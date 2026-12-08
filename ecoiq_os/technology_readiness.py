"""Read-only capability inventory; no installation or database mutation."""
from importlib.util import find_spec


def runtime_capabilities(connection):
    modules = {}
    for module in ("pgvector", "sentry_sdk", "opentelemetry", "geopandas", "shapely"):
        try:
            modules[module] = find_spec(module) is not None
        except (ImportError, ValueError):
            modules[module] = False
    extensions = None
    if connection.vendor == "postgresql":
        with connection.cursor() as cursor:
            cursor.execute("SELECT extname, extversion FROM pg_extension WHERE extname IN (%s, %s)",
                           ["postgis", "vector"])
            extensions = dict(cursor.fetchall())
    return {"python_modules_discoverable": modules, "database_vendor": connection.vendor,
            "installed_database_extensions": extensions,
            "production_readiness_verified": False,
            "telemetry_export_verified": False}
