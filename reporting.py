"""One preparation path shared by the app and exports."""
import json
from datetime import datetime,timezone
from pathlib import Path
import subprocess
import pandas as pd
from core import ROOT,apply_reviews,entity_mentions,apply_target_reviews,normalise
from transfer_analysis import extract_discussion

NODE=Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/node/bin/node.exe')


def read_json(path,default):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else default


def latest_snapshot():
    pointer=read_json(ROOT/'data/latest.json',{})
    return Path(pointer['path']) if pointer else None


def prepare(snapshot,extra_names=None):
    snapshot=Path(snapshot)
    videos=pd.read_csv(snapshot/'videos.csv',keep_default_na=False)
    comments=pd.read_csv(snapshot/'analysed.csv',keep_default_na=False)
    comments=apply_reviews(comments,read_json(ROOT/'reviews/comments.json',{}))
    discussion=extract_discussion(comments)
    fields=['comment_id','topic_tags','topic_triggers','amount_raw','amount_values','unresolved_amount_raw','money_context','require_review','evidence_status']
    comments=comments.merge(discussion[fields],on='comment_id',validate='one_to_one')
    comments['topics']=comments['topic_tags'].map(lambda x:', '.join(json.loads(x)))
    comments['quoted_money']=comments['amount_raw'].map(lambda x:'; '.join(json.loads(x)))
    comments['unresolved_money']=comments['unresolved_amount_raw'].map(lambda x:'; '.join(json.loads(x)))
    if 'review_flags' not in comments:comments['review_flags']=''
    comments['review_flags']=comments['review_flags'].where(comments['unresolved_money'].eq(''),comments['review_flags']+'; Unresolved number/unit: '+comments['unresolved_money'])
    finance_tags={'transfer preference','fee discussion','loan','contract'}
    comments['transfer_cue']=comments['topic_tags'].map(lambda x:bool(set(json.loads(x))&finance_tags))|comments['quoted_money'].ne('')|comments['unresolved_money'].ne('')
    definitions=read_json(ROOT/'entities.json',[])
    known={normalise(alias) for entity in definitions for alias in entity['aliases']}
    for name in extra_names or []:
        name=name.strip();identity=normalise(name)
        if name and identity not in known:
            definitions.append(dict(entity_id='custom:'+identity,name=name,kind='player',aliases=[name]))
            known.add(identity)
    mentions=entity_mentions(comments,definitions)
    mentions=apply_target_reviews(mentions,read_json(ROOT/'reviews/targets.json',{}))
    active=mentions.loc[mentions['include_match'].eq(True)]
    names=active.groupby('comment_id')['entity_name'].agg(lambda x:', '.join(x)).to_dict()
    comments['players']=comments['comment_id'].map(names).fillna('')
    manifest=read_json(snapshot/'manifest.json',{})
    config=read_json(ROOT/'sample.json',{})
    groups={r['video_id']:r.get('source_group','Other source') for r in config.get('videos',[])}
    videos['source_group']=videos['video_id'].map(groups).fillna('Custom selection')
    videos['eligible_comments']=videos['video_id'].map(comments.groupby('video_id').size()).fillna(0).astype(int)
    summary=active.groupby(['entity_id','entity_name']).agg(mention_comments=('comment_id','nunique'),videos_with_mentions=('video_id','nunique'),reviewed_pairs=('target_confirmed','sum')).reset_index()
    summary['eligible_comments']=len(comments)
    summary['mention_rate']=summary['mention_comments']/len(comments) if len(comments) else 0
    grid=pd.DataFrame([{'entity_id':e['entity_id'],'entity_name':e['name'],'video_id':v} for e in definitions for v in videos['video_id']])
    per_video=active.groupby(['entity_id','video_id']).size().rename('mention_comments').reset_index()
    features=grid.merge(per_video,on=['entity_id','video_id'],how='left').merge(videos[['video_id','published_at','source_group','eligible_comments']],on='video_id',validate='many_to_one')
    features['mention_comments']=features['mention_comments'].fillna(0).astype(int)
    features['mention_rate']=features['mention_comments'].div(features['eligible_comments'].replace(0,float('nan')))
    features['analysis_cutoff_utc']=(pd.to_datetime(features['published_at'],utc=True)+pd.Timedelta(hours=6)).astype(str)
    features['collected_at_utc']=manifest.get('completed_at','')
    audit=read_json(ROOT/'kent_review.json',{'method':'AI-assisted review pending','rows':[],'issues':[]})
    hashes=comments.set_index('comment_id')['text_hash'].to_dict()
    audit_matches=audit.get('snapshot_name')==snapshot.name and all(hashes.get(cid)==value for cid,value in audit.get('source_comment_hashes',{}).items())
    if not audit_matches:audit={'method':'No AI context audit matched to this snapshot. Review the current wording.','rows':[],'issues':[]}
    return dict(videos=videos,comments=comments,mentions=mentions,players=summary,features=features,manifest=manifest,audit=audit,snapshot=str(snapshot))


def records(frame):return json.loads(frame.to_json(orient='records',date_format='iso'))


def export_excel(case):
    if not NODE.exists():raise RuntimeError('Excel regeneration needs the configured local export runtime. CSV downloads work without it; the saved case workbook is also supplied.')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder=ROOT/'outputs'/('export_'+stamp);folder.mkdir(parents=True)
    payload={k:records(case[k]) for k in ['videos','comments','mentions','players','features']}
    payload['manifest']=case['manifest'];payload['ai_audit']=case['audit']
    (folder/'payload.json').write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
    process=subprocess.run([str(NODE),str(ROOT/'build_workbook.mjs'),str(folder)],capture_output=True,text=True,encoding='utf-8',timeout=150)
    if process.returncode:
        (folder/'export_error.log').write_text(process.stderr,encoding='utf-8')
        raise RuntimeError('Excel export failed. The local export log contains diagnostics; CSV exports remain available.')
    return folder/'Football_transfer_discussion.xlsx'
