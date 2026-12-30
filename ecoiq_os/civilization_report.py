"""Dependency-free interactive report for the synthetic research slice."""
import json


def render_html(report: dict) -> str:
    data = json.dumps(report, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    return _HTML.replace("__REPORT_DATA__", data)


_HTML = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EcoIQ Civilization Studio — research demonstration</title>
<style>
:root{color-scheme:dark;--bg:#0b171c;--panel:#15272e;--line:#314a52;--text:#e5f1ef;--muted:#a8bab9;--accent:#8fdfc1;--gold:#f2c68b;font:15px/1.5 system-ui,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text)}header,main{max-width:1300px;margin:auto;padding:22px 4%}header{display:flex;align-items:center;gap:16px;border-bottom:1px solid var(--line)}header strong{font-size:24px;color:var(--accent)}header span{color:var(--muted)}h1{font-size:clamp(26px,4vw,42px);line-height:1.15;margin:8px 0}h2{font-size:19px;margin:0 0 12px}h3{font-size:15px;margin:0 0 8px}p{margin:0 0 12px}small,.muted{color:var(--muted)}.notice{color:var(--gold);border-left:3px solid var(--gold);padding:8px 12px;margin:15px 0}.grid{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:16px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:17px;min-width:0}.lenses{display:flex;gap:7px;flex-wrap:wrap;margin:20px 0}button,select{font:inherit;background:#15272e;color:var(--text);border:1px solid var(--line);padding:10px 13px;border-radius:7px}button{cursor:pointer}button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);background:#24403e}button:focus-visible,select:focus-visible{outline:3px solid var(--gold);outline-offset:3px}.flow{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:16px 0}.node{border:1px solid var(--line);padding:12px;border-radius:9px;flex:1;text-align:center}.node b{display:block;color:var(--accent);font-size:22px}.arrow{color:var(--muted)}.bar{display:flex;height:30px;border-radius:6px;overflow:hidden;background:#293a40;margin:16px 0}.delivered{background:#80d8b4}.residual{background:#d7ad78}.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px}.cardlist{display:grid;gap:10px}.item{border:1px solid var(--line);border-radius:8px;padding:12px}.item p{margin:4px 0}.tag{color:var(--gold);font-size:12px}.formula{font-size:clamp(22px,4vw,34px);color:var(--accent);overflow-wrap:anywhere}.hash{overflow-wrap:anywhere;font-family:monospace;font-size:11px}.label{display:block;color:var(--muted);font-size:12px;margin-top:10px}.timeline{display:flex;gap:7px;flex-wrap:wrap;margin:12px 0}.scenario{width:100%;margin:10px 0}.frame{border:1px solid var(--line);border-radius:10px;padding:18px;background:linear-gradient(145deg,#203c3e,#15272e);min-height:150px}.frame strong{font-size:25px;color:var(--accent)}[hidden]{display:none!important}@media(max-width:760px){.grid{grid-template-columns:1fr}header{flex-wrap:wrap}.node{min-width:90px}.flow{gap:5px}}
</style></head>
<body><header><strong>EcoIQ</strong><span>Civilization Studio / Water research</span></header>
<main><h1>Explore a water system</h1><p id="notice" class="notice"></p>
<nav class="lenses" aria-label="Research lenses">
<button data-view="system" aria-pressed="true">System atlas</button><button data-view="ethics" aria-pressed="false">Quran &amp; Sunnah</button><button data-view="formula" aria-pressed="false">Formula lab</button><button data-view="skills" aria-pressed="false">Future professions</button><button data-view="film" aria-pressed="false">Scenario cinema</button>
</nav>
<div class="grid"><section class="panel" aria-label="Research workspace">
<div id="system" data-panel><h2>Water flow · 2050 scenario</h2><label for="scenario">Compare scenarios</label><select id="scenario" class="scenario"></select>
<div class="flow"><div class="node">Supply<b id="supply"></b></div><span class="arrow">→</span><div class="node">Delivery<b id="delivery"></b></div><span class="arrow">+</span><div class="node">Residual<b id="residual"></b></div></div>
<small id="unit"></small><div class="bar" aria-hidden="true"><div class="delivered" id="delivered-bar"></div><div class="residual" id="residual-bar"></div></div><div class="legend"><span>Mint — delivered</span><span>Amber — residual</span></div><p id="assumption"></p><p class="muted">Costs, ecological impacts and uncertainty remain unknown. Not a policy recommendation.</p><div id="comparison" class="cardlist"></div></div>
<div id="ethics" data-panel hidden><h2>Ethical research questions</h2><p class="muted">Reference locators only. Sources and scholarly review are still required.</p><div id="principles" class="cardlist"></div></div>
<div id="formula" data-panel hidden><h2>Formula discovery</h2><p id="equation" class="formula"></p><div id="metrics" class="cardlist"></div><h3>Historical sample — synthetic</h3><div id="observations" class="cardlist"></div></div>
<div id="skills" data-panel hidden><h2>Proposed professions</h2><p class="muted">Research-gap suggestions; labour-market demand and accreditation not verified.</p><div id="roles" class="cardlist"></div></div>
<div id="film" data-panel hidden><h2>Evidence-to-video storyboard</h2><p class="muted">Frames are a storyboard, not generated video or archival footage.</p><div class="timeline" id="frames"></div><div class="frame"><div id="frame-kind" class="tag"></div><h3 id="frame-caption"></h3><strong id="frame-number"></strong></div></div>
</section><aside class="panel"><h2>Scientific gate</h2><span class="label">Next step</span><strong id="gate"></strong><p id="reason" class="muted"></p><span class="label">Causal evidence</span><strong id="evidence"></strong><span class="label">Mizan</span><strong id="mizan"></strong><span class="label">Implementation / publication</span><strong id="permission"></strong><span class="label">AI execution</span><strong id="ai"></strong><span class="label">Run digest</span><p class="hash" id="digest"></p></aside></div></main>
<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script>
'use strict';
const report=JSON.parse(document.getElementById('report-data').textContent);
const $=id=>document.getElementById(id);
const write=(id,value)=>{$(id).textContent=value===null?'Unknown':String(value)};
const n=v=>v===null?'Unknown':Number(v.toFixed(3)).toLocaleString('en-US');
function item(parent,title,detail,tag){const d=document.createElement('div');d.className='item';const h=document.createElement('h3');h.textContent=title;const p=document.createElement('p');p.textContent=detail;d.append(h,p);if(tag){const s=document.createElement('small');s.className='tag';s.textContent=tag;d.append(s);}$(parent).append(d)}
write('notice',report.notice);write('gate',report.decision.next_stage);write('reason',report.decision.reason);write('evidence',report.formula.evidence_status);write('mizan',report.mizan.status);write('permission','Blocked / blocked');write('ai',report.ai_research.status);write('digest',report.run_sha256);
document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('[data-view]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));document.querySelectorAll('[data-panel]').forEach(x=>x.hidden=x.id!==b.dataset.view)}));
report.scenarios.forEach(s=>{const option=document.createElement('option');option.value=s.id;option.textContent=s.title;$('scenario').append(option);item('comparison',s.title,n(s.delivery)+' delivered / '+n(s.residual)+' residual '+s.unit,'Synthetic scenario')});
function scenario(){const s=report.scenarios.find(x=>x.id===$('scenario').value);write('supply',n(s.supply));write('delivery',n(s.delivery));write('residual',n(s.residual));write('unit',s.unit);$('delivered-bar').style.width=(s.delivery/s.supply*100)+'%';$('residual-bar').style.width=(s.residual/s.supply*100)+'%';write('assumption','Assumed residual recovery: '+(s.recovery_assumption*100)+'%. Mass balance: '+(s.conserves_water?'holds':'fails'))}
$('scenario').addEventListener('change',scenario);scenario();
report.ethics.forEach(e=>item('principles',e.concept,e.question+' · '+e.quran_locators.join(', ')+(e.hadith_review_locator?' · '+e.hadith_review_locator:''),e.source_status+' · '+e.blocked_by.join(', ')));
write('equation',report.formula.expression);item('metrics','Holdout RMSE',n(report.formula.holdout_rmse)+' '+report.formula.output_unit,'Synthetic benchmark');item('metrics','Baseline RMSE',n(report.formula.baseline_holdout_rmse)+' '+report.formula.output_unit,'Training selected candidate; later holdout evaluation');report.dataset.observations.forEach(r=>item('observations',String(r.period),n(r.x)+' → '+n(r.y)+' '+report.formula.input_unit,r.source_ref));
report.proposed_roles.forEach(r=>item('roles',r.title,r.research_gap+' · '+r.competencies.join(' · '),'Demand not verified'));
function frame(index){const f=report.storyboard[index];write('frame-kind',f.kind);write('frame-caption',f.caption);write('frame-number',f.delivery===null?'Unknown':n(f.delivery)+' '+f.unit);document.querySelectorAll('[data-frame]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.frame)===index)))}
report.storyboard.forEach((f,i)=>{const b=document.createElement('button');b.dataset.frame=i;b.textContent=f.year===null?'Archive':f.id==='reference'?String(f.year):f.id;b.addEventListener('click',()=>frame(i));$('frames').append(b)});frame(0);
</script></body></html>"""
