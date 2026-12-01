"""One bounded metadata search. Select videos before reading their comments."""
from datetime import datetime,timezone
import json
from pathlib import Path
import pandas as pd
from collect import YouTube,local_key
from core import ROOT

folder=ROOT/'data'/('discovery_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
(folder/'raw').mkdir(parents=True)
api=YouTube(local_key(),folder)
queries=['West Ham January transfer','West Ham transfer news']
found={}
for i,query in enumerate(queries):
    result=api.get('search',dict(part='snippet',q=query,type='video',maxResults=25,order='date',publishedAfter='2026-11-01T00:00:00Z'),f'search_{i}')
    for item in result.get('items',[]):
        found[item['id']['videoId']]=item['snippet']
rows=[]
ids=list(found)
if ids:
    result=api.get('videos',dict(part='snippet,statistics,contentDetails',id=','.join(ids)),'candidate_metadata')
    for video in result.get('items',[]):
        snippet=video['snippet'];stats=video['statistics']
        rows.append(dict(video_id=video['id'],title=snippet['title'],channel_title=snippet['channelTitle'],channel_id=snippet['channelId'],
            published_at=snippet['publishedAt'],duration=video['contentDetails']['duration'],
            comment_count=int(stats.get('commentCount',0)),views=int(stats.get('viewCount',0)),
            source_url='https://www.youtube.com/watch?v='+video['id'],description=snippet.get('description','')))
pd.DataFrame(rows).to_csv(folder/'candidates.csv',index=False,encoding='utf-8-sig')
(folder/'manifest.json').write_text(json.dumps(dict(queries=queries,published_after='2026-11-01T00:00:00Z',requests=api.requests),indent=2),encoding='utf-8')
print('Saved candidate metadata:',folder)
print(pd.DataFrame(rows).drop(columns=['description','channel_id']).to_string(index=False))
