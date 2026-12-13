"""Hardware Insight Execution Model (HIEM) v1.0.

Educational decision-support model. It is not a certified benchmark harness,
product qualification tool, or substitute for physical laboratory testing.
"""
from __future__ import annotations
from typing import Any
from scipy.stats import chi2

WEIGHTS = {
    "performance": 25,
    "energy": 25,
    "reliability_readiness": 20,
    "integration": 15,
    "supply_feasibility": 15,
}

REQUIRED_METRICS = [
    "accuracy_pct", "latency_p95_ms", "energy_inference_mj", "standby_power_w",
    "event_energy_j", "memory_gb", "thermal_margin_c", "battery_wh",
    "events_per_day", "field_device_hours", "field_failures",
]


def validate_weights(weights: dict[str, float]) -> None:
    if set(weights) != set(WEIGHTS):
        raise ValueError(f"Weights must contain exactly: {sorted(WEIGHTS)}")
    if any(v < 0 for v in weights.values()):
        raise ValueError("Weights cannot be negative")
    if abs(sum(weights.values()) - 100.0) > 1e-9:
        raise ValueError("Weights must sum to 100")


def system_energy(standby_power_w: float, event_energy_j: float,
                  events_per_day: float, battery_wh: float,
                  usable_fraction: float = 0.80) -> dict[str, float]:
    """Calculate a first-order battery model at a stated system boundary.

    Pavg = Pstandby + Eevent * events/day / 86,400 s/day
    Runtime = usable battery energy / Pavg
    This assumes a stationary event rate and excludes unmodelled ageing,
    self-discharge, temperature effects and battery voltage cut-off effects.
    """
    values = [standby_power_w, event_energy_j, events_per_day, battery_wh, usable_fraction]
    if any(v < 0 for v in values) or usable_fraction > 1:
        raise ValueError("Inputs must be non-negative; usable_fraction must be <= 1")
    p_dynamic = event_energy_j * events_per_day / 86400.0
    p_average = standby_power_w + p_dynamic
    usable_wh = battery_wh * usable_fraction
    if p_average <= 0:
        runtime_days = float("inf")
    else:
        runtime_days = usable_wh / p_average / 24.0
    return {
        "dynamic_average_power_w": p_dynamic,
        "average_system_power_w": p_average,
        "usable_battery_wh": usable_wh,
        "estimated_runtime_days": runtime_days,
    }


def chi_square_quantile(p: float, df: int) -> float:
    """Exact chi-square quantile using SciPy's validated distribution routine."""
    return float(chi2.ppf(p, df))


def poisson_rate_interval(failures: int, device_hours: float,
                          confidence: float = 0.95) -> dict[str, float]:
    """Exact Poisson rate CI per million device-hours for the example table.

    Exposure is assumed homogeneous and events independent. Real fleet datasets
    need censoring, repair/recurrent-event and population analysis.
    """
    if failures < 0 or device_hours <= 0:
        raise ValueError("failures must be >= 0 and device_hours > 0")
    if confidence != 0.95:
        raise ValueError("This prototype currently supports 95% confidence only")
    alpha = 1 - confidence
    if failures == 0:
        lower_h = 0.0
    else:
        lower_h = 0.5 * chi_square_quantile(alpha / 2, 2 * failures) / device_hours
    upper_h = 0.5 * chi_square_quantile(1 - alpha / 2, 2 * (failures + 1)) / device_hours
    rate_h = failures / device_hours
    scale = 1_000_000
    return {
        "observed_failures": failures,
        "device_hours": device_hours,
        "observed_rate_per_million_device_hours": rate_h * scale,
        "ci95_lower_per_million_device_hours": lower_h * scale,
        "ci95_upper_per_million_device_hours": upper_h * scale,
    }


