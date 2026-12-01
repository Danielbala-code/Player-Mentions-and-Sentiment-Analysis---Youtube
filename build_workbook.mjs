import fs from 'node:fs/promises';
import path from 'node:path';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';

const folder=path.resolve(process.argv[2]);
const d=JSON.parse(await fs.readFile(path.join(folder,'payload.json'),'utf8'));
const wb=Workbook.create();
const s=wb.worksheets.add('Summary'),c=wb.worksheets.add('Comment review'),p=wb.worksheets.add('Player review'),f=wb.worksheets.add('Features');
const navy='#243346',claret='#71304A',yellow='#FFF2CC';
const safe=x=>typeof x==='string'&&/^[=+@-]/.test(x)?"'"+x:x;
function write(sh,range,rows){sh.getRange(range).values=rows.map(row=>row.map(x=>safe(x??null)));}
function head(sh,range,row){write(sh,range,[row]);sh.getRange(range).format.fill=navy;sh.getRange(range).format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};sh.getRange(range).format.wrapText=true;sh.getRange(range).format.rowHeight=34;}
function title(sh,text){sh.getRange('B2').values=[[text]];sh.getRange('B2').format.font={name:'Arial',size:14,bold:true,color:navy};}
for(const sh of [s,c,p,f]){sh.showGridLines=false;sh.getRange('A1:Q400').format.font={name:'Arial',size:10,color:'#263445'};sh.getRange('A1:A400').format.columnWidth=3;sh.getRange('B1:Q400').format.columnWidth=17;sh.getRange('B1:Q400').format.rowHeight=22;sh.getRange('B1:B400').format.columnWidth=28;}
const ce=6+d.comments.length,pe=6+d.mentions.length,fe=6+d.features.length;
title(c,'Comment evidence and review');
write(c,'B3',[['Original wording is retained. Yellow cells are editable. Whole-comment labels do not represent sentiment toward every named player.']]);
head(c,'B6:Q6',['Comment ID','Video ID','Baseline tone','Your tone','Reviewed 1/0','Language review','Effective tone','Transfer cue 1/0','Quoted money','Money context','Topic cues','Your notes','Original comment','Source URL','Published UTC','Review flags']);
const cr=d.comments.map(r=>[r.comment_id,r.video_id,r.model_label,r.review_label,Number(r.human_confirmed),r.review_language,null,Number(r.transfer_cue),r.quoted_money,r.money_context,r.topics,r.review_notes,r.text_raw,r.source_url,new Date(r.published_at),r.review_flags]);
write(c,`B7:Q${ce}`,cr.map(row=>row.map(x=>x instanceof Date?null:x)));
c.getRange(`P7:P${ce}`).values=cr.map(row=>[row[14]]);c.getRange(`P7:P${ce}`).setNumberFormat('dd mmm yyyy hh:mm');
c.getRange(`H7:H${ce}`).formulas=d.comments.map((_,i)=>{const r=i+7;return[`=IF(F${r}=1,IF(G${r}="Other","Excluded (language)",IF(E${r}<>"",E${r},D${r})),D${r})`];});
c.getRange(`E7:G${ce}`).format.fill=yellow;c.getRange(`M7:M${ce}`).format.fill=yellow;
c.getRange(`E7:E${ce}`).dataValidation={rule:{type:'list',values:['Positive','Neutral','Negative','Mixed','Unclear']}};
c.getRange(`F7:F${ce}`).dataValidation={rule:{type:'whole',operator:'between',formula1:0,formula2:1}};
c.getRange(`G7:G${ce}`).dataValidation={rule:{type:'list',values:['Unverified','English','Other','Unclear']}};
c.getRange(`B7:Q${ce}`).format.rowHeight=48;c.getRange(`J7:N${ce}`).format.wrapText=true;
c.getRange('M1:M400').format.columnWidth=36;c.getRange('N1:N400').format.columnWidth=90;c.getRange('O1:O400').format.columnWidth=45;c.getRange('P1:P400').format.columnWidth=24;c.getRange('Q1:Q400').format.columnWidth=30;c.freezePanes.freezeRows(6);

