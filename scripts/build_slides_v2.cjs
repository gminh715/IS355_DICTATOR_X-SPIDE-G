/* Week 5 deck revision 2. Canonical measurements stay in results/.
 * Usage: set SLIDES_NODE_MODULES to a directory containing pptxgenjs, then
 * node scripts/build_slides_v2.cjs. No model fitting or transactions occur.
 */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const {execFileSync} = require('child_process');
const PptxGenJS = require(
  process.env.SLIDES_NODE_MODULES
    ? path.join(process.env.SLIDES_NODE_MODULES, 'pptxgenjs')
    : (() => {
        try { return require.resolve('pptxgenjs'); }
        catch { return path.join(__dirname, '..', 'build/tools/slides-deps/node_modules/pptxgenjs'); }
      })()
);
const ROOT = path.resolve(__dirname,'..');
const outIdx = process.argv.indexOf('--out');
const OUT = outIdx !== -1 && process.argv[outIdx + 1]
  ? path.resolve(ROOT, process.argv[outIdx + 1])
  : path.join(ROOT, 'doc/paper/slides_v2');
const ASSETS = path.join(ROOT, 'doc/paper/slides_v2/assets');
fs.mkdirSync(OUT,{recursive:true});
const read = p => fs.readFileSync(path.join(ROOT,p),'utf8');
const inputs = new Set();
['doc/requirements/IS355_Week5_Project_Requirements_ENG.pdf','doc/requirements/4_DICTATOR_IS355_Week4.docx','doc/research/preregistration.md'].forEach(p=>inputs.add(p));
function csv(p) {
  inputs.add(p);
  const s=read(p).replace(/^\uFEFF/,''); const rows=[]; let row=[],v='',q=false;
  for(let i=0;i<s.length;i++) {
    const c=s[i];
    if(c==='"') {if(q && s[i+1]==='"'){v+='"';i++;}else q=!q;}
    else if(!q && (c===',' || c==='\n')) {row.push(v.replace(/\r$/,''));v=''; if(c==='\n'){if(row.some(Boolean))rows.push(row);row=[];}}
    else v+=c;
  }
  if(v || row.length){row.push(v.replace(/\r$/,''));rows.push(row);}
  const headers=rows.shift();
  return rows.map(r=>Object.fromEntries(headers.map((h,i)=>[h,r[i]??''])));
}
const fmt=(n,d=4)=>Number(n).toFixed(d);
const signed=(n,d=4)=>(Number(n)>=0?'+':'−')+Math.abs(Number(n)).toFixed(d);
const pm=(m,s,d=4)=>`${fmt(m,d)} ± ${fmt(s,d)}`;
const ci=(a,b,d=4)=>`[${signed(a,d)}, ${signed(b,d)}]`;
const briefPM=s=>s.replaceAll('+/-','±');
const titleCase=s=>s.replaceAll('_',' ');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT,p))).digest('hex');
function contain(p,x,y,w,h) {
  const b=fs.readFileSync(p), iw=b.readUInt32BE(16), ih=b.readUInt32BE(20);
  const scale=Math.min(w/iw,h/ih);
  return {x:x+(w-iw*scale)/2,y:y+(h-ih*scale)/2,w:iw*scale,h:ih*scale};
}
const mainTex=read('doc/paper/main.tex');
const tagMatch=mainTex.match(/\\newcommand\{\\repotag\}\{([^}]+)\}/);
if(!tagMatch) throw Error('Missing \\repotag in doc/paper/main.tex');
const releaseTag=tagMatch[1];
const commit=execFileSync('git',['rev-parse','--verify','HEAD^{commit}'],{cwd:ROOT,encoding:'utf8'}).trim();
let tagCheck='';
try{tagCheck=execFileSync('git',['show-ref','--verify','refs/tags/'+releaseTag],{cwd:ROOT,encoding:'utf8',stdio:['pipe','pipe','pipe']}).trim();}catch{tagCheck='';}
if(tagCheck){
  const taggedCommit=execFileSync('git',['rev-parse','--verify','refs/tags/'+releaseTag+'^{commit}'],{cwd:ROOT,encoding:'utf8'}).trim();
  if(taggedCommit!==commit) throw Error(`Tag ${releaseTag} points to ${taggedCommit}, not HEAD ${commit}`);
}
const short=commit.slice(0,7);
const summary=csv('results/tables/Tab_T1-02_summary.csv');
const stat=csv('results/tables/Tab_T1-02_prereg_holm8.csv');
const clones=csv('results/tables/Tab_T1-01_clone_leakage.csv');
const repro=csv('results/tables/Tab_T1-01_published_vs_reproduced.csv');
const sensitivity=csv('results/tables/Tab_T2-01_ablation_sensitivity.csv');
const s3=csv('results/tables/Tab_T2-01_s3_temporal.csv');
const multi=csv('results/tables/Tab_T1-02_multi_baseline.csv');
const gas=csv('results/tables/Tab_T5-01_gas.csv');
const latency=csv('results/tables/Tab_T5-02_latency.csv');
const runtime=csv('results/raw/T7-01_runtime.csv');
const e6=csv('results/raw/T7-01_external_e6.csv');
const stage=csv('results/tables/Tab_T6-01_stage_timings.csv');
const cases=csv('results/raw/T2-02_error_cases.csv');
const e2e=csv('results/raw/T6-01_e2e.csv');
const batches=csv('results/raw/T6-02_merkle_e2e.csv');
const functional=csv('results/tables/Tab_T3-01_functional.csv');
const manifest=csv('results/RESULTS_MANIFEST.csv');
const E=(method,metric='pr_auc')=>summary.find(r=>r.method===method && r.metric===metric);
const S=comparison=>stat.find(r=>r.comparison===comparison);
const B=S('E4b vs E1'), G=S('E4c vs E1'), C=clones[0];
const gasRow=(network,variant,fn,size=1)=>gas.find(r=>r.network===network && r.variant===variant && r.function===fn && +r.input_size===size);
const gCan=gas.filter(r=>r.network==='anvil_pyevm');
const finals=gCan.filter(r=>r.function.includes('finalized'));
const primary=repro.find(r=>r.run_or_paper==='E0_1009_47feats_unbal');
const bugCtrl=repro.find(r=>r.run_or_paper==='E0_1009_47feats_notebook_bug');
const published=repro[0];
const e0cv=repro.find(r=>r.run_or_paper==='E0_random5fold_99feats_gridbest');
if(!primary || Math.abs(+primary.delta_f1_vs_paper)<=.03) throw Error('Expected clean E0 F1 gap > 0.03');
if(!bugCtrl || Math.abs(+bugCtrl.delta_f1_vs_paper)>.001) throw Error('Expected E0_1009_47feats_notebook_bug control within 0.001 F1 of published');
const extraction=runtime.find(r=>r.stage==='end_to_end');
const gsemRuntime=runtime.find(r=>r.stage==='gsem');
const s3E1=s3.find(r=>r.experiment==='E1_S3_temporal');
const s3E4c=s3.find(r=>r.experiment==='E4c_S3_temporal');
const s3E4b=s3.find(r=>r.experiment==='E4b_S3_temporal');
const external=e6.find(r=>r.metric==='pr_auc');
const d1=gasRow('anvil_pyevm','D1','finalized_case_total');
const d2=gasRow('anvil_pyevm','D2','finalized_case_total');
const d3=gasRow('anvil_pyevm','D3','batch_finalized_total',100);
const thousands=(n,d=0)=>Number(n).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
if(!B || !G || !s3E1 || !s3E4c || !gsemRuntime || clones.length!==4 || latency.length!==2 || manifest.length!==32) throw Error('Unexpected canonical input schema');
const pptx = new PptxGenJS();
pptx.layout='LAYOUT_WIDE';
pptx.author='Group 4 – DICTATOR'; pptx.subject='IS355 Final Course Project Results (X-SPIDE-G 2.0, slides_v2)';
pptx.title='X-SPIDE-G 2.0 — Final Results — slides_v2'; pptx.company='University of Information Technology, VNU-HCM';
pptx.lang='en-US';
const THEME={name:'SeRel academic blue',headFontFace:'Trebuchet MS',bodyFontFace:'Calibri',colors:{dk1:'0F2344',lt1:'FFFFFF',dk2:'475569',lt2:'F8FAFC',accent1:'2563EB',accent2:'10B981',accent3:'EF4444',accent4:'F59E0B',accent5:'93C5FD',accent6:'DBEAFE',hlink:'2563EB',folHlink:'1E3A8A'}};
pptx.theme={headFontFace:THEME.headFontFace,bodyFontFace:THEME.bodyFontFace,lang:'en-US'};
const P={navy:'0F2344',blue:'2563EB',text:'1E293B',muted:'475569',bg:'F8FAFC',border:'E2E8F0',light:'EFF6FF',green:'10B981',greenLight:'D1FAE5',red:'DC2626',redLight:'FEF2F2',amber:'B45309',amberLight:'FFFBEB'};
const W=13.333333,H=7.5;
pptx.defineSlideMaster({title:'BODY',background:{color:P.bg},objects:[
  {placeholder:{options:{name:'title',type:'title',x:.55,y:.49,w:12.2,h:.53,fontFace:'Trebuchet MS',fontSize:30.5,bold:true,color:P.navy,margin:0,align:'left',valign:'mid',breakLine:false}}},
  {text:{text:'X-SPIDE-G   IS355   Group 4 – DICTATOR',options:{x:.55,y:7.26,w:8,h:.14,fontSize:8.5,color:'64748B',margin:0}}}
],slideNumber:{x:12.35,y:7.23,w:.42,h:.19,color:'64748B',fontFace:'Calibri',fontSize:9,align:'right',margin:0}});
pptx.defineSlideMaster({title:'COVER',background:{color:P.bg},objects:[
  {rect:{x:0,y:0,w:.15,h:4.35,fill:{color:P.navy},line:{color:P.navy}}},
  {rect:{x:0,y:4.35,w:.15,h:3.15,fill:{color:P.blue},line:{color:P.blue}}}
]});
const plan=[]; const refs=[];
function text(slide,value,x,y,w,h,size=16,opts={}) {
  slide.addText(value,{x,y,w,h,fontFace:'Calibri',fontSize:size,color:P.text,margin:0,breakLine:false,valign:'top',isTextBox:true,...opts});
}
function head(slide,value,x,y,w,h=.32,size=18,color=P.navy){text(slide,value,x,y,w,h,size,{fontFace:'Trebuchet MS',bold:true,color,objectName:'Panel heading'});}
function rect(slide,x,y,w,h,fill='FFFFFF',line=P.border,extra={}){slide.addShape(pptx.ShapeType.rect,{x,y,w,h,fill:{color:fill},line:{color:line,width:.7},...extra});}
function line(slide,x1,y1,x2,y2,color=P.border,width=1,extra={}){slide.addShape(pptx.ShapeType.line,{x:x1,y:y1,w:x2-x1,h:y2-y1,line:{color,width,...extra}});}
function panel(slide,title,x,y,w,h,accent=P.blue,fill='FFFFFF'){
  rect(slide,x,y,w,h,fill);rect(slide,x,y,w,.055,accent,accent);head(slide,title,x+.19,y+.19,w-.38,.36,18);
}
function source(slide,ids,files) {
  const n=plan.length; refs.push({slide:n,result_ids:ids,files});
  text(slide,`${ids.length?ids.join(', ')+': ':''}${files.join('; ')}   evidence commit ${short}`,.55,6.96,12.12,.27,8.5,{color:'64748B',objectName:'Source'});
}
function base(title,kicker,seconds=0,speaker='',notes='') {
  const section=plan.length<16?'Main presentation':'Appendix';
  if(plan.length===0 || plan.length===16) pptx.addSection({title:section});
  const slide=pptx.addSlide({masterName:'BODY',sectionTitle:section});
  slide.addText(title,{placeholder:'title',objectName:'Title'});
  text(slide,kicker.toUpperCase(),.55,.2,12.1,.16,9.5,{charSpacing:2.5,color:P.blue,bold:true,objectName:'Section label'});
  [.0,.13,.26].forEach((dx,i)=>slide.addShape(pptx.ShapeType.ellipse,{x:.55+dx,y:1.17,w:.075,h:.075,line:{transparency:100},fill:{color:[P.blue,'60A5FA','DBEAFE'][i]}}));
  plan.push({slide:plan.length+1,title,section,seconds,speaker});
  slide.addNotes(`${section==='Main presentation'?`Suggested speaker: ${speaker}. Duration: ${seconds} seconds. `:'Appendix, not presented in the 12-minute main talk. '}${notes}\nEvidence source: ${releaseTag}, commit ${commit}. Deck revision: 2 (${releaseTag}).`);
  return slide;
}
function table(slide,headers,rows,x,y,width,colW,opts={}) {
  const fsiz=opts.fontSize??13;
  const numeric=v=>/^[+−-]?\d[\d,.]*(?:\s*±\s*[\d,.]+)?(?:e[+-]?\d+)?%?$/i.test(String(v));
  const numericCols=headers.map((_,j)=>rows.filter(r=>numeric(r[j])).length>=rows.length*.7);
  const data=[headers.map((t,j)=>({text:t,options:{bold:true,color:'FFFFFF',fill:P.navy,align:numericCols[j]?'right':'left',margin:opts.margin??[7,8,7,8]}})),...rows.map((r,i)=>r.map((t,j)=>({text:String(t),options:{fill:opts.highlight===i?P.light:(i%2?'F8FAFC':'FFFFFF'),color:opts.highlight===i?P.blue:P.text,bold:opts.highlight===i && j===0,align:numericCols[j]?'right':'left',margin:opts.margin??[6,8,6,8]}})))];
  slide.addTable(data,{x,y,w:width,h:(rows.length+1)*(opts.rowH??.4),colW,fontFace:'Calibri',fontSize:fsiz,color:P.text,border:{type:'solid',pt:.65,color:P.border},rowH:opts.rowH??.4,margin:[6,8,6,8],autoPage:false,breakLine:false,vertAnchor:'mid',...opts});
}
function assessment(slide,label,body,tone='blue') {
  const color=tone==='red'?P.red:tone==='green'?'047857':P.blue;
  const fill=tone==='red'?P.redLight:tone==='green'?'ECFDF5':P.light;
  rect(slide,.55,6.07,12.2,.69,fill);
  text(slide,'ASSESSMENT',.75,6.21,1.35,.18,10.5,{bold:true,color});
  text(slide,label,2.14,6.16,10.35,.23,14,{bold:true,color});
  text(slide,body,2.14,6.43,10.35,.23,12.5,{color:P.muted});
}
function figure(slide,name,x,y,w,h){
  const p='results/figures/'+name+'.png';inputs.add(p);
  slide.addShape(pptx.ShapeType.rect,{x,y,w,h,line:{color:'FFFFFF'},fill:{color:'FFFFFF'}});
  slide.addImage({path:path.join(ROOT,p),...contain(path.join(ROOT,p),x,y,w,h),objectName:name});
}
// 01 Cover: the reference's plain academic cover and institutional marks.
{
  pptx.addSection({title:'Main presentation'});
  const s=pptx.addSlide({masterName:'COVER',sectionTitle:'Main presentation'});
  plan.push({slide:1,title:'X-SPIDE-G',section:'Main presentation',seconds:20,speaker:'Minh'});
  text(s,'X-SPIDE-G',.58,1.46,11.5,1.3,70,{fontFace:'Trebuchet MS',bold:true,color:P.navy,objectName:'Title'});
  text(s,'Clone-Aware Ponzi Detection\nand On-Chain Risk Attestation',.6,2.88,11.3,1,27,{color:P.muted,objectName:'Subtitle'});
  line(s,.6,4.45,5.3,4.45,P.blue,3);
  text(s,'IS355 – Blockchain Technology\nGroup 4 – DICTATOR\nIS355.R11.CTTT.2\n12 December 2026',.6,4.82,5.25,1.32,17,{color:P.muted,breakLine:false,paraSpaceAfterPt:8,bold:true});
  table(s,['Member','Student ID'],[['Pham Vu Gia Minh','23520948'],['Vu The Vinh','23521801'],['Hoang Phan Anh Son','23521354'],['Nguyen Thien Nhan','23521084'],['Vo Minh Quan','23521274']],6.7,4.72,5.85,[4,1.85],{fontSize:14,rowH:.31,margin:[3,6,3,6]});
  s.addImage({path:path.join(ASSETS,'uit.png'),...contain(path.join(ASSETS,'uit.png'),10.7,.36,.83,.74)});
  s.addImage({path:path.join(ASSETS,'fis.png'),...contain(path.join(ASSETS,'fis.png'),11.85,.3,.85,.85)});
  text(s,`IS355 Final Results   Official slides_v2   Release: ${releaseTag}, ${short}`,.6,7.08,11.9,.2,11,{color:P.muted});
  s.addNotes('Minh, 20 seconds. Introduce the application, clone-aware evaluation and multi-auditor evidence registry. This v2.0-final deck synchronizes RQ1=Inconclusive with main.tex after isolating X-SPIDE’s 72/76 opcode column-swap bug and incorporates completed S3 temporal holdout results.');
}

