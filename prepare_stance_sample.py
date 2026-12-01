"""Freeze review IDs and the split before human labels arrive. No API calls."""
import json
from pathlib import Path
import pandas as pd
from core import ROOT,text_hash
from reporting import prepare,latest_snapshot,read_json
from stance_model import model_text

IDS=[
'Ugwoj7Ld9-PQYM5k8vl4AaABAg','UgxWlUMN8hkRr32yZ3x4AaABAg','UgyV7X4merfrbfoMZUx4AaABAg',
'UgxqEvWlqrZbWE_2kVJ4AaABAg','UgxCKDIpGvD8UDDGPgJ4AaABAg','Ugw3xAgyJH3mfVWt_YV4AaABAg',
'Ugw00Ih-WlbURJgMBiZ4AaABAg','UgyutHBO3rJjwOO5XcV4AaABAg','UgxDYoNOl2zoIs_rpfN4AaABAg',
'UgxxSPqx939Sjpxxaj94AaABAg','Ugx2JMLcUnyk5N59L9F4AaABAg','Ugx0LOWhIY1nBTtAIO14AaABAg',
'UgzhnWZQotIx3m32UJR4AaABAg','Ugy_cqwHi9ouCfUOjJd4AaABAg','UgzVy6cARn7xPVTZkd94AaABAg',
'Ugz-bpgwquqdRgKspMx4AaABAg','Ugz7LU5Qj2PjIyera9Z4AaABAg','UgySui3cbr4GzY9m_mx4AaABAg',
'Ugzi5fWg0p9RLvpWaCR4AaABAg','UgwVYQf1QfD4-rz3KWV4AaABAg']
TRAIN_IDS={1,3,4,5,7,8,10,11,13,14,15,20}


def main():
    case=prepare(latest_snapshot());mentions=case['mentions'].loc[lambda d:d.include_match]
    counts=mentions.groupby('comment_id').size();mentions=mentions.loc[mentions.comment_id.map(counts).eq(1)]
    lookup=mentions.set_index('comment_id');comments=case['comments'].set_index('comment_id')
    definitions={e['entity_id']:e for e in read_json(ROOT/'entities.json',[])}
    rows=[]
    for i,cid in enumerate(IDS,1):
        row=lookup.loc[cid];source=comments.loc[cid]
        rows.append(dict(review_id=i,comment_id=cid,entity_id=row.entity_id,entity_name=row.entity_name,video_id=row.video_id,
            text_raw=row.text_raw,text_hash=text_hash(row.text_raw),source_url=source.source_url,
            model_label=source.model_label,model_text=model_text(row.text_raw,definitions[row.entity_id]['aliases']),
            split='train' if i in TRAIN_IDS else 'test',
            video_published_at_utc=str(source.video_published_at),comment_published_at_utc=str(source.published_at),
            comment_updated_at_utc=str(source.updated_at),collected_at_utc=str(source.retrieved_at),
            hours_after_video=(pd.Timestamp(source.published_at)-pd.Timestamp(source.video_published_at)).total_seconds()/3600,
            window_end_utc=str(pd.Timestamp(source.video_published_at)+pd.Timedelta(hours=6))))
    sample=pd.DataFrame(rows);path=ROOT/'data/stance_sample.csv'
    if path.exists():
        old=pd.read_csv(path,keep_default_na=False)
        assert old.to_dict('records')==sample[old.columns].to_dict('records'),'Do not silently replace a frozen review sample.'
    sample.to_csv(path,index=False)
    manifest=dict(method='Purposive diagnostic sample, not random or representative',sample_rows=20,train_rows=12,test_rows=8,
        split_frozen_before_human_labels=True,target='Transfer stance towards one explicit tracked player; acquisition and retention',
        raw_text_public=False,source_snapshot=Path(case['snapshot']).name,
        rows=sample[['review_id','comment_id','entity_id','video_id','text_hash','split','video_published_at_utc','comment_published_at_utc','comment_updated_at_utc','collected_at_utc','hours_after_video','window_end_utc']].to_dict('records'))
    (ROOT/'outputs/stance_sample_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('Frozen 20 review rows: 12 training, 8 held out. No human labels assigned.')


if __name__=='__main__':main()
