# Phase 3 — JAX scientific research

Offline CPU-only experimental layer using existing Scientific Lab ResearchContext.
All public research entry points check the existing kernel and return modelled,
human-reviewed-only reports with input digest, library version and precision.
No database writes, deployment, score publication or implementation authority.

Methods:
- quadratic_sensitivity: JIT, value_and_grad and Hessian of explicit quadratic.
- batched_stock_flow: vmap, lax.scan, JIT for discrete linear stock trajectories.
- bounded_quadratic_minimum: convex quadratic, projected gradient, box constraints,
  feasibility and descent checks, residual-based convergence diagnostic.
- benchmark_quadratic: compilation separated from warm CPU execution, synchronous
  timing and analytical NumPy parity. JAX is not presumed faster.

Run in an isolated worker:
    pip install -r requirements-jax-lab.txt
    JAX_ENABLE_X64=true JAX_PLATFORMS=cpu python -m unittest ecoiq_os.test_jax_lab -v

Caller must verify source lineage, project access, units, model calibration,
physical conservation and all candidate-level Mizan constraints. Box bounds
are not arbitrary policy constraints. Sensitivities are model derivatives,
not empirically identified causal effects. No Samruk-Kazyna data is included.
No GPU/TPU deployment, dependency lock or measured production speedup.
