"""Bounded, offline scientific methods. No production writes or approvals."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import networkx as nx
from scipy.optimize import linprog
from scipy.integrate import solve_ivp

from ecoiq_os.kernel import EcoIQOSCase, evaluate_case, SIMULATE_ISLAH, HUMAN_REVIEW_FOR_IMPLEMENTATION
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import ASSOCIATION_ONLY


def array(values, ndim=None):
    raw = np.asarray(values, dtype=object)
    if raw.size == 0 or raw.size > 100_000 or any(
        isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating))
        for v in raw.flat
    ):
        raise ValueError("Expected bounded, explicit numerical inputs; unknown is not zero")
    out = raw.astype(float)
    if not np.isfinite(out).all() or (ndim is not None and out.ndim != ndim):
        raise ValueError("Invalid shape or non-finite input")
    return out


@dataclass(frozen=True)
class ResearchContext:
    case: EcoIQOSCase
    evidence_refs: tuple[str, ...]
    assumptions: tuple[str, ...]

    def validate(self):
        decision = evaluate_case(self.case)
        if decision.next_stage not in (SIMULATE_ISLAH, HUMAN_REVIEW_FOR_IMPLEMENTATION) or decision.blocked_by:
            raise ValueError("Existing EcoIQ kernel does not permit policy simulation")
        if not self.evidence_refs or not self.assumptions or any(
            not isinstance(s, str) or not s.strip() for s in self.evidence_refs + self.assumptions
        ):
            raise ValueError("Explicit evidence references and assumptions required")
        return decision

    def report(self, method, result):
        decision = self.validate()
        return {"case_id": self.case.case_id, "method": method, "result": result,
                "evidence_refs": list(self.evidence_refs), "assumptions": list(self.assumptions),
                "kernel_stage": decision.next_stage, "status": "MODELLED_EXPERIMENTAL",
                "requires_human_review": True, "implementation_authorized": False,
                "publication_authorized": False}


def weighted_total(values, weights):
    x, w = array(values, 1), array(weights, 1)
    if x.shape != w.shape:
        raise ValueError("Shape mismatch")
    result = float(x @ w)
    if not np.isfinite(result):
        raise ValueError("Overflow")
    return result


def linear_allocation(cost, constraints, limits):
    """Minimise c*x subject to A*x <= b and x >= 0."""
    c, a, b = array(cost, 1), array(constraints, 2), array(limits, 1)
    if a.shape != (len(b), len(c)) or len(c) > 500:
        raise ValueError("Invalid optimisation dimensions")
    result = linprog(c, A_ub=a, b_ub=b, bounds=(0, None), method="highs",
                     options={"time_limit": 10.0})
    if not result.success:
        return {"status": "NO_VERIFIED_SOLUTION", "solver_status": int(result.status), "solution": None}
    if not np.isfinite(result.x).all() or not np.isfinite(result.fun) or np.any(a @ result.x > b + 1e-7) or np.any(result.x < -1e-7):
        raise ValueError("Solver result failed feasibility check")
    return {"status": "SOLVED", "solution": result.x.tolist(), "objective": float(result.fun)}


def industrial_allocation(cost, constraints, limits):
    """Optional Pyomo/HiGHS linear solver; no automatic installation."""
    import pyomo.environ as pyo
    c, a, b = array(cost, 1), array(constraints, 2), array(limits, 1)
    if a.shape != (len(b), len(c)) or len(c) > 500:
        raise ValueError("Invalid optimisation dimensions")
    model = pyo.ConcreteModel()
    model.x = pyo.Var(range(len(c)), domain=pyo.NonNegativeReals)
    model.objective = pyo.Objective(expr=sum(float(c[j])*model.x[j] for j in range(len(c))))
    model.constraints = pyo.ConstraintList()
    for i in range(len(b)):
        if not np.any(a[i]):
            if b[i] < 0:
                return {"status": "NO_VERIFIED_SOLUTION", "solution": None}
            continue
        model.constraints.add(sum(float(a[i,j])*model.x[j] for j in range(len(c))) <= float(b[i]))
    solver = pyo.SolverFactory("appsi_highs")
    if not solver.available(exception_flag=False):
        raise RuntimeError("Install optional HiGHS solver")
    solver.options["time_limit"] = 10
    result = solver.solve(model, load_solutions=False)
    if result.solver.termination_condition != pyo.TerminationCondition.optimal:
        return {"status": "NO_VERIFIED_SOLUTION", "solution": None}
    model.solutions.load_from(result)
    x = array([pyo.value(model.x[j]) for j in range(len(c))], 1)
    if np.any(a @ x > b + 1e-7) or np.any(x < -1e-7):
        raise ValueError("Solver result failed feasibility check")
    return {"status": "SOLVED", "solution": x.tolist(), "objective": weighted_total(x, c)}


def transport_assignment(costs):
    """Minimum-cost one-to-one assignment using OR-Tools CP-SAT; integer costs."""
    from ortools.sat.python import cp_model
    c = array(costs, 2)
    n, m = c.shape
    if n != m or n > 50 or np.any(c != np.floor(c)) or np.max(np.abs(c)) > 10**9:
        raise ValueError("Expected bounded square integer cost matrix")
    model = cp_model.CpModel()
    x = {(i,j): model.NewBoolVar(f"x_{i}_{j}") for i in range(n) for j in range(n)}
    for i in range(n):
        model.AddExactlyOne(x[i,j] for j in range(n))
    for j in range(n):
        model.AddExactlyOne(x[i,j] for i in range(n))
    model.Minimize(sum(int(c[i,j])*x[i,j] for i,j in x))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    solver.parameters.num_search_workers = 1
    status = solver.Solve(model)
    if status != cp_model.OPTIMAL:
        return {"status": "NO_VERIFIED_OPTIMUM", "assignment": None}
    return {"status": "SOLVED", "assignment": [[i,j] for i,j in x if solver.Value(x[i,j])],
            "objective": int(round(solver.ObjectiveValue()))}


def flow_network(graph: UniversalFlowGraph):
    """Preserve parallel edges, missing values, units and evidence."""
    if graph.validation_issues():
        raise ValueError("Invalid Universal Flow Graph")
    g = nx.MultiDiGraph()
    for node in graph.nodes:
        g.add_node(node.id, name=node.name, node_type=node.node_type)
    for edge in graph.edges:
        g.add_edge(edge.source, edge.target, key=edge.id, value=edge.value, unit=edge.unit,
                   resource_type=edge.resource_type, period=edge.period, evidence_refs=edge.evidence_refs)
    return g


def monte_carlo(means, covariance, weights, *, seed: int, samples=10000):
    """Explicit multivariate normal assumptions; not a forecast."""
    mu, cov, w = array(means, 1), array(covariance, 2), array(weights, 1)
    if len(mu) > 100 or cov.shape != (len(mu), len(mu)) or w.shape != mu.shape or not 1 <= samples <= 50000 or samples*len(mu)>2_000_000:
        raise ValueError("Invalid simulation size")
    if not np.allclose(cov, cov.T) or np.min(np.linalg.eigvalsh(cov)) < -1e-10:
        raise ValueError("Covariance must be positive semidefinite")
    draws = np.random.default_rng(seed).multivariate_normal(mu, cov, size=samples, check_valid="raise") @ w
    if not np.isfinite(draws).all():
        raise ValueError("Non-finite simulation")
    return {"seed": seed, "samples": samples, "mean": float(draws.mean()),
            "quantiles": np.quantile(draws, [.05,.5,.95]).tolist()}


def stock_flow(initial, rates, horizon, steps=100):
    """Linear stock-flow system dx/dt = rates @ x; consistent time units required."""
    x, a = array(initial, 1), array(rates, 2)
    horizon = float(array([horizon], 1)[0])
    if a.shape != (len(x),len(x)) or len(x)>50 or not 0<horizon<=100 or not 2<=steps<=1000 or np.max(np.abs(a))*horizon>100:
        raise ValueError("Invalid bounded stock-flow model")
    result = solve_ivp(lambda t,y: a @ y, (0,horizon), x, t_eval=np.linspace(0,horizon,steps))
    if not result.success or not np.isfinite(result.y).all():
        raise ValueError("Integration failed")
    return {"time": result.t.tolist(), "stocks": result.y.T.tolist()}


def adjusted_association(treatment, outcome, controls):
    """OLS adjustment; identification and falsification are NOT established."""
    t, y, z = array(treatment,1), array(outcome,1), array(controls,2)
    if len(t)!=len(y) or len(t)!=len(z):
        raise ValueError("Observation mismatch")
    design = np.column_stack((np.ones(len(t)),t,z))
    if len(t)<=design.shape[1] or np.linalg.matrix_rank(design)!=design.shape[1]:
        raise ValueError("Insufficient observations or rank")
    beta = np.linalg.lstsq(design,y,rcond=None)[0]
    if not np.isfinite(beta).all():
        raise ValueError("Non-finite regression")
    return {"coefficient":float(beta[1]), "evidence_status":ASSOCIATION_ONLY,
            "causal_effect":None, "observations":len(t)}


def pareto_front(objectives):
    """Exact nondominated indices, all objectives minimised; no hidden weighting."""
    x = array(objectives,2)
    if len(x)>2000:
        raise ValueError("Too many candidates")
    return [i for i,row in enumerate(x) if not np.any(np.all(x<=row,axis=1)&np.any(x<row,axis=1))]


def tabular_q_learning(transitions, rewards, *, seed: int, episodes=500, horizon=50):
    """Offline finite MDP experiment, no actions against real systems."""
    p,r = array(transitions,3),array(rewards,2)
    n,a,k=p.shape
    if n!=k or r.shape!=(n,a) or n>100 or a>50 or not 1<=episodes<=5000 or not 1<=horizon<=100:
        raise ValueError("Invalid bounded MDP")
    if np.any(p<0) or not np.allclose(p.sum(axis=2),1):
        raise ValueError("Transition probabilities must sum to one")
    rng=np.random.default_rng(seed)
    q=np.zeros((n,a))
    for _ in range(episodes):
        s=0
        for _ in range(horizon):
            action=int(rng.integers(a)) if rng.random()<.1 else int(np.argmax(q[s]))
            nxt=int(rng.choice(n,p=p[s,action]))
            q[s,action]+=.1*(r[s,action]+.95*np.max(q[nxt])-q[s,action])
            s=nxt
    if not np.isfinite(q).all():
        raise ValueError("Non-finite policy")
    return {"q_values":q.tolist(),"policy":np.argmax(q,axis=1).tolist(),"seed":seed,
            "status":"EXPERIMENTAL_SIMULATION_ONLY","implementation_authorized":False}


def run_research(context: ResearchContext, method: str, inputs: dict):
    """Trusted internal entry point; never expose arbitrary inputs as an HTTP API."""
    context.validate()
    methods = {
        "numpy": weighted_total, "scipy": linear_allocation,
        "pyomo": industrial_allocation, "ortools": transport_assignment,
        "monte_carlo": monte_carlo, "system_dynamics": stock_flow,
        "adjusted_association": adjusted_association, "pareto": pareto_front,
        "q_learning": tabular_q_learning,
    }
    if method == "networkx":
        if inputs:
            raise ValueError("Network uses the case graph only")
        graph = flow_network(context.case.flow_graph)
        result = {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(),
                  "graph": context.case.flow_graph.to_dict()}
    elif method in methods:
        result = methods[method](**inputs)
    else:
        raise ValueError("Unknown scientific method")
    return context.report(method, result)
