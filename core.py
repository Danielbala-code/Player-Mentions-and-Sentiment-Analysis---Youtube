"""Inspectable preparation and review functions. No credentials or network calls."""
import hashlib
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlparse,parse_qs
import pandas as pd

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
LABELS=['Positive','Neutral','Negative','Mixed','Unclear']
COMMENT_COLUMNS=['comment_id','video_id','parent_id','comment_type','text_raw','published_at','updated_at','like_count','video_published_at','retrieved_at']


def parse_video_id(value):
    value=value.strip()
    if re.fullmatch(r'[A-Za-z0-9_-]{11}',value):return value
    url=urlparse(value)
    host=(url.hostname or '').lower()
    if url.scheme!='https':raise ValueError('Use an https YouTube URL or an 11-character video ID.')
    if host=='youtu.be':candidate=url.path.strip('/').split('/')[0]
    elif host in ['youtube.com','www.youtube.com','m.youtube.com']:
        candidate=parse_qs(url.query).get('v',[''])[0]
        if url.path.startswith(('/shorts/','/live/')):candidate=url.path.strip('/').split('/')[1]
    else:raise ValueError('This is not a supported YouTube host.')
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}',candidate):raise ValueError('Video ID not found.')
    return candidate


def select_cohort(comments,hours=6):
    if comments.empty:return comments.copy()
    frame=comments.copy()
    for column in ['published_at','updated_at','video_published_at','retrieved_at']:
        frame[column]=pd.to_datetime(frame[column],utc=True,format='ISO8601')
    end=frame['video_published_at']+pd.Timedelta(hours=hours)
    mask=(frame['comment_type'].eq('top_level')&frame['published_at'].ge(frame['video_published_at'])
          &frame['published_at'].lt(end)&frame['updated_at'].lt(end)&frame['retrieved_at'].ge(end))
    return frame.loc[mask].copy()


def normalise(text):
    text=unicodedata.normalize('NFKD',str(text)).casefold()
    return ''.join(x for x in text if not unicodedata.combining(x))


def text_hash(text):
    return hashlib.sha256(str(text).encode('utf-8')).hexdigest()


def score_comments(comments):
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    analyzer=SentimentIntensityAnalyzer()
    frame=comments.copy()
    scores=frame['text_raw'].map(analyzer.polarity_scores)
    frame['compound']=scores.map(lambda s:s['compound'])
    frame['model_label']=frame['compound'].map(lambda s:'Positive' if s>=.05 else 'Negative' if s<=-.05 else 'Neutral')
    frame['text_hash']=frame['text_raw'].map(text_hash)
    normalised=frame['text_raw'].map(normalise).str.replace(r'\s+',' ',regex=True).str.strip()
    frame['duplicate_text']=normalised.duplicated(keep=False)
    frame['review_flags']=frame.apply(review_flags,axis=1)
    frame['source_url']='https://www.youtube.com/watch?v='+frame['video_id']+'&lc='+frame['comment_id']
    return apply_reviews(frame,{})


def review_flags(row):
    text=str(row['text_raw'])
    flags=[]
    if len(text.split())<4:flags.append('Short text')
    if row['compound']==0:flags.append('No net lexical signal')
    if row['duplicate_text']:flags.append('Repeated wording')
    if re.search(r'\b(better than|worse than|but|versus|vs)\b',text,re.I):flags.append('Comparison or contrast')
    if re.search(r'\b(lol|lmao|yeah right|as if)\b|[😂🤣💀]',text,re.I):flags.append('Possible irony')
    return '; '.join(flags)


def apply_reviews(comments,reviews):
    frame=comments.copy()
    for column,default in [('review_label',''),('review_language','Unverified'),('review_notes',''),('human_confirmed',False)]:
        frame[column]=[reviews.get(r.comment_id,{}).get(column,default)
                       if reviews.get(r.comment_id,{}).get('text_hash')==r.text_hash else default
                       for r in frame.itertuples()]
    valid=frame['human_confirmed'].eq(True)&frame['review_label'].isin(LABELS)
    frame['effective_label']=frame['review_label'].where(valid,frame['model_label'])
    frame.loc[frame['human_confirmed'].eq(True)&frame['review_language'].eq('Other'),'effective_label']='Excluded (language)'
    return frame


def entity_mentions(comments,definitions):
    rows=[]
    for entity in definitions:
        aliases=[normalise(x) for x in entity['aliases'] if x.strip()]
        pattern=r'(?<!\w)(?:'+'|'.join(re.escape(x) for x in aliases)+r')(?!\w)'
        matched=comments['text_raw'].map(normalise).str.contains(pattern,regex=True,na=False)
        if entity.get('video_ids'):matched&=comments['video_id'].isin(entity['video_ids'])
        if entity.get('exclude_phrases'):
            exclusion='|'.join(re.escape(normalise(x)) for x in entity['exclude_phrases'])
            matched&=~comments['text_raw'].map(normalise).str.contains(exclusion,regex=True,na=False)
        for row in comments.loc[matched].itertuples():
            rows.append(dict(comment_id=row.comment_id,video_id=row.video_id,entity_id=entity['entity_id'],
                entity_name=entity['name'],entity_kind=entity['kind'],text_raw=row.text_raw,
                text_hash=text_hash(row.text_raw),include_match=True,target_tone='Unreviewed',target_notes='',target_confirmed=False))
    columns=['comment_id','video_id','entity_id','entity_name','entity_kind','text_raw','text_hash','include_match','target_tone','target_notes','target_confirmed']
    result=pd.DataFrame(rows,columns=columns)
    assert not result.duplicated(['comment_id','entity_id']).any()
    return result


def apply_target_reviews(mentions,reviews):
    result=mentions.copy()
    for column,default in [('include_match',True),('target_tone','Unreviewed'),('target_notes',''),('target_confirmed',False)]:
        result[column]=[reviews.get(r.comment_id+'|'+r.entity_id,{}).get(column,default)
            if reviews.get(r.comment_id+'|'+r.entity_id,{}).get('text_hash')==r.text_hash else default
            for r in result.itertuples()]
    result['target_confirmed']=result['target_confirmed'].eq(True)&result['target_tone'].isin(LABELS)
    result.loc[~result['target_confirmed'],'target_tone']='Unreviewed'
    return result


def csv_bytes(frame):
    """Spreadsheet-safe text at the export boundary; original stored text is intact."""
    safe=frame.copy()
    for column in safe.select_dtypes(include=['object','str']).columns:
        safe[column]=safe[column].map(lambda x:"'"+x if isinstance(x,str) and x.startswith(('=','+','-','@')) else x)
    return safe.to_csv(index=False).encode('utf-8-sig')