title(p,'Player-specific name and sentiment review');
write(p,'B3',[['Local identities only. Exclude an incorrect name match. A target tone needs explicit human review; AI draft notes are separate.']]);
head(p,'B6:L6',['Comment ID','Video ID','Local player ID','Player','Include 1/0','Your target tone','Reviewed 1/0','Your notes','Original comment','Source URL','AI-assisted draft notes']);
const notes=new Map();
for(const r of d.ai_audit?.rows||[]){const a=notes.get(r.comment_id)||[];a.push(`${r.entity_name}: ${r.target_tone}; ${r.notes}`);notes.set(r.comment_id,a);}
write(p,`B7:L${pe}`,d.mentions.map(r=>[r.comment_id,r.video_id,r.entity_id,r.entity_name,Number(r.include_match),r.target_tone,Number(r.target_confirmed),r.target_notes,r.text_raw,'https://www.youtube.com/watch?v='+r.video_id+'&lc='+r.comment_id,(notes.get(r.comment_id)||[]).join(' | ')]));
p.getRange(`F7:I${pe}`).format.fill=yellow;p.getRange(`F7:F${pe}`).dataValidation={rule:{type:'whole',operator:'between',formula1:0,formula2:1}};
p.getRange(`H7:H${pe}`).dataValidation={rule:{type:'whole',operator:'between',formula1:0,formula2:1}};
p.getRange(`G7:G${pe}`).dataValidation={rule:{type:'list',values:['Unreviewed','Positive','Neutral','Negative','Mixed','Unclear']}};
p.getRange('D1:E400').format.columnWidth=25;p.getRange('I1:I400').format.columnWidth=35;p.getRange('J1:J400').format.columnWidth=90;p.getRange('K1:K400').format.columnWidth=45;p.getRange('L1:L400').format.columnWidth=70;
p.getRange(`I7:L${pe}`).format.wrapText=true;p.getRange(`B7:L${pe}`).format.rowHeight=58;p.freezePanes.freezeRows(6);

title(f,'Dated player attention features');
write(f,'B3',[['These local IDs would need a verified mapping before joining a platform. No transfer valuation or demographic feature is supplied.']]);
head(f,'B6:J6',['Local player ID','Player','Video ID','Mention comments','Eligible comments','Mention rate','Video publication UTC','Six-hour cutoff UTC','Source group']);
write(f,`B7:J${fe}`,d.features.map(r=>[r.entity_id,r.entity_name,r.video_id,null,null,null,null,null,r.source_group]));
f.getRange(`E7:G${fe}`).formulas=d.features.map((_,i)=>{const r=i+7;return[
`=COUNTIFS('Player review'!$D$7:$D$${pe},B${r},'Player review'!$C$7:$C$${pe},D${r},'Player review'!$F$7:$F$${pe},1)`,
`=COUNTIF('Comment review'!$C$7:$C$${ce},D${r})`,`=IF(F${r}=0,"",E${r}/F${r})`];});
f.getRange(`H7:I${fe}`).values=d.features.map(r=>[new Date(r.published_at),new Date(r.analysis_cutoff_utc)]);
f.getRange(`H7:I${fe}`).setNumberFormat('dd mmm yyyy hh:mm');f.getRange(`G7:G${fe}`).setNumberFormat('0.0%');f.getRange('B1:C400').format.columnWidth=26;f.getRange('H1:I400').format.columnWidth=24;f.freezePanes.freezeRows(6);

