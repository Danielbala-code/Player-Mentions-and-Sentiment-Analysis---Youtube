import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import pandas as pd
from core import text_hash
from reporting import prepare


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.snapshot=self.root/'case';self.snapshot.mkdir()
        self.text='Player A was great.'
        pd.DataFrame([dict(video_id='abcdefghijk',title='Test',channel_title='Source',published_at='2026-11-01T00:00:00Z',public_comment_count=1,source_url='https://www.youtube.com/watch?v=abcdefghijk')]).to_csv(self.snapshot/'videos.csv',index=False)
        pd.DataFrame([dict(comment_id='c1',video_id='abcdefghijk',text_raw=self.text,model_label='Positive',text_hash=text_hash(self.text))]).to_csv(self.snapshot/'analysed.csv',index=False)
        (self.snapshot/'manifest.json').write_text(json.dumps({'completed_at':'2026-11-02T00:00:00Z'}))
        (self.root/'entities.json').write_text(json.dumps([dict(entity_id='local:a',name='Player A',kind='player',aliases=['Player A'])]))

    def tearDown(self):self.temp.cleanup()

    def test_repeated_or_existing_additional_aliases_do_not_duplicate(self):
        with patch('reporting.ROOT',self.root):case=prepare(self.snapshot,['Player A','player a','Another Player','Another Player'])
        self.assertEqual(len(case['mentions']),1)
        self.assertEqual(len(case['features']),2)

    def test_context_audit_requires_snapshot_and_wording(self):
        audit=dict(snapshot_name='case',source_comment_hashes={'c1':text_hash(self.text)},method='draft',rows=[{'comment_id':'c1'}])
        (self.root/'kent_review.json').write_text(json.dumps(audit))
        with patch('reporting.ROOT',self.root):self.assertEqual(len(prepare(self.snapshot)['audit']['rows']),1)
        audit['source_comment_hashes']['c1']='stale'
        (self.root/'kent_review.json').write_text(json.dumps(audit))
        with patch('reporting.ROOT',self.root):self.assertEqual(prepare(self.snapshot)['audit']['rows'],[])

    def test_excluded_alias_updates_summary_and_features(self):
        (self.root/'reviews').mkdir()
        (self.root/'reviews/targets.json').write_text(json.dumps({'c1|local:a':dict(text_hash=text_hash(self.text),include_match=False)}))
        with patch('reporting.ROOT',self.root):case=prepare(self.snapshot)
        self.assertTrue(case['players'].empty)
        self.assertEqual(case['features']['mention_comments'].sum(),0)


if __name__=='__main__':unittest.main()
