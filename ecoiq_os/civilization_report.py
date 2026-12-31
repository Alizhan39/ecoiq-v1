"""Dependency-free interactive report for the synthetic research slice."""
import json
import re

from ecoiq_os.civilization_graph import build_graph


def render_html(report: dict, graph: dict | None = None) -> str:
    """Embed exact report and current graph; offline mode resolves no sources."""
    live = graph is not None
    graph = build_graph(report) if graph is None else graph
    if graph["case_id"] != report["case_id"] or graph["run_sha256"] != report["run_sha256"]:
        raise ValueError("Graph is not bound to the displayed report.")
    def encoded(value):
        return json.dumps(value, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    values = {
        "__REPORT_DATA__": encoded(report),
        "__GRAPH_DATA__": encoded(graph),
        "__GRAPH_MODE__": (
            "Current bounded editorial lookup at page render."
            if live else "Offline graph: editorial records were not looked up."
        ),
    }
    return re.sub(r"__REPORT_DATA__|__GRAPH_DATA__|__GRAPH_MODE__", lambda m: values[m.group()], _HTML)


_HTML = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EcoIQ Civilization Studio — research demonstration</title>
<style>
:root{color-scheme:dark;--bg:#0b171c;--panel:#15272e;--line:#314a52;--text:#e5f1ef;--muted:#a8bab9;--accent:#8fdfc1;--gold:#f2c68b;font:15px/1.5 system-ui,sans-serif}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text)}header,main{max-width:1300px;margin:auto;padding:22px 4%}header{display:flex;align-items:center;gap:16px;border-bottom:1px solid var(--line)}header strong{font-size:24px;color:var(--accent)}header span{color:var(--muted)}h1{font-size:clamp(26px,4vw,42px);line-height:1.15;margin:8px 0}h2{font-size:19px;margin:0 0 12px}h3{font-size:15px;margin:0 0 8px}p{margin:0 0 12px}small,.muted{color:var(--muted)}.notice{color:var(--gold);border-left:3px solid var(--gold);padding:8px 12px;margin:15px 0}.grid{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:16px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:17px;min-width:0}.lenses{display:flex;gap:7px;flex-wrap:wrap;margin:20px 0}button,select{font:inherit;background:#15272e;color:var(--text);border:1px solid var(--line);padding:10px 13px;border-radius:7px}button{cursor:pointer}button[aria-pressed=true]{border-color:var(--accent);color:var(--accent);background:#24403e}button:focus-visible,select:focus-visible{outline:3px solid var(--gold);outline-offset:3px}.flow{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:16px 0}.node{border:1px solid var(--line);padding:12px;border-radius:9px;flex:1;text-align:center}.node b{display:block;color:var(--accent);font-size:22px}.arrow{color:var(--muted)}.bar{display:flex;height:30px;border-radius:6px;overflow:hidden;background:#293a40;margin:16px 0}.delivered{background:#80d8b4}.residual{background:#d7ad78}.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:13px}.cardlist{display:grid;gap:10px}.item{border:1px solid var(--line);border-radius:8px;padding:12px}.item p{margin:4px 0}.tag{color:var(--gold);font-size:12px}.formula{font-size:clamp(22px,4vw,34px);color:var(--accent);overflow-wrap:anywhere}.hash{overflow-wrap:anywhere;font-family:monospace;font-size:11px}.label{display:block;color:var(--muted);font-size:12px;margin-top:10px}.timeline{display:flex;gap:7px;flex-wrap:wrap;margin:12px 0}.scenario{width:100%;margin:10px 0}.frame{border:1px solid var(--line);border-radius:10px;padding:18px;background:linear-gradient(145deg,#203c3e,#15272e);min-height:150px}.frame strong{font-size:25px;color:var(--accent)}[hidden]{display:none!important}@media(max-width:760px){.grid{grid-template-columns:1fr}header{flex-wrap:wrap}.node{min-width:90px}.flow{gap:5px}}
.graph-toolbar{display:flex;align-items:end;gap:10px;flex-wrap:wrap;margin:16px 0}.graph-toolbar label{display:flex;flex-direction:column;gap:4px;color:var(--muted);font-size:13px;flex:1;min-width:130px}.graph-toolbar input[type=search]{font:inherit;color:var(--text);background:var(--bg);border:1px solid var(--line);padding:10px;border-radius:7px;width:100%}.graph-toolbar .graph-check{flex-basis:100%;flex-direction:row;align-items:center}.graph-toolbar select{width:100%}.graph-map{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.15fr) minmax(0,1fr);gap:10px;align-items:start;margin:16px 0}.graph-column{min-width:0;display:grid;gap:8px}.graph-column h3{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:.05em}.graph-link{display:block;text-align:left;width:100%;white-space:normal;overflow-wrap:anywhere;font-size:13px;border-left:3px solid #679c91}.graph-link small{display:block;font-size:11px;line-height:1.4;margin-top:5px}.graph-focus{border:1px solid var(--accent);border-radius:12px;background:#203b38;padding:14px;min-width:0;overflow-wrap:anywhere}.graph-focus h3{font-size:19px;color:var(--accent);text-transform:none;letter-spacing:0}.graph-focus p{font-size:13px}.graph-meta{display:grid;grid-template-columns:minmax(0,1fr);gap:4px;margin:14px 0}.graph-meta dt{text-transform:none;color:var(--muted);font-size:11px}.graph-meta dd{margin:0 0 8px;font-size:12px;overflow-wrap:anywhere}.graph-state{color:var(--gold);font-size:13px}.graph-list-wrap{max-height:380px;overflow:auto;padding:2px}.graph-link[data-missing=true]{border-left-color:var(--gold)}@media(max-width:1000px){.graph-map{grid-template-columns:1fr 1fr}.graph-focus{grid-column:1/-1;grid-row:1}.graph-column:first-child{grid-column:1}.graph-column:last-child{grid-column:2}}@media(max-width:540px){.graph-map{grid-template-columns:1fr}.graph-column:first-child,.graph-column:last-child{grid-column:1}.graph-list-wrap{max-height:260px}}
</style></head>
<body><header><strong>EcoIQ</strong><span>Civilization Studio / Water research</span></header>
<main><h1>Explore a water system</h1><p id="notice" class="notice"></p>
<nav class="lenses" aria-label="Research lenses">
<button data-view="system" aria-pressed="true">System atlas</button><button data-view="ethics" aria-pressed="false">Quran &amp; Sunnah</button><button data-view="formula" aria-pressed="false">Formula lab</button><button data-view="skills" aria-pressed="false">Future professions</button><button data-view="film" aria-pressed="false">Scenario cinema</button><button data-view="knowledge" aria-pressed="false">Knowledge graph</button>
</nav>
<div class="grid"><section class="panel" aria-label="Research workspace">
<div id="system" data-panel><h2>Water flow · 2050 scenario</h2><label for="scenario">Compare scenarios</label><select id="scenario" class="scenario"></select>
<div class="flow"><div class="node">Supply<b id="supply"></b></div><span class="arrow">→</span><div class="node">Delivery<b id="delivery"></b></div><span class="arrow">+</span><div class="node">Residual<b id="residual"></b></div></div>
<small id="unit"></small><div class="bar" aria-hidden="true"><div class="delivered" id="delivered-bar"></div><div class="residual" id="residual-bar"></div></div><div class="legend"><span>Mint — delivered</span><span>Amber — residual</span></div><p id="assumption"></p><p class="muted">Costs, ecological impacts and uncertainty remain unknown. Not a policy recommendation.</p><div id="comparison" class="cardlist"></div></div>
<div id="ethics" data-panel hidden><h2>Ethical research questions</h2><p class="muted">Reference locators only. Sources and scholarly review are still required.</p><div id="principles" class="cardlist"></div></div>
<div id="formula" data-panel hidden><h2>Formula discovery</h2><p id="equation" class="formula"></p><div id="metrics" class="cardlist"></div><h3>Historical sample — synthetic</h3><div id="observations" class="cardlist"></div></div>
<div id="skills" data-panel hidden><h2>Proposed professions</h2><p class="muted">Research-gap suggestions; labour-market demand and accreditation not verified.</p><div id="roles" class="cardlist"></div></div>
<div id="film" data-panel hidden><h2>Evidence-to-video storyboard</h2><p class="muted">Frames are a storyboard, not generated video or archival footage.</p><div class="timeline" id="frames"></div><div class="frame"><div id="frame-kind" class="tag"></div><h3 id="frame-caption"></h3><strong id="frame-number"></strong></div></div>
<div id="knowledge" data-panel hidden><h2>Knowledge graph</h2><p class="muted">__GRAPH_MODE__ Relationships are descriptive, not scientific or religious approval.</p>
<p id="graph-count" class="graph-state" aria-live="polite"></p>
<div class="graph-toolbar"><label for="graph-search">Find a node<input id="graph-search" type="search" placeholder="Name or identifier"></label><label for="graph-kind">Node type<select id="graph-kind"></select></label><label for="graph-select">Focus<select id="graph-select"></select></label>
<label class="graph-check"><input id="graph-missing" type="checkbox"> Only source locators without a reviewed record</label></div>
<p id="graph-filter-status" class="muted" aria-live="polite"></p>
<div class="graph-map"><div class="graph-column"><h3>Incoming relationships</h3><div id="graph-in" class="cardlist graph-list-wrap"></div></div>
<div class="graph-focus" aria-live="polite"><h3 id="graph-title"></h3><p id="graph-type" class="tag"></p><dl id="graph-meta" class="graph-meta"></dl></div>
<div class="graph-column"><h3>Outgoing relationships</h3><div id="graph-out" class="cardlist graph-list-wrap"></div></div></div>
<p class="muted">Select a connected node to follow a relationship. Filters apply to the node selector, not to the relationships of the focused node.</p><span class="label">Graph digest</span><p class="hash" id="graph-digest"></p></div>
</section><aside class="panel"><h2>Scientific gate</h2><span class="label">Next step</span><strong id="gate"></strong><p id="reason" class="muted"></p><span class="label">Causal evidence</span><strong id="evidence"></strong><span class="label">Mizan</span><strong id="mizan"></strong><span class="label">Implementation / publication</span><strong id="permission"></strong><span class="label">AI execution</span><strong id="ai"></strong><span class="label">Run digest</span><p class="hash" id="digest"></p></aside></div></main>
<script id="report-data" type="application/json">__REPORT_DATA__</script>
<script id="graph-data" type="application/json">__GRAPH_DATA__</script>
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

const graph=JSON.parse($('graph-data').textContent);
const graphNodes=new Map(graph.nodes.map(v=>[v.id,v]));
const graphTypes={research_case:'Research case',ethical_question:'Draft ethical question',source_locator:'Source locator',editorially_reviewed_record:'Editorial record',candidate_formula:'Candidate formula',synthetic_scenario:'Synthetic scenario',proposed_profession:'Proposed profession',competency:'Competency',storyboard_frame:'Storyboard frame'};
const graphRelations={investigates_draft_question:'Investigates draft question',cites_locator_for_review:'Cites locator for review',has_matching_editorial_record:'Matching editorial record',tests_candidate_on_synthetic_data:'Tests on synthetic data',used_in_illustrative_scenario:'Used in illustrative scenario',suggests_research_role:'Suggests research role',proposes_competency:'Proposes competency',illustrated_by_storyboard:'Illustrated by storyboard'};
const graphLabels={source_status:'Source status',review_status:'Review status',blocked_by:'Review requirements',interpretation_approved:'Interpretation approved',evidence_status:'Evidence status',requires_review:'Review required',implementation_allowed:'Implementation allowed',video_generated:'Video generated',demand_verified:'Demand verified'};
const graphMissing=v=>v.kind==='source_locator'&&v.data.source_status==='NO_REVIEWED_RECORD_AVAILABLE';
const displayValue=v=>v===null?'Unknown':typeof v==='boolean'?(v?'Yes':'No'):Array.isArray(v)?v.join(' · '):String(v);
const describeKind=k=>graphTypes[k]||k;
const optionFor=(value,label)=>{const o=document.createElement('option');o.value=value;o.textContent=label;return o;};
let graphFocus=graph.nodes.find(v=>v.kind==='research_case').id;
$('graph-kind').append(optionFor('all','All types'));
[...new Set(graph.nodes.map(v=>v.kind))].sort().forEach(k=>$('graph-kind').append(optionFor(k,describeKind(k))));
write('graph-count',graph.nodes.length+' nodes · '+graph.edges.length+' links · '+graph.nodes.filter(graphMissing).length+' source locators without reviewed records in this graph');
write('graph-digest',graph.graph_sha256);
function followNode(id){$('graph-search').value='';$('graph-kind').value='all';$('graph-missing').checked=false;graphFocus=id;filterGraph();}
function drawLinks(container,links,side){
  $(container).replaceChildren();
  if(!links.length){const p=document.createElement('p');p.className='muted';p.textContent='No links in this direction.';$(container).append(p);return;}
  links.forEach(e=>{const v=graphNodes.get(e[side]);const b=document.createElement('button');b.className='graph-link';b.dataset.missing=String(graphMissing(v));b.textContent=v.label;
    const d=document.createElement('small');d.textContent=graphRelations[e.relation]||e.relation;b.append(d);b.addEventListener('click',()=>followNode(v.id));$(container).append(b);});
}
function drawGraphFocus(){
  const v=graphNodes.get(graphFocus);
  write('graph-title',v.label);write('graph-type',describeKind(v.kind));$('graph-meta').replaceChildren();
  Object.entries(v.data).forEach(([k,val])=>{const t=document.createElement('dt');t.textContent=graphLabels[k]||k.replaceAll('_',' ');const d=document.createElement('dd');d.textContent=displayValue(val);$('graph-meta').append(t,d);});
  drawLinks('graph-in',graph.edges.filter(e=>e.target===v.id),'source');
  drawLinks('graph-out',graph.edges.filter(e=>e.source===v.id),'target');
}
function filterGraph(){
  const q=$('graph-search').value.trim().toLowerCase();const kind=$('graph-kind').value;
  const matches=graph.nodes.filter(v=>(kind==='all'||v.kind===kind)&&(!$('graph-missing').checked||graphMissing(v))&&(!q||(v.label+' '+v.id).toLowerCase().includes(q)));
  $('graph-select').replaceChildren();matches.forEach(v=>$('graph-select').append(optionFor(v.id,v.label)));
  $('graph-select').disabled=!matches.length;
  if(matches.length){if(!matches.some(v=>v.id===graphFocus))graphFocus=matches[0].id;$('graph-select').value=graphFocus;write('graph-filter-status',matches.length+' matching nodes');}
  else write('graph-filter-status','No matching nodes. Showing the last selected neighbourhood.');
  drawGraphFocus();
}
$('graph-search').addEventListener('input',filterGraph);
$('graph-kind').addEventListener('change',filterGraph);
$('graph-missing').addEventListener('change',filterGraph);
$('graph-select').addEventListener('change',()=>{graphFocus=$('graph-select').value;drawGraphFocus();});
filterGraph();
</script></body></html>"""
