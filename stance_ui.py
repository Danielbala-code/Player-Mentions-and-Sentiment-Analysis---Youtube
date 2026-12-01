"""Blind, source-linked human review before a small stance experiment."""
import json
import pandas as pd
import streamlit as st
from core import ROOT,csv_bytes
from reporting import read_json
from stance_model import LABELS,attach_labels,experiment_fingerprint
from run_stance import save_experiment


def render_stance_lab(case):
    st.subheader('Transfer stance: learn from reviewed examples')
    st.write('This experiment asks whether a comment supports signing/keeping a player, opposes it, has no explicit transfer position, or is conditional/mixed/unclear. Praise, abuse and team-selection preferences alone do not establish transfer stance.')
    path=ROOT/'data/stance_sample.csv'
    if not path.exists():
        st.info('Prepare the fixed case review sample with: python prepare_stance_sample.py. This requires the original case video/comment IDs in a local snapshot.')
        return
    sample=pd.read_csv(path,keep_default_na=False)
    current=case['comments'].set_index('comment_id')['text_hash'].to_dict()
    if not all(current.get(r.comment_id)==r.text_hash for r in sample.itertuples()):
        st.warning('The frozen review sample does not match this snapshot. It is kept separate; no old labels or results are applied.')
        return
    reviews=read_json(ROOT/'reviews/stance.json',{})
    data=attach_labels(sample,reviews)
    st.metric('Human-reviewed stance examples',f'{data.label_status.eq("Reviewed").sum()} / {len(data)}')
    st.caption('Purposive learning sample: 12 training and 8 held-out comments, fixed before labels. Model output is hidden during review. The sample does not represent the fan population.')
    with st.expander('Label definitions'):
        st.markdown('**Support signing/keeping:** an expressed preference to acquire or retain the named player. **Oppose signing/keeping:** an expressed preference to avoid acquiring or sell/release that player. **No explicit transfer position:** praise, criticism, selection discussion or unrelated talk without a transfer preference. **Conditional/mixed/unclear:** a price/other condition controls the preference, positions conflict, or the transfer stance cannot be resolved.')
    index=st.selectbox('Review example',range(len(data)),format_func=lambda i:f"{int(data.iloc[i].review_id)} — {data.iloc[i].entity_name}",key='stance_index')
    row=data.iloc[index]
    st.write(f'**Named player: {row.entity_name}**')
    st.caption(f"Video published UTC: {row.get('video_published_at_utc','unavailable')} · Comment published UTC: {row.get('comment_published_at_utc','unavailable')}")
    st.caption(f"Comment updated UTC: {row.get('comment_updated_at_utc','unavailable')} · Collected UTC: {row.get('collected_at_utc','unavailable')} · Hours after video: {row.get('hours_after_video',float('nan')):.2f}")
    st.info(row.text_raw)
    st.link_button('Read the source comment',row.source_url)
    choices=['Unreviewed']+LABELS
    default=row.stance_label if row.stance_label else 'Unreviewed'
    label=st.selectbox('Your transfer-stance label',choices,index=choices.index(default),key=f'stance_label_{row.review_id}')
    if st.button('Save this stance label',disabled=label=='Unreviewed'):
        reviews[str(row.review_id)]=dict(entity_id=row.entity_id,text_hash=row.text_hash,stance_label=label,human_reviewed=True,label_source='human_app')
        (ROOT/'reviews').mkdir(exist_ok=True)
        (ROOT/'reviews/stance.json').write_text(json.dumps(reviews,ensure_ascii=False,indent=2),encoding='utf-8')
        st.session_state.pop('stance_result',None)
        st.rerun()
    ready=data.label_status.eq('Reviewed').all()
    if st.button('Run the fixed stance experiment',disabled=not ready):
        try:st.session_state['stance_result']=save_experiment(data)
        except ValueError as error:st.error(str(error))
    result=st.session_state.get('stance_result')
    if result and result[0]['fingerprint']==experiment_fingerprint(data):
        report,predictions,coefficients=result
        st.write(f"**Held-out examples:** {report['model_correct']} / {report['test_rows']} correct. Most-frequent-training-label baseline: {report['majority_correct']} / {report['test_rows']}.")
        st.warning('Eight examples provide an error check, not a dependable accuracy estimate. Test comments can share videos with training comments. Do not tune the model using these test results.')
        st.dataframe(predictions,hide_index=True,width='stretch')
        st.download_button('Download held-out stance predictions',csv_bytes(predictions),file_name='stance_test_predictions.csv',mime='text/csv')
        with st.expander('Inspect learned phrase weights'):
            st.caption('Positive coefficients increase a class score; negative coefficients decrease it. They describe this tiny training sample, not causal effects or universal meanings.')
            st.dataframe(coefficients,hide_index=True,width='stretch')
    with st.expander('The mathematics and limitations'):
        st.write('Words and two-word phrases become TF-IDF features, fitted only on training text. Negation words are retained; the named player is replaced with targetplayer to reduce direct name memorisation. A regularised logistic regression learns class weights from human labels. C=1 is fixed; no test-set tuning is performed.')
        st.latex(r'z_k=b_k+\sum_j w_{kj}x_j,\qquad p_k=\frac{e^{z_k}}{\sum_l e^{z_l}}')
        st.write('The largest class score supplies the prediction. Scores are uncalibrated. VADER still describes whole-comment tone, a different target; it is not scored as a stance model. This experiment covers one explicit tracked player per comment and can miss other named or implicit targets.')
