# Universal Research Engine — first offline adapter
Depends on PR 439 and 437. Reuses existing scientific_dispatch and Study,
not a parallel scientific engine. Raw WDI bytes parsed and pinned by digest;
explicit sorted years and single unit, no imputation. Review must bind the
dataset hash, code digest, method, rights and validity window. Trusted
operator must supply a real review authentication function; no implementation
of identity, revocation or receipt persistence is provided. Test callbacks
are synthetic, not production approvals. No public HTTP API.
First executable adapter: equal-weight historical mean via existing NumPy
weighted_total, cross-checked with math.fsum. Historical range is descriptive,
not an uncertainty/confidence interval. No causal or forecast claim. Plan
hash pins data, inputs, case ID, study metadata and review hash; does not
authenticate case content, runtime environment or code digest. No durable
experiment storage or automatic repeat guarantee across runtimes.
All ten module interfaces inventoried. Remaining nine need actual compatible
data and module-specific scientific review. Existing SALib handles explicit
scenario distributions; existing risk_amanah.compare_alternatives and
pareto_mizan_lab retain hard constraints and human approval. Do not infer
uncertainty distributions, engineering limits or religious rulings from WDI
historical ranges. No automatic execution or implementation.
Four synthetic contract tests (dispatcher mocked), no live data execution,
no independent scientific or scholarly validation. No new dependencies,
server, migration or production deployment.
