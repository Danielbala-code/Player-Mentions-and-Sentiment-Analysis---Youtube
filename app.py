"""Local companion: inspect evidence first, then review the model's suggestions."""
import json
from pathlib import Path
import streamlit as st
import plotly.express as px
from core import ROOT,LABELS,csv_bytes
from collect import collect,local_key
from reporting import latest_snapshot,prepare,read_json,export_excel
from stance_ui import render_stance_lab

st.set_page_config(page_title='Football transfer discussion',page_icon='⚽',layout='wide')
st.title('Football transfer discussion')
st.caption('A public-conversation companion for player research. Inspect source wording, review player references and export the evidence.')

with st.sidebar:
    st.header('Data and players')
    st.write('The saved case opens without an API key. A new collection needs your own key or the private key already stored on this computer.')
    urls=st.text_area('YouTube links or video IDs, one per line',placeholder='https://www.youtube.com/watch?v=...')
    supplied_key=st.text_input('YouTube API key for a new collection',type='password')
    if st.button('Collect selected videos',disabled=not urls.strip()):
        ids=[x.strip() for x in urls.splitlines() if x.strip()]
        try:
            with st.spinner('Collecting public comments and replies. Previous snapshots are preserved.'):
                collect(ids,supplied_key or local_key())
            st.session_state.pop('xlsx_path',None)
            st.rerun()
        except (ValueError,RuntimeError) as error:st.error(str(error))
    extra=st.text_area('Additional player names, one per line',help='Use specific names. These are local search aliases, not a verified current squad list.')
    st.divider()
    st.caption('Local prototype. No club account access, demographic inference or financial valuation. The default alias list covers five discussed players only.')

snapshot=latest_snapshot()
if snapshot is None:
    st.info('No snapshot yet. Paste one to eight public YouTube video links in the sidebar and collect them.')
    st.stop()
case=prepare(snapshot,extra.splitlines())
comments=case['comments'];mentions=case['mentions'];videos=case['videos'];manifest=case['manifest']

metrics=st.columns(4)
metrics[0].metric('Videos',len(videos))
metrics[1].metric('Collected records, including replies',manifest.get('raw_comment_records',0))
metrics[2].metric('Eligible top-level comments',len(comments))
metrics[3].metric('Comments with a tracked player',comments['players'].ne('').sum())
st.caption(f"Snapshot completed {manifest.get('completed_at','unknown')}. Primary scope: currently visible top-level comments posted within six hours of video publication; later-edited text excluded. This is a selected discussion sample.")

