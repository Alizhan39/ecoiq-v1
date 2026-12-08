"""Trusted offline WDI archive adapter; no public API or research approval."""
from hashlib import sha256
from ecoiq_os.automated_ingestion import parse, endpoint, MAX_BYTES
from ecoiq_os.research_contract import digest

PARSER_VERSION = "wdi-v1"


def prepare(code, raw):
    parsed = parse(code, raw)
    checksum = sha256(raw).hexdigest()
    source = endpoint(code)
    version = digest({"source": source, "raw_sha256": checksum, "parser": PARSER_VERSION})
    rows = sorted(parsed["observations"], key=lambda row: row["period"])
    return {"version": version, "raw_sha256": checksum, "source": source,
            "object_key": "research-public/wdi/" + code + "/" + checksum + ".json",
            "parser_version": PARSER_VERSION, "rows": rows,
            "provider_last_updated": parsed["provider_last_updated"],
            "rights_review": "pending", "publication_authorized": False}


def archive_raw(client, bucket, snapshot, raw):
    if len(raw) > MAX_BYTES or sha256(raw).hexdigest() != snapshot["raw_sha256"]:
        raise ValueError("Raw digest mismatch")
    key = snapshot["object_key"]
    from botocore.exceptions import ClientError
    try:
        client.put_object(Bucket=bucket, Key=key, Body=raw,
                          ContentType="application/json", IfNoneMatch="*")
    except ClientError as exc:
        if exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 412:
            raise
    body = client.get_object(Bucket=bucket, Key=key)["Body"]
    try:
        saved = body.read(MAX_BYTES + 1)
    finally:
        body.close()
    if saved != raw:
        raise ValueError("Archive readback mismatch")


def persist(connection, snapshot):
    """Caller supplies dedicated PostgreSQL connection with schema provisioned.
    Atomic DB transaction; object archive must already have succeeded.
    """
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """INSERT INTO ecoiq_lake.source_version
                (version_id, source_url, raw_sha256, object_key, parser_version, provider_updated)
                VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT (version_id) DO NOTHING
                RETURNING version_id""",
                (snapshot["version"], snapshot["source"], snapshot["raw_sha256"],
                 snapshot["object_key"], snapshot["parser_version"], snapshot["provider_last_updated"]))
            created = cursor.fetchone() is not None
            for row in snapshot["rows"]:
                cursor.execute(
                    """INSERT INTO ecoiq_lake.observation
                    (version_id, source_indicator, scope, period, unit, value, provider_status)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (version_id, source_indicator, scope, period) DO NOTHING""",
                    (snapshot["version"], row["source_indicator"], row["country"],
                     row["period"], row["unit"], row["value"], row["status"]))
            cursor.execute("SELECT count(*) FROM ecoiq_lake.observation WHERE version_id=%s",
                           (snapshot["version"],))
            if cursor.fetchone()[0] != len(snapshot["rows"]):
                raise ValueError("Incomplete observation version")
            cursor.execute("INSERT INTO ecoiq_lake.retrieval (version_id) VALUES (%s)",
                           (snapshot["version"],))
    return {"version": snapshot["version"], "new_version": created,
            "publication_authorized": False}


def collect(connection, client, bucket, code, raw):
    snapshot = prepare(code, raw)
    archive_raw(client, bucket, snapshot, raw)
    return persist(connection, snapshot)


def lineage(snapshot):
    """Provenance edges only; no inferred causal or theological relationships."""
    source = "source:" + snapshot["version"]
    nodes = [{"id": source, "kind": "source_version", "sha256": snapshot["raw_sha256"]}]
    edges = []
    for row in snapshot["rows"]:
        node = "observation:" + digest({"version": snapshot["version"], "row": row})
        nodes.append({"id": node, "kind": "provider_observation", "row": row})
        edges.append({"from": node, "to": source, "relation": "reported_in"})
    return {"nodes": nodes, "edges": edges, "publication_authorized": False}


def research_readiness(snapshot, module):
    from ecoiq_os.scientific_dispatch import MODULES
    if module not in MODULES:
        raise ValueError("Unknown scientific module")
    return {"module": module, "source_version": snapshot["version"],
            "ready": False, "blockers": ["RIGHTS_REVIEW", "INDEPENDENT_REVIEW",
                                        "MODULE_SPECIFIC_INPUT_MAPPING"],
            "execution_authorized": False}
