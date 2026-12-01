"""Small supervised stance experiment. Human labels are never inferred."""
import hashlib
import json
import re
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,confusion_matrix,f1_score
from sklearn.pipeline import Pipeline
from core import normalise,text_hash

LABELS=['Support signing/keeping','Oppose signing/keeping','No explicit transfer position','Conditional/mixed/unclear']
CODES=dict(zip('SONC',LABELS))


def validate_sample_manifest(data,manifest):
    fields=['review_id','comment_id','entity_id','text_hash','split']
    expected=pd.DataFrame(manifest.get('rows',[]))
    if expected.empty:raise ValueError('The frozen sample manifest is missing.')
    current=data[fields].sort_values('review_id').to_dict('records')
    saved=expected[fields].sort_values('review_id').to_dict('records')
    if current!=saved:raise ValueError('The frozen review sample or split has changed.')


def model_text(text,aliases):
    value=normalise(str(text).replace('’',"'").replace('‘',"'"))
    names=sorted({normalise(a) for a in aliases if a},key=len,reverse=True)
    if names:
        pattern=r'(?<!\w)(?:'+'|'.join(re.escape(a) for a in names)+r')(?!\w)'
        value=re.sub(pattern,'targetplayer',value)
    return re.sub(r'\s+',' ',value).strip()


def attach_labels(sample,reviews):
    result=sample.copy();labels=[];statuses=[];sources=[]
    for row in result.itertuples():
        review=reviews.get(str(row.review_id),{})
        valid=(review.get('human_reviewed') is True and review.get('label_source') in ['human_app','human_chat']
               and review.get('entity_id')==row.entity_id and review.get('text_hash')==row.text_hash==text_hash(row.text_raw)
               and review.get('stance_label') in LABELS)
        labels.append(review['stance_label'] if valid else '')
        statuses.append('Reviewed' if valid else 'Unreviewed')
        sources.append(review.get('label_source','') if valid else '')
    result['stance_label']=labels;result['label_status']=statuses;result['label_source']=sources
    result['human_reviewed']=result['label_status'].eq('Reviewed')
    return result


def fit_model(train):
    if not train['split'].eq('train').all():raise ValueError('Fit accepts training rows only.')
    if len(train)<8:raise ValueError('Review at least eight training examples for this learning experiment.')
    if train.stance_label.nunique()<2:raise ValueError('Training needs at least two reviewed classes.')
    model=Pipeline([
        ('tfidf',TfidfVectorizer(ngram_range=(1,2),lowercase=False,token_pattern=r"(?u)\b\w[\w']*\b",sublinear_tf=True)),
        ('classifier',LogisticRegression(C=1.0,max_iter=1000,solver='lbfgs',random_state=42))
    ])
    model.fit(train.model_text,train.stance_label)
    return model


def experiment_fingerprint(data):
    columns=['review_id','comment_id','entity_id','text_hash','split','model_text','stance_label','label_source']
    content=data[columns].sort_values('review_id').to_json(orient='records')
    return hashlib.sha256(content.encode()).hexdigest()


def run_experiment(data):
    if not data.label_status.eq('Reviewed').all():raise ValueError('Complete human review before running the experiment.')
    if not (data.human_reviewed.eq(True)&data.label_source.isin(['human_app','human_chat'])).all():
        raise ValueError('Every experiment label needs human review provenance.')
    if not data.text_hash.eq(data.text_raw.map(text_hash)).all():raise ValueError('Review wording changed; repeat human review.')
    if not data.stance_label.isin(LABELS).all():raise ValueError('Unrecognised review label.')
    if data.comment_id.duplicated().any():raise ValueError('A duplicate comment would leak across the sample.')
    if not data['split'].isin(['train','test']).all():raise ValueError('Use the frozen train/test split.')
    train=data.loc[data['split'].eq('train')];test=data.loc[data['split'].eq('test')]
    if len(test)<4:raise ValueError('The fixed experiment needs at least four test examples.')
    if set(train.model_text)&set(test.model_text):raise ValueError('A duplicate wording crosses the train/test split.')
    if set(train.text_hash)&set(test.text_hash):raise ValueError('A duplicate text hash crosses the train/test split.')
    model=fit_model(train)
    predicted=model.predict(test.model_text)
    majority=DummyClassifier(strategy='most_frequent').fit(np.zeros((len(train),1)),train.stance_label)
    baseline=majority.predict(np.zeros((len(test),1)))
    available=['review_id','comment_id','entity_id','entity_name','video_id','stance_label','label_source']
    predictions=test[[c for c in available if c in test]].copy()
    predictions['predicted_stance']=predicted;predictions['majority_prediction']=baseline
    predictions['top_model_score_uncalibrated']=model.predict_proba(test.model_text).max(axis=1)
    predictions['correct']=predicted==test.stance_label.to_numpy()
    if 'model_label' in test:predictions['vader_whole_comment_tone']=test.model_label.to_numpy()
    classes=model.named_steps['classifier'].classes_
    vocabulary=model.named_steps['tfidf'].get_feature_names_out()
    weights=model.named_steps['classifier'].coef_
    if len(classes)==2:weights=np.vstack([-weights[0],weights[0]])
    rows=[]
    for label,coef in zip(classes,weights):
        for index in np.argsort(np.abs(coef))[-15:][::-1]:
            rows.append(dict(label=label,feature=vocabulary[index],coefficient=float(coef[index])))
    observed=sorted(test.stance_label.unique())
    report=dict(model='TF-IDF word unigrams/bigrams + L2 logistic regression',C=1.0,
        train_rows=len(train),test_rows=len(test),human_labels=len(data),
        model_correct=int(predictions.correct.sum()),majority_correct=int((baseline==test.stance_label.to_numpy()).sum()),
        accuracy=float(accuracy_score(test.stance_label,predicted)),majority_accuracy=float(accuracy_score(test.stance_label,baseline)),
        macro_f1_observed_test_classes=float(f1_score(test.stance_label,predicted,labels=observed,average='macro',zero_division=0)),
        train_class_counts={label:int(train.stance_label.eq(label).sum()) for label in LABELS},
        test_class_counts={label:int(test.stance_label.eq(label).sum()) for label in LABELS},
        labels=LABELS,confusion_matrix=confusion_matrix(test.stance_label,predicted,labels=LABELS).tolist(),
        learned_classes=classes.tolist(),untested_classes=[c for c in LABELS if c not in observed],
        shared_video_ids=sorted(set(train.video_id)&set(test.video_id)),
        fingerprint=experiment_fingerprint(data),
        scope='Purposive small learning sample; held-out comments can share videos/sources. Not a population accuracy estimate.',
        vader_comparison='Whole-comment sentiment is a different task and is not scored as transfer stance.',
        score_note='Model scores are not calibrated confidence estimates.')
    return report,predictions,pd.DataFrame(rows)
