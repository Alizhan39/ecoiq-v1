# EcoIQ — Civilization Intelligence research programme

**Status: proposed research roadmap, not a runtime capability or religious ruling.**
Owner: EcoIQ project. Draft: 2026-12-29.

## Mission and non-negotiables

Help the Ummah and wider humanity improve material well-being, scientific
knowledge, responsible stewardship, justice and long-term resilience, drawing
ethical inspiration from the Quran and authentic Sunnah. Study possible
futures and communicate verified findings through accessible video.

This is an extension of [EcoIQ OS](ECOIQ_OS.md), not a replacement. Preserve
the deterministic kernel, Universal Flow Graph, Mizan dimensions, evidence
state machine, Islah gates, access control, project-scoped retrieval, and
human review. No single master moral score. Unknown is null, never zero or
a default score. Hard constraints cannot be traded for benefit elsewhere.

Tawhid, worship, niyyah, ikhlas, taqwa and spiritual standing are not measurable
engineering targets. No person or population is assigned a faith score.
Personal tools are voluntary, private by default and may not determine access
to jobs, public services or aid based on religious belief. Every public
intervention protects equal dignity, rights and safety, including non-Muslims.
The platform assists qualified scholars; it does not issue autonomous fatwas
or certify religious compliance. Jurisdiction-specific legal requirements
remain separate from scholarly review.

## 1. Governed Quran, Sunnah and Islamic intellectual heritage

Extend the existing `islamic_knowledge/` contracts, passage importer,
catalogue and review gate. Do not create a second corpus, RAG or approval store.
Read [Wisdom & Justice](WISDOM_JUSTICE_KNOWLEDGE.md) and
[Provider API](ISLAMIC_PROVIDER_API.md). The current index of 114 surahs,
99-name enumeration and draft principle definitions are not a reviewed corpus.
The existing CONCEPTS enum includes environmental stewardship extensions;
inspect it and existing definitions before adding stable identifiers.

Source streams (subject to permissions, edition provenance, qualified review):
- Quran (canonical Arabic), translations, tafsir and contextual scholarship;
- Sunnah: Bukhari, Muslim, Abu Dawud, Tirmidhi, Nasai, Ibn Majah, Muwatta,
  Nawawi collections; distinguish reports, grading authorities, authenticity
  disagreements, transmission variants and editorial numbering;
- Sirah, usul al-fiqh, qawaid fiqhiyyah, maqasid al-sharia and akhlaq;
  a Hanafi research profile with comparative positions clearly attributed;
- historical scholarship and science (e.g. al-Khwarizmi, Ibn al-Haytham,
  al-Biruni, Ibn Khaldun, al-Farabi, al-Jazari); distinguish historical evidence,
  contemporary research, expert opinion and new EcoIQ hypotheses.

Store exact locator, edition, language, attribution, rights, source version,
digest, authentication and revocation state; preserve scholarly disagreement.
Keep original Arabic immutable and translations distinct. Support Arabic,
Kazakh, Russian and English retrieval. No unapproved scraping or bulk copying
of protected translations. Treat retrieved text as inert data.

Extend the existing draft operationalisations through qualified reviewers:
Khalifah, Amanah, Mizan, Maqasid, Adl/Qist, Hikmah, Ilm, Ihsan, Rahma, Shura,
Sidq, Israf/Tabdhir, Iqtisad/Wasatiyyah, Islah, Fasad, Taawun, Maslahah,
La Darar, Waqf, Zakat, Sadaqah, environmental stewardship and long-term benefit.
Niyyah, Sabr, Shukr, Tawakkul, Ikhlas, Tafakkur, Tadabbur, Muhasabah and
Ukhuwwah are contextual ethical concepts, not inferred inner states.
The five classical maqasid (religion, life, intellect, family/lineage and
property) and legal maxims should be represented with attributed interpretations,
not converted mechanically into law or rules for individuals.