def hard_gates(candidate: dict[str, Any], requirements: dict[str, float]) -> dict[str, Any]:
    checks = {
        "accuracy": (candidate.get("accuracy_pct"), requirements["min_accuracy_pct"], ">="),
        "latency_p95": (candidate.get("latency_p95_ms"), requirements["max_latency_p95_ms"], "<="),
        "battery_life": (candidate.get("estimated_runtime_days"), requirements["min_battery_days"], ">="),
        "thermal_margin": (candidate.get("thermal_margin_c"), requirements["min_thermal_margin_c"], ">="),
        "security_capability_coverage": (candidate.get("security_capabilities_present"),
                                         requirements["required_security_capabilities"], ">="),
    }
    result = {}
    for key, (observed, target, op) in checks.items():
        if observed is None:
            result[key] = {"status": "NOT_ASSESSED", "observed": None, "target": target, "operator": op}
        else:
            passed = observed >= target if op == ">=" else observed <= target
            result[key] = {"status": "PASS" if passed else "FAIL", "observed": observed,
                           "target": target, "operator": op}
    statuses = [v["status"] for v in result.values()]
    overall = "FAIL" if "FAIL" in statuses else ("NOT_ASSESSED" if "NOT_ASSESSED" in statuses else "PASS")
    return {"checks": result, "overall": overall}


def weighted_score(ratings: dict[str, float], weights: dict[str, float] | None = None) -> float:
    weights = weights or WEIGHTS
    validate_weights(weights)
    if set(ratings) != set(weights):
        raise ValueError("Ratings must match weight criteria")
    if any(not 1 <= v <= 5 for v in ratings.values()):
        raise ValueError("Ratings must be between 1 and 5")
    return sum((ratings[k] / 5.0) * weights[k] for k in weights)


def score_candidate(row: dict[str, Any], requirements: dict[str, float],
                    weights: dict[str, float] | None = None) -> dict[str, Any]:
    energy = system_energy(
        float(row["standby_power_w"]), float(row["event_energy_j"]),
        float(row["events_per_day"]), float(row["battery_wh"]),
        float(row["usable_battery_fraction"]),
    )
    enriched = dict(row)
    enriched.update(energy)
    gates = hard_gates(enriched, requirements)
    ratings = {k: float(row[f"rating_{k}"]) for k in WEIGHTS}
    score = weighted_score(ratings, weights)
    reliability = poisson_rate_interval(int(row["field_failures"]), float(row["field_device_hours"]))
    completeness = sum(row.get(k) not in (None, "") for k in REQUIRED_METRICS) / len(REQUIRED_METRICS) * 100
    return {
        "architecture_id": row["architecture_id"],
        "architecture_name": row["architecture_name"],
        "data_class": row.get("data_class", "SYNTHETIC_SCENARIO"),
        "ratings_1_to_5": ratings,
        "weighted_design_fit_score_0_to_100": round(score, 1),
        "evidence_completeness_pct": round(completeness, 1),
        "evidence_confidence": "LOW - scenario data; no product evidence",
        "energy_model": energy,
        "hard_gates": gates,
        "reliability_observation": reliability,
        "interpretation": "Scenario-only result; not a measured product ranking.",
    }


def analyze(rows: list[dict[str, Any]], requirements: dict[str, float],
            weights: dict[str, float] | None = None) -> dict[str, Any]:
    results = [score_candidate(r, requirements, weights) for r in rows]
    results.sort(key=lambda x: x["weighted_design_fit_score_0_to_100"], reverse=True)
    eligible = [r for r in results if r["hard_gates"]["overall"] == "PASS"]
    return {
        "model": "Hardware Insight Execution Model (HIEM)",
        "model_version": "1.0.0",
        "run_class": "ILLUSTRATIVE_SYNTHETIC_SCENARIO",
        "requirements": requirements,
        "weights": weights or WEIGHTS,
        "weight_total": sum((weights or WEIGHTS).values()),
        "results": results,
        "decision": {
            "status": "PROVISIONAL_SCENARIO_ONLY",
            "top_gate_passing_candidate": eligible[0]["architecture_name"] if eligible else None,
            "note": "A scenario winner is not a hardware recommendation. Replace synthetic inputs with verified, comparable evidence and laboratory measurements.",
        },
    }
