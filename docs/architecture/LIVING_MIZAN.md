# Living Mizan — contextual intelligence and justice restoration

## Product direction

Make every EcoIQ decision experience answer: what is happening in real life,
which measurable effects are involved, which Quranic ethical questions may be
relevant, who is affected, what is entrusted to whom, and which corrective
options could be tested? The Quran supplies ethical orientation, not numerical
thresholds or formula validation. Mathematical calculations describe conditional
outcomes; they do not determine divine judgment, guilt, or human worth.

## First integration: staff-only research preview

`ecoiq_os/living_mizan.py` composes the existing 12 governance domains, their
KPI crosswalk, 20 candidate formulas, and draft principle gates. All 20 formula
candidates have independent synthetic numerical examples. These are not one
coherent organisation baseline, actual cases, official benchmarks or forecasts.
This catalogue covers the 20 foundation registry candidates, not every formula
in EcoIQ (e.g. Formula Designer has six additional situation templates).

GET `/api/v2/living-mizan/` (active staff only) lists the existing domains and
formula metadata. POST on the same URL accepts JSON with CSRF protection.
An explicit domain selection is required. Optional bounded English/Russian
keyword suggestions help navigation but never determine applicability. Free
text is not echoed, stored or sent to a model. No source approval or score is
written. The endpoint is deliberately not in public navigation.

Example (synthetic, not a real business):

```json
{"domain_code":"04","demo":true,"situation":"worker salary"}
```

Use a reported baseline and hypothetical comparison instead of the demo:

```json
{
  "domain_code":"04",
  "period":"2026-01",
  "observations":{
    "living_wage_coverage":{
      "baseline":{"eligible_workers_at_or_above_local_benchmark":60,"assessed_workers":100},
      "alternative":{"eligible_workers_at_or_above_local_benchmark":90,"assessed_workers":100},
      "source_ref":"reported:payroll-review",
      "alternative_ref":"scenario:proposed-pay-policy"
    }
  }
}
```

Use decimal strings or integers and null for unknown. Reported observations
require an explicit reporting period. Formula-specific inputs,
units and bounds are canonical; source identifiers are user-reported, not
trusted measurements or durable evidence receipts. Unprovided formulas remain
unknown. Every result retains formula version, expression, substituted inputs,
unit, baseline, alternative, change direction, delta (percentage points for
percentage ratios), limitations and an intervention question. No uncertainty
interval is inferred from two values. A change in a ratio is not causal proof
or evidence of fairness. No automatic Islah implementation is permitted.

Quran locators are existing domain research hints, not automatically approved
interpretations. The API retrieves matching text only through
`KnowledgePassage.published()` and rechecks the source digest, returning original
source attribution, version, language and rights. Absent sources remain absent;
no generated Arabic or translation is substituted. Editorially reviewed text
does not prove relevance, authorize a fatwa or pass `assess_definition`.
Changing numeric inputs never changes the domain's verse references. All
commentary is framed as investigator questions, with Maqasid and Amanah outcome
gaps explicit. No public claim, religious verdict or implementation is allowed.

## Platform migration plan (not implemented by the preview)

1. **Inventory and evidence:** inventory the other formula engines, their
   canonical owners, existing tests, units and validation status. Register
   adapters rather than duplicate formulas. Integrate authorised MeasurementClaim
   observations, ReviewEvent, immutable evidence snapshots and project access.
   Compare real, traceable datasets with labelled hypotheses; support independent
   validation and explicit missingness.
2. **Context:** extend topic coverage to households, housing, healthcare,
   consumer trade, poverty, accessibility and public services. Review contextual
   applicability on a case-specific basis, with qualified scholars, diverse
   interpretive positions, affected parties and domain reviewers. Load licensed
   Arabic, translations and tafsir with versioned provenance. Support EN/RU/KK
   from reviewed sources, never fabricated translations. Distinguish verse
   text, tafsir, modern ethical reasoning, and mathematical evidence.
3. **Consequences:** connect evidence-backed dimensions to mizan.system_balance,
   separate Maqasid outcomes and Amanah duties to existing OS contracts. Reuse
   causal, sensitivity and multi-objective labs for testable Islah alternatives.
   Report group-specific distributions, rights constraints, costs, benefits,
   long-term scenarios and uncertainty. No compensating serious harm with a
   higher score elsewhere or making ungrounded causal declarations.
4. **Product UI:** add an accessible, existing-design-system Living Mizan
   dashboard: natural-language situation, explicit topic confirmation, formula
   cards with live inputs and conditional results, context/source drawer,
   before/after comparisons, evidence and review badges, and intervention
   options. Add an explicit preference for contextual religious material; never
   impose a religious score. Use current API, session and project boundaries.
5. **Platform rollout:** integrate the shared contract into company, country,
   project, digital twin, personal decision and AI agent flows incrementally.
   Each adapter needs access, provenance, review, CI and browser verification;
   public score eligibility and existing kernel gates remain authoritative.
   No changes to financial/public policy or automatic interventions before
   authorised human review and actual outcome monitoring.

## Tests and limits

Run `python -m unittest ecoiq_os.test_living_mizan -v` for pure Python coverage.
Run `DEBUG=True python manage.py test ecoiq_os.test_living_mizan api.tests_v2_living_mizan --noinput`
with the full Django dependencies for access, source publication and API tests.
This preview requires no migrations, new packages, external API keys or LLMs.
It does not replace the existing Mizan engine, assess justice in a real
population, execute interventions, publish religious interpretation or claim
that a formula is a Quranic law.

## Follow-up: staff situation studio and research video plan

The existing `/video-studio/` staff page now contains a formula comparison and
Quranic research context form, synthetic and user-reported input modes, and
JSON export for a 30-second offline research video. A WAN 3.0 cloud adapter
(operator-confirmed billable request only), WAN 2.2 GPU command and Remotion
composition are described in [Living Mizan video](LIVING_MIZAN_VIDEO.md).
This is still a restricted research preview; browser, render and full Django
verification are pending, not a complete platform migration.