// 02 Headline results and all five verdicts.
{
  const s=base('Bigrams improve E1; batch gains depend on network','01  Key results at a glance',60,'Minh','Explain the three comparisons and their distinct evidence scopes. Random versus near-grouped is descriptive, with different folds/training contexts.');
  const blocks=[
    ['Random versus near',signed(C.Delta_PR_AUC_leak),`PR-AUC: 0.9251 to 0.8767\n95% CI ${C.Delta_PR_AUC_CI95}\n25 folds per protocol`,P.blue],
    ['Bigrams versus E1',signed(B.mean_delta),`PR-AUC: ${fmt(B.mean_b)} to ${fmt(B.mean_a)}\n95% NB CI ${ci(B.ci95_low,B.ci95_high)}\np_Holm = ${fmt(B.p_holm)}; 25/25 wins`,P.blue],
    ['D3 versus D1 on Cancun',signed((+d3.gas_per_item / +d1.gas_per_item-1)*100,1)+'%',`${thousands(d3.gas_per_item,1)} versus ${thousands(d1.gas_per_item)} gas/case\nN = 100; n = 1 per operation/state\nSepolia D3: 15,474.7 gas/case`,P.green]
  ];
  blocks.forEach((b,i)=>{const x=.55+i*4.15;panel(s,b[0],x,1.55,3.9,2.86,b[3]);text(s,b[1],x+.2,2.2,3.5,.68,42,{fontFace:'Trebuchet MS',bold:true,color:b[3]});text(s,b[2],x+.2,3.02,3.5,1.03,16,{color:P.muted});});
  table(s,['RQ1','RQ2a','RQ2b','RQ3a','RQ3b'],[['Inconclusive','Supported','Inconclusive','Supported','Rejected']],.55,4.77,12.2,[2.44,2.44,2.44,2.44,2.44],{fontSize:15,rowH:.38});
  rect(s,.55,5.95,12.2,.7,P.light);text(s,'Takeaway: bigrams lift near & S3 PR-AUC; keep Sepolia gas and partial UI bounds explicit.',.8,6.14,11.7,.28,17,{bold:true,color:P.navy});
  source(s,['R25','R26','R29'],['Tab_T1-01_clone_leakage.csv','Tab_T1-02_prereg_holm8.csv','Tab_T5-01_gas.csv']);
}

