-- Explicit operator provisioning only. Dedicated private PostgreSQL schema.
BEGIN;
CREATE SCHEMA IF NOT EXISTS ecoiq_lake;
CREATE TABLE IF NOT EXISTS ecoiq_lake.source_version (
 version_id char(64) PRIMARY KEY,
 source_url text NOT NULL,
 raw_sha256 char(64) NOT NULL,
 object_key text NOT NULL,
 parser_version text NOT NULL,
 provider_updated text,
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(source_url, raw_sha256, parser_version)
);
CREATE TABLE IF NOT EXISTS ecoiq_lake.observation (
 version_id char(64) NOT NULL REFERENCES ecoiq_lake.source_version(version_id),
 source_indicator text NOT NULL,
 scope text NOT NULL,
 period text NOT NULL,
 unit text NOT NULL,
 value numeric,
 provider_status text NOT NULL CHECK(provider_status IN ('missing','provider_reported')),
 CHECK ((value IS NULL) = (provider_status = 'missing')),
 PRIMARY KEY(version_id, source_indicator, scope, period)
);
CREATE INDEX IF NOT EXISTS lake_series_period ON ecoiq_lake.observation(source_indicator, scope, period);
CREATE TABLE IF NOT EXISTS ecoiq_lake.retrieval (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 version_id char(64) NOT NULL REFERENCES ecoiq_lake.source_version(version_id),
 retrieved_at timestamptz NOT NULL DEFAULT now()
);
REVOKE ALL ON SCHEMA ecoiq_lake FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA ecoiq_lake FROM PUBLIC;
COMMIT;
