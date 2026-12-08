import { useState } from 'react';
import './visual-wisdom.css';

const BOUNDARIES = ['Climate change', 'Biosphere integrity', 'Land-system change', 'Freshwater change', 'Biogeochemical flows', 'Ocean acidification', 'Stratospheric ozone', 'Atmospheric aerosols', 'Novel entities'];
const CAPITALS = ['Financial', 'Natural', 'Human', 'Intellectual', 'Social', 'Cultural', 'Infrastructure', 'Institutional', 'Technological', 'Biological', 'Agricultural', 'Water', 'Energy', 'Digital', 'Strategic'];
const GIS = ['Settlements', 'Population', 'Rivers', 'Lakes', 'Reservoirs', 'Groundwater', 'Agricultural land', 'Pastures', 'Forests', 'Mountains', 'Deserts', 'Industrial facilities', 'Oil and gas fields', 'Mineral deposits', 'Power plants', 'Electricity grid', 'Pipelines', 'Railways', 'Roads', 'Protected areas', 'Wildlife corridors', 'Pollution sources', 'Water infrastructure', 'Renewable energy'];
const SCIENCE = ['Optimization', 'PyTorch', 'JAX', 'Causal inference', 'Pareto optimization', 'Process simulation', 'Sensitivity analysis', 'Reinforcement learning', 'Distributed computing', 'Experiment registry'];
const THEMES = [{ name: 'Mizan', arabic: 'ميزان', description: 'Balance and measure', locator: '55:7–9' }, { name: 'Amanah', arabic: 'أمانة', description: 'Responsibility and trust', locator: '4:58' }, { name: 'Islah', arabic: 'إصلاح', description: 'Reform and improvement', locator: '11:88' }, { name: 'Adl', arabic: 'عدل', description: 'Justice', locator: '16:90' }] as const;
const TABS = ['Planetary boundaries', 'Kazakhstan twin', 'Visual wisdom', 'National capital', 'Scientific labs', 'Scenario studio'] as const;
type Tab = typeof TABS[number];

export function waterScenario(available: number, reserve: number, demand: number) {
  if (![available, reserve, demand].every(v => Number.isFinite(v) && v >= 0)) throw new Error('Invalid scenario');
  const delivered = reserve > available ? 0 : Math.min(demand, available - reserve);
  return { delivered, unmet: demand - delivered, reserveDeficit: Math.max(0, reserve - available) };
}

function Catalog({ items, label }: { items: string[]; label: string }) {
  return <ul className="wisdom-catalog" aria-label={label}>{items.map(item => <li key={item}><strong>{item}</strong><span>Data not connected</span></li>)}</ul>;
}

export function VisualWisdomStudio() {
  const [tab, setTab] = useState<Tab>(TABS[0]);
  const [theme, setTheme] = useState<(typeof THEMES)[number]>(THEMES[0]);
  const [available, setAvailable] = useState(100);
  const [reserve, setReserve] = useState(30);
  const [demand, setDemand] = useState(90);
  const result = waterScenario(available, reserve, demand);
  return <section className="wisdom-studio" aria-labelledby="wisdom-heading">
    <header className="wisdom-header">
      <p className="wisdom-kicker">ECOIQ / MIZAN 360</p>
      <h2 id="wisdom-heading">Visual Wisdom Studio</h2>
      <p>Explore the relationship between planetary systems, national wealth and human wellbeing.</p>
      <p className="wisdom-disclosure">Research interface preview. Catalogs are not live assessments. All scenarios below use illustrative inputs.</p>
    </header>
    <nav className="wisdom-nav" aria-label="Studio views">
      {TABS.map(t => <button type="button" key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>{t}</button>)}
    </nav>
    <div className="wisdom-panel">
      <h3>{tab}</h3>
      {tab === 'Planetary boundaries' && <><p>Nine Earth-system processes. No current boundary measurements are asserted.</p><Catalog items={BOUNDARIES} label="Planetary boundary catalog" /></>}
      {tab === 'Kazakhstan twin' && <><p>Planned spatial layers. No geographic geometries or live GIS are connected in this preview.</p><Catalog items={GIS} label="GIS layer catalog" /></>}
      {tab === 'National capital' && <><p>Separate capital accounts, not a combined wealth score.</p><Catalog items={CAPITALS} label="Capital catalog" /></>}
      {tab === 'Scientific labs' && <><p>Research module inventory. Execution and verified results are not connected.</p><Catalog items={SCIENCE} label="Research module catalog" /></>}
      {tab === 'Visual wisdom' && <>
        <p>Conceptual research themes, pending scholarly review. These links do not establish theological conclusions.</p>
        <div className="wisdom-concepts" aria-label="Select a research theme">{THEMES.map(t => <button type="button" key={t.name} aria-pressed={theme.name === t.name} onClick={() => setTheme(t)}><span lang="ar" dir="rtl">{t.arabic}</span>{t.name}</button>)}</div>
        <div className="wisdom-concept-detail" aria-live="polite"><strong>{theme.name}</strong><p>{theme.description}</p><p>Reference for research: {theme.locator}. Review pending.</p></div>
      </>}
      {tab === 'Scenario studio' && <>
        <p>Illustrative water balance, in million cubic metres per period. No engineering or investment approval.</p>
        <div className="wisdom-inputs">
          <label>Available water: {available}<input type="range" min="0" max="200" step="5" value={available} onChange={e => setAvailable(Number(e.target.value))} /></label>
          <label>Ecological reserve: {reserve}<input type="range" min="0" max="200" step="5" value={reserve} onChange={e => setReserve(Number(e.target.value))} /></label>
          <label>Demand: {demand}<input type="range" min="0" max="200" step="5" value={demand} onChange={e => setDemand(Number(e.target.value))} /></label>
        </div>
        <dl className="wisdom-results" aria-live="polite"><div><dt>Delivered</dt><dd>{result.delivered}</dd></div><div><dt>Unmet demand</dt><dd>{result.unmet}</dd></div><div><dt>Reserve deficit</dt><dd>{result.reserveDeficit}</dd></div></dl>
      </>}
    </div>
  </section>;
}
