#!/usr/bin/env python3
"""Run HIEM scenario analysis and export reproducible JSON/CSV results."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
from typing import Any
from model.engine import analyze

ROOT = Path(__file__).resolve().parent

def load_rows(path: Path) -> list[dict[str, Any]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))

def cast_row(row: dict[str, str]) -> dict[str, Any]:
    """Convert numeric CSV fields while preserving textual provenance fields."""
    output: dict[str, Any] = dict(row)
    text_fields = {"architecture_id", "architecture_name", "data_class",
                   "compute_type", "accelerator_type", "scenario_notes"}
    for key, value in list(output.items()):
        if key in text_fields:
            continue
        try:
            output[key] = float(value) if value != "" else None
        except (TypeError, ValueError):
            pass
    output["field_failures"] = int(output["field_failures"])
    output["security_capabilities_present"] = int(output["security_capabilities_present"])
    return output

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the HIEM illustrative hardware scenario.")
    parser.add_argument("--data", type=Path, default=ROOT / "data/candidate_architectures.csv")
    parser.add_argument("--requirements", type=Path, default=ROOT / "config/requirements.json")
    parser.add_argument("--weights-config", type=Path, default=ROOT / "config/scoring_weights.json")
    parser.add_argument("--weight-scenario",
        choices=("balanced", "performance_led", "battery_led", "field_reliability_led"),
        default="balanced", help="Sensitivity scenario from config/scoring_weights.json.")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/analysis.json")
    args = parser.parse_args()

    rows = [cast_row(row) for row in load_rows(args.data)]
    requirements = json.loads(args.requirements.read_text(encoding="utf-8"))
    weights_config = json.loads(args.weights_config.read_text(encoding="utf-8"))
    try:
        weights = weights_config["scenarios"][args.weight_scenario]
    except KeyError as exc:
        raise SystemExit(f"Missing weight scenario: {args.weight_scenario}") from exc

    result = analyze(rows, requirements, weights)
    result["weight_scenario"] = args.weight_scenario
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    comparison_path = args.output.parent / "comparison.csv"
    with comparison_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["architecture", "synthetic_score", "battery_days",
            "average_power_mw", "gate_status", "observed_failures_per_million_hours",
            "ci95_lower", "ci95_upper", "evidence_class"])
        for item in result["results"]:
            rel = item["reliability_observation"]
            energy = item["energy_model"]
            writer.writerow([item["architecture_name"],
                item["weighted_design_fit_score_0_to_100"],
                round(energy["estimated_runtime_days"], 3),
                round(energy["average_system_power_w"] * 1000, 3),
                item["hard_gates"]["overall"],
                round(rel["observed_rate_per_million_device_hours"], 3),
                round(rel["ci95_lower_per_million_device_hours"], 3),
                round(rel["ci95_upper_per_million_device_hours"], 3),
                item["data_class"]])

    print(f"Run class: {result['run_class']}")
    print(f"Weight scenario: {args.weight_scenario}")
    print(f"Weights: {result['weight_total']} / 100")
    for item in result["results"]:
        rel, energy = item["reliability_observation"], item["energy_model"]
        print(f"{item['architecture_name']}: fit={item['weighted_design_fit_score_0_to_100']:.1f}, "
              f"battery={energy['estimated_runtime_days']:.1f} d, "
              f"gates={item['hard_gates']['overall']}, "
              f"field-rate={rel['observed_rate_per_million_device_hours']:.1f}/1e6 h")
    print("Decision: " +
          f"{result['decision']['top_gate_passing_candidate'] or 'No candidate passes all gates'} "
          "(scenario only)")
    print(f"Saved: {args.output} and {comparison_path}")

if __name__ == "__main__":
    main()
