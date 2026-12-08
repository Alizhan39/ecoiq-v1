import json
from datetime import date
from unittest import TestCase
from ecoiq_os.hypothesis_discovery import (
    correlation, wdi_panel, discovery_plan, temporal_validation, holm_adjust,
)

YEARS = tuple(range(2000,2012))
A, B = "SP.POP.TOTL", "NY.GDP.MKTP.CD"


def fixture(code, values):
    return json.dumps([{"page":1,"pages":1,"total":len(values)}, [
        {"indicator":{"id":code},"countryiso3code":"KAZ","date":str(year),"value":value}
        for year,value in zip(YEARS,values)]]).encode()


class HypothesisTests(TestCase):
    def setUp(self):
        values = [100,101,103,106,110,115,121,122,124,127,131,136]
        self.sources = {A:fixture(A,values), B:fixture(B,[2*x for x in values])}
        self.args = dict(years=YEARS,discovery_end=2005)
        panel = wdi_panel(self.sources,**self.args)
        today = date.today().isoformat()
        self.review = {"reviewer":"synthetic fixture","receipt_id":"test-only",
                       "panel_sha256":panel["panel_sha256"],
                       "method":"temporal_exploratory_association","rights":"licensed",
                       "outcome":"approved_for_research","reviewed_on":today,"expires_on":today}
        self.args.update(review=self.review,authenticate_review=lambda _:True)

    def test_repeat(self):
        plan = discovery_plan(self.sources,**self.args)
        self.assertEqual(len(plan["candidates"]),1)
        report = temporal_validation(self.sources,**self.args,frozen_plan=plan,
                                     authenticate_plan=lambda _:True)
        self.assertTrue(report["results"][0]["direction_and_threshold_repeated"])
        self.assertIsNone(report["causal_effect"])
        self.assertFalse(report["statistical_significance_established"])

    def test_review_and_plan(self):
        with self.assertRaises(ValueError):
            discovery_plan(self.sources,**(self.args | {"authenticate_review":lambda _:False}))
        plan = discovery_plan(self.sources,**self.args)
        with self.assertRaises(ValueError):
            temporal_validation(self.sources,**self.args,frozen_plan=plan,
                                authenticate_plan=lambda _:False)
        with self.assertRaises(ValueError):
            temporal_validation(self.sources,**self.args,frozen_plan=plan | {"pairs_screened":2},
                                authenticate_plan=lambda _:True)

    def test_missing(self):
        sources = self.sources | {A:fixture(A,[None]+list(range(11)))}
        with self.assertRaises(ValueError):
            wdi_panel(sources,years=YEARS,discovery_end=2005)

    def test_constant_and_holm(self):
        self.assertIsNone(correlation([1]*5,list(range(5))))
        adjusted = holm_adjust([.04,.01,.03])
        for actual,expected in zip(adjusted,[.06,.03,.06]):
            self.assertAlmostEqual(actual,expected)
        with self.assertRaises(ValueError):
            holm_adjust([float("nan")])

    def test_holdout_not_used_for_selection(self):
        plan = discovery_plan(self.sources,**self.args)
        values = [200,202,206,212,220,230,240,230,222,216,212,210]
        sources = self.sources | {B:fixture(B,values)}
        panel = wdi_panel(sources,years=YEARS,discovery_end=2005)
        args = self.args | {"review":self.review | {"panel_sha256":panel["panel_sha256"]}}
        changed = discovery_plan(sources,**args)
        self.assertEqual(plan["candidates"],changed["candidates"])
        report = temporal_validation(sources,**args,frozen_plan=changed,
                                     authenticate_plan=lambda _:True)
        self.assertFalse(report["results"][0]["direction_and_threshold_repeated"])
