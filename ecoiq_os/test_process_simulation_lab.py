import importlib.util
import unittest

from ecoiq_os.process_simulation_lab import simulate_process
from ecoiq_os.scientific_lab import ResearchContext
from ecoiq_os.kernel import EcoIQOSCase
from ecoiq_os.flow import UniversalFlowGraph
from ecoiq_os.evidence import CAUSAL_SUPPORT
from mizan.system_balance import assess_balance, BalanceDimension, MizanConstraint, IMBALANCED


def fixture(blocked=False):
    case=EcoIQOSCase("synthetic","manufacturing","process simulation",
                    UniversalFlowGraph((),()),
                    assess_balance(scope_level="company",
                        dimensions=[BalanceDimension("economic",IMBALANCED)],
                        constraints=[MizanConstraint("safety",blocked,"worker","Safety","fixture")]),
                    CAUSAL_SUPPORT)
    ctx=ResearchContext(case,("synthetic fixture",),("serial FIFO","no observed facility data"))
    stage=dict(name="station",source="fixture",capacity=1,service_min=2,
               service_mode=2,service_max=2,delay_probability=0,delay_duration=0)
    data=dict(arrival_times=[0,0,0],stages=[stage],horizon=5,
              time_unit="minutes",item_unit="jobs",replications=1)
    return ctx,data


class SimulationValidationTests(unittest.TestCase):
    def test_kernel_gate(self):
        ctx,data=fixture(True)
        with self.assertRaises(ValueError):
            simulate_process(ctx,**data)

    def test_unknown(self):
        ctx,data=fixture()
        data["stages"][0]["service_min"]=None
        with self.assertRaises(ValueError):
            simulate_process(ctx,**data)

    def test_invalid_arrivals(self):
        ctx,data=fixture()
        data["arrival_times"]=[2,0]
        with self.assertRaises(ValueError):
            simulate_process(ctx,**data)

    def test_invalid_probability(self):
        ctx,data=fixture()
        data["stages"][0]["delay_probability"]=2
        with self.assertRaises(ValueError):
            simulate_process(ctx,**data)


@unittest.skipUnless(importlib.util.find_spec("simpy"),"optional SimPy")
class SimulationNumericalTests(unittest.TestCase):
    def test_fifo_and_censoring(self):
        ctx,data=fixture()
        report=simulate_process(ctx,**data)
        self.assertFalse(report["implementation_authorized"])
        self.assertFalse(report["publication_authorized"])
        run=report["result"]["runs"][0]
        self.assertEqual(run["arrived"],3)
        self.assertEqual(run["completed"],2)
        self.assertEqual(run["unfinished"],1)
        self.assertAlmostEqual(run["mean_cycle_time_completed"],3)
        s=run["stations"][0]
        self.assertAlmostEqual(s["utilisation"],1)
        self.assertAlmostEqual(s["mean_wait_started"],2)
        self.assertAlmostEqual(s["mean_queue_length"],1.2)
        self.assertEqual(s["in_service_at_horizon"],1)

    def test_multiple_stations(self):
        ctx,data=fixture()
        data["stages"].append(dict(data["stages"][0],name="second"))
        run=simulate_process(ctx,**data)["result"]["runs"][0]
        self.assertEqual(run["completed"],1)
        self.assertEqual(run["unfinished"],2)
        self.assertEqual(sum(s["queued_at_horizon"]+s["in_service_at_horizon"]
                             for s in run["stations"]),2)

    def test_delay_and_reproducibility(self):
        ctx,data=fixture()
        data["stages"][0].update(delay_probability=1,delay_duration=2)
        data["replications"]=3
        report=simulate_process(ctx,**data)
        self.assertEqual(report,simulate_process(ctx,**data))
        run=report["result"]["runs"][0]
        self.assertEqual(run["completed"],1)
        self.assertEqual(run["stations"][0]["delay_occupied_time"],2)

    def test_no_completed_jobs(self):
        ctx,data=fixture()
        data["horizon"]=1
        run=simulate_process(ctx,**data)["result"]["runs"][0]
        self.assertIsNone(run["mean_cycle_time_completed"])
        self.assertEqual(run["unfinished"],3)