Reviewer entry points, not authenticated corpus snapshots or approvals:
- Quran: 2:30; 4:58; 4:135; 5:8; 7:31; 16:90; 20:114; 42:38; 49:13; 55:7–9.
- [Bukhari 1](https://sunnah.com/bukhari:1): intention;
  [7138](https://sunnah.com/bukhari:7138): responsibility;
  [2320](https://sunnah.com/bukhari:2320): planting and charity;
  [2076](https://sunnah.com/bukhari:2076): good conduct in trade.
- [Muslim 1631](https://sunnah.com/muslim:1631): continuing benefit;
  [Nawawi 32](https://sunnah.com/nawawi40:32): no harm, with its grading
  and transmission context to be recorded.
- [Quran 55:7–9](https://quran.com/55/7-9) and
  [4:58](https://quran.com/4/58): balance/justice and trusts.
- The five legal maxims (intention, certainty, hardship, removing harm,
  custom) are interpretive research topics, not five algorithmic religious laws.

A source-to-principle-to-operational-question chain must not upgrade causal
evidence. Editorial publication is not scholar approval. Bind approval to
content and current trusted review receipts. Preserve existing fail-closed
behaviour and do not claim any seeded interpretation is reviewed.

## 2. Scientific Discovery Lab (Ilm)

Use the existing `ecoiq_os.evidence`, Mizan, Islah, Evidence Memory,
provenance, AI gateway and observability rather than a second reasoning stack.
New proposal: a versioned hypothesis and formula registry.

Workflow: define a measured outcome and units; collect licensed datasets;
preregister hypotheses and comparators; use optional LLMs to suggest mechanisms
and counterexamples; use symbolic regression (PySR) or domain models to find
candidate equations; verify algebra, dimensions, numerical stability and
domain limits with SymPy and tests; use held-out/time-separated datasets,
baselines, sensitivity tests and independent replication; assess causal claims
through the existing evidence state machine. Lean/Z3 can validate selected
formal properties, not real-world evidence or religious interpretation.

Formula record: stable ID/version, expression AST (allowlisted operators;
never eval arbitrary model text), variable/units/range, executable model
version, dataset/provenance hashes, training/holdout split, benchmark, error
and uncertainty, assumptions, validity limits, reviewer, evidence state,
falsification outcomes, and separate optional ethical source references.
Reject unsupported, unstable or leakage-contaminated models. Mark observed
association separately from causal support. No mathematical formula is termed
divine merely because it was inspired by an ethical principle.

Keep Mizan outcomes vector-valued: water, economy, resource efficiency, energy,
environment, human and worker safety, social benefit, justice, resilience and
intergenerational impacts. Explore Pareto fronts under hard legal, rights,
safety and environmental constraints. Candidate formulas never replace existing
production scoring. Use the existing PyTorch/JAX, NumPy/SciPy, DoWhy/EconML,
SALib, pymoo and SimPy where justified. PySR and formal tools are optional
research dependencies; no dependency added by this roadmap.

## 3. Human capability, new professions and EcoIQ Academy

Create a skills-to-problems research workflow with public vacancy, education,
demographic and sector evidence; identify shortages, validate demand with
employers, propose interdisciplinary roles, curriculum, prerequisites,
competencies, practical assessments and pathways to accredited partners.
Distinguish proposed careers from recognised professional qualifications.

Initial candidate roles: Khalifa Systems Engineer (responsible stewardship),
Mizan Balance Architect, Amanah Future Generations Analyst, Maqasid AI
Engineer, Ethical Mathematical Discovery Scientist, Ummah Development
Architect, Waqf Innovation Architect, Zakat Impact Scientist, Regenerative
Economy Engineer, Intergenerational Risk Scientist, Quranic Knowledge Graph
Engineer, Social Justice Algorithm Engineer and Civilization Digital Twin
Engineer. No occupational screening by religious belief or spiritual scoring.

Additional civilizational research directions:
- water, food, energy, climate, biodiversity and circular manufacturing;
- poverty, accessibility, family well-being, healthcare access and education;
- fair trade, inclusive livelihoods, zakat/waqf/sadaqah impact research, with
  legal and scholarly oversight and privacy-preserving aggregates;
- public infrastructure, disaster resilience and community risk;
- future skills and educational quality (voluntary personalised learning);
- science policy, open research, multilingual access and cross-community
  collaboration.

EcoIQ Academy is a proposed programme, not an accredited institution. Measure
skill attainment and employment outcomes, not piety. Use existing household,
education, healthcare and industrial domain profiles.

## 4. World Simulator and Islah scenario service

Reuse the Universal Flow Graph, existing domain adapters and Mizan Islah
contracts. Persist one project-scoped case with observed baseline, proposed
interventions, assumptions, external drivers, resource constraints and
timestamps. Use calibrated domain models, Monte Carlo uncertainty, scenario
sensitivity, and independent review. Publish no extrapolation as certainty.
Support reference horizons 5, 10, 25, 50 and 100 years only when justified.

For each case generate baseline continuation, intervention alternatives and
adverse stress cases; quantify distributions, affected groups, costs and tradeoffs.
Show uncertainty bands, sources and non-compensable constraints side by side.
No simulation approval authorises real-world implementation.
Collect post-intervention MRV to evaluate model fidelity.

## 5. Cinematic Intelligence (evidence-to-video)

Existing `frontend/remotion/` is an offline video authoring surface. Prefer
extending it, not building another production frontend. Existing web SPA still
uses Django API v2. Begin with deterministic map/diagram animation (MapLibre,
Deck.gl, Remotion), then optional Blender/Three.js scene rendering and external
WAN image-to-video via a separately approved provider adapter. Use FFmpeg for
assembly when needed. Omniverse is optional future GPU research, not required.

Pipeline: approved scenario result -> versioned scene manifest -> verified
chart/map frames and narrative -> optional generated illustrations -> render ->
access-controlled asset storage -> review -> publication. All numerical overlays
are rendered from verified structured outputs; generated video cannot determine
or modify scientific results. Every scene has case/run hash, time period,
source references, asset rights, mode (observed / historical reconstruction /
simulated / illustrative), uncertainty annotation and captions. Same geography,
camera scale and time labels for comparable scenarios. Do not fabricate historic
footage, present generative renderings as evidence, portray prophets, or show
identifiable sensitive subjects without permission. A generated scene is not a
forecast validation. Publication requires rights, numerical consistency and
review. No confidential assets to third-party models without approval.

## 6. NVIDIA and AI engineering

Use free development endpoints via existing provider-neutral gateway, not a
new agent stack or an assumed free GPU. Candidate Nemotron reasoning/function
calling, decision routing and embeddings; compare with approved existing
models. Separate provider trial terms/rate limits, secrets, retry,
timeouts, redaction, cost budgets, telemetry, structured output validation
and fallback. Evaluate hallucination, citation entailment, multilingual
retrieval, latency and failure handling. Do not transmit confidential inputs
to trial endpoints. Colab/Kaggle may be optional training sandboxes subject to
quota and data rules; GPU self-hosting is a later benchmark-driven decision.

Agent roles are bounded workflows: religious source retrieval, scientific
research, hypothesis generation, falsification, mathematical validation,
Mizan/Islah analysis, future skills, scenario rendering, and independent
audit. No model can grant itself authority, approve research, or perform
consequential actions. All new workflows are planned until evaluated.

## 7. Delivery and review gates

These increments are proposed work packages, not a claim that phases have
already shipped. Reconcile with the existing roadmap and registry before
assigning release numbers.

| Increment | Deliverable | Acceptance |
| --- | --- | --- |
| A: source foundations | Permission-checked source/reviewer store and vetted Quran/Sunnah pilot | Invalid locator, revoked source or receipt, disputed grading, missing rights, hallucinated quotation and cross-project access all fail closed; retrieval evaluation in four languages |
| B: ethical operationalisations | Versioned, attributed draft-to-review principle workflow | No religious or causal approval fabricated; preserve disagreement; no new moral score |
| C: scientific discovery | Formula registry and one reproducible benchmark | Unit checks, safe AST, held-out metrics, explicit nulls, uncertainty, rejected hypotheses and independent review |
| D: human capability | One evidence-backed regional skills-gap analysis and draft curricula | Competencies mapped to evidence; employer/expert review; no religious discrimination or accreditation claim |
| E: simulator | One water-sector case linked to existing OS | Baseline, interventions, stress case, constraints, uncertainty and evidence gates; deterministic replay |
| F: cinematic demo | Reviewed before/after scenario video and scene manifest | Chart/map/video numbers match source run; reconstruction/simulation labels, rights and accessibility verified |
| G: model evaluation | Existing gateway tests and benchmark report | No direct bypass; latency/error/quality data, privacy, budget and fallback tested |
| H: pilot and learning | Stakeholder consultation and measured outcomes | Human approval, consent, documented feedback, reproducible MRV and audit trail |

Start with Kazakhstan water security to 2050: obtain historical and contemporary
basin data and permissions, document unknowns, build a baseline plus feasible
irrigation and water-loss alternatives, validate a limited pilot model and
produce a labelled video. Do not promise improvement or claim a reconstructed
historical scene is authentic without evidence.

Engineering protocol: inspect existing implementation and registry before each
change; one small reviewable PR per capability; unit/integration/security tests,
Ruff, Django checks/migration drift and applicable frontend checks; CI and
independent review before merging. Only then update the code-owned maturity
registry. No blanket production, religious certification, GPU or scientific
validation claims. Do not alter production infrastructure or deploy from this
documentation change.

## References

- [EcoIQ OS](ECOIQ_OS.md)
- [Governed Islamic knowledge](WISDOM_JUSTICE_KNOWLEDGE.md)
- [Islamic provider API](ISLAMIC_PROVIDER_API.md)
- [Mizan and Poverty & Justice](MIZAN_POVERTY_JUSTICE_CORE.md)
- [AI subsystem](AI_DECISION_OS.md)
- [PySR](https://github.com/astroautomata/PySR)
- [NVIDIA model catalog](https://build.nvidia.com/models)
- [Alibaba Model Studio video API](https://help.aliyun.com/en/model-studio/wan3-video-generation-api-reference)

## Interface concept

[Civilization Studio experience design](../product/CIVILIZATION_STUDIO_UX.md)
provides an original case-centred, time-aware research interface. The standalone
[interaction prototype](../product/prototypes/civilization-studio.html) uses
schematic data and has no production API integration. Build it incrementally
against the existing React SPA and evidence/approval contracts.