// 03 RQs and registered acceptance criteria.
{
  const s=base('Five hypotheses test detection and evidence integrity','02  Problem, research questions and hypotheses',30,'Vinh','Primary ML metric is PR-AUC because positive prevalence is 11.82%. These are the original Week 4 hypotheses, not new hypotheses introduced after seeing results.');
  panel(s,'Evaluation problem',.55,1.52,5.94,1.35,P.blue,P.light);text(s,'Clone overlap can inflate random-split scores. Unigrams omit opcode order.',.76,2.02,5.5,.56,17,{color:P.muted});
  panel(s,'Evidence problem',6.76,1.52,5.99,1.35,P.green,P.greenLight);text(s,'Off-chain risk logs need verifiable commitments and independent auditor agreement.',6.97,2.02,5.5,.56,17,{color:P.muted});
  table(s,['ID','Research question','Registered acceptance gate'],[
    ['RQ1','Do reproduced and grouped results differ?','E0 within ±0.02 F1/ROC; PR-AUC drop ≥0.015'],
    ['RQ2a','Do sequential or graph features improve E1?','Δ PR-AUC ≥0.020; NB CI >0; Holm p <0.05'],
    ['RQ2b','Are CFG attributions and sensitivity credible?','≥2 CFG features in global top-5; S1–S4/E6 gates'],
    ['RQ3a','Does the registry preserve quorum invariants?','All tests/assert guards; 250 fuzz traces; zero errors'],
    ['RQ3b','Can the signed workflow meet gas and lag targets?','D3 N=100 ≤10k gas/case; ≤2 blocks; 5/5 E2E']
  ],.55,3.18,12.2,[.8,4.5,6.9],{fontSize:14,rowH:.43});
  text(s,'Primary measure: PR-AUC. Random reference = 0.1182. Current outcomes appear on slide 13.',.55,6.42,12,.25,15,{color:P.muted});
  source(s,[],['doc/requirements/4_DICTATOR_IS355_Week4.docx','doc/research/preregistration.md']);
}

// 04 Editable workflow, showing the trust boundary and I1/I2.
{
  const s=base('Clone-aware scoring feeds a wallet-signed registry','03  Method and improvements I1 / I2',30,'Vinh','I1 covers clone-aware evaluation and ordered/graph representations. I2 binds canonical evidence to a client-signed quorum. Approximate MinHash retrieval does not establish exhaustive clone discovery.');
  text(s,'OFF-CHAIN ANALYSIS',.55,1.5,12.2,.2,11,{bold:true,color:P.blue,charSpacing:2});
  const top=[['1  Corpus audit','7,446 contracts\nBytecode provenance'],['2  Clone groups  I1','CBOR; opcode 5-grams\nMinHash J ≥0.90'],['3  Features  I1','99 base + bigrams\nGSTAT / GSEM'],['4  Model + XAI  I1','Nested 5×5 CV\nOOF TreeSHAP'],['5  JSON  I2','Risk + model hashes\nCanonical commitment']];
  top.forEach((v,i)=>{const x=.55+i*2.46;rect(s,x,1.94,2.25,1.3,P.light,'BFDBFE');head(s,v[0],x+.12,2.12,2.01,.4,15);text(s,v[1],x+.12,2.58,2.01,.5,13.5,{color:P.muted});if(i<4)line(s,x+2.28,2.58,x+2.43,2.58,'94A3B8',1.2,{endArrowType:'triangle'});});
  line(s,.55,3.6,12.75,3.6,'94A3B8',1,{dash:'dash'});text(s,'TRUST BOUNDARY: AUDITORS SIGN EIP-1559 TRANSACTIONS IN THEIR WALLETS',.55,3.38,12.2,.17,10.5,{bold:true,color:P.muted,charSpacing:1.1});
  const bottom=[['Browser signer','MetaMask; no server keys'],['6a  D1 / D2 registry  I2','k-of-n votes; threshold snapshot'],['6b  D3 Merkle batch  I2','One root; individual inclusion proofs'],['Public verification','Check hash, membership and status']];
  bottom.forEach((v,i)=>{const x=.55+i*3.1;rect(s,x,4.05,2.9,1.2,i===2?P.greenLight:P.light,i===2?'A7F3D0':'BFDBFE');head(s,v[0],x+.14,4.25,2.62,.43,16);text(s,v[1],x+.14,4.7,2.62,.5,13.5,{color:P.muted});if(i<3)line(s,x+2.94,4.63,x+3.07,4.63,'94A3B8',1.2,{endArrowType:'triangle'});});
  rect(s,.55,5.73,12.2,.79,P.navy,P.navy);text(s,'Since Week 4: matched random control, four model families, corrected CFG complexity and T13 quorum isolation',.8,5.97,11.7,.31,16.5,{color:'FFFFFF',bold:true});
  source(s,[],['doc/design/system.md','doc/design/contract_spec.md','src/evidence/canonical.py']);
}

// 05 Fairness and environment.
{
  const s=base('Feature variants share folds and tuning budgets','04 Experimental setup',60,'Minh','Feature comparisons share folds within a protocol. Random/exact/near protocols use different partitions on the same corpus. Exact-grouped E1 exists for LightGBM only.');
  panel(s,'Data and splits',.55,1.52,3.9,4.55);panel(s,'Models and statistics',4.7,1.52,3.9,4.55);panel(s,'Chain and environment',8.85,1.52,3.9,4.55);
  const lists=[
    [['7,446 contracts','880 Ponzi; 11.82% prevalence'],['81 saved splits','25 near, 25 exact, 25 random; 5 E0; 1 S3 80/20 temporal'],['Approximate clone groups','Opcode 5-grams; J ≥0.90; 128 permutations'],['External screen','107 contracts; 10 unique Ponzi; Risk R6']],
    [['Four model families','LightGBM, XGBoost, RF and MLP'],['Nested CV','5×5 CV, seeds 42–46\n3 inner folds'],['Equal tuning budget','30 Optuna TPE trials per outer fold'],['Registered inference','NB correction ρ=0.25; Holm-8; MDE +0.020']],
    [['Vyper 0.4.3','D1 full; D2 compact; D3 Merkle'],['Three environments','PyEVM Cancun, Sepolia, Arb Sepolia'],['Research machine','i5-12450H; 16 GB RAM; Windows 11'],['Source snapshot',`Python 3.12; ${releaseTag}; ${short}`]]
  ];
  lists.forEach((ls,i)=>ls.forEach((v,j)=>{const x=.77+i*4.15,y=2.22+j*.88;head(s,v[0],x,y,3.43,.26,16);text(s,v[1],x,y+.34,3.43,.54,15,{color:P.muted});}));
  text(s,'Binary thresholds, top-k vocabularies, scaling and feature selection fit only inside training folds.',.55,6.36,12.2,.27,16,{color:P.muted});
  source(s,[],['configs/','splits/','results/logs/environment_and_machine.json','src/models/tuning.py']);
}

const progress=[
 ['T1-01','35 / 215 records','Complete','T1-01_runs.csv','7, 23 / R1,R2'],
 ['T1-02','175 / 425 config-folds','Complete','T1-02_runs.csv','7,24 / R3–R6'],
 ['T2-01','175 / 275 + 6 S3','Complete','T2-01_runs.csv; T2-01_s3_temporal.csv','8,32 / R7,R32'],
 ['T2-02','S3 + SHAP / 5 seeds','Complete','T2-02_shap_ranking.csv; T2-02_error_cases.csv','8,15 / R8,R9'],
 ['T3-01','34 / 55; rerun 61','Complete','T3-01_functional.csv; T3_T4_tests.xml','11 / R10'],
 ['T4-01','6 / 6 + live checks','Complete','T4_security.csv','11 / R11'],
 ['T4-02','6 / 27 states','Complete','T4_security.csv','11 / R11'],
 ['T4-03','6 / 6+ guards','Complete','T4_security.csv','11 / R11'],
 ['T4-04','10 / 10+ vectors','Complete','T4_security.csv','11 / R11'],
 ['T4-05','250 / 250 traces','Complete','T4-05_fuzz_rerun.csv; T3_T4_tests.xml','11 / R11'],
 ['T4-06','Boundary / documented','Complete','T4_security.csv','11 / R11'],
 ['T5-01','65 / 115 operations','Complete','T5-01_gas.csv','9 / R12'],
 ['T5-02','60 / 60 txs','Complete','T5-02_latency.csv','10 / R13'],
 ['T6-01','5 UI / 1 UI + RPC','Partial: UI','T6-01_e2e.csv; T6-01_stage_timings.csv','12 / R14,R31'],
 ['T6-02','3 indep. / 4 mixed','Partial: batch','T6-02_merkle_e2e.csv','12 / R14'],
 ['T7-01','7,446 + E6 / done','Complete: R6','T7-01_runtime.csv; T7-01_external_e6.csv','12 / R15']
];
// 06 Full registered scenario table, actual n and raw paths.
{
  const s=base('14 scenarios complete; 2 retain partial scope','05  Execution status versus Week 4',30,'Minh','Counts denote method/configuration/fold records, not independent experiments. All paths in the fourth column are relative to results/raw/. Details and deviations follow in the appendix.');
  table(s,['Scenario','Registered / recorded','Status','Raw file in results/raw/','Slide / result'],progress,.55,1.49,12.2,[.77,1.7,1.27,6.55,1.91],{fontSize:10.5,rowH:.235,margin:[2,5,2,5]});
  rect(s,.55,6.21,12.2,.52,P.light);text(s,'Major deviations: S3 is a single 80/20 split (not rolling-origin); manual UI is 1/5; batch records span environments. CV folds share data.',.75,6.36,11.8,.24,13.5,{color:P.muted});
  source(s,['R1–R15','R31','R32'],['results/raw/','results/RESULTS_MANIFEST.csv','results/DEVIATIONS.md']);
}

