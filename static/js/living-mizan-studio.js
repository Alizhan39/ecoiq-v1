/* Staff-only Living Mizan research UI. No browser-side video provider calls. */
(() => {
  'use strict';
  const root = document.getElementById('living-mizan-studio');
  if (!root) return;
  const $ = id => document.getElementById(`lm-${id}`);
  let catalog, plan, busy = false;
  const el = (tag, value) => { const node = document.createElement(tag); if (value !== undefined) node.textContent = value; return node; };
  const set = (id, value) => { $(id).textContent = value; };
  const addOption = (select, value, title) => { const option = el('option', title); option.value = value; select.append(option); };
  const metric = value => value === null ? 'Unknown' : value;
  const selectedFormula = () => catalog.formula_candidates.find(f => f.key === $('formula').value);
  const clear = () => { plan = null; $('result').hidden = true; if (catalog && !busy) set('status', 'Ready to analyse.'); };
  function variables() {
    clear();
    const spec = selectedFormula();
    if (!spec) return;
    $('variables').replaceChildren();
    for (const variable of spec.required_inputs) {
      for (const phase of ['baseline', 'alternative']) {
        const container = el('div');
        const input = el('input'); input.type = 'text'; input.inputMode = 'decimal'; input.maxLength = 80;
        input.id = `lm-${phase}-${variable.key}`; input.placeholder = 'Unknown if blank';
        const label = el('label', `${phase === 'baseline' ? 'Baseline' : 'Alternative'} · ${variable.key.replaceAll('_', ' ')} (${variable.unit})`);
        label.htmlFor = input.id; container.append(label, input); $('variables').append(container);
      }
    }
  }
  function domainChanged() {
    $('formula').replaceChildren();
    const domain = catalog.domains.find(d => d.code === $('domain').value);
    for (const key of domain.formula_keys) {
      const spec = catalog.formula_candidates.find(f => f.key === key);
      addOption($('formula'), key, spec.title);
    }
    variables();
  }
  function modeChanged() {
    $('reported').hidden = $('mode').value !== 'reported';
    for (const id of ['period', 'source', 'alt-source']) $(id).required = !$('reported').hidden;
    clear();
  }
  const showText = (node, heading, body) => {
    const panel = el('div'); panel.className = 'lm-panel'; panel.append(el('strong', heading), el('p', body)); node.append(panel);
  };
  function display(result) {
    plan = result.video_plan;
    const row = result.calculations.find(c => c.formula_key === plan.formula_key);
    set('mode-result', `${plan.remotion_props.mode} · Not a verified impact, legal or religious verdict.`);
    set('title', row.title); set('equation', row.expression);
    set('baseline', `${metric(row.baseline.value_decimal)} ${row.baseline.unit}`);
    set('alternative', `${metric(row.alternative.value_decimal)} ${row.alternative.unit}`);
    set('delta', metric(row.delta_decimal)); set('unit', row.delta_unit);
    set('baseline-calc', row.baseline.substituted_expression); set('alt-calc', row.alternative.substituted_expression);
    set('provenance', `Period: ${row.baseline.period} · Baseline: ${row.baseline.source_identifiers.join(', ')} · Scenario: ${row.alternative.source_identifiers.join(', ')} · ${row.baseline.formula_version}`);
    $('commentary').replaceChildren();
    for (const [label, comment] of Object.entries(result.commentary)) showText($('commentary'), label.toUpperCase(), comment.question);
    $('verses').replaceChildren();
    for (const lead of result.quran_reference_leads) {
      const card = el('section'); card.className = 'lm-panel';
      const link = el('a', `Quran ${lead.locator}`); link.href = lead.source_url; link.target = '_blank'; link.rel = 'noopener noreferrer';
      card.append(link, el('p', 'Thematic reference · scholarly review pending'));
      if (!lead.passages.length) card.append(el('p', 'No reviewed source passage available.'));
      for (const passage of lead.passages) {
        const quote = el('p', passage.passage); quote.dir = 'auto'; quote.lang = passage.language;
        card.append(quote, el('small', `${passage.work} · ${passage.edition} · ${passage.attribution} · ${passage.source_version}`));
      }
      if (lead.passages_truncated) card.append(el('small', 'Additional source records are not included in this preview.'));
      $('verses').append(card);
    }
    set('action', row.action_to_investigate); set('limit', row.interpretation_limit);
    $('scenes').replaceChildren();
    for (const scene of plan.scenes) $('scenes').append(el('li', `${scene.start_seconds}–${scene.start_seconds + scene.duration_seconds}s: ${scene.overlay}`));
    set('cloud', `python -m ecoiq_os.living_mizan_video_cli submit ${plan.domain_code} --model wan3.0-video --confirm-paid\npython -m ecoiq_os.living_mizan_video_cli poll YOUR_TASK_ID`);
    set('local', `python -m ecoiq_os.living_mizan_video_cli wan22-command ${plan.domain_code}`);
    $('result').hidden = false;
    const hints = result.suggested_domains.map(code => catalog.domains.find(d => d.code === code)?.title).filter(Boolean);
    set('status', hints.length ? `Prepared. Suggested topics: ${hints.join(', ')}. Your selected domain has not changed.` : 'Research preview and storyboard prepared. No video rendered or provider called.');
  }
  async function run(event) {
    event.preventDefault(); if (busy) return;
    clear(); busy = true;
    const controls = Array.from($('form').querySelectorAll('input:not([type=hidden]),select,textarea,button'));
    controls.forEach(control => { control.disabled = true; });
    set('status', 'Calculating formula and checking reviewed source passages…');
    const data = {domain_code: $('domain').value, demo: $('mode').value === 'demo', situation: $('situation').value, video_formula: $('formula').value};
    if (!data.demo) {
      const spec = selectedFormula(), before = {}, after = {};
      for (const inp of spec.required_inputs) {
        before[inp.key] = $(`baseline-${inp.key}`).value.trim() || null;
        after[inp.key] = $(`alternative-${inp.key}`).value.trim() || null;
      }
      data.period = $('period').value;
      data.observations = {[spec.key]: {baseline: before, alternative: after, source_ref: $('source').value.trim(), alternative_ref: $('alt-source').value.trim()}};
    }
    try {
      const response = await fetch(root.dataset.api, {method: 'POST', credentials: 'same-origin',
        headers: {'Content-Type': 'application/json', 'X-CSRFToken': root.querySelector('[name=csrfmiddlewaretoken]').value}, body: JSON.stringify(data)});
      if (!response.ok) throw new Error('Unable to prepare preview. Check data and staff session.');
      const result = await response.json(); display(result);
    } catch (error) { clear(); set('status', error.message); }
    finally { busy = false; controls.forEach(control => { control.disabled = false; }); }
  }
  $('export').addEventListener('click', () => {
    if (!plan) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(plan.remotion_props, null, 2)], {type: 'application/json'}));
    const a = el('a'); a.href = url; a.download = 'living-mizan-props.json'; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  $('form').addEventListener('submit', run);
  $('form').addEventListener('input', clear);
  $('domain').addEventListener('change', domainChanged);
  $('formula').addEventListener('change', variables);
  $('mode').addEventListener('change', modeChanged);
  fetch(root.dataset.api, {credentials: 'same-origin'}).then(r => {
    if (!r.ok) throw new Error('Staff sign-in required or catalogue unavailable.'); return r.json();
  }).then(data => {
    catalog = data;
    for (const d of data.domains) addOption($('domain'), d.code, d.title);
    $('domain').value = '04'; domainChanged(); $('formula').value = 'living_wage_coverage'; variables();
    $('run').disabled = false; set('status', 'Ready to analyse.');
  }).catch(error => set('status', error.message));
})();
