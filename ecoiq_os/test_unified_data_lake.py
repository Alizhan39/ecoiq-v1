import unittest
from unittest.mock import MagicMock
from ecoiq_os.test_automated_ingestion import fixture, CODE
from ecoiq_os.unified_data_lake import prepare, lineage, persist, research_readiness, archive_raw


class LakeTests(unittest.TestCase):
    def test_versions(self):
        a = prepare(CODE, fixture())
        self.assertEqual(a, prepare(CODE, fixture()))
        self.assertNotEqual(a["version"], prepare(CODE, fixture(200))["version"])
        graph = lineage(a)
        self.assertEqual(len(graph["nodes"]), 2)
        self.assertEqual(graph["edges"][0]["relation"], "reported_in")

    def test_all_modules_block_unreviewed(self):
        from ecoiq_os.scientific_dispatch import MODULES
        for module in MODULES:
            self.assertFalse(research_readiness(prepare(CODE, fixture()), module)["ready"])

    def test_bad_digest(self):
        client = MagicMock()
        with self.assertRaises(ValueError):
            archive_raw(client, "private-test", prepare(CODE, fixture()), fixture(200))
        client.put_object.assert_not_called()

    def test_persist(self):
        conn = MagicMock()
        cursor = conn.cursor.return_value.__enter__.return_value
        cursor.fetchone.side_effect = [("version",), (1,)]
        result = persist(conn, prepare(CODE, fixture()))
        self.assertTrue(result["new_version"])
        self.assertFalse(result["publication_authorized"])
        self.assertEqual(cursor.execute.call_count, 4)
