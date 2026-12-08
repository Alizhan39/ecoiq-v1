import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import './living-earth.css';
import { useEarthMotion } from './useEarthMotion';

type GlobeCountry = { slug: string; name: string; published: boolean };
const THEMES = ['Energy', 'Water', 'Industry', 'Capital', 'Environment', 'Human outcomes'];

export function LivingEarth() {
  const [countries, setCountries] = useState<GlobeCountry[] | null>(null);
  const [paused, setPaused] = useState(false);
  const [smooth, setSmooth] = useState(false);
  const root = useRef<HTMLElement>(null);
  useEarthMotion(root, paused, smooth);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/globe/layers/', { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error('Globe unavailable');
        return response.json();
      })
      .then((data: { countries?: unknown }) => {
        if (!Array.isArray(data.countries)) return;
        setCountries(data.countries.filter((c): c is GlobeCountry =>
          !!c && typeof c.slug === 'string' && typeof c.name === 'string' &&
          typeof c.published === 'boolean').slice(0, 12));
      })
      .catch(() => { /* Keep the static experience usable without the API. */ });
    return () => controller.abort();
  }, []);

  return (
    <section ref={root} className="living-earth" aria-labelledby="earth-title" data-paused={paused}>
      <div className="living-earth__stars" aria-hidden="true" />
      <div className="living-earth__planet" aria-hidden="true">
        <svg viewBox="0 0 600 600" focusable="false">
          <defs>
            <radialGradient id="earth-ocean" cx="36%" cy="30%" r="75%">
              <stop stopColor="#326f93" />
              <stop offset=".55" stopColor="#102f52" />
              <stop offset="1" stopColor="#030a19" />
            </radialGradient>
            <radialGradient id="earth-shade" cx="30%" cy="22%" r="85%">
              <stop stopColor="#000" stopOpacity="0" />
              <stop offset=".55" stopColor="#000" stopOpacity=".08" />
              <stop offset="1" stopColor="#000" stopOpacity=".78" />
            </radialGradient>
            <clipPath id="earth-disc"><circle cx="300" cy="300" r="234" /></clipPath>
          </defs>
          <circle cx="300" cy="300" r="238" fill="none" stroke="#68d9ff" strokeWidth="3" opacity=".7" />
          <circle cx="300" cy="300" r="234" fill="url(#earth-ocean)" />
          <g clipPath="url(#earth-disc)" className="living-earth__surface">
            <g fill="#59958c" stroke="#96c6b5" strokeWidth="1.2" opacity=".75">
              <path d="M91 150 L150 113 221 126 245 154 219 186 188 198 170 242 144 250 123 211 98 194 Z" />
              <path d="M175 249 L218 263 252 309 230 372 207 406 189 465 165 424 159 352 142 306 Z" />
              <path d="M285 142 L327 115 384 126 415 103 477 135 530 172 513 218 474 232 441 272 412 247 386 212 353 221 331 191 296 183 Z" />
              <path d="M291 209 L346 212 377 254 353 315 324 365 296 334 278 274 263 244 Z" />
              <path d="M428 348 L472 335 506 365 490 400 446 406 419 379 Z" />
            </g>
            <g fill="none" stroke="#9edfff" strokeWidth=".75" opacity=".22">
              <ellipse cx="300" cy="300" rx="104" ry="234" />
              <ellipse cx="300" cy="300" rx="184" ry="234" />
              <ellipse cx="300" cy="300" rx="234" ry="105" />
              <ellipse cx="300" cy="300" rx="234" ry="176" />
              <path d="M66 300H534 M300 66V534" />
            </g>
          </g>
          <circle cx="300" cy="300" r="234" fill="url(#earth-shade)" />
          <ellipse cx="300" cy="300" rx="286" ry="98" fill="none" stroke="#71e5d0" strokeDasharray="3 14" opacity=".36" transform="rotate(-27 300 300)" />
        </svg>
      </div>
      <div className="living-earth__copy">
        <p className="living-earth__eyebrow">Global decision intelligence</p>
        <h1 id="earth-title">One planet.<br />Better decisions.</h1>
        <p>Make better decisions with evidence you can inspect. Understand organisations, investments and projects through science, evidence and balance.</p>
        <p>Today the platform does the part below: evidence-backed assessments. The planetary research studio is a preview, not a live national decision engine.</p>
        <Link className="living-earth__cta" to="/intelligence">Explore Intelligence <span aria-hidden="true">↗</span></Link>
      </div>
      <div className="living-earth__bottom">
        <ul aria-label="Research themes">{THEMES.map(theme => <li key={theme}>{theme}</li>)}</ul>
        {countries && countries.length > 0 && <div className="living-earth__markets">
          <p>Featured markets</p>
          <ul>{countries.map(country => <li key={country.slug}>{country.published ?
            <a href={'/countries/' + encodeURIComponent(country.slug) + '/'}>{country.name}</a> : country.name}</li>)}</ul>
        </div>}
        <button type="button" className="living-earth__motion" aria-pressed={paused} onClick={() => setPaused(value => !value)}>{paused ? 'Resume motion' : 'Pause motion'}</button>
        <button type="button" className="living-earth__motion" aria-pressed={smooth} onClick={() => setSmooth(value => !value)}>{smooth ? 'Disable smooth scrolling' : 'Enable smooth scrolling'}</button>
        <p className="living-earth__caption">Illustrative Earth motif — not an asset map.</p>
      </div>
    </section>
  );
}