// 07 T1 main comparison and published reproduction.
{
  const s=base('Opcode bigrams improve E1 by 0.0227 PR-AUC','06  Results T1 – main comparison',60,'Minh','The primary Holm-8 family is separate from the post-hoc multi-family families. RQ1 is Inconclusive: clean E0 F1 misses +/-0.02 (-0.033), but replicating X-SPIDE’s 72/76 opcode column-name swap in 1009_best_features_SHAP.ipynb yields F1=0.8669 (delta -0.0001). Full mean, SD and 95% CI for PR-AUC, F1 and positive recall are on slide 31.');
  figure(s,'Fig_T1-02_pr_auc_by_method',.55,1.54,7.1,3.65);
  text(s,'LightGBM, near-grouped 5×5 CV; n = 25 folds. Points and mean 95% t-CIs; paired Δ uses 95% NB CIs.',.65,5.34,6.87,.41,12.5,{color:P.muted});
  head(s,'Published versus reproduced',8.0,1.55,4.7,.35,20);
  table(s,['Run','F1','ROC-AUC'],[
    ['X-SPIDE (2025)',fmt(published.f1_mean_sd),fmt(published.roc_auc_mean_sd)],
    ['E0 primary (n=1)',fmt(primary.f1_mean_sd),fmt(primary.roc_auc_mean_sd)],
    ['E0 bug ctrl (n=1)',fmt(bugCtrl.f1_mean_sd),fmt(bugCtrl.roc_auc_mean_sd)],
    ['E0 99-feat CV (n=5)',briefPM(e0cv.f1_mean_sd),briefPM(e0cv.roc_auc_mean_sd)]
  ],8.0,2.04,4.75,[2.05,1.35,1.35],{fontSize:11.5,rowH:.37,margin:[4,6,4,6]});
  text(s,'Clean E0 F1 gap = −0.033; replicating X-SPIDE’s 72/76 opcode column swap yields F1 0.8669 (Δ −0.0001).',8.0,4.08,4.75,.82,14.5,{color:P.muted});
  head(s,`E4b: ${pm(E('E4b').mean,E('E4b').sd)}`,8.0,5.1,4.75,.3,19,P.blue);
  assessment(s,'Strong for E4b; RQ1 Inconclusive (column-swap root cause isolated)',`Δ = ${signed(B.mean_delta)} ${ci(B.ci95_low,B.ci95_high)}; p_Holm = ${fmt(B.p_holm)}; 25/25 wins. Full metric table: slide 31.`);
  source(s,['R1','R3–R5','R18','R26','R27'],['Fig_T1-02_pr_auc_by_method.png','Tab_T1-01_published_vs_reproduced.csv','Tab_T1-02_prereg_holm8.csv']);
}

// 08 T2 ablation and stable attribution.
{
  const s=base('CFG ranks are stable; feature gains remain unclear','06  Results T2 – ablation and sensitivity',55,'Nhan','S2/S4 yield small observed differences, not equivalence proofs. S3 temporal holdout (cutoff block 5,025,677, 100% block coverage, 29.73% test Ponzi rate) achieves PR-AUC 0.8451 for E1 and 0.8646 for E4c. Five-seed SHAP stability describes fitted-model attribution. The best CFG global rank averages 6.2, so the top-5 acceptance condition fails.');
  head(s,'Ablation and sensitivity, n = 25 folds + S3',.55,1.5,5.94,.34,18);head(s,'OOF CFG SHAP, 5 seeds and 7,446 contracts',6.8,1.5,5.94,.34,18);
  figure(s,'Fig_T2-01_ablation_delta',.55,2.02,5.94,2.91);figure(s,'Fig_T2-02_shap_top10_gsem',6.8,2.02,5.94,2.91);
  text(s,`S2/S4: |Δ PR-AUC| ≤0.0032; p ≥0.536\nS3 (100% blocks, 29.7% pos): E1 ${fmt(s3E1.PR_AUC)}, E4c ${fmt(s3E4c.PR_AUC)}`,.75,5.16,5.55,.62,15.5,{color:P.muted});
  text(s,'Seed rank ρ = 0.9885; 9.6/10 top-10 overlap\nBest CFG global rank: 5–8 (mean 6.2)',7.0,5.16,5.55,.62,16,{color:P.muted});
  assessment(s,'Inconclusive for registered RQ2b','The global top-5 acceptance gate fails; stable SHAP ranks do not establish a causal mechanism or an incremental predictive gain.');
  source(s,['R7','R8','R20','R21','R28','R32'],['Fig_T2-01_ablation_delta.png','Fig_T2-02_shap_top10_gsem.png','Tab_T2-01_s3_temporal.csv']);
}

// 09 T5 gas, kept distinct from latency.
{
  const s=base('D3 cuts Cancun gas 99.1%; Sepolia misses 10k','06  Results T5 – gas and cost',50,'Son','Gas is deterministic per operation and state. D3 gas totals count register_batch plus two attestations. The 21k transaction floor does not bound amortized gas per case. Sepolia N≥155 is derived, not an observed full workflow. No fork cause is established.');
  figure(s,'Fig_T5-01_gas_per_record',.55,1.55,6.45,3.97);
  head(s,'Finalized gas per case, k = 2',7.37,1.56,5.3,.35,20);
  table(s,['Design','Cancun','Sepolia'],[['D1 full storage','D1','finalized_case_total',1],['D2 compact + events','D2','finalized_case_total',1],['D3, N = 100','D3','batch_finalized_total',100]].map(([label,v,f,n])=>[label,thousands(gasRow('anvil_pyevm',v,f,n).gas_per_item,v==='D3'?2:0),thousands(gasRow('sepolia',v,f,n).gas_per_item,v==='D3'?2:0)]),7.37,2.11,5.38,[2.15,1.56,1.67],{fontSize:14,rowH:.48,highlight:2});
  text(s,'Registered D3 ceiling: 10,000 gas/case\nSepolia 3.47x–3.88x vs Cancun (fork attribution unverified)\nMeasured Cancun D3: 4,148.1 vs Week 4 est. 3,570',7.37,4.24,5.3,.92,15,{color:P.muted});
  text(s,`Cancun D3 at 20 gwei: ${fmt(+d3.cost_eth_20gwei / +d3.input_size,8)} ETH/case\nn = 1 per operation/state; detail: Appendix A10`,7.37,5.25,5.3,.53,14,{color:P.muted});
  assessment(s,'Conditional gas savings; registered RQ3b is rejected','D3 N=100 clears 10k on Cancun/L2 and exceeds it on measured Sepolia. D3 accumulation and full-workflow latency remain unmeasured.');
  source(s,['R12','R22','R29'],['Fig_T5-01_gas_per_record.png','Tab_T5-01_gas.csv']);
}

// 10 T5 receipt latency, actual windows and n.
{
  const s=base('D1 receipts reach Sepolia in one block','06  Results T5 – live testnet latency',45,'Son','These are sequential D1.attest receipts, 15 cold plus 15 warm, one observation window per network. Receipt inclusion differs from finality, and this does not measure complete D3 workflows.');
  figure(s,'Fig_T5-02_latency_ecdf',.55,1.55,6.45,3.97);
  head(s,'D1.attest receipts, n = 30 per network',7.37,1.56,5.3,.35,18.5);
  table(s,['Network','Median (s)','p95 (s)','Max (s)'],latency.map(r=>[r.network==='sepolia'?'Sepolia':'Arb Sepolia',fmt(r.median_s,3),fmt(r.p95_s,3),fmt(r.max_s,3)]),7.37,2.11,5.38,[1.58,1.32,1.24,1.24],{fontSize:13,rowH:.51});
  text(s,'21 November 2026, UTC\nSepolia: 13:53–13:59\nArbitrum Sepolia: 14:07–14:09',7.37,4.07,5.2,1.04,17,{color:P.muted});
  text(s,'One receipt confirmation; p95 is indicative at n <100.',7.37,5.29,5.2,.48,15,{color:P.muted});
  assessment(s,'The measured receipt criterion passes','Sepolia median = 1.0 block ≤2 registered blocks. Single-window D1 receipts do not establish finality or D3 full-pipeline performance.');
  source(s,['R13','R23','R30'],['Fig_T5-02_latency_ecdf.png','Tab_T5-02_latency.csv']);
}

// 11 T3/T4 tests and quantified edge effects.
{
  const s=base('Recorded checks support quorum invariants','06  Results T3 / T4 – functionality and security',45,'Son','The 3 December confirmation records 61 tests and 250 traces, without rerunning them for this redesign. Assert coverage is explicit-guard coverage. Quorum collusion and loss of off-chain evidence remain residual threats.');
  [['61 / 61','Recorded checks'],['58 / 58','Explicit assert guards'],['250','Fuzz traces (0 errors)']].forEach((v,i)=>{const x=.55+i*4.15;panel(s,v[1],x,1.51,3.9,1.32);text(s,v[0],x+.2,2.05,3.5,.63,34,{bold:true,fontFace:'Trebuchet MS',color:P.blue});});
  table(s,['Scenario','Expected behavior','Recorded observation'],[
    ['T4-01  Access control','Non-auditors and owner cannot vote','Local reverts; 5/5 live privilege calls revert'],
    ['T4-02/03  Replay and inputs','No vote inflation, duplicate IDs or null payloads','Tally parity; invalid calls revert'],
    ['T4-04  JSON and Merkle tamper','Reject one-byte changes and forged siblings','Exact checks true; tampered checks false'],
    ['T4-05  Quorum isolation','Reject post-creation Sybil participation','Sepolia Sybil revert: 25,371 gas'],
    ['T4-06  Residual threats','Document ≥k collusion, RPC and URI loss','Operational controls; no blanket safety claim']
  ],.55,3.15,12.2,[2.45,4.25,5.5],{fontSize:13,rowH:.39});
  assessment(s,'Supported for RQ3a within the recorded threat model','100% of explicit assert guards and bounded invariant tests pass. Commitments and authorized votes do not certify prediction accuracy.');
  source(s,['R10','R11'],['Tab_T3-01_functional.csv','Tab_T4_security.csv','results/raw/T3_T4_tests.xml']);
}

