"""CPU-only differentiable research scenarios; no publication or implementation."""
from __future__ import annotations

import hashlib
import json
from time import perf_counter

import numpy as np
from ecoiq_os.scientific_lab import ResearchContext, array


def _runtime():
    import jax
    import jax.numpy as jnp
    if not jax.config.read("jax_enable_x64"):
        raise RuntimeError("Start isolated worker with JAX_ENABLE_X64=true")
    return jax, jnp


def _finite(value):
    out = np.asarray(value, dtype=np.float64)
    if not np.isfinite(out).all():
        raise ValueError("Non-finite numerical result")
    return out


def _report(context, method, result, inputs, jax):
    digest = hashlib.sha256(json.dumps(inputs, sort_keys=True, allow_nan=False,
                                      separators=(",", ":")).encode()).hexdigest()
    return context.report(method, {**result, "input_sha256": digest,
                                  "jax_version": jax.__version__, "device": "cpu",
                                  "precision": "float64"})


def quadratic_sensitivity(context: ResearchContext, *, point, linear, curvature):
    """f(x)=c*x+0.5*x^T Q*x; symmetric Q, explicit consistent units."""
    context.validate()
    x, c, q = array(point, 1), array(linear, 1), array(curvature, 2)
    n = len(x)
    if n > 64 or c.shape != x.shape or q.shape != (n,n) or not np.allclose(q,q.T,rtol=1e-12,atol=1e-12):
        raise ValueError("Invalid quadratic dimensions or asymmetric curvature")
    jax, jnp = _runtime()
    with jax.default_device(jax.devices("cpu")[0]):
        xj, cj, qj = map(jnp.asarray, (x,c,q))
        def objective(z):
            return cj @ z + 0.5 * z @ qj @ z
        value, grad = jax.jit(jax.value_and_grad(objective))(xj)
        hessian = jax.jit(jax.hessian(objective))(xj)
        result = {"objective": float(_finite(value)), "gradient": _finite(grad).tolist(),
                  "hessian": _finite(hessian).tolist()}
    return _report(context,"jax_quadratic_sensitivity",result,
                   {"point":x.tolist(),"linear":c.tolist(),"curvature":q.tolist()},jax)


def batched_stock_flow(context: ResearchContext, *, initial, transition, steps):
    """Discrete scenario trajectories x[t+1]=A*x[t]; vmap + scan + jit.

    A is a nonnegative transition matrix per scenario. No inferred physical
    conservation: caller must establish units and validate stock-flow accounting.
    """
    context.validate()
    x, a = array(initial, 2), array(transition, 3)
    batch,n = x.shape
    if batch>128 or n>32 or a.shape!=(batch,n,n) or type(steps) is not int or not 1<=steps<=250:
        raise ValueError("Invalid bounded scenario dimensions")
    if np.any(x<0) or np.any(a<0) or batch*n*(steps+1)>500_000:
        raise ValueError("Expected nonnegative bounded stock scenarios")
    jax,jnp = _runtime()
    with jax.default_device(jax.devices("cpu")[0]):
        def trajectory(start, matrix):
            def advance(state, _):
                nxt = matrix @ state
                return nxt, nxt
            _, history = jax.lax.scan(advance,start,None,length=steps)
            return jnp.concatenate((start[None,:],history),axis=0)
        simulate = jax.jit(jax.vmap(trajectory))
        history = _finite(simulate(jnp.asarray(x),jnp.asarray(a)))
    return _report(context,"jax_batched_stock_flow",
                   {"trajectories":history.tolist(),"steps":steps,"scenarios":batch},
                   {"initial":x.tolist(),"transition":a.tolist(),"steps":steps},jax)


