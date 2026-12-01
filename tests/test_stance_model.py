import unittest
import pandas as pd
from core import text_hash
from stance_model import LABELS, model_text, attach_labels, fit_model, run_experiment,validate_sample_manifest


def fixture():
    rows=[]
    phrases=['please keep targetplayer','sell targetplayer now','targetplayer played yesterday','only keep targetplayer if cheap']
    for group,label in enumerate(LABELS):
        for i in range(4):
            text=f'{phrases[group]} example{group}{i}'
            rows.append(dict(review_id=len(rows)+1,comment_id=f'c{group}{i}',entity_id='p',entity_name='Player',video_id=f'v{group}',text_raw=text,text_hash=text_hash(text),model_text=text,split='train' if i<3 else 'test',stance_label=label,human_reviewed=True,label_source='human_app',label_status='Reviewed'))
    return pd.DataFrame(rows)


class StanceTests(unittest.TestCase):
    def test_name_masking_preserves_negation_and_handles_curly_apostrophes(self):
        value=model_text('Don’t sign Sancho. SANCHO is not ready.',['Sancho'])
        self.assertIn("don't sign targetplayer",value)
        self.assertIn('not ready',value)
        self.assertNotIn('sancho',value)

    def test_reviews_need_target_hash_and_human_provenance(self):
        frame=fixture().iloc[:1]
        row=frame.iloc[0]
        good=dict(entity_id='p',text_hash=row.text_hash,stance_label=LABELS[0],human_reviewed=True,label_source='human_chat')
        self.assertEqual(attach_labels(frame,{'1':good}).iloc[0].label_status,'Reviewed')
        for field,value in [('text_hash','stale'),('entity_id','wrong'),('human_reviewed',False),('label_source','AI draft')]:
            changed={**good,field:value}
            self.assertEqual(attach_labels(frame,{'1':changed}).iloc[0].label_status,'Unreviewed')

    def test_vectorizer_fits_training_rows_only(self):
        data=fixture();data.loc[data.split.eq('test'),'model_text']='holdoutonlytoken'
        model=fit_model(data.loc[data.split.eq('train')])
        self.assertNotIn('holdoutonlytoken',model.named_steps['tfidf'].vocabulary_)
        self.assertIn('keep targetplayer',model.named_steps['tfidf'].vocabulary_)

    def test_reports_actual_held_out_count_and_majority_benchmark(self):
        report,predictions,coefficients=run_experiment(fixture())
        self.assertEqual(report['test_rows'],4)
        self.assertEqual(len(predictions),4)
        self.assertIn('majority_accuracy',report)
        self.assertTrue(set(coefficients.label).issubset(set(LABELS)))

    def test_duplicate_comment_cannot_cross_split(self):
        data=fixture();data.loc[data.index[-1],'comment_id']=data.iloc[0].comment_id
        with self.assertRaisesRegex(ValueError,'duplicate'):run_experiment(data)

    def test_unreviewed_rows_prevent_evaluation(self):
        data=fixture();data.loc[0,'label_status']='Unreviewed'
        with self.assertRaisesRegex(ValueError,'review'):run_experiment(data)

    def test_same_wording_cannot_cross_split(self):
        data=fixture();data.loc[data.index[-1],'model_text']=data.iloc[0].model_text
        with self.assertRaisesRegex(ValueError,'duplicate'):run_experiment(data)

    def test_changed_wording_invalidates_old_label_even_if_hash_column_is_stale(self):
        frame=fixture().iloc[:1].copy();row=frame.iloc[0]
        review=dict(entity_id='p',text_hash=row.text_hash,stance_label=LABELS[0],human_reviewed=True,label_source='human_chat')
        frame.loc[frame.index[0],'text_raw']='Changed wording'
        self.assertEqual(attach_labels(frame,{'1':review}).iloc[0].label_status,'Unreviewed')

    def test_direct_caller_cannot_bypass_human_provenance(self):
        data=fixture();data.loc[0,'label_source']='AI draft'
        with self.assertRaisesRegex(ValueError,'human'):run_experiment(data)

    def test_frozen_split_cannot_be_changed(self):
        data=fixture();fields=['review_id','comment_id','entity_id','text_hash','split']
        manifest={'rows':data[fields].to_dict('records')}
        validate_sample_manifest(data,manifest)
        data.loc[0,'split']='test'
        with self.assertRaisesRegex(ValueError,'frozen'):validate_sample_manifest(data,manifest)


if __name__=='__main__':unittest.main()
