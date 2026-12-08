import importlib.util
import unittest

from ecoiq_os.rl_twin_lab import InventorySpec, make_environment, train_inventory_policy
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def fixture(blocked=False):
    case=EcoIQOSCase("synthetic","manufacturing","inventory experiment",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                        dimensions=[BalanceDimension("economic",IMBALANCED)],
                        constraints=[MizanConstraint("safety",blocked,"worker","Safety","fixture")]),
                    CAUSAL_SUPPORT)
    ctx=ResearchContext(case,("synthetic fixture",),("uniform demand","illustrative costs"))
    spec=InventorySpec(capacity=10,initial_stock=8,max_production=5,
                       water_per_unit=2,water_budget=6,demand_low=1,demand_high=3,
                       horizon=5,holding_cost=.1,production_cost=1,shortage_cost=5,
                       source="fixture")
    return ctx,spec


class RLValidationTests(unittest.TestCase):
    def test_kernel_gate(self):
        ctx,spec=fixture(True)
        with self.assertRaises(ValueError):
            train_inventory_policy(ctx,spec=spec)

    def test_step_budget(self):
        ctx,spec=fixture()
        with self.assertRaises(ValueError):
            train_inventory_policy(ctx,spec=spec,training_steps=129)


@unittest.skipUnless(importlib.util.find_spec("gymnasium"),"optional gymnasium")
class EnvironmentTests(unittest.TestCase):
    def test_shield_and_conservation(self):
        _,spec=fixture()
        env=make_environment(spec)
        try:
            obs,_=env.reset(seed=9)
            self.assertTrue(env.observation_space.contains(obs))
            for _ in range(spec.horizon):
                before=env.stock
                obs,reward,done,truncated,info=env.step(5)
                self.assertTrue(info["produced"]<=5)
                self.assertGreaterEqual(info["water_remaining"],0)
                self.assertEqual(before+info["produced"],info["served"]+info["stock"])
                self.assertEqual(info["demand"],info["served"]+info["shortage"])
                self.assertEqual(reward,-info["cost"])
                self.assertTrue(env.observation_space.contains(obs))
            self.assertTrue(done)
            self.assertFalse(truncated)
            with self.assertRaises(RuntimeError):
                env.step(0)
        finally:
            env.close()

    def test_seeded_episode(self):
        _,spec=fixture()
        env=make_environment(spec)
        def run():
            env.reset(seed=12)
            return [env.step(2)[4] for _ in range(spec.horizon)]
        try:
            self.assertEqual(run(),run())
        finally:
            env.close()

    def test_gym_contract(self):
        from gymnasium.utils.env_checker import check_env
        _,spec=fixture()
        env=make_environment(spec)
        try:
            check_env(env,skip_render_check=True)
        finally:
            env.close()


@unittest.skipUnless(importlib.util.find_spec("stable_baselines3"),"optional SB3")
class TrainingTests(unittest.TestCase):
    def test_ppo_smoke_and_paired_evaluation(self):
        ctx,spec=fixture()
        report=train_inventory_policy(ctx,spec=spec,training_steps=128,evaluation_episodes=5)
        self.assertFalse(report["implementation_authorized"])
        self.assertFalse(report["publication_authorized"])
        r=report["result"]
        self.assertFalse(r["optimality_proven"])
        self.assertFalse(r["policy_exported"])
        self.assertEqual(r["training_steps_actual"],128)
        policies=[r[k]["runs"] for k in ("learned_policy","base_stock_baseline","no_production_baseline")]
        for episodes in zip(*policies):
            self.assertEqual(len({e["demand"] for e in episodes}),1)
            for e in episodes:
                self.assertLessEqual(e["water_used"],spec.water_budget)
                self.assertEqual(e["served"]+e["shortage"],e["demand"])