// 12 T6/T7: partial UI, local timing and external sanity.
{
  const s=base('Manual E2E is partial; E6 remains a sanity check','06  Results T6 / T7 – end-to-end and robustness',45,'Quan','Manual UI covers one historical wallet flow; current React/Starlette interaction remains unverified. Batch checks span environments and are not three independent Sepolia repetitions. Local stage timings are additional diagnostics, not live measurements.');
  panel(s,'End-to-end evidence',.55,1.53,5.94,4.15);panel(s,'Runtime and external screen',6.8,1.53,5.94,4.15,P.green,P.greenLight);
  table(s,['Evidence scope','Passed / recorded','Registered target'],[
    ['Historical manual UI',`${e2e.filter(r=>r.network==='streamlit-ui-demo'&&r.status==='PASS').length} / 1`,'5 independent UI flows'],
    ['All D1 records',`${e2e.filter(r=>r.status==='PASS').length} / ${e2e.length}`,'Mixed UI/backend/RPC'],
    ['D3 batch records',`${batches.filter(r=>r.status==='PASS').length} / ${batches.length}`,'3 independent N=100']
  ],.77,2.18,5.5,[1.82,1.53,2.15],{fontSize:12,rowH:.48,margin:[5,6,5,6]});
  const parity=e2e.filter(r=>r.evidence_hash_match==='True'&&r.tamper_detected==='True').length+batches.filter(r=>r.inclusion_verified==='True'&&r.tamper_rejected==='True').length;
  text(s,`${parity}/${e2e.length+batches.length} heterogeneous records pass exact/inclusion and tamper checks. This is not the registered independent-run denominator.\n\nManual UI = 1/5 planned; current React UI unverified. Local stage timing: slide 27.`,.78,4.08,5.48,1.38,14.5,{color:P.muted});
  text(s,`${fmt(extraction.median_ms,2)} ms`,7.03,2.2,5.48,.66,37,{bold:true,fontFace:'Trebuchet MS',color:'047857'});text(s,`full extraction median (GSEM: ${fmt(gsemRuntime.median_ms,2)} ms); p95 = ${fmt(extraction.p95_ms,2)} ms`,7.03,2.88,5.48,.34,16.5,{bold:true});
  text(s,`n = ${thousands(extraction.n_contracts)} contracts; ${extraction.n_errors} extraction errors\n\nE6: ${external.n_test} contracts, ${external.n_test_ponzi} Ponzi; 1 fitted model\nPR-AUC = ${fmt(external.value)}; bootstrap SD ${fmt(external.boot_std,3)}\n95% CI [${fmt(external.ci95_low)}, ${fmt(external.ci95_high)}]\n${thousands(external.n_resamples)} resamples; not independent model runs`,7.03,3.43,5.48,1.84,15.5,{color:P.muted});
  assessment(s,'Preliminary E2E; external generalization remains unproven','Five local timing cases are separate diagnostics. E6 follows the registered R6 downgrade because fewer than 30 unseen Ponzi contracts remain.');
  source(s,['R14','R15','R31'],['Tab_T6_e2e.csv','Tab_T7-01_robustness.csv','Tab_T6-01_stage_timings.csv']);
}

// 13 Synchronized verdicts across report and slides_v2.
{
  const s=base('Two hypotheses pass; two inconclusive; one rejected','07  Expected versus observed',60,'Nhan','RQ1 is Inconclusive (synchronized with main.tex): clean E0 F1 misses +/-0.02 (-0.033), but replicating X-SPIDE’s 72/76 opcode column-name swap in 1009_best_features_SHAP.ipynb yields F1=0.8669 (delta -0.0001). S3 temporal holdout is completed and reported under RQ2b.');
  table(s,['ID','Week 4 expectation / gate','Observed evidence (actual n)','Verdict'],[
    ['RQ1','Reproduce within ±0.02; reject if F1 gap >.03; grouped drop ≥.015','Clean E0 F1 .834 vs .867 (−.033) traced to X-SPIDE 72/76 opcode swap (ctrl .8669); random−near Δ −.0484','Inconclusive'],
    ['RQ2a','Uplift +.015 to +.035; Δ≥.020, NB CI>0, Holm p<.05',`E4b ${signed(B.mean_delta)} ${ci(B.ci95_low,B.ci95_high)}; p=${fmt(B.p_holm)}, 25/25 wins`,'Supported'],
    ['RQ2b','≥2 CFG global top-5 features; complete sensitivity gates',`Best CFG global rank 5–8 (mean 6.2); 0 parse errors. S3 done (E1 ${fmt(s3E1.PR_AUC)}, E4c ${fmt(s3E4c.PR_AUC)}); E6 10 Ponzi`,'Inconclusive'],
    ['RQ3a','All test/guard checks; 250 fuzz traces without errors','61/61 tests; 58/58 guards; 250 traces; zero counterexamples, recorded 3 Dec','Supported'],
    ['RQ3b','D3 N=100 ≤10k gas/case; ≤2 blocks; 5/5 E2E','4,148 Cancun/L2; 15,475 Sepolia fails. Receipt 1 block (n=30); manual UI 1/5','Rejected']
  ],.55,1.56,12.2,[.75,3.75,5.7,2.0],{fontSize:12.5,rowH:.76});
  text(s,'RQ1 = Inconclusive (synchronized with main.tex): clean F1 misses ±0.02, while the 72/76 column-swap control matches paper to ±0.0001; other E0 configs pass.',.55,6.4,12.2,.35,12.5,{color:P.blue});
  source(s,['R1','R5','R8','R10–R14','R32'],['Tab_T1-01_published_vs_reproduced.csv','Tab_T2-01_s3_temporal.csv','4_DICTATOR_IS355_Week4.docx']);
}

// 14 Six benchmarks and self-rating.
{
  const s=base('Bigram gains pass the registered improvement gate','08  Six benchmarks and self-rating',55,'Nhan','Statistical and practical significance are separate. E4b clears both within this setting. Clean E0’s -0.033 F1 gap is isolated to X-SPIDE’s 72/76 opcode swap. Testnet fees are reference evidence, not mainnet operational costs.');
  table(s,['Benchmark','Evidence and interpretation'],[
    ['01  Baseline',`E4b Δ ${signed(B.mean_delta)} with NB CI ${ci(B.ci95_low,B.ci95_high)}; exceeds +0.020 MDE`],
    ['02  Published results','Clean E0 F1 −0.033 isolated to X-SPIDE 72/76 opcode swap (ctrl 0.8669); ROC matches'],
    ['03  Week 4 expectation','Synchronized original gates: two supported, two inconclusive, one rejected'],
    ['04  Reference bounds','Random PR-AUC = 0.1182; S3 test base rate = 29.73%. Amortized gas falls below 21k base'],
    ['05  Stability',`Bigram gains in 4/4 families; S2/S4 |Δ| ≤0.0032; S3 holdout E1 ${fmt(s3E1.PR_AUC)} / E4c ${fmt(s3E4c.PR_AUC)}`],
    ['06  Trade-offs','E4b training: 856.5 vs 167.6 s. D3 requires off-chain proofs and batch accumulation']
  ],.55,1.53,12.2,[2.62,9.58],{fontSize:14.5,rowH:.48});
  const r=[['Strong','Bigrams and bounded quorum checks',P.blue,P.light],['Conditional','Gas savings depend on environment',P.green,P.greenLight],['Negative','CFG incremental gain and Sepolia D3 budget',P.red,P.redLight]];
  r.forEach((a,i)=>{const x=.55+i*4.15;panel(s,a[0],x,5.35,3.9,1.23,a[2],a[3]);text(s,a[1],x+.2,5.95,3.5,.42,15,{color:P.muted});});
  source(s,['R1','R5','R6','R12','R32'],['Tab_T1-02_prereg_holm8.csv','Tab_T1-02_multi_baseline.csv','Tab_T2-01_s3_temporal.csv']);
}

// 15 Three individual failure cases, mixed-label scope, and four threats.
{
  const s=base('Failure cases limit feature interpretations','09  Error analysis and threats to validity',30,'Quan','The audit samples 24 seed-42 OOF errors (12 FP, 12 FN). All 24 mixed-label near-clone groups are now exported in data_audit_summary.json. The complete file contains full addresses and diagnostics.');
  head(s,'Concrete examples from the 24-case audit',.55,1.53,5.95,.35,19);
  const selected=[cases.find(r=>r.error_category==='benign_contract_with_payout_loop_motif'),cases.find(r=>r.error_type==='FN' && r.n_scc_cycles==='0.0')||cases.find(r=>r.error_type==='FN'),cases.find(r=>r.error_category.includes('unresolved'))||cases.find(r=>+r.unresolved_jump_ratio>.5)];
  selected.forEach((r,i)=>{const y=2.08+i*1.04;rect(s,.55,y,5.95,.89);text(s,`${String(i+1).padStart(2,'0')}  ${r.error_type}: ${r.sample_id}`,.75,y+.12,5.55,.3,17,{bold:true});text(s,`${r.address.slice(0,10)}…${r.address.slice(-4)}   score=${+r.y_proba>=.001?fmt(r.y_proba):Number(r.y_proba).toExponential(2)}\n${titleCase(r.error_category)}`,.75,y+.43,5.55,.4,13,{color:P.muted});});
  text(s,'24 mixed-label near-clone groups contain 13 FP and 38 FN. Independent label auditing remains necessary.',.55,5.46,5.95,.53,14.5,{color:P.muted});
  head(s,'Threat and mitigation',6.8,1.53,5.95,.35,19);
  const threats=[['Internal','Approximate clone retrieval; unresolved CFG jumps','In-fold fitting, fixed groups and explicit CFG diagnostics'],['External','Single 80/20 S3 cut (242/1,490 cross-time clones); E6 10 Ponzi','Report S3 + near-isolated control; bound E6 to sanity screen'],['Construct','Receipt inclusion differs from finality; quorum differs from truth','Report each verification and latency scope separately'],['Conclusion','Repeated folds overlap; many feature comparisons','Registered NB correction and Holm-8 inference']];
  threats.forEach((v,i)=>{const y=2.08+i*.97;head(s,v[0],6.8,y,5.95,.25,16);text(s,v[1],6.8,y+.3,5.95,.31,13.5,{color:P.muted});text(s,v[2],6.8,y+.63,5.95,.27,12.5,{color:P.blue});});
  source(s,['R9','R32'],['results/raw/T2-02_error_cases.csv','results/data_audit_summary.json','doc/research/limitations.md']);
}

