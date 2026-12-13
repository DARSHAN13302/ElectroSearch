# Hardware Insight Execution Model (HIEM) v1.0

Week 2 execution and prototyping work for the Virtual Electronics & Hardware Insights Internship.

## Purpose
HIEM is an educational decision-support prototype for a battery-powered consumer edge-AI device (smart doorbell/security camera). It assesses performance, system energy, reliability evidence, integration and supply feasibility. It applies hard requirement gates before a weighted trade-off score and reports evidence confidence separately.

## Evidence boundary
The three architecture profiles in `data/candidate_architectures.csv` are **synthetic illustrative inputs**. They are not real vendor SKUs, measured silicon results, certification data or product recommendations. The MLPerf Tiny reference in `data/public_benchmark_reference.json` is kept separate because its measurement conditions are not directly comparable to the scenario profiles.

## Quick start
Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_model.py
```

Sensitivity runs:
```bash
python run_model.py --weight-scenario performance_led --output outputs/performance_led.json
python run_model.py --weight-scenario battery_led --output outputs/battery_led.json
python run_model.py --weight-scenario field_reliability_led --output outputs/reliability_led.json
```

Open `web_demo/index.html` locally for the browser prototype.

## Model logic
1. Hard gates: accuracy, p95 latency, estimated battery life, thermal margin and security capability coverage.
2. Weighted score: performance, energy, reliability readiness, integration and supply feasibility.
3. Reliability: exact Poisson rate interval using SciPy and illustrative device-hour exposure.
4. Evidence classes must not be conflated: synthetic, vendor claim, public benchmark, reproduced laboratory result and independently measured result.

## Limitations
Battery runtime is a first-order estimate. It excludes battery aging, temperature-dependent capacity, self-discharge, cell cut-off, radio retries and unmodelled loads. Reliability intervals assume homogeneous exposure and a Poisson event process. No physical hardware was procured or measured for this prototype. No safety certification, formal qualification, independent benchmark replication or customer validation is claimed.

See `docs/MODEL_CARD.md` for intended use, assumptions and governance.
