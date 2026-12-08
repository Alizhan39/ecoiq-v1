# Phase 7 — National Digital Twin foundation

Initial 24-layer registry, WGS84 point validation, public GeoJSON export,
spherical distance and two-stage bounded linear resource allocation.
The first LP minimizes unmet demand, the second minimizes quantity-distance
without worsening unmet demand. Declared ecological reserves and permission
gates cannot be traded away. Results are offline experimental only.

Potential sources to evaluate before ingestion (no access or licence claims):
- Kazakhstan Bureau of National Statistics: https://stat.gov.kz/
- Kazakhstan open data portal: https://data.egov.kz/
- HydroSHEDS: https://www.hydrosheds.org/
- Copernicus: https://dataspace.copernicus.eu/
- FAO AQUASTAT: https://www.fao.org/aquastat/
- OpenStreetMap: https://www.openstreetmap.org/copyright
- GBIF: https://www.gbif.org/

Verify dataset-specific licences, attribution, dates, coordinate reference
systems, scale, quality and access controls; keep source hashes and immutable
snapshots. No real coordinates, geometry or population figures are imported.
Public export is deliberately restricted to declared observed settlement,
lake and mountain points, not infrastructure, sensitive species or resources.
Caller must authenticate provenance and public-release permission; boolean
flags are not access control. This module is not exposed through HTTP.

No polygons, river topology, raster, terrain, groundwater or flood models.
No actual network routing, pumping costs, hydrological constraints or
distributional fairness model. Distances are spherical approximations;
scenario inputs must use consistent units and period. No household locations.
No new production dependency, database migration, API, dashboard or deployment.
Six regression tests; independent scientific validation and integration
with the kernel, source store and GIS review are pending. Depends on PR 427.
