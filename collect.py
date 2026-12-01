"""Collect only selected public video/comment fields. Never output credentials."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import time
import requests
import pandas as pd
from core import ROOT,COMMENT_COLUMNS,parse_video_id,select_cohort,score_comments


def local_key():
    if os.environ.get('YOUTUBE_API_KEY'):return os.environ['YOUTUBE_API_KEY']
    paths=[ROOT/'.env',ROOT.parent/'f1_media_intelligence/.env']
    for path in paths:
        if not path.exists():continue
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if '=' not in line or line.lstrip().startswith('#'):continue
            name,value=line.strip().removeprefix('export ').split('=',1)
            if name.strip() in ['YOUTUBE_API_KEY','YOUTUBE_KEY','GOOGLE_API_KEY','API_KEY']:
                return value.strip().strip(chr(34)).strip(chr(39))
    return None


def utc_now():return datetime.now(timezone.utc).isoformat()


class YouTube:
    def __init__(self,key,folder):
        self.key=key;self.folder=folder;self.requests=[];self.session=requests.Session()

    def get(self,resource,params,name):
        for attempt in range(3):
            try:response=self.session.get('https://www.googleapis.com/youtube/v3/'+resource,params={**params,'key':self.key},timeout=25)
            except requests.RequestException:raise RuntimeError('YouTube network request failed; credential and URL details suppressed.') from None
            if response.status_code not in [429,500,502,503] or attempt==2:break
            time.sleep(.5*(2**attempt))
        payload=response.json()
        if response.status_code!=200:
            reasons=[e.get('reason','unknown') for e in payload.get('error',{}).get('errors',[])]
            raise RuntimeError(f'YouTube HTTP {response.status_code}: '+', '.join(reasons))
        raw=json.dumps(payload,ensure_ascii=False,indent=2).encode('utf-8')
        filename=name+'.json';(self.folder/'raw'/filename).write_bytes(raw)
        self.requests.append(dict(resource=resource,parameters=params,file=filename,sha256=hashlib.sha256(raw).hexdigest(),retrieved_at=utc_now()))
        return payload


def flatten(comment,video,kind,parent,retrieved):
    snippet=comment['snippet']
    return dict(comment_id=comment['id'],video_id=video['video_id'],parent_id=parent,comment_type=kind,
        text_raw=snippet.get('textOriginal',snippet.get('textDisplay','')),published_at=snippet['publishedAt'],
        updated_at=snippet['updatedAt'],like_count=snippet.get('likeCount',0),
        video_published_at=video['published_at'],retrieved_at=retrieved)


def collect(ids,key,out=None,include_replies=True):
    ids=list(dict.fromkeys(parse_video_id(x) for x in ids))
    if not ids or len(ids)>8:raise ValueError('Select between one and eight videos for this pilot.')
    if not key:raise ValueError('A YouTube API key is required for a new collection.')
    out=Path(out) if out else ROOT/'data'/('snapshot_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    if out.exists():raise ValueError('Use a new snapshot folder to preserve previous captures.')
    (out/'raw').mkdir(parents=True)
    api=YouTube(key,out);started=utc_now()
    payload=api.get('videos',dict(part='snippet,statistics,contentDetails',id=','.join(ids)),'video_metadata')
    items={v['id']:v for v in payload['items']}
    if set(ids)!=set(items):raise ValueError('One or more selected videos are unavailable. The saved metadata can be inspected.')
    videos=[];rows=[];statuses=[]
    for video_id in ids:
        raw=items[video_id];snippet=raw['snippet'];stats=raw['statistics']
        video=dict(video_id=video_id,title=snippet['title'],channel_id=snippet['channelId'],channel_title=snippet['channelTitle'],
            published_at=snippet['publishedAt'],duration=raw['contentDetails']['duration'],
            public_comment_count=int(stats['commentCount']) if 'commentCount' in stats else None,
            views_at_retrieval=int(stats.get('viewCount',0)),source_url='https://www.youtube.com/watch?v='+video_id)
        videos.append(video);token=None;page=0;threads=[]
        try:
            while True:
                page+=1
                params=dict(part='snippet',videoId=video_id,maxResults=100,order='time',textFormat='plainText',fields='nextPageToken,items(id,snippet(videoId,totalReplyCount,topLevelComment(id,snippet(textOriginal,textDisplay,publishedAt,updatedAt,likeCount))))')
                if token:params['pageToken']=token
                result=api.get('commentThreads',params,f'{video_id}_top_{page:03}')
                threads.extend(result.get('items',[]));token=result.get('nextPageToken')
                if not token:break
        except RuntimeError as error:
            if 'commentsDisabled' not in str(error):raise
            statuses.append(dict(video_id=video_id,status='Comments disabled',replies_complete=False))
            continue
        captured=utc_now()
        rows.extend(flatten(t['snippet']['topLevelComment'],video,'top_level','',captured) for t in threads)
        for i,thread in enumerate(threads):
            parent=thread['snippet']['topLevelComment']['id']
            if not include_replies or thread['snippet'].get('totalReplyCount',0)==0:continue
            token=None;page=0
            while True:
                page+=1;params=dict(part='snippet',parentId=parent,maxResults=100,textFormat='plainText',fields='nextPageToken,items(id,snippet(parentId,textOriginal,textDisplay,publishedAt,updatedAt,likeCount))')
                if token:params['pageToken']=token
                result=api.get('comments',params,f'{video_id}_thread_{i:04}_replies_{page:03}')
                rows.extend(flatten(c,video,'reply',parent,utc_now()) for c in result.get('items',[]))
                token=result.get('nextPageToken')
                if not token:break
        statuses.append(dict(video_id=video_id,status='Public API pagination complete',replies_complete=include_replies))
        print(f"Collected {video_id}: {len(threads)} top-level threads",flush=True)
    comments=pd.DataFrame(rows,columns=COMMENT_COLUMNS)
    assert comments['comment_id'].is_unique,'Duplicate IDs in snapshot; investigate before analysis.'
    parents=set(comments.loc[comments['comment_type'].eq('top_level'),'comment_id'])
    assert comments.loc[comments['comment_type'].eq('reply'),'parent_id'].isin(parents).all()
    cohort=select_cohort(comments)
    analysed=score_comments(cohort)
    for frame,name in [(pd.DataFrame(videos),'videos'),(comments,'comments'),(analysed,'analysed')]:
        frame.to_csv(out/(name+'.csv'),index=False,encoding='utf-8-sig')
    manifest=dict(started_at=started,completed_at=utc_now(),video_ids=ids,requests=api.requests,statuses=statuses,
        raw_comment_records=len(comments),cohort_comments=len(cohort),window_hours=6,
        method='Top-level first-six-hour mature windows; latest edits at/after boundary excluded. Replies separate. VADER English rule/lexicon baseline; no target sentiment inference or demographics.')
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'data').mkdir(exist_ok=True)
    (ROOT/'data/latest.json').write_text(json.dumps({'path':str(out.resolve())}),encoding='utf-8')
    print(json.dumps({'snapshot':str(out),'raw_records':len(comments),'cohort':len(cohort),'requests':len(api.requests)},ensure_ascii=False))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--ids',nargs='*');parser.add_argument('--out')
    args=parser.parse_args()
    config=json.loads((ROOT/'sample.json').read_text(encoding='utf-8'))
    collect(args.ids or [v['video_id'] for v in config['videos']],local_key(),args.out)
