# Phase 5: multi-objective Mizan research

NSGA-II explores an approximate Pareto front of affine objectives with explicit
variable bounds and affine hard constraints. Both minimisation and maximisation
are supported. Existing Mizan constraint keys and source strings must appear in
the supplied model; this is not independent verification of their semantics.
The existing kernel must permit simulation before computation. Results are
rechecked for feasibility in original units and nondominance among returned
candidates. No automatic choice, weighted moral score, publication or implementation.

Example use: compare production, water consumption, emissions and employment.
Define each in its own units with explicit coefficients, offset, direction,
Mizan dimension and source; specify non-negotiable limits separately. The model
does not invent coefficients or assume every social outcome is measurable.

Install and test in an isolated Python 3.11 worker:
    pip install -r requirements-pareto-lab.txt
    python -m unittest ecoiq_os.test_pareto_mizan_lab -v

Call optimize_mizan(context, variable_names=..., lower=..., upper=...,
objectives=..., constraints=..., population=80, generations=100, seed=42).

Caller must verify coefficient units, sources, constraints, scope, project
permissions and actual candidate-level Mizan assessments independently.
Matching names and sources is not proof of correct thresholds. NSGA-II is
stochastic and does not certify global optimality or prove infeasibility.
No real Samruk-Kazyna data, API, persistent audit or production deployment.
