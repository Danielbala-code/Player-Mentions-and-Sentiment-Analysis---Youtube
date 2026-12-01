import unittest
import pandas as pd
from core import parse_video_id, select_cohort, entity_mentions, text_hash, apply_reviews


class CoreTests(unittest.TestCase):
    def test_url_and_host_boundaries(self):
        self.assertEqual(parse_video_id('https://www.youtube.com/watch?v=GaNQKUwRcDQ&t=10'),'GaNQKUwRcDQ')
        self.assertEqual(parse_video_id('https://youtu.be/GaNQKUwRcDQ'),'GaNQKUwRcDQ')
        for value in ['https://youtube.com.evil.test/watch?v=GaNQKUwRcDQ','https://evil.test/GaNQKUwRcDQ','bad-id']:
            with self.assertRaises(ValueError):parse_video_id(value)

    def test_six_hour_and_edit_boundaries(self):
        rows=[['a','2026-11-27T00:00:00Z','2026-11-27T00:00:00Z','top_level'],
              ['b','2026-11-27T06:00:00Z','2026-11-27T06:00:00Z','top_level'],
              ['c','2026-11-27T01:00:00Z','2026-11-27T06:01:00Z','top_level'],
              ['d','2026-11-27T01:00:00Z','2026-11-27T01:00:00Z','reply']]
        frame=pd.DataFrame(rows,columns=['comment_id','published_at','updated_at','comment_type'])
        frame['video_published_at']='2026-11-27T00:00:00Z'
        frame['retrieved_at']='2026-11-28T00:00:00Z'
        self.assertEqual(select_cohort(frame)['comment_id'].tolist(),['a'])

    def test_incomplete_window_is_not_comparable(self):
        frame=pd.DataFrame([dict(comment_id='a',published_at='2026-11-27T01:00:00Z',updated_at='2026-11-27T01:00:00Z',comment_type='top_level',video_published_at='2026-11-27T00:00:00Z',retrieved_at='2026-11-27T02:00:00Z')])
        self.assertTrue(select_cohort(frame).empty)

    def test_mentions_are_explicit_once_per_target(self):
        definitions=[dict(entity_id='player:bowen',name='Jarrod Bowen',kind='player',aliases=['Bowen']),dict(entity_id='player:mavropanos',name='Konstantinos Mavropanos',kind='player',aliases=['Mavropanos'])]
        frame=pd.DataFrame([dict(comment_id='a',video_id='v',text_raw='Bowen brilliant, Bowen! Mavropanos awful.',model_label='Positive')])
        pairs=entity_mentions(frame,definitions)
        self.assertEqual(len(pairs),2)
        self.assertTrue(pairs['target_tone'].eq('Unreviewed').all())
        self.assertTrue(entity_mentions(frame.assign(text_raw='The forward was great'),definitions).empty)

    def test_review_attaches_only_to_same_text(self):
        frame=pd.DataFrame([dict(comment_id='a',text_raw='Great goal',model_label='Positive',text_hash=text_hash('Great goal'))])
        reviews={'a':dict(text_hash=text_hash('Great goal'),review_label='Negative',review_language='English',review_notes='sarcasm',human_confirmed=True)}
        result=apply_reviews(frame,reviews)
        self.assertEqual(result.iloc[0]['effective_label'],'Negative')
        changed=frame.assign(text_raw='Edited wording',text_hash=text_hash('Edited wording'))
        self.assertEqual(apply_reviews(changed,reviews).iloc[0]['effective_label'],'Positive')

    def test_unconfirmed_review_does_not_replace_baseline(self):
        frame=pd.DataFrame([dict(comment_id='a',text_raw='Great',model_label='Positive',text_hash=text_hash('Great'))])
        reviews={'a':dict(text_hash=text_hash('Great'),review_label='Negative',human_confirmed=False)}
        self.assertEqual(apply_reviews(frame,reviews).iloc[0]['effective_label'],'Positive')

    def test_empty_cohort(self):
        frame=pd.DataFrame(columns=['comment_id','published_at','updated_at','comment_type','video_published_at','retrieved_at'])
        self.assertTrue(select_cohort(frame).empty)


if __name__=='__main__':unittest.main()
