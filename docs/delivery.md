# Forecast and delivery workstream

Use [contracts](contracts.md) and [release criteria](metrics.md). Backend paths under src/xc/, matching tests/test_ID.py. UI tasks own web/ subpaths and colocated tests. Integrator coordinates dependency and workflow changes.

### R1

forecast/gfs.py. Retrieve one archived GFS run with explicit issue and valid times. Record source coverage, release latency, levels and licensing in docs/gfs.md. Test that a later run cannot replace a missing earlier run. Preserve a tiny synthetic fixture. No analysis fallback.

### R2

forecast/ifs.py. Repeat for ECMWF IFS and document in docs/ifs.md. Verify shared units, missing variables and horizon alignment against R1. Keep native model identifiers. Never assume historical coverage extends to 2016.

### R3

forecast/replay.py. Replay one day at one horizon using only model inputs available by the decision cutoff. Compare common variables against HRRR for bias. Refit or calibrate with archived forecasts on earlier folds. Test rejection of future runs and analysis leakage. Extend by configuration to morning-of, previous evening and 3/5/7 days. Evaluate HRRR and RRFS short-range separately where archives permit.

### U1

web/fixtures/. Create synthetic valid, sparse and unavailable JSON examples. Match the public contract, mark examples as mock, include empty analogs and missing onset. Validate JSON and probability ordering. No UI or data fetching.

### U2

web/ except fixtures. Build a mobile-first static React/TypeScript view from U1. Show route km and intervals, percentiles, exceedances, launch bins with support, window and both analog lists. Distinguish missing estimates from zero. Verify a narrow viewport, keyboard access and stale state. No live endpoint.

### V2

verification/scorecard.py. Summarize rolling-season results by issue horizon, model, route and metric. Compare top-ten day overlap, quantile loss, coverage and probability reliability to baselines. Include missingness and independent event counts. Test that a failed gate suppresses only the affected metric. Document gates before final holdout evaluation.

### P1

publish/export.py. Serialize one forecast to the U1 contract with provenance, validation status and freshness. Verify that unavailable values remain null and private fields cannot escape. Run the UI fixture checks against exported JSON.

### P2

Integrator owns .github/workflows/publish.yml and docs/operations.md. Test a manual dry run, limited permissions, cache reuse, last-good snapshot retention and rollback before enabling incremental updates. Document costs and Pages setup. Deploy only validated or explicitly experimental outputs. Verify public page and stale-data warning. No raw archives in Pages.
