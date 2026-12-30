# EcoIQ Civilization Studio — experience design

Status: proposed interface and standalone interaction prototype, not a deployed
feature. Open [prototype](prototypes/civilization-studio.html) locally in a
browser; it has no server, model calls, data requests or dependencies.
The prototype demonstrates interaction only; geographic globe, scientific
computation, datasets, review and video remain planned.

## Design thesis

A decision environment rather than a collection of dashboards: one selected
case, one spatial or systems scene, one time selector, one evidence trail.
The same question is explored through lenses; switching lenses retains case,
scenario and time. Users can follow the chain from a measurable observation
through a hypothesis and intervention to a possible consequence, then back
to the exact evidence and approval. The interface is an original EcoIQ concept,
not a clone of a proprietary dashboard.

## Core surfaces

| Surface | Signature interaction |
| --- | --- |
| Living Earth / System Atlas | Select a country, basin, facility or process; progressively reveal the underlying resource flows and stakeholders. Switch geography to an accessible graph or table. |
| Quran & Sunnah / Hikmah Lens | Select an ethical question and inspect attributed source, translation, scholarly position, disagreement and current review. Never show a piety score or claim a numeric result is divine. |
| Mizan Flow Lens | Follow material, water, energy, labour and value through a directed graph; inspect units, losses, hard constraints and affected groups. |
| Formula Lab | Inspect hypothesis, equation, variable units, training/holdout evidence, counterexamples, errors and versioned approval; never label an equation a discovery before validation. |
| Islah Decision Studio | Branch baseline, intervention and stress cases; compare paired outcomes, constraints, assumptions and uncertainty at the same horizon. |
| Amanah Time Lens | Scrub observed years and possible 5/10/25/50/100-year outcomes; label data gaps and scenarios, never interpolate an unobserved historical point as fact. |
| Future Professions | Explore a skills graph from documented societal problems to proposed professions, competencies and curricula; rank by evidence of demand, not religious identity. |
| Scenario Cinema | Align archival/reconstructed, current and simulated scenes; inspect run/source IDs and uncertainty; export only review-eligible films. |
| Shura Review | Inspect stakeholder perspectives, disagreement, alternatives and reviewer state; permission-checked approval remains server owned. |

## Screen composition

- Header: case identity, evidence state and selection.
- Left rail: research lenses; use descriptive labels rather than invented
  decorative indicators. Collapse into an accessible selector on mobile.
- Center: immersive spatial/system canvas. Use a real, licensed map/terrain
  layer for geography only when actual coordinates and evidence exist.
  Non-geographic diagrams must be clearly schematic.
- Right: contextual inspector with source trail, method, unknowns,
  uncertainty, unit, and review state. Selecting an element opens its evidence,
  never an unsupported confidence number.
- Bottom: shared temporal controls and paired scenario comparison; compare
  baseline and intervention at same scope, time and units. An optional split
  screen keeps visual camera and scale aligned.
- Cinema storyboard: observed archival footage / reconstruction / measured
  baseline / simulated future separately marked; no fake progress indicator
  or disabled action presented as working.

Visual style: deep neutral ocean/slate base, restrained mint accents for
selection, amber for unresolved evidence, distinct danger semantics;
high-contrast typography, generous whitespace, subtle purposeful motion.
Use realistic licensed visuals for source-backed geographic scenes; avoid
unnecessary ornament. No UI resembling another proprietary product.

## Implementation against existing frontend

Reuse `frontend/web/src/app`, `components`, `design-system`, the existing
API client, useApi state union, React Router and TypeScript guards. Do not
replace the existing home, SPA, routes, evidence contracts or auth.
The inspected package manifest includes React, React Router, model-viewer
and xyflow; inspect the current implementation and reuse dependencies rather
than assume other libraries are already present. Geographic MapLibre/Deck.gl
or a WebGL renderer are candidate adapters only, loaded on demand if justified.
Preserve a 2D/table fallback, reduced-motion support, keyboard navigation,
screen reader status, RTL Arabic layout, and responsive mobile/desktop.

Proposed route and API contract names require router/endpoint inspection before
implementation. One case selection state, one server-owned run/scenario state,
one evidence-selection state. No client-side scientific scoring, external
fetch outside approved client, browser secrets, or exposing withheld data.
Use existing permission and publication checks, same-origin session and CSRF
contracts. Unknown values render as unknown, not zero. Never issue AI prompts
from unauthorised or private data. Use Remotion offline video and reviewed
scene manifest from the [research roadmap](../architecture/CIVILIZATION_INTELLIGENCE_ROADMAP.md).

## Acceptance and phased rollout

1. Review the standalone prototype with users; test lens switching, selected
   node, scenario/time controls, responsive layout and missing evidence.
2. Build a route behind an explicit experimental boundary; add API contracts
   only after the OS case persistence and access gates exist.
3. Implement evidence-backed atlas for one water case with text/table fallback.
4. Add formula/skills and scenario views using verified server-generated data.
5. Wire storyboard to reviewed video manifest and export workflow.
6. Validate keyboard, contrast, screen readers, reduced motion, RTL, 375px
   mobile and 1440px desktop; test slow/loading/error/empty states and access
   isolation. Browser integration, visual screenshots and regression checks
   required before production.
7. Measure bundle impact, interaction latency and accessibility; lazy-load
   heavy rendering, release GPU resources, and retain a no-WebGL fallback.
8. Run typecheck, lint, unit tests, Playwright and build; commit matching
   `static/spa/` artifact only when production SPA source changes, per
   [frontend deployment](FRONTEND_DEPLOYMENT.md). No runtime deployment from
   this prototype PR.

The standalone prototype is English and schematic by design; multilingual
content, real geography and backend integration are separate work.