// 16 Required claim-evidence table and release status.
{
  const s=base('Five claims have evidence and explicit limits','10  From results to paper',45,'Minh','All five claims now reflect completed E0 bug-control and S3 temporal holdout runs under v2.0-final, while keeping explicit boundaries on rolling-origin CV, manual UI, and external Ponzi size.');
  table(s,['Claim','Evidence','Strength','Still missing'],[
    ['Random/near protocol differences across four families','R1,R2,R17,R25,R32','Strong, descriptive','Common-test isolation; rolling-origin S3'],
    ['Bigrams improve E1; CFG increment misses the MDE','R3–R6,R18,R26,R27','Strong / Negative','Larger external Ponzi corpus'],
    ['CFG SHAP ranks are stable across tested seeds/models','R8,R9,R21,R28','Conditional','Independent label/causal audit'],
    ['Quorum and tamper checks pass within the threat model','R10,R11','Strong, bounded','Governance and data availability'],
    ['D3 gas savings depend on network and batch size','R12–R14,R22,R29','Conditional','Full D3 latency; independent E2E']
  ],.55,1.54,12.2,[5.0,2.25,1.7,3.25],{fontSize:13,rowH:.45});
  panel(s,`Release status (${releaseTag})`,.55,5.08,5.94,1.52,P.blue,P.light);text(s,'Completed: results/DEVIATIONS.md (Part 0), E0 72/76 swap control, 100% block_number + S3 holdout, 24/24 mixed-label export, ≤15p LNCS report & slides_v2.',.75,5.66,5.54,.82,13.5,{color:P.muted});
  panel(s,'Remaining boundaries for defense Q&A',6.8,5.08,5.94,1.52,P.green,P.greenLight);text(s,'Future work: multi-origin rolling CV, 5/5 independent manual UI E2E, full D3 batch-accumulation latency, and larger non-overlapping Ponzi sets.',7.0,5.66,5.54,.82,13.5,{color:P.muted});
  source(s,['R16','R32'],['doc/research/CLAIM_EVIDENCE.md','Tab_Claim_Evidence.csv','results/DEVIATIONS.md']);
}

// Appendix A1: reproducibility and exact source identity.
{
  const s=base('Reproduce the frozen research evidence','Appendix A1  Reproducibility');
  panel(s,'Source and commands',.55,1.53,7.0,4.83);panel(s,'Recorded environment',7.85,1.53,4.9,4.83,P.green,P.greenLight);
  head(s,releaseTag,.8,2.19,6.5,.5,30,P.blue);text(s,`${releaseTag} · commit ${short}\nhttps://github.com/gminh715/IS355_DICTATOR_X-SPIDE-G`,.8,2.89,6.5,.63,15,{color:P.muted});
  text(s,'make results\npython scripts/reproduce_all.py --validate-only',.8,3.87,6.5,.63,18,{bold:true});
  text(s,'The first command regenerates tables and figures from recorded raw files. The second checks file presence. Neither command trains models or sends transactions.',.8,4.89,6.5,1.0,17,{color:P.muted});
  text(s,'Windows 11\nIntel Core i5-12450H (12 threads)\n15.63 GB RAM\nPython 3.12.13\nVyper 0.4.3\nLightGBM 4.7; SHAP 0.54\nSepolia and Arbitrum Sepolia',8.1,2.28,4.4,2.45,18,{color:P.muted,paraSpaceAfterPt:10});
  text(s,'32 result IDs, 18 tables and 8 figures. Raw observations and frozen CV splits remain unchanged.',8.1,5.14,4.4,.9,16,{bold:true,color:'047857'});
  source(s,[],['doc/reproducibility.md','data/manifest.json','results/logs/environment_and_machine.json']);
}

// Appendix A2: Week 4 status + 2026-12-03 feedback response (Part 0).
{
  const s=base('Week 4 and Week 5 feedback map to code and evidence','Appendix A2  Feedback response (Part 0)');
  table(s,['Feedback item (Week 4 & 03 Dec review)','What the repo changed','Evidence'],[
    ['Clone-aware terminology & LSH bounds','Replaced "leakage-free" with "clone-aware"; bounded MinHash t=0.90','src/, tests/, limitations.md'],
    ['E0 F1 −0.033 root cause (03 Dec)','Added E0_1009_47feats_notebook_bug (72/76 swap, F1 0.8669)','src/models/e0_repro.py; Tab_T1-01'],
    ['S3 temporal holdout (03 Dec)','100% block_number via Etherscan V2; S3 E1 0.8451 / E4c 0.8646','fetch_creation_blocks.py; S3 CSV'],
    ['24 mixed-label groups & D1–D3 trade-offs','Exported 24/24 mixed groups; consolidated D1/D2/D3 table','src/data/audit.py; main.tex'],
    ['D1.attest latency & gas attribution','Split D1.attest (10.56s) from D3; fork attribution unverified','configs/T5-01.yaml; Tab_T6_e2e'],
    ['Admin custody & deterministic hashing','Owner exclusion, quorum isolation, Canonical JSON v1.0','contracts/; src/evidence/'],
    ['External generalization gate (E6)','Overlap filtering; registered Risk R6 downgrade (<30 Ponzi)','run_phase4_experiments.py; E6']
  ],.55,1.55,12.2,[3.55,4.95,3.7],{fontSize:12.5,rowH:.48});
  rect(s,.55,6.2,12.2,.48,P.light);text(s,'Week 4 feedback status (no separate file archived; tracked via 4_DICTATOR_IS355_Week4.docx) and 03 Dec review actions are logged in results/DEVIATIONS.md §3.',.75,6.32,11.8,.28,11.5,{color:P.navy});
  source(s,[],['results/DEVIATIONS.md','doc/requirements/4_DICTATOR_IS355_Week4.docx','doc/design/']);
}

// Appendix A3: dated deviation log from results/DEVIATIONS.md.
{
  const s=base('Deviations are dated and tracked in results/DEVIATIONS.md','Appendix A3  Deviation record');
  table(s,['Item / date','Registered plan','Observed scope','Reason / effect'],[
    ['S3 / 11 Dec 2026','Temporal holdout if block coverage ≥50%','7,446/7,446 (100%) blocks; E1 0.8451, E4c 0.8646','Completed in v2.0-final (single 80/20 split; not rolling-origin)'],
    ['E0 / 11 Dec 2026','Compare E0 against E1 grouped CV','Added 72/76 swap control (F1 0.8669) + matched random','Isolates −0.033 F1 gap; RQ1 stays Inconclusive'],
    ['E6 / 14 Nov 2026','Formal transfer if ≥30 unseen Ponzi','10 Ponzi + 97 benign; PR-AUC 0.6169 [0.35, 0.88]','Risk R6 sanity-only; broad transfer unverified'],
    ['T6-01 / 21 Nov 2026','5 independent signed UI workflows','1 manual MetaMask + Streamlit + 5 local/RPC diagnostics','UI remains 1/5 partial; local timing isolated in R31'],
    ['T6-02 / 21 Nov 2026','3 independent N=100 batch pipelines','4/4 heterogeneous records (PyEVM, Sepolia, Arb, N=1000)','Not 3 independent Sepolia repetitions'],
    ['T4-05 & Models / 03 Dec','250 fuzz traces; LightGBM Holm-8','61 tests, 58 guards, 250 traces; post-hoc XGB/RF/MLP','Bounded invariant support; separate family scopes']
  ],.55,1.55,12.2,[2.15,3.0,3.6,3.45],{fontSize:12.5,rowH:.59});
  text(s,'Full dated log of Deviations #1–#11, M1–M4 milestones and feedback responses is maintained in results/DEVIATIONS.md (packaged in Results Kit).',.55,6.3,12.2,.39,12.5,{color:P.blue});
  source(s,['R32'],['results/DEVIATIONS.md','configs/T2-01.yaml','doc/research/limitations.md']);
}

// Appendix A4: dated milestones M1-M4 from results/DEVIATIONS.md.
{
  const s=base('Milestones M1–M4 tracked with dated commits','Appendix A4  Milestones M1–M4');
  table(s,['Milestone','Registered target','Actual completion & commits','Scope / boundary record'],[
    ['M1  Data and split freeze','18 Nov 2026','13 Nov 2026 (1d344d2 / dec0538): 7,446 audited contracts, 80 frozen CV splits','125 baseline SHA-256 checksums locked in logs/'],
    ['M2  ML runs and models','29 Nov 2026','21 Nov–03 Dec (9f9a032 / v1.0-report) + 11 Dec S3 & E0 bug-ctrl','All CV + S3 complete; E6 Risk R6 sanity-only'],
    ['M3  Contract and live logs','07 Dec 2026','21 Nov (5120e68) + 03 Dec 250-trace confirmation (9e76e3e)','T1–T13 & gas/latency complete; manual UI 1/5'],
    ['M4  Report and final release','13 Dec 2026',`08 Dec (v1.0-report d3e3523) -> 12 Dec (${releaseTag} prep)`,'LNCS ≤15p, slides_v2, Results Kit + DEVIATIONS.md']
  ],.55,1.58,12.2,[2.45,1.7,4.95,3.1],{fontSize:13.5,rowH:.83});
  rect(s,.55,6.13,12.2,.57,P.light);text(s,`Release snapshot: ${releaseTag}, commit ${short} (inherits immutable v1.0-report at d3e3523). Full milestone table in results/DEVIATIONS.md.`,.8,6.3,11.7,.25,14,{color:P.muted});
  source(s,[],['results/DEVIATIONS.md','doc/requirements/4_DICTATOR_IS355_Week4.docx','doc/research/validation.md']);
}

