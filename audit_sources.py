"""Reconcile saved API responses with tables using IDs, parents and timestamps."""
import hashlib
import json
import pandas as pd
from core import ROOT,text_hash,select_cohort
from reporting import latest_snapshot


def main():
    folder=latest_snapshot();manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    comments=pd.read_csv(folder/'comments.csv',keep_default_na=False).set_index('comment_id')
    analysed=pd.read_csv(folder/'analysed.csv',keep_default_na=False)
    videos=pd.read_csv(folder/'videos.csv',keep_default_na=False).set_index('video_id')
    assert comments.index.is_unique
    parent_video={};found={};reply_payloads=[];hashes=0;metadata_count=0
    for request in manifest['requests']:
        raw=(folder/'raw'/request['file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==request['sha256'],'Raw response hash mismatch'
        hashes+=1;payload=json.loads(raw)
        if request['resource']=='videos':
            for video in payload['items']:
                saved=videos.loc[video['id']]
                assert saved.channel_id==video['snippet']['channelId']
                assert pd.Timestamp(saved.published_at)==pd.Timestamp(video['snippet']['publishedAt'])
                metadata_count+=1
        if request['resource']=='commentThreads':
            requested_video=request['parameters']['videoId']
            for thread in payload.get('items',[]):
                assert thread['snippet']['videoId']==requested_video,'Response video differs from requested video'
                comment=thread['snippet']['topLevelComment'];cid=comment['id']
                assert cid not in found,'Duplicate source comment'
                found[cid]=(requested_video,'',comment['snippet']);parent_video[cid]=requested_video
        if request['resource']=='comments':reply_payloads.append((request['parameters']['parentId'],payload))
    replies=0
    for requested_parent,payload in reply_payloads:
        for comment in payload.get('items',[]):
            cid=comment['id'];snippet=comment['snippet']
            assert snippet['parentId']==requested_parent,'Reply parent differs from requested parent'
            assert cid not in found,'Duplicate source reply'
            found[cid]=(parent_video[requested_parent],requested_parent,snippet);replies+=1
    assert set(found)==set(comments.index),'Table/source comment ID mismatch'
    for cid,(video,parent,snippet) in found.items():
        saved=comments.loc[cid]
        assert saved.video_id==video and saved.parent_id==parent,'Crossed video or parent join'
        assert text_hash(saved.text_raw)==text_hash(snippet.get('textOriginal',snippet.get('textDisplay','')))
        assert pd.Timestamp(saved.published_at)==pd.Timestamp(snippet['publishedAt'])
        assert pd.Timestamp(saved.updated_at)==pd.Timestamp(snippet['updatedAt'])
    expected=select_cohort(comments.reset_index())
    assert set(analysed.comment_id)==set(expected.comment_id),'Six-hour cohort mismatch'
    assert all(text_hash(r.text_raw)==r.text_hash for r in analysed.itertuples())
    sample=pd.read_csv(ROOT/'data/stance_sample.csv',keep_default_na=False)
    assert all(comments.loc[r.comment_id].video_id==r.video_id for r in sample.itertuples())
    report=dict(status='passed',raw_response_hashes_checked=hashes,video_metadata_rows_checked=metadata_count,
        top_level_video_links_checked=len(parent_video),reply_parent_and_video_links_checked=replies,
        total_source_rows_reconciled=len(found),six_hour_cohort_rows=len(expected),stance_sample_video_links_checked=len(sample),
        wording_and_publication_edit_timestamps_match_saved_responses=True,
        method='Top-level response snippet.videoId checked against request; replies checked through response parentId and that parent video. No new API collection.',
        timing='UTC comment publication in [video publication, video publication+6h); latest edits before cutoff; collection after mature cutoff.',
        scope='Checks saved API-returned content at capture; cannot recover deleted/hidden comments or independently verify transfer claims.')
    (ROOT/'outputs/source_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
