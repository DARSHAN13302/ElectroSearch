# HIEM Model Card

**Name:** Hardware Insight Execution Model (HIEM)  
**Version:** 1.0.0  
**Intended use:** educational concept screening for battery-powered consumer edge devices.  
**Not intended use:** product safety certification, formal reliability prediction, vendor procurement, regulatory compliance or silicon benchmarking.

## Inputs
Exact architecture context; workload quality and latency; compute-level inference energy; whole-board event energy; standby/peak power; memory; thermal conditions; battery capacity and usable fraction; event rate; security-capability checklist; field exposure and failures; ordinal design ratings.

## Outputs
First-order battery life; hard-gate statuses; weighted design-fit score; observed failures per million device-hours and 95% Poisson confidence interval; machine-readable analysis.

## Key assumptions
- Scenario input values are internally coherent but synthetic.
- Event rate is stationary for the calculation window.
- `event_energy_j` includes the selected product-level event boundary; it is not the same metric as compute-only `energy_inference_mj`.
- Reliability exposure is homogeneous and failures follow a Poisson process for the illustrative calculation.
- Weighted ratings are reviewer-entered judgements, not trained or statistically calibrated predictions.
- Security capability count is a checklist coverage field, not certification.

## Limitations and failure modes
Battery autonomy is sensitive to radio retries, camera active duration, ambient temperature, cell age and signal quality. Reliability intervals do not account for heterogeneous populations, repairable/recurrent events, censoring, competing risks or non-constant hazard. Weighted scoring can hide preference choices and is sensitive to criteria weights. Missing evidence must be `NOT_ASSESSED`, not silently imputed.

## Governance
Store raw measurements and derived values separately. Preserve source URL/date/version/locator, exact SKU/board/firmware, instrument and calibration, scripts/commit, operator, environment, power boundary, test deviations and data hashes. Review every important score and every evidence conflict.