// Manifest: give exact filenames and a v2-specific slide map without altering the canonical manifest.
const mapped={R1:'7',R2:'23',R3:'31',R4:'7;25',R5:'7;25',R6:'24',R7:'8;32',R8:'8',R9:'15',R10:'11;33',R11:'11',R12:'9;26',R13:'10',R14:'12;27',R15:'12;29',R16:'16',R17:'23',R18:'7',R19:'24',R20:'8',R21:'8',R22:'9',R23:'10',R24:'29',R25:'2',R26:'2',R27:'7',R28:'8',R29:'2;9',R30:'10',R31:'12;27',R32:'8;32'};
for(const [offset,count,title] of [[0,16,'R1–R16 trace tables to raw observations'],[16,16,'R17–R32 trace figures, S3 and key numbers']]){
  const s=base(title,`Appendix A${offset===0?5:6}  Results manifest`);
  const rows=manifest.slice(offset,offset+count).map(r=>[r.result_id,path.basename(r.file),r.scenario_id,(mapped[r.result_id]||r.slide_no).replaceAll(';',', ')]);
  table(s,['ID','Canonical filename','Scenario','v2 slide'],rows,.55,1.5,12.2,[.65,8.2,1.8,1.55],{fontSize:11.5,rowH:.255,margin:[2,6,2,6]});
  text(s,'The companion RESULTS_MANIFEST_v2.csv retains source_data, regeneration command and execution commit, and adds the v2 slide positions.',.55,6.44,12.2,.31,12.5,{color:P.muted});
  source(s,[],['results/RESULTS_MANIFEST.csv','doc/paper/slides_v2/RESULTS_MANIFEST_v2.csv']);
}

// Appendix A7: controlled protocol comparisons, no causal leakage claim.
{
  const s=base('Random PR-AUC exceeds near in four families','Appendix A7  Protocol comparison');
  figure(s,'Fig_T1-01_clone_leakage_by_family',.55,1.6,7.5,3.9);
  table(s,['Family','Δ PR-AUC [95% CI]'],clones.map(r=>[r.model_family,`${signed(r.Delta_PR_AUC_leak)} ${r.Delta_PR_AUC_CI95}`]),8.35,1.68,4.4,[1.5,2.9],{fontSize:12,rowH:.55});
  text(s,'n = 25 folds per protocol\nSame corpus; different folds and fitted training contexts\nExact-grouped baseline exists for LightGBM only',8.35,4.5,4.4,1.05,15,{color:P.muted});
  assessment(s,'Strong for observed protocol differences','Approximate grouping and changed training contexts limit causal leakage attribution. No common-test isolation or LSH recall audit is available.');
  source(s,['R2','R17','R25'],['Fig_T1-01_clone_leakage_by_family.png','Tab_T1-01_clone_leakage.csv']);
}

// Appendix A8: four model families, separate Holm scopes.
{
  const s=base('Bigrams improve all four tested model families','Appendix A8  Post-hoc model-family comparison');
  figure(s,'Fig_T1-02_multi_baseline_delta',.55,1.55,6.2,4.12);
  const families=['lgbm','xgb','rf','mlp'];
  const rows=families.map(f=>{const b=multi.find(r=>r.scope==='within_family'&&r.family===f&&r.comparison.includes('E4b vs')&&r.comparison.endsWith('E1'));const g=multi.find(r=>r.scope==='within_family'&&r.family===f&&r.comparison.includes('E4c vs')&&r.comparison.endsWith('E1'));return [{lgbm:'LightGBM',xgb:'XGBoost',rf:'Random Forest',mlp:'Tabular MLP'}[f],fmt(b.mean_b),fmt(b.mean_a),signed(b.mean_delta),fmt(b.p_holm_scope),signed(g.mean_delta)];});
  table(s,['Family','E1','E4b','Δ bigram','p_H','Δ CFG'],rows,7.0,1.7,5.75,[1.45,.82,.82,.96,.75,.95],{fontSize:11.5,rowH:.56});
  text(s,'25 matched folds per family\nWithin-family Holm m = 3\nCross-family Holm m = 6\nPrimary LightGBM Holm-8 remains separate',7.0,4.7,5.75,1.14,16,{color:P.muted});
  assessment(s,'Consistent within the tested model families','The post-hoc model audit supports robustness within this corpus; it does not establish broad external generalization.');
  source(s,['R6','R19'],['Fig_T1-02_multi_baseline_delta.png','Tab_T1-02_multi_baseline.csv']);
}

// Appendix A9: all eight registered comparisons, no cherry picking.
{
  const s=base('The full Holm-8 family retains all comparisons','Appendix A9  Registered statistical tests');
  table(s,['Comparison','Δ PR-AUC','95% NB CI','p_Holm,NB','Wins / losses','Saved test label'],stat.map(r=>[r.comparison,signed(r.mean_delta),ci(r.ci95_low,r.ci95_high),+r.p_holm<.0001?Number(r.p_holm).toExponential(2):fmt(r.p_holm),`${r.wins} / ${r.losses}`,r.conclusion]),.55,1.56,12.2,[2.3,1.3,2.9,1.5,1.5,2.7],{fontSize:12.5,rowH:.48});
  text(s,'All tests use n = 25 paired folds. NB variance correction ρ = 0.25, df = 24. Confirmation requires Δ ≥0.020, CI lower >0 and Holm p <0.05.',.55,6.3,12.2,.37,15,{color:P.muted});
  source(s,['R4','R5'],['Tab_T1-02_paired_vs_E1.csv','Tab_T1-02_prereg_holm8.csv']);
}

// Appendix A10: state, estimated gas and cost from the canonical table.
{
  const s=base('Cold and warm operations have distinct gas costs','Appendix A10  Selected gas detail; full CSV in repo');
  const selected=gCan.filter(r=>(r.variant==='D1'&&['register_case','attest_cold_1_open','attest_cold_2_finalize','attest_warm_replace','finalized_case_total','revoke_removed_auditor_vote'].includes(r.function))||(r.variant==='D2'&&r.function==='finalized_case_total')||(r.variant==='D3'&&(r.function==='batch_finalized_total'||(+r.input_size===100&&['register_batch','attest_batch_1_open','attest_batch_2_finalize','attest_batch_warm_replace'].includes(r.function)))));
  table(s,['Design / operation','N','State','n','Estimate','Gas used','Δ estimate','ETH at 20 gwei'],selected.map(r=>[`${r.variant} ${r.function}`,+r.input_size,r.state,r.n,r.estimated_gas?fmt(r.estimated_gas,0):'N/A',fmt(r.mean,0),r.diff_vs_estimate_pct?`${signed(r.diff_vs_estimate_pct,1)}%`:'N/A',Number(r.cost_eth_20gwei).toPrecision(4)]),.55,1.5,12.2,[3.9,.6,.95,.35,1.2,1.25,1.35,2.6],{fontSize:10.5,rowH:.245,margin:[2,5,2,5]});
  text(s,'Environment: local PyEVM Cancun. Exact deterministic calls have n=1 per operation/state. Full 115-operation evidence also includes Sepolia and L2.',.55,6.28,12.2,.38,14,{color:P.muted});
  source(s,['R12'],['Tab_T5-01_gas.csv','results/raw/T5-01_gas.csv','configs/T5-01.yaml']);
}

// Appendix A11: local diagnostics do not replace registered manual/live runs.
{
  const s=base('Local timing stays separate from live E2E counts','Appendix A11  Stage timing and E2E boundaries');
  table(s,['Local stage','n','Mean (ms)','SD (ms)','Median (ms)'],stage.map(r=>[titleCase(r.stage),r.n,fmt(+r.mean_s*1000,3),fmt(+r.sd_s*1000,3),fmt(+r.median_s*1000,3)]),.55,1.56,7.15,[3.75,.55,1.1,.85,.9],{fontSize:13,rowH:.45});
  panel(s,'What this evidence establishes',8.0,1.56,4.75,4.9,P.blue,P.light);text(s,'Six recorded stages for each of five local cases\n\nCanonical hash parity and tamper rejection in the recorded backend checks\n\nManual UI: 1/5 planned flows\n\nThree independent N=100 live batch workflows remain unverified',8.22,2.3,4.31,3.69,17,{color:P.muted});
  text(s,'These measurements exclude network receipt time, D3 batch accumulation and manual interaction. Keep them outside the registered live/UI denominators.',.55,5.56,7.15,.81,17,{color:P.muted});
  source(s,['R14','R31'],['Tab_T6-01_stage_timings.csv','results/raw/T6-01_stage_timings.csv','Tab_T6_e2e.csv']);
}

// Appendix A12: presentation assignments total exactly 12 minutes.
{
  const s=base('Five members share a 12-minute talk','Appendix A12  Contributions and presentation plan');
  const members=[['Minh','Pham Vu Gia Minh','23520948','ML, nested CV, statistics, report and package','20%'],['Vinh','Vu The Vinh','23521801','Corpus audit, CBOR, MinHash and graph features','20%'],['Son','Hoang Phan Anh Son','23521354','Vyper D1–D3, T13 and gas/latency evidence','20%'],['Nhan','Nguyen Thien Nhan','23521084','Canonical JSON, SHAP, E0 and manifest','20%'],['Quan','Vo Minh Quan','23521274','Wallet E2E evidence and demonstration','20%']];
  table(s,['Member / ID','Recorded contribution','Share','Suggested v2 slides','Time'],members.map(([key,name,id,role,share])=>{const pages=plan.slice(0,16).filter(p=>p.speaker===key);const seconds=pages.reduce((a,b)=>a+b.seconds,0);return [`${name}\n${id}`,role,share,pages.map(p=>p.slide).join(', '),`${Math.floor(seconds/60)}m ${String(seconds%60).padStart(2,'0')}s`];}),.55,1.57,12.2,[2.7,5.0,.7,2.3,1.5],{fontSize:14,rowH:.7});
  text(s,'Main talk: 12:00. Q&A: 5:00. All members should attend and be ready to explain any result ID. Presentation assignments are suggestions for this redesign.',.55,6.22,12.2,.6,16,{color:P.muted});
  source(s,[],['doc/paper/main.tex (Author Contributions)','doc/paper/slides_v2/BUILD_RECEIPT_v2.json']);
}

