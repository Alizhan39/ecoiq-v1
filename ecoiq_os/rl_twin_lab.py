"""Offline reinforcement learning in a bounded inventory twin, never live control."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from importlib.metadata import version
import hashlib
import json

import numpy as np

from ecoiq_os.scientific_lab import ResearchContext


@dataclass(frozen=True)
class InventorySpec:
    capacity: int
    initial_stock: int
    max_production: int
    water_per_unit: int
    water_budget: int
    demand_low: int
    demand_high: int
    horizon: int
    holding_cost: float
    production_cost: float
    shortage_cost: float
    source: str

    def validate(self):
        bounds = ((self.capacity,1,1000),(self.initial_stock,0,self.capacity),
                  (self.max_production,1,100),(self.water_per_unit,1,1000),
                  (self.water_budget,0,1000000),(self.demand_low,0,100),
                  (self.demand_high,self.demand_low,100),(self.horizon,2,100))
        for value,low,high in bounds:
            if type(value) is not int or not low<=value<=high:
                raise ValueError("Invalid bounded inventory parameter")
        for value in (self.holding_cost,self.production_cost,self.shortage_cost):
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not np.isfinite(value) or not 0<=value<=10000:
                raise ValueError("Invalid explicit economic cost")
        if not isinstance(self.source,str) or not self.source.strip():
            raise ValueError("Source required")


def make_environment(spec: InventorySpec):
    """A single-item inventory simulation with integer water and stock limits."""
    spec.validate()
    import gymnasium as gym
    from gymnasium import spaces

    class InventoryEnv(gym.Env):
        metadata = {"render_modes":[]}

        def __init__(self):
            super().__init__()
            self.action_space=spaces.Discrete(spec.max_production+1)
            self.observation_space=spaces.Box(low=0,high=1,shape=(3,),dtype=np.float32)
            self.finished=True

        def _obs(self):
            return np.array([self.stock/spec.capacity,
                             self.water/max(1,spec.water_budget),
                             self.day/spec.horizon],dtype=np.float32)

        def reset(self, *, seed=None, options=None):
            super().reset(seed=seed)
            self.stock=spec.initial_stock
            self.water=spec.water_budget
            self.day=0
            self.finished=False
            return self._obs(),{}

        def feasible_max(self):
            return min(spec.max_production,spec.capacity-self.stock,
                       self.water//spec.water_per_unit)

        def step(self,action):
            if self.finished:
                raise RuntimeError("Reset required")
            if not self.action_space.contains(action):
                raise ValueError("Invalid action")
            requested=int(action)
            produced=min(requested,self.feasible_max())
            before=self.stock
            water_used=produced*spec.water_per_unit
            self.water-=water_used
            available=before+produced
            demand=int(self.np_random.integers(spec.demand_low,spec.demand_high+1))
            served=min(available,demand)
            shortage=demand-served
            self.stock=available-served
            self.day+=1
            if not 0<=self.stock<=spec.capacity or self.water<0 or before+produced!=served+self.stock:
                raise RuntimeError("Hard constraint or inventory conservation failed")
            cost=(spec.production_cost*produced+spec.holding_cost*self.stock+
                  spec.shortage_cost*shortage)
            self.finished=self.day==spec.horizon
            return self._obs(),-float(cost),self.finished,False,{
                "requested":requested,"produced":produced,"shielded":requested!=produced,
                "water_used":water_used,"water_remaining":self.water,"demand":demand,
                "served":served,"shortage":shortage,"stock":self.stock,"cost":float(cost)}

    return InventoryEnv()


def train_inventory_policy(context: ResearchContext, *, spec: InventorySpec,
                           seed=42, training_steps=2048, evaluation_episodes=10):
    """PPO on a synthetic twin; paired, disjoint evaluation seeds and baselines."""
    context.validate()
    spec.validate()
    if type(seed) is not int or not 0<=seed<=2**32-10000:
        raise ValueError("Invalid seed")
    if type(training_steps) is not int or not 128<=training_steps<=16384 or training_steps%128:
        raise ValueError("Training steps must be bounded multiples of 128")
    if type(evaluation_episodes) is not int or not 5<=evaluation_episodes<=30:
        raise ValueError("Invalid evaluation episode count")
    import torch
    from stable_baselines3 import PPO

    env=make_environment(spec)
    try:
        model=PPO("MlpPolicy",env,seed=seed,device="cpu",n_steps=128,
                  batch_size=64,n_epochs=4,policy_kwargs={"net_arch":[32,32]},verbose=0)
        model.learn(total_timesteps=training_steps)
        def evaluate(policy):
            runs=[]
            for i in range(evaluation_episodes):
                test_env=make_environment(spec)
                try:
                    obs,_=test_env.reset(seed=seed+1000+i)
                    totals={"cost":0.0,"demand":0,"served":0,"shortage":0,
                            "water_used":0,"produced":0,"shielded_actions":0}
                    done=False
                    while not done:
                        action=policy(test_env,obs)
                        obs,_,done,truncated,info=test_env.step(action)
                        done=done or truncated
                        for k in ("cost","demand","served","shortage","water_used","produced"):
                            totals[k]+=info[k]
                        totals["shielded_actions"]+=int(info["shielded"])
                    totals["final_stock"]=test_env.stock
                    if totals["water_used"]>spec.water_budget:
                        raise RuntimeError("Water constraint breached")
                    runs.append(totals)
                finally:
                    test_env.close()
            summary={k:float(np.mean([r[k] for r in runs])) for k in runs[0]}
            return {"mean":summary,"runs":runs}
        learned=evaluate(lambda e,o:int(model.predict(o,deterministic=True)[0].item()))
        # Explicit heuristic: replenish toward one period of maximum demand.
        baseline=evaluate(lambda e,o:min(e.feasible_max(),max(0,spec.demand_high-e.stock)))
        no_production=evaluate(lambda e,o:0)
        inputs={"spec":asdict(spec),"seed":seed,"training_steps":training_steps,
                "evaluation_episodes":evaluation_episodes}
        digest=hashlib.sha256(json.dumps(inputs,sort_keys=True,allow_nan=False,
                                          separators=(",",":")).encode()).hexdigest()
        return context.report("sb3_ppo_inventory",{
            "status":"EXPERIMENTAL_SIMULATION_ONLY","input_sha256":digest,"inputs":inputs,
            "versions":{k:version(k) for k in ("gymnasium","stable-baselines3","torch")},
            "torch_device":"cpu","evaluation_seed_start":seed+1000,
            "training_steps_actual":int(model.num_timesteps),
            "learned_policy":learned,"base_stock_baseline":baseline,
            "no_production_baseline":no_production,
            "beats_both_cost_baselines":learned["mean"]["cost"]<min(baseline["mean"]["cost"],no_production["mean"]["cost"]),
            "optimality_proven":False,"policy_exported":False,
            "requires_candidate_mizan_review":True,
            "limitations":["Only stock and water hard limits are enforced by this twin",
                           "Economic reward is not a Mizan score",
                           "Independent uniform demand is a model assumption",
                           "No real-world policy execution or calibrated digital twin"]})
    finally:
        env.close()