def bounded_quadratic_minimum(context: ResearchContext, *, point, linear, curvature,
                              lower, upper, iterations=300, tolerance=1e-7):
    """Projected gradient for convex quadratic with explicit box bounds.

    Does not implement arbitrary Mizan constraints: results are candidates only.
    """
    context.validate()
    x,c,q,lo,hi = array(point,1),array(linear,1),array(curvature,2),array(lower,1),array(upper,1)
    n=len(x)
    if n>64 or c.shape!=x.shape or lo.shape!=x.shape or hi.shape!=x.shape or q.shape!=(n,n):
        raise ValueError("Invalid dimensions")
    if np.any(lo>hi) or np.any(x<lo) or np.any(x>hi) or not np.allclose(q,q.T,rtol=1e-12,atol=1e-12):
        raise ValueError("Invalid bounds or curvature")
    if type(iterations) is not int or not 1<=iterations<=2000 or isinstance(tolerance,bool) or not 1e-12<=tolerance<=1e-3:
        raise ValueError("Invalid iteration settings")
    eigenvalues=np.linalg.eigvalsh(q)
    if eigenvalues[0]<0:
        raise ValueError("Convex curvature required")
    step=1/max(float(eigenvalues[-1]),1.0)
    jax,jnp=_runtime()
    with jax.default_device(jax.devices("cpu")[0]):
        xj,cj,qj,lj,hj=map(jnp.asarray,(x,c,q,lo,hi))
        def objective(z):
            return cj @ z + 0.5*z @ qj @ z
        grad=jax.grad(objective)
        def update(_,z):
            return jnp.clip(z-step*grad(z),lj,hj)
        solve=jax.jit(lambda z:jax.lax.fori_loop(0,iterations,update,z))
        candidate=solve(xj)
        residual=float(_finite(jnp.max(jnp.abs(candidate-update(0,candidate)))/step))
        solution=_finite(candidate)
        value=float(_finite(objective(candidate)))
        initial_value=float(_finite(objective(xj)))
    if np.any(solution<lo) or np.any(solution>hi) or value>initial_value+1e-8*max(1,abs(initial_value)):
        raise ValueError("Candidate failed feasibility or descent check")
    return _report(context,"jax_box_optimization",
                   {"solution":solution.tolist(),"objective":value,"initial_objective":initial_value,
                    "projected_gradient_residual":residual,"converged":residual<=tolerance,
                    "iterations":iterations,"candidate_only":True},
                   {"point":x.tolist(),"linear":c.tolist(),"curvature":q.tolist(),
                    "lower":lo.tolist(),"upper":hi.tolist(),"iterations":iterations,"tolerance":tolerance},jax)


def benchmark_quadratic(context: ResearchContext, *, point, linear, curvature, repeats=20):
    """Separate compilation from warm execution; verify analytical NumPy parity."""
    context.validate()
    x,c,q=array(point,1),array(linear,1),array(curvature,2)
    if len(x)>64 or c.shape!=x.shape or q.shape!=(len(x),len(x)) or type(repeats) is not int or not 5<=repeats<=100:
        raise ValueError("Invalid benchmark")
    if not np.allclose(q,q.T,rtol=1e-12,atol=1e-12):
        raise ValueError("Symmetric curvature required")
    jax,jnp=_runtime()
    with jax.default_device(jax.devices("cpu")[0]):
        xj,cj,qj=map(jnp.asarray,(x,c,q))
        def objective(z,cost,matrix):
            return cost @ z + 0.5*z @ matrix @ z
        fn=jax.jit(jax.value_and_grad(objective))
        start=perf_counter()
        compiled=fn.lower(xj,cj,qj).compile()
        compile_s=perf_counter()-start
        def run():
            v,g=compiled(xj,cj,qj)
            v.block_until_ready()
            g.block_until_ready()
            return v,g
        v,g=run()
        expected_v=float(c@x+0.5*x@q@x)
        expected_g=c+q@x
        if not np.allclose(_finite(v),_finite(expected_v),rtol=1e-9,atol=1e-9) or not np.allclose(_finite(g),_finite(expected_g),rtol=1e-9,atol=1e-9):
            raise ValueError("Numerical parity failed")
        jt,nt=[],[]
        for _ in range(repeats):
            start=perf_counter()
            run()
            jt.append(perf_counter()-start)
            start=perf_counter()
            _=float(c@x+0.5*x@q@x),c+q@x
            nt.append(perf_counter()-start)
    return _report(context,"jax_cpu_benchmark",
                   {"compile_seconds":compile_s,"jax_warm_median_seconds":float(np.median(jt)),
                    "numpy_median_seconds":float(np.median(nt)),"repeats":repeats,
                    "parity_verified":True,"timing_scope":"device-resident CPU, no transfer"},
                   {"point":x.tolist(),"linear":c.tolist(),"curvature":q.tolist(),"repeats":repeats},jax)
