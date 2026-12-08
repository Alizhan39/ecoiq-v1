import importlib.util
import unittest
import numpy as np

from ecoiq_os import jax_lab as lab
from ecoiq_os.test_neural_lab import context


class JaxValidationTests(unittest.TestCase):
    def test_blocked_context(self):
        with self.assertRaises(ValueError):
            lab.quadratic_sensitivity(context(True),point=[1],linear=[1],curvature=[[1]])

    def test_unknown_rejected(self):
        with self.assertRaises(ValueError):
            lab.quadratic_sensitivity(context(),point=[None],linear=[1],curvature=[[1]])

    def test_nonconvex_rejected(self):
        with self.assertRaises(ValueError):
            lab.bounded_quadratic_minimum(context(),point=[1],linear=[1],curvature=[[-1]],lower=[0],upper=[2])


@unittest.skipUnless(importlib.util.find_spec("jax"),"optional JAX runtime")
class JaxNumericalTests(unittest.TestCase):
    def test_derivatives(self):
        report=lab.quadratic_sensitivity(context(),point=[2,3],linear=[1,2],curvature=[[2,1],[1,4]])
        result=report["result"]
        np.testing.assert_allclose(result["gradient"],[8,16])
        np.testing.assert_allclose(result["hessian"],[[2,1],[1,4]])
        self.assertAlmostEqual(result["objective"],36)
        self.assertFalse(report["implementation_authorized"])
        self.assertFalse(report["publication_authorized"])

    def test_batch(self):
        result=lab.batched_stock_flow(context(),initial=[[2],[3]],transition=[[[2]],[[0.5]]],steps=2)["result"]
        np.testing.assert_allclose(result["trajectories"],[[[2],[4],[8]],[[3],[1.5],[0.75]]])

    def test_box(self):
        result=lab.bounded_quadratic_minimum(context(),point=[0,0],linear=[-4,-10],curvature=[[2,0],[0,2]],lower=[0,0],upper=[3,4])["result"]
        np.testing.assert_allclose(result["solution"],[2,4],atol=1e-7)
        self.assertTrue(result["converged"])

    def test_benchmark(self):
        result=lab.benchmark_quadratic(context(),point=[2],linear=[1],curvature=[[2]],repeats=5)["result"]
        self.assertTrue(result["parity_verified"])
        self.assertGreaterEqual(result["compile_seconds"],0)