// Appendix A13: the eighth canonical figure and the external-screen confidence interval.
{
  const s=base('Extraction meets the registered p95 budget','Appendix A13  Runtime and external sanity screen');
  figure(s,'Fig_T7-01_extraction_runtime',.55,1.6,6.45,3.95);
  head(s,'PonziGuard E6: 107 filtered contracts',7.35,1.6,5.4,.36,19);
  const metrics=['pr_auc','f1','recall'];
  const rows=metrics.map(m=>{const r=e6.find(r=>r.metric===m);return [m==='pr_auc'?'PR-AUC':m==='f1'?'F1':'Recall',`${fmt(r.value)}\nSD ${fmt(r.boot_std,3)}`,`[${fmt(r.ci95_low)}, ${fmt(r.ci95_high)}]`];});
  table(s,['Metric','Value / boot SD','95% bootstrap CI'],rows,7.35,2.17,5.4,[1.3,1.5,2.6],{fontSize:12.5,rowH:.57});
  text(s,'10 Ponzi +97 non-Ponzi; one fitted model\n1,000 stratified bootstrap resamples\nRisk R6: fewer than 30 unseen Ponzi',7.35,4.42,5.4,1.03,16,{color:P.muted});
  assessment(s,'Runtime criterion passes; transfer remains sanity-only','Full extraction p95 = 50.84 ms <100 ms across 7,446 contracts. The small external set leaves a wide PR-AUC confidence interval.');
  source(s,['R15','R24'],['Fig_T7-01_extraction_runtime.png','results/raw/T7-01_external_e6.csv']);
}

// Appendix A14: verified local bibliography entries; no new literature claims.
{
  const s=base('Research sources define the scope of each claim','Appendix A14  References and source files');
  const refsText=[
    ['Pennella et al. (2025)','X-SPIDE: An explainable machine learning pipeline for detecting smart Ponzi contracts. IEEE Access 13. DOI 10.1109/ACCESS.2025.3569565'],
    ['Bartoletti et al. (2020)','Dissecting Ponzi schemes on Ethereum. Future Generation Computer Systems 102. DOI 10.1016/j.future.2019.08.014'],
    ['Liang et al. (2024)','PonziGuard: Detecting Ponzi schemes on Ethereum with contract runtime behavior graphs. ICSE. Dataset: github.com/PonziDetection/PonziGuard'],
    ['Nadeau and Bengio (2003)','Inference for the generalization error. Machine Learning. DOI 10.1023/A:1024068626366'],
    ['Holm (1979)','A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics 6(2), 65–70'],
    ['Lundberg and Lee (2017)','A unified approach to interpreting model predictions. NeurIPS 30'],
    ['Technical sources','Vyper 0.4.3; EIP-712; Solidity contract metadata documentation; full BibTeX in doc/paper/references.bib'],
    ['Course and style sources','IS355_Week5_Project_Requirements_ENG.pdf; 4_DICTATOR_IS355_Week4.docx; SeRel-LightFM-Presentation.pptx.pdf']
  ];
  table(s,['Source','Reference'],refsText,.55,1.56,12.2,[2.6,9.6],{fontSize:12.5,rowH:.49});
  text(s,'Full bibliography, dataset links and exact source versions remain in the repository.',.55,6.32,12.2,.36,14,{color:P.muted});
  source(s,[],['doc/paper/references.bib','doc/requirements/','results/RESULTS_MANIFEST.csv']);
}

// Appendix A15: absolute metrics, spread and positive-class recall.
{
  const s=base('All eight main variants retain their metric spread','Appendix A15  Full T1 metric summary');
  const methods=['E1','E3','E3b','E3c','E4','E4b','E4c','E4d'];
  const cell=(method,metric)=>{const r=E(method,metric);return `${pm(r.mean,r.sd)}\n[${fmt(r.ci95_low)}, ${fmt(r.ci95_high)}]`;};
  table(s,['Method','PR-AUC: mean ± SD; 95% CI','F1: mean ± SD; 95% CI','Ponzi recall: mean ± SD; 95% CI'],methods.map(m=>[m,cell(m,'pr_auc'),cell(m,'f1'),cell(m,'recall')]),.55,1.52,12.2,[.9,3.77,3.77,3.76],{fontSize:12,rowH:.44,margin:[4,7,4,7]});
  text(s,'LightGBM; near-grouped 5×5 CV; n=25 outer folds per method, seeds 42–46. Marginal 95% t-CIs; paired comparisons use NB CIs (slide 25). PR-AUC random reference = 0.1182.',.55,6.34,12.2,.44,13,{color:P.muted});
  source(s,['R3'],['Tab_T1-02_summary.csv']);
}

// Appendix A16: show the absolute ablation metric alongside each difference, plus S3 temporal holdout.
{
  const s=base('Ablation differences and S3 holdout retain uncertainty','Appendix A16  Full T2 sensitivity & S3 table');
  const t2Rows=sensitivity.map(r=>{
    if(r.study==='S3_temporal_holdout' || !r.var_PR_AUC_sd){
      const posPct=(Number(r.test_pos_rate)*100).toFixed(2);
      return [`${r.variant} vs ${r.reference}`,r.n_folds,`${fmt(r.var_PR_AUC_mean)}\nboot ${r.var_PR_AUC_boot_ci95}`,fmt(r.ref_PR_AUC_mean),`${signed(r.Delta_PR_AUC)} (Unpaired)\npos rate ${posPct}%`,'Unpaired'];
    }
    return [`${r.variant} vs ${r.reference}`,r.n_folds,pm(r.var_PR_AUC_mean,r.var_PR_AUC_sd),fmt(r.ref_PR_AUC_mean),`${signed(r.Delta_PR_AUC)} ${ci(r.ci95_low,r.ci95_high)}`,r.p_nb?fmt(r.p_nb):'Unpaired'];
  });
  table(s,['Variant / reference','n','PR-AUC','Ref mean','Δ PR-AUC [95% CI]','p_NB'],t2Rows,.55,1.48,12.2,[3.2,.45,2.45,1.15,3.85,1.1],{fontSize:10.0,rowH:.34,margin:[2,5,2,5]});
  text(s,'CV rows: n=25 folds (S1 is unpaired; others paired NB CIs). S3 rows: single 80/20 deployment-block holdout (cutoff 5,025,677; n_test=1,490, 443 Ponzi; 1,000-resample 95% bootstrap CI).',.55,6.34,12.2,.44,12.5,{color:P.muted});
  source(s,['R7','R32'],['Tab_T2-01_ablation_sensitivity.csv','Tab_T2-01_s3_temporal.csv']);
}

// Appendix A17: preserve every canonical functional test group.
{
  const s=base('The canonical functional table retains every group','Appendix A17  Full recorded functional groups');
  table(s,['Test module','Variant','Passed / total'],functional.map(r=>[r.module,r.variant,`${r.cases_passed} / ${r.cases_total}`]),.55,1.48,12.2,[8.8,1.7,1.7],{fontSize:10.5,rowH:.2,margin:[1,5,1,5]});
  text(s,'Canonical grouping: 55/55 checks. A separate expanded suite on 3 Dec records 61/61; these overlapping counts are not summed. Individual function/assert cases: T3_T4_tests.xml and reports/contract_coverage.md.',.55,6.32,12.2,.46,12.5,{color:P.muted});
  source(s,['R10'],['Tab_T3-01_functional.csv','T3_T4_tests.xml','results/logs/week5_validation.json']);
}

function csvEscape(v){const s=String(v??'');return /[",\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s;}
async function finish(){
  if(plan.length!==33 || plan.slice(0,16).reduce((a,p)=>a+p.seconds,0)!==720)throw Error('Slide count or speaking time differs from the Week 5 plan');
  const file=path.join(OUT,'X-SPIDE-G_Slides_v2.pptx');
  await pptx.writeFile({fileName:file});
  // Use the provided helper when available; it supplies actual Office scheme colors.
  const themeHelper=process.env.SLIDES_THEME_HELPER;
  if(themeHelper) await require(themeHelper).applyTheme(file,THEME);
  const allFields=[...Object.keys(manifest[0]),'v2_slide_no','v2_evidence_snapshot'];
  fs.writeFileSync(path.join(OUT,'RESULTS_MANIFEST_v2.csv'),allFields.join(',')+'\n'+manifest.map(r=>allFields.map(f=>csvEscape(f==='v2_slide_no'?mapped[r.result_id]:f==='v2_evidence_snapshot'?short:r[f])).join(',')).join('\n')+'\n');
  const receipt={deck_revision:2,audit_revision:2,rq1_interpretation:'Inconclusive: clean E0 F1 gap -0.033 traced to 72/76 opcode column swap in official X-SPIDE notebook (bug-control F1=0.8669 matches 0.867); synchronized with main.tex',reference:'doc/requirements/SeRel-LightFM-Presentation.pptx.pdf',reference_sha256:sha('doc/requirements/SeRel-LightFM-Presentation.pptx.pdf'),evidence_tag:releaseTag,evidence_commit:commit,manifest_entries:manifest.length,main_slides:16,appendix_slides:17,main_talk_seconds:720,font_family:{headings:'Trebuchet MS',body:'Calibri'},slides:plan,source_lines:refs,input_sha256:Object.fromEntries([...inputs].sort().map(p=>[p,sha(p)])),builder_sha256:sha('scripts/build_slides_v2.cjs')};
  fs.writeFileSync(path.join(OUT,'BUILD_RECEIPT_v2.json'),JSON.stringify(receipt,null,2)+'\n');
  console.log(`Created ${file}: ${plan.length} slides (16 main + 17 appendix), 12:00 main talk; evidence ${short}`);
}
finish().catch(e=>{console.error(e);process.exit(1);});
