# Formula discovery v0 — first executable research increment

This is an offline experimental capability, not a production scientific
discovery system or an Islamic ruling. It is a small step toward the
[Civilization Intelligence roadmap](CIVILIZATION_INTELLIGENCE_ROADMAP.md)
and its [Studio interface](../product/CIVILIZATION_STUDIO_UX.md).

## Implemented

`ecoiq_os/formula_discovery.py` fits constant, proportional and affine
candidate families to one variable using earlier annual observations only.
The choice is based exclusively on training error; a fixed tie tolerance
prefers simpler models. Later observations evaluate the selected candidate
and constant baseline. Results capture dataset identity/digest, declared
units, periods, coefficients, training range, out-of-range holdout flag
and errors. Invalid or missing measurements stop execution; zero is valid.
Unknown is never silently imputed. Source references are required but
not independently authenticated by this module.

The only executable expression is a fixed affine calculation; there is no
arbitrary model-generated code or expression evaluation. No extra dependencies,
GPU, LLM, database, API, production scoring, registry or deployment changes.
This is a bounded one-feature fitting experiment, not general symbolic
regression, full dimensional analysis or a persistent formula registry.

The result is always `UNTESTED` under the existing evidence-state contract
and requires review; it cannot authorise intervention. A good holdout
error is not causal support. Ethical principles can guide the research
question, but source approval is independent and must use the existing
`islamic_knowledge` trusted review boundary.

## Reproduce

```bash
python -m unittest ecoiq_os.test_formula_discovery -v
```

```python
from ecoiq_os.formula_discovery import Observation, discover

rows = tuple(
    Observation(2000 + i, float(i), float(3 + 2 * i), f"synthetic:{i}")
    for i in range(8)
)
result = discover(
    rows, dataset_id="water-demo", dataset_kind="synthetic",
    input_unit="m3", output_unit="m3", holdout_start=2005,
)
print(result.selected.expression, result.holdout_rmse,
      result.baseline_holdout_rmse, result.evidence_status)
```

Synthetic example: y = 3 + 2x; holdout RMSE 0; baseline holdout
RMSE approximately 8.165; status UNTESTED. The holdout extrapolates
outside the training input range. This is an intentionally constructed
benchmark, not an observed Kazakhstan water relationship. Zero error on
this benchmark is not evidence of real-world accuracy.

## Next steps — one governed water-security pilot

1. Obtain authoritative annual basin-level observations and source rights;
   document measurement definitions, missing data, unit conversions and
   coverage. Do not use annual aggregated data to make individual decisions.
2. In parallel, obtain rights-cleared Quran/Sunnah source snapshots, scholar
   review and a trusted permission-checked receipt adapter; start with
   Mizan, Amanah, Israf and no-harm operational questions. The existing
   review gate remains the only authority, and no source text is added here.
3. Register the target and predictor, preregister the train/holdout boundary
   and baseline, test a realistic model against held-out data; report
   extrapolation, uncertainty and alternative hypotheses. Extend this fitting
   experiment to bounded symbolic regression, dimensional proof and
   reproducibility only after the baseline is understood.
4. Link validated research records to an OS case, flow graph, Mizan and Islah.
   Subject scenarios to the existing causal, safety and human review gates.
5. Implement a read-only, permission-checked API v2 research view and
   Civilization Studio's Formula Lab, evidence view, scenario and timeline
   after case persistence. Build the React SPA using its existing pipeline.
6. Render a reviewed, source-labelled storyboard using Remotion. External
   WAN video generation is optional and may not change the scenario's values.
7. Use evaluated Nemotron through the existing gateway for hypothesis
   suggestions and narration only; introduce no autonomous authority.

Before claiming beta or production readiness, add independent real-data
evaluation, cross-basin or temporal replication, model uncertainty, source and
review persistence, scoped access, security checks and full repository CI.
