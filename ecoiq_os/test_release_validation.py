from datetime import date,timedelta
from dataclasses import replace
import unittest
from ecoiq_os.release_validation import REQUIRED,ReleaseEvidence,release_report


class ReleaseTests(unittest.TestCase):
    def test_missing(self):
        report=release_report("a"*40,[])
        self.assertEqual(len(report["checks"]),15)
        self.assertFalse(report["production_ready"])

    def test_declared_not_authenticated(self):
        today=date.today()
        rows=[ReleaseEvidence(k,"a"*40,"b"*64,"fixture",today,today,True) for k in REQUIRED]
        report=release_report("a"*40,rows)
        self.assertTrue(report["all_declared_checks_pass"])
        self.assertFalse(report["deployment_authorized"])
        self.assertFalse(report["production_ready"])
        for change,status in (({"commit_sha":"c"*40},"WRONG_COMMIT"),
                              ({"passed":False},"FAILED"),
                              ({"reviewed_on":today-timedelta(days=2),"expires_on":today-timedelta(days=1)},"STALE_OR_FUTURE")):
            result=release_report("a"*40,[replace(rows[0],**change)]+rows[1:])
            self.assertEqual(result["checks"][REQUIRED[0]],status)
            self.assertFalse(result["all_declared_checks_pass"])

    def test_duplicate(self):
        today=date.today()
        row=ReleaseEvidence(REQUIRED[0],"a"*40,"b"*64,"fixture",today,today,True)
        with self.assertRaises(ValueError):
            release_report("a"*40,[row,row])
