# Phase 7: SALib global sensitivity research

The existing ResearchContext gate is mandatory. Analyze explicit affine or
quadratic numerical responses using independent uniform inputs and stated
source-backed parameter ranges. No arbitrary model callbacks are accepted.

Sobol reports first-order S1 and total-effect ST indices with bootstrap
confidence half-widths. Second-order pairwise indices are disabled. ST includes
interactions, while S1 measures the main effect. Morris reports signed mu,
absolute mu_star, sigma and bootstrap mu_star_conf. Morris sigma may indicate
nonlinearity or interaction; it does not identify their individual causes.
Sampling error can produce negative Sobol estimates; do not clip to zero.
Constant responses have undefined indices (null). Model output quantiles
describe sampled scenarios, not confidence intervals or real-world forecasts.

Install in isolated Python 3.11:
    pip install -r requirements-sensitivity-lab.txt
    python -m unittest ecoiq_os.test_sensitivity_lab -v

Call analyze_sensitivity(context, parameters=..., linear=..., quadratic=...,
offset=..., output_unit=..., model_source=..., method="sobol", samples=512, seed=42).

Each parameter requires name, lower, upper, unit and source. Coefficients and
units must be verified by caller. Independent uniform ranges are explicit
assumptions and do not establish real-world distributions. Correlated inputs,
arbitrary nonlinear models, SimPy integration and causal identification are
outside this implementation. No evidence promotion, automatic selection,
implementation authority, production API or actual Samruk-Kazyna data.
