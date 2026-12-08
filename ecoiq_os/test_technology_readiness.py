from unittest import TestCase
from unittest.mock import MagicMock
from ecoiq_os.technology_readiness import runtime_capabilities


class TechnologyReadinessTests(TestCase):
    def test_sqlite_no_query(self):
        connection = MagicMock(vendor="sqlite")
        result = runtime_capabilities(connection)
        connection.cursor.assert_not_called()
        self.assertIsNone(result["installed_database_extensions"])
        self.assertFalse(result["production_readiness_verified"])

    def test_postgresql_read_only(self):
        connection = MagicMock(vendor="postgresql")
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [("vector", "0.8.0")]
        result = runtime_capabilities(connection)
        self.assertEqual(result["installed_database_extensions"], {"vector":"0.8.0"})
        self.assertTrue(cursor.execute.call_args.args[0].startswith("SELECT"))
