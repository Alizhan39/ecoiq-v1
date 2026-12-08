# National twin calibration — first demographic backtest
Uses exact WDI SP.POP.TOTL raw bytes and existing series_manifest.
Explicit consecutive training and later holdout years; constant geometric
growth estimated from training endpoints, recursive holdout against
persistence baseline, MAE and RMSE in people. No tuning on holdout within
the function; operator can still reuse holdout, no preregistration enforced.
Provider-reported data not independently authenticated. No confidence
interval, demographic cohort model or long-range forecast. A better
baseline score does not authorize projection or policy. No live API
fetch or real national calibration performed here. Four synthetic tests.
Eight water management basin identifiers based on government inspectorate
order https://www.gov.kz/org/kroivr-water/documents/details/744463 and
https://www.frontiersin.org/journals/water/articles/10.3389/frwa.2025.1601671/full
No geometries or basin observations imported.
KEGOC annual electricity balance, BNS regional accounts and Samruk fund
website are source pointers, not imported observations. Need exact period,
unit, version, source digest, rights, review and spatial crosswalk.
Do not treat generation as delivered supply, electricity access as
consumption, national GDP as regional industrial output, or national
withdrawals as basin stock. Next: reviewed basin hydrology, monthly
electricity balance, sectoral intensities, regional demographic and GRP
series, audited asset reports; join on compatible geography and time.
No automatic application of fitted parameter to civilization twin.
No new infrastructure, dependency, migration or deployment.
