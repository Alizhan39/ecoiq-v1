"""Bounded offline discrete-event process simulation using SimPy."""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import version

import numpy as np

from ecoiq_os.scientific_lab import ResearchContext, array


def simulate_process(context: ResearchContext, *, arrival_times, stages, horizon,
                     time_unit, item_unit, seed=42, replications=10):
    """Serial FIFO stations with parallel servers and optional per-job rework delay.

    Infinite intermediate buffers, no machine calendars or preemption.
    A delay occupies the server; it is not a simulated machine-wide failure.
    All supplied arrivals occur in [0,horizon). Unfinished jobs are censored.
    """
    context.validate()
    arrivals=array(arrival_times,1)
    horizon=float(array([horizon],1)[0])
    if not 0<horizon<=1e9 or len(arrivals)>2000 or np.any(arrivals<0) or np.any(arrivals>=horizon) or np.any(np.diff(arrivals)<0):
        raise ValueError("Invalid ordered arrivals or horizon")
    if any(not isinstance(v,str) or not v.strip() for v in (time_unit,item_unit)):
        raise ValueError("Explicit time and item units required")
    if type(seed) is not int or not 0<=seed<2**32 or type(replications) is not int or not 1<=replications<=50:
        raise ValueError("Invalid reproducibility settings")
    if not 1<=len(stages)<=12 or len(arrivals)*len(stages)*replications>300000:
        raise ValueError("Simulation exceeds event budget")
    configs=[]
    for s in stages:
        if any(not isinstance(s.get(k),str) or not s[k].strip() for k in ("name","source")):
            raise ValueError("Station name and source required")
        capacity=s["capacity"]
        if type(capacity) is not int or not 1<=capacity<=64:
            raise ValueError("Invalid capacity")
        low,mode,high,p,delay=array([s["service_min"],s["service_mode"],s["service_max"],
                                     s["delay_probability"],s["delay_duration"]],1)
        if not 0<low<=mode<=high<=1e9 or not 0<=p<=1 or not 0<=delay<=1e9:
            raise ValueError("Invalid service or delay model")
        configs.append(dict(name=s["name"],source=s["source"],capacity=capacity,
                            service_min=float(low),service_mode=float(mode),service_max=float(high),
                            delay_probability=float(p),delay_duration=float(delay)))
    if len({s["name"] for s in configs})!=len(configs):
        raise ValueError("Duplicate station name")
    import simpy

    def once(child):
        rng=np.random.default_rng(child)
        env=simpy.Environment()
        resources=[simpy.Resource(env,capacity=s["capacity"]) for s in configs]
        waiting=[{} for _ in configs]
        active=[{} for _ in configs]
        completed_wait=[[] for _ in configs]
        busy=[0.0 for _ in configs]
        delay_busy=[0.0 for _ in configs]
        finished_stage=[0 for _ in configs]
        done=[]
        arrived=0
        def job(i,at):
            nonlocal arrived
            yield env.timeout(float(at))
            arrived+=1
            for j,(s,res) in enumerate(zip(configs,resources)):
                waiting[j][i]=env.now
                with res.request() as req:
                    yield req
                    queued=waiting[j].pop(i)
                    completed_wait[j].append(env.now-queued)
                    start=env.now
                    service=s["service_min"] if s["service_min"]==s["service_max"] else float(rng.triangular(s["service_min"],s["service_mode"],s["service_max"]))
                    delay=s["delay_duration"] if rng.random()<s["delay_probability"] else 0.0
                    active[j][i]=(start,service,delay)
                    yield env.timeout(service+delay)
                    active[j].pop(i)
                    busy[j]+=service+delay
                    delay_busy[j]+=delay
                    finished_stage[j]+=1
            done.append(env.now-float(at))
        for i,at in enumerate(arrivals):
            env.process(job(i,at))
        env.run(until=horizon)
        station=[]
        for j,s in enumerate(configs):
            for start,service,delay in active[j].values():
                elapsed=horizon-start
                busy[j]+=elapsed
                delay_busy[j]+=min(delay,max(0.0,elapsed-service))
            queue_area=sum(completed_wait[j])+sum(horizon-at for at in waiting[j].values())
            utilisation=busy[j]/(horizon*s["capacity"])
            if not 0<=utilisation<=1+1e-10:
                raise ValueError("Invalid resource accounting")
            station.append({"name":s["name"],"completed":finished_stage[j],
                "queued_at_horizon":len(waiting[j]),"in_service_at_horizon":len(active[j]),
                "mean_wait_started":float(np.mean(completed_wait[j])) if completed_wait[j] else None,
                "mean_queue_length":queue_area/horizon,"utilisation":min(1.0,utilisation),
                "occupied_time":busy[j],"delay_occupied_time":delay_busy[j]})
        unfinished=sum(len(v) for v in waiting)+sum(len(v) for v in active)
        if arrived!=len(arrivals) or arrived!=len(done)+unfinished:
            raise ValueError("Flow conservation failed")
        return {"arrived":arrived,"completed":len(done),"unfinished":unfinished,
                "throughput":len(done)/horizon,
                "mean_cycle_time_completed":float(np.mean(done)) if done else None,
                "p95_cycle_time_completed":float(np.quantile(done,.95)) if done else None,
                "stations":station}
    runs=[once(child) for child in np.random.SeedSequence(seed).spawn(replications)]
    inputs={"arrivals":arrivals.tolist(),"stages":configs,"horizon":horizon,
            "time_unit":time_unit,"item_unit":item_unit,"seed":seed,"replications":replications}
    digest=hashlib.sha256(json.dumps(inputs,sort_keys=True,allow_nan=False,separators=(",",":")).encode()).hexdigest()
    completed=[r["completed"] for r in runs]
    return context.report("simpy_serial_process",{
        "input_sha256":digest,"simpy_version":version("simpy"),"inputs":inputs,
        "runs":runs,"completed_mean":float(np.mean(completed)),
        "completed_quantiles":np.quantile(completed,[.05,.5,.95]).tolist(),
        "quantiles_are_simulation_not_confidence_intervals":True,
        "limitations":["Serial FIFO with infinite buffers","No machine-wide failures or repair calendars",
                       "Cycle-time summaries exclude unfinished jobs","No real-world calibration"],
        "requires_candidate_mizan_review":True})