overview,stance,evidence,targets,method=st.tabs(['Overview','Transfer stance','Evidence review','Player review','Method and sources'])
with overview:
    st.subheader('Who is explicitly discussed?')
    if case['players'].empty:st.info('No explicit tracked-player matches in this cohort. Add a specific player name or inspect the comments.')
    else:
        left,right=st.columns([1,1.1])
        with left:st.dataframe(case['players'][['entity_name','mention_comments','videos_with_mentions','eligible_comments','mention_rate']].rename(columns={'entity_name':'Player','mention_comments':'Comments mentioning player','videos_with_mentions':'Videos','eligible_comments':'Eligible comments','mention_rate':'Mention rate'}),hide_index=True,column_config={'Mention rate':st.column_config.NumberColumn(format='%.3f')},width='stretch')
        with right:
            fig=px.bar(case['players'].sort_values('mention_comments'),x='mention_comments',y='entity_name',orientation='h',labels={'mention_comments':'Comments explicitly mentioning player','entity_name':''},color_discrete_sequence=['#71304A'])
            fig.update_layout(height=300,margin=dict(l=5,r=10,t=5,b=20),showlegend=False)
            fig.update_xaxes(rangemode='tozero')
            st.plotly_chart(fig,width='stretch')
    st.caption('A comment counts once per player and can name several players. Counts depend on the selected topics and aliases. They are not player-quality, transfer-demand or financial-value scores.')
    st.subheader('Transfer-related evidence to inspect')
    relevant=comments.loc[comments['transfer_cue']]
    st.write(f'{len(relevant)} comments contain a transfer or price-like lexical cue. These are review candidates, not confirmed transfer facts.')
    st.dataframe(relevant[['players','topics','quoted_money','unresolved_money','money_context','text_raw','source_url']].head(12),hide_index=True,width='stretch',column_config={'source_url':st.column_config.LinkColumn('Source'),'text_raw':st.column_config.TextColumn('Original comment',width='large')})
    with st.expander('Provisional whole-comment tone diagnostic'):
        st.write('VADER is an English rule/lexicon baseline. These labels describe overall wording and are not automatically assigned to any named player. Football slang, sarcasm and praise for the presenter can produce errors.')
        st.dataframe(comments['model_label'].value_counts().rename_axis('Baseline label').rename('Comments').reset_index(),hide_index=True)
    st.download_button('Download dated player feature table',csv_bytes(case['features']),file_name='player_attention_features.csv',mime='text/csv')
    st.caption('One row per local player ID and video cutoff. A future platform could map these IDs to its own player records. No xTV values or financial effects are supplied.')
    if st.button('Generate full-case Excel workbook'):
        try:
            with st.spinner('Creating the evidence workbook…'):xlsx=export_excel(case)
            st.session_state['xlsx_path']=str(xlsx)
        except RuntimeError as error:st.error(str(error))
    if st.session_state.get('xlsx_path'):
        xlsx=Path(st.session_state['xlsx_path'])
        st.download_button('Download generated Excel workbook',xlsx.read_bytes(),file_name=xlsx.name,mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        st.caption('The workbook is a saved snapshot. Regenerate after changes; Excel edits do not write back into this app.')

with stance:
    render_stance_lab(case)

with evidence:
    st.subheader('Inspect and correct comment labels')
    options=['All comments','Transfer/finance cues','Review flags']
    mode=st.radio('Show',options,horizontal=True)
    view=comments.copy()
    if mode==options[1]:view=view.loc[view['transfer_cue']]
    if mode==options[2]:view=view.loc[view['review_flags'].ne('')]
    query=st.text_input('Find text or player name')
    if query:view=view.loc[view['text_raw'].str.contains(query,case=False,regex=False)]
    blind=st.checkbox('Hide baseline label while reviewing',value=True)
    columns=['comment_id','text_raw','players','topics','quoted_money','unresolved_money','review_flags','review_label','review_language','review_notes','human_confirmed','source_url']
    if not blind:columns.insert(6,'model_label')
    editable=['review_label','review_language','review_notes','human_confirmed']
    edited=st.data_editor(view[columns],hide_index=True,width='stretch',disabled=[c for c in columns if c not in editable],key='comment_review',column_config={
        'review_label':st.column_config.SelectboxColumn('Your whole-comment label',options=['']+LABELS),
        'review_language':st.column_config.SelectboxColumn('Language review',options=['Unverified','English','Other','Unclear']),
        'human_confirmed':st.column_config.CheckboxColumn('Human reviewed'),
        'text_raw':st.column_config.TextColumn('Original comment',width='large'),
        'source_url':st.column_config.LinkColumn('Source')})
    if st.button('Save comment reviews'):
        reviews=read_json(ROOT/'reviews/comments.json',{})
        hashes=comments.set_index('comment_id')['text_hash'].to_dict()
        for row in edited.to_dict('records'):
            reviews[row['comment_id']]={**{k:row[k] for k in editable},'text_hash':hashes[row['comment_id']]}
        (ROOT/'reviews').mkdir(exist_ok=True)
        (ROOT/'reviews/comments.json').write_text(json.dumps(reviews,ensure_ascii=False,indent=2),encoding='utf-8')
        st.session_state.pop('xlsx_path',None)
        st.rerun()
    st.download_button('Download displayed evidence as CSV',csv_bytes(view),file_name='comment_evidence.csv',mime='text/csv')

with targets:
    st.subheader('Review sentiment toward a specific player')
    st.write('A whole-comment label is not player sentiment. Read the wording and make an explicit target judgement. No financial effect is inferred.')
    names=sorted(mentions['entity_name'].unique())
    player=st.selectbox('Player',['All tracked players']+names)
    view=mentions.copy()
    if player!='All tracked players':view=view.loc[view['entity_name'].eq(player)]
    cols=['comment_id','entity_id','entity_name','text_raw','include_match','target_tone','target_notes','target_confirmed']
    edited=st.data_editor(view[cols],hide_index=True,width='stretch',key='target_review',disabled=['comment_id','entity_id','entity_name','text_raw'],column_config={'include_match':st.column_config.CheckboxColumn('Include name match'),'target_tone':st.column_config.SelectboxColumn('Your player-specific tone',options=['Unreviewed']+LABELS),'target_confirmed':st.column_config.CheckboxColumn('Human reviewed'),'text_raw':st.column_config.TextColumn('Original comment',width='large')})
    if st.button('Save player reviews'):
        reviews=read_json(ROOT/'reviews/targets.json',{})
        hashes={(r.comment_id,r.entity_id):r.text_hash for r in mentions.itertuples()}
        for row in edited.to_dict('records'):
            reviews[row['comment_id']+'|'+row['entity_id']]={**{k:row[k] for k in ['include_match','target_tone','target_notes','target_confirmed']},'text_hash':hashes[(row['comment_id'],row['entity_id'])]}
        (ROOT/'reviews').mkdir(exist_ok=True)
        (ROOT/'reviews/targets.json').write_text(json.dumps(reviews,ensure_ascii=False,indent=2),encoding='utf-8')
        st.session_state.pop('xlsx_path',None)
        st.rerun()
    st.download_button('Download displayed player mentions as CSV',csv_bytes(view),file_name='player_mentions.csv',mime='text/csv')
    audit=case['audit']
    if audit.get('rows'):
        with st.expander('Kent’s AI-assisted contextual audit'):
            st.caption(audit['method'])
            st.dataframe(audit['rows'],hide_index=True,width='stretch')

with method:
    st.subheader('Scope and use')
    st.write('Use this prototype to locate and review public discussion about players, fee expectations and transfer preferences. A price mentioned in a comment may be a wish, rumour, wage, fee or unrelated expense. Values are not automatically assigned to players or converted into transfer valuations.')
    st.write('YouTube-only public data cannot establish demographics, buying-club interest, willingness to pay or a change in xTV. A future financial study would need dated valuation/transfer outcomes, controls and chronological validation. No such effect has been tested here.')
    st.write('Topics and monetary expressions are deterministic lexical candidates. VADER 3.3.2 uses default +0.05/−0.05 thresholds. No football-specific training, probability calibration or human-validated accuracy is claimed. The default name list is deliberately limited; ambiguous identities require review.')
    if set(manifest.get('video_ids',[]))=={v['video_id'] for v in read_json(ROOT/'sample.json',{}).get('videos',[])}:
        st.write('The included case uses six videos selected for explicit transfer relevance before sentiment scoring. They are supporter-media discussions, not official recruitment statements. Some channels share a brand; repetition is not independent corroboration.')
    else:st.write('This is a custom video selection. Competition, source type and representativeness have not been independently verified. The default alias list may not cover its players.')
    st.write('Replies are retained separately. Deleted/hidden comments and earlier versions of edited text cannot be recovered. An AI contextual audit is shown only for its matching snapshot and wording hashes.')
    st.dataframe(videos[['title','channel_title','source_group','published_at','public_comment_count','eligible_comments','source_url']],hide_index=True,width='stretch',column_config={'source_url':st.column_config.LinkColumn('Video')})
    st.markdown('[YouTube comment fields](https://developers.google.com/youtube/data/reference/rest/v3/comments) · [VADER method](https://github.com/cjhutto/vaderSentiment) · [TransferRoom xTV](https://blog.transferroom.com/expected-transfer-value-xtv-qa)')
