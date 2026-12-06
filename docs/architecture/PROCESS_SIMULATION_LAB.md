# Phase 6: SimPy discrete-event research

The existing ResearchContext gate is required. Serial FIFO stations model explicit
arrival schedules, parallel servers, triangular or fixed service durations and
optional per-job delay occupying a server. Intermediate buffers are infinite.
The model does not simulate machine-wide breakdowns, maintenance calendars,
routing, finite buffers, blocking, resource consumption or inventory mass balance.

Reports include job-count conservation, throughput, censored backlog, server
utilisation, time-weighted queue lengths, wait among jobs starting service,
cycle time among completed jobs and empirical simulation quantiles.
Completion exactly at the exclusive horizon is not counted.
No completed observations means null, never an invented zero mean.
Independent seeded replications are reproducible within the same runtime.
Quantiles across runs are not statistical confidence intervals.
Inputs carry sources, units, seed, model assumptions and SHA-256 digest.
Caller must verify sources and candidate-level Mizan constraints; job-count
conservation is not physical material balance. No automatic implementation.

Run on an isolated worker:
    pip install -r requirements-simpy-lab.txt
    python -m unittest ecoiq_os.test_process_simulation_lab -v

Call simulate_process(context, arrival_times=..., stages=..., horizon=...,
time_unit=..., item_unit=..., seed=42, replications=10).

Potential uses: rail loading queues, factory workstations, maintenance workshops,
food packing and dispatch. No real Samruk-Kazyna inputs are included.
No API, persistent evidence store or production deployment.
