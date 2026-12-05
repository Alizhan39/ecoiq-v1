# Scientific optimisation lab (experimental)

This offline library extends the existing EcoIQ OS, not a parallel decision kernel.
No production route, database write, company score, public report or implementation approval is added.
NumPy, SciPy, NetworkX, Monte Carlo, linear system dynamics, adjusted association,
Pareto filtering, tabular Q-learning and optional Pyomo/HiGHS and OR-Tools are implemented.
The OR-Tools example solves assignment, not full vehicle routing. OLS is not proof of causation.
The Pareto function filters supplied candidates; it does not generate an exhaustive frontier.

## Run

    pip install -r requirements-scientific.txt
    python -m unittest ecoiq_os.test_scientific_lab

## Integration

Use existing EcoIQOSCase and ResearchContext. Call run_research(context, method, inputs)
to enforce the kernel gate before computing and to return a labelled research report. Numerical functions
are low-level research utilities, not permission boundaries. Do not expose them as
untrusted HTTP endpoints. The kernel rejects insufficient evidence, hard Mizan
breaches and unresolved conflicts. ResearchContext records references and assumptions;
it does not verify the references or persist provenance. The caller must verify
project access, source lineage, units and periods before constructing the context.
Results remain experimental and require human review.

For Samruk-Kazyna use public sourced inputs only, distinguish consolidated and
subsidiary amounts, and document resource constraints explicitly in the solver
matrix. Re-evaluate Mizan for each candidate before considering an implementation
proposal. Do not infer a missing number or report modelled savings as realised.

Optional solver dependencies are intentionally outside the Render runtime.
Dedicated worker isolation, resource limits, locked dependencies, source-backed
case assembly, persistent audit records and measured evaluation are required
before exposing any API. No automatic execution or production deployment.
