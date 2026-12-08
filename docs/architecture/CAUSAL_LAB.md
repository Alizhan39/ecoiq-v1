# Phase 4: DoWhy / EconML causal research

Experimental offline independent-row binary-treatment analysis.
A restricted DAG declares all supplied controls to be pre-treatment direct
common causes of treatment and outcome. The graph is a hypothesis, not proof.
DoWhy identifies a backdoor estimand and fits linear regression. EconML
LinearDML cross-fits nuisance models and provides a model-based ATE interval.
A cross-fitted logistic propensity diagnostic screens extreme non-overlap.
Permutation placebo quantiles are exploratory diagnostics, not valid
observational hypothesis-test p-values. Agreement between estimators does not
rule out shared bias. No automatic causal discovery, status promotion,
public score, implementation approval or database writes.

Unlike policy simulation, causal research can begin at UNTESTED. The existing
case kernel is evaluated; invalid flow graphs are rejected. The returned
evidence status is UNTESTED regardless of effect size or statistical significance.
Existing human review and Mizan restrictions remain authoritative.

Caller must independently verify provenance, independent sampling, temporal
ordering, treatment definition, units, exchangeability, consistency,
positivity, no interference and no post-treatment adjustment. Panel data,
clustered inference, causal heterogeneity, sensitivity to unmeasured confounding,
negative controls and independent replication require additional implementation.
The interval assumes the fitted design and does not account for unknown bias.

Run in a separate Python 3.11 environment:
    pip install -r requirements-causal-lab.txt
    python -m unittest ecoiq_os.test_causal_lab -v

Use estimate_effect(context, treatment=..., outcome=..., controls=...,
control_names=..., edges=..., outcome_unit=..., population=..., period=...).

Example research hypothesis: does a maintenance intervention reduce downtime
after adjustment for pre-intervention equipment age and workload? Real
Samruk-Kazyna data and verified observation-level lineage are not included.
No production deployment or claims of actual savings.
