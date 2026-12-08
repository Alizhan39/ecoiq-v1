# Regenerative optimization: first robust portfolio comparator
Independent of PR 441; uses merged planetary_cycles and existing kernel.
Compare up to 50 explicit alternatives, up to 10 common stress scenario
names, annual inputs for 100 years, and horizons 5/10/25/50/100.
Resource budget is water: annual supply minus ecological reserve, essential
needs and proposed use. Seven separate minimized cumulative annual flow
or deficit metrics; caller must ensure comparable real price basis, units,
definitions, no overlapping resource accounts, and valid annual quantities.
No summation of stock values: use annual depletion flows and habitat
deficit area-years, not repeated stock totals. No discounting or implied
monetary value of human dignity. Worst-case metric across declared scenarios
is not a probability, confidence interval or forecast; componentwise maxima
may come from different scenarios. All annual gates must pass through year
100 even for shorter horizon frontier; intentionally conservative.
Pareto screening of supplied portfolios only, not search over new
interventions or global optimization. No automated portfolio selection.
Source and gate declarations not independently authenticated; no actual
scientific/theological signoff. Source digests do not prove correctness.
No national thresholds inferred from scripture. No calibrated dynamics,
cross-resource interaction, industrial exchange execution, or real data
simulation. Reuse industrial_symbiosis, human_national_wealth, risk_amanah
and scientific dispatch for separately reviewed domain models.
Three synthetic tests with mocked kernel; no new dependencies or production
writes. Future work: calibrated stock-flow and uncertainty models, explicit
per-resource balances, reviewed project options and robust solver integration,
end-to-end independently reviewed experiments and durable receipts.