title(s,'West Ham transfer discussion case');
write(s,'B3',[['Six selected supporter-media videos. First-six-hour top-level comments. Counts describe this corpus; identities and claims need review.']]);
write(s,'B5:C5',[['Eligible comments',null]]);s.getRange('C5').formulas=[[`=COUNTA('Comment review'!B7:B${ce})`]];
write(s,'E5:F5',[['Collected, with replies',d.manifest.raw_comment_records]]);
head(s,'B7:F7',['Tracked player','Mention comments','Eligible comments','Mention rate','Reviewed pairs']);
write(s,`B8:B${7+d.players.length}`,d.players.map(r=>[r.entity_name]));
s.getRange(`C8:F${7+d.players.length}`).formulas=d.players.map((_,i)=>{const r=i+8;return[
`=COUNTIFS('Player review'!$E$7:$E$${pe},B${r},'Player review'!$F$7:$F$${pe},1)`,`=$C$5`,`=C${r}/D${r}`,
`=COUNTIFS('Player review'!$E$7:$E$${pe},B${r},'Player review'!$F$7:$F$${pe},1,'Player review'!$H$7:$H$${pe},1,'Player review'!$G$7:$G$${pe},"<>Unreviewed")`];});
s.getRange(`E8:E${7+d.players.length}`).setNumberFormat('0.0%');
const chart=s.charts.add('bar',[s.getRange(`B7:B${7+d.players.length}`),s.getRange(`C7:C${7+d.players.length}`)]);
chart.setPosition('H7','O22');chart.title='Explicit player mentions';chart.titleTextStyle.typeface='Arial';chart.titleTextStyle.fontSize=12;
chart.xAxis={axisType:'textAxis',textStyle:{typeface:'Arial',fontSize:10}};chart.yAxis={numberFormatCode:'0',textStyle:{typeface:'Arial',fontSize:10}};chart.series.items[0].fill=claret;
head(s,'B16:C16',['Whole-comment tone','Effective count']);
write(s,'B17:B22',[['Positive'],['Neutral'],['Negative'],['Mixed'],['Unclear'],['Excluded (language)']]);
s.getRange('C17:C22').formulas=Array.from({length:6},(_,i)=>[`=COUNTIF('Comment review'!$H$7:$H$${ce},B${i+17})`]);
write(s,'D18',[['Baseline diagnostic, not player sentiment or validated accuracy.']]);
head(s,'B26:H26',['Video ID','Video title','Channel','Source group','Published UTC','Eligible comments','Source URL']);
write(s,`B27:H${26+d.videos.length}`,d.videos.map(r=>[r.video_id,r.title,r.channel_title,r.source_group,null,null,r.source_url]));
s.getRange(`F27:F${26+d.videos.length}`).values=d.videos.map(r=>[new Date(r.published_at)]);s.getRange(`F27:F${26+d.videos.length}`).setNumberFormat('dd mmm yyyy hh:mm');
s.getRange(`G27:G${26+d.videos.length}`).formulas=d.videos.map((_,i)=>[`=COUNTIF('Comment review'!$C$7:$C$${ce},B${i+27})`]);
s.getRange('C27:E32').format.wrapText=true;s.getRange('B27:H32').format.rowHeight=88;
s.getRange('C1:C400').format.columnWidth=24;s.getRange('D1:D400').format.columnWidth=27;s.getRange('E1:E400').format.columnWidth=24;s.getRange('F1:F400').format.columnWidth=24;s.getRange('H27:H32').format.columnWidth=45;
write(s,'B35',[['Snapshot completed UTC: '+d.manifest.completed_at]]);
write(s,'B37',[['Money expressions are unverified comment text and may describe wages, budgets or unrelated costs. They are not player valuations.']]);
write(s,'B39',[['AI context audit is purposive and not human ground truth. Human review fields initially remain unconfirmed.']]);
wb.recalculate();
if(s.getRange('C5').values[0][0]!==d.comments.length)throw Error('Denominator mismatch');
const values=s.getRange(`C8:C${7+d.players.length}`).values.map(r=>r[0]);
if(values.some((n,i)=>n!==d.players[i].mention_comments))throw Error('Player count mismatch');
const old=c.getRange('E7:F7').values;
c.getRange('E7:F7').values=[['Mixed',1]];wb.recalculate();
if(c.getRange('H7').values[0][0]!=='Mixed')throw Error('Review override did not recalculate');
c.getRange('E7:F7').values=old;wb.recalculate();
const before=s.getRange('C8').values[0][0];
const firstName=p.getRange('E7').values[0][0];const pos=d.players.findIndex(r=>r.entity_name===firstName)+8;
const initial=s.getRange(`C${pos}`).values[0][0];const include=p.getRange('F7').values;
p.getRange('F7').values=[[0]];wb.recalculate();
if(include[0][0]===1&&s.getRange(`C${pos}`).values[0][0]!==initial-1)throw Error('Name inclusion did not propagate');
p.getRange('F7').values=include;wb.recalculate();
for(const [sheetName,range] of [['Summary','B2:O39'],['Comment review','B6:M10'],['Player review','B6:I10'],['Features','B2:J13']]){
const preview=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(folder,sheetName.replaceAll(' ','_')+'.png'),new Uint8Array(await preview.arrayBuffer()));}
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!',options:{useRegex:true,maxResults:10},maxChars:1800});
await fs.writeFile(path.join(folder,'formula_scan.ndjson'),errors.ndjson);
const file=await SpreadsheetFile.exportXlsx(wb);await file.save(path.join(folder,'Football_transfer_discussion.xlsx'));
await fs.writeFile(path.join(folder,'workbook_checks.json'),JSON.stringify({denominator:d.comments.length,player_counts:values,review_override:'passed/restored',inclusion_change:'passed/restored',sheets:4},null,2));
console.log('Exported workbook; counts and editable review changes verified.');
