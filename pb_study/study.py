"""Reproducible exploratory study for GNN Research Study 20 (participatory budgeting).

Run from the study directory:
    PYTHONPATH=. python3.13 -m pb_study.study run --out evidence
    PYTHONPATH=. python3.13 -m pb_study.study verify
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import shutil
import statistics
import tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any

from .allocation import allocation_receipt, greedy_allocation, verify_receipt
from .evaluator import build_truth, evaluate_world
from .masking import MaskedView, mask_ballots
from .model import BundleModel
from .pb_format import Instance, load_corpus
from .policy import choose_uncertainty, choose_uniform

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "pabulib"
EVIDENCE_DIR = ROOT / "evidence"

POLICIES = ("uniform", "uncertainty")
POSTERIOR_DRAWS = 32
T_CRIT_DF19 = 2.093024054408263

SETTINGS: tuple[dict[str, Any], ...] = (
    {
        "label": "primary-mask0.70-budget200",
        "mask_rate": 0.70,
        "query_budget": 200,
        "replicates": 8,
        "setting_index": 0,
        "role": "primary",
    },
    {
        "label": "sensitivity-mask0.50-budget200",
        "mask_rate": 0.50,
        "query_budget": 200,
        "replicates": 4,
        "setting_index": 1,
        "role": "sensitivity",
    },
    {
        "label": "sensitivity-mask0.85-budget200",
        "mask_rate": 0.85,
        "query_budget": 200,
        "replicates": 4,
        "setting_index": 2,
        "role": "sensitivity",
    },
    {
        "label": "sensitivity-mask0.70-budget100",
        "mask_rate": 0.70,
        "query_budget": 100,
        "replicates": 4,
        "setting_index": 3,
        "role": "sensitivity",
    },
)

METRICS: tuple[str, ...] = (
    "exact_match",
    "jaccard",
    "all_voter_coverage_gap",
    "small_group_coverage_gap",
    "rare_group_coverage_gap",
    "small_query_share",
    "rare_query_share",
    "small_query_lift",
    "rare_query_lift",
    "query_yes_rate",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_bytes(value: Any) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json_bytes(value))


def seed_values(setting: dict[str, Any], district: int, replicate: int) -> tuple[int, int]:
    base = setting["setting_index"] * 100_000 + district * 1_000 + replicate
    return 1_000_000 + base, 2_000_000 + base


def run_world(
    instance: Instance,
    hidden: tuple[bool, ...],
    query_budget: int,
    policy: str,
    policy_seed: int,
    posterior_draws: int = POSTERIOR_DRAWS,
) -> dict[str, Any]:
    """Run one paired world. Only the sealed runner reads complete ballots."""
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy {policy}")
    view = MaskedView.from_instance(instance, hidden)
    model = BundleModel(view)
    rng = random.Random(policy_seed)
    for _ in range(query_budget):
        if view.available_cell_count() == 0:
            break
        if policy == "uniform":
            voter_index, project_id = choose_uniform(view, rng)
        else:
            voter_index, project_id = choose_uncertainty(
                view,
                model,
                instance.projects,
                instance.budget,
                rng,
                draws=posterior_draws,
            )
        # Sealed oracle: only the value of the queried cell leaves this boundary.
        reply = 1 if project_id in instance.voters[voter_index].approvals else 0
        view.record_reply(voter_index, project_id, reply)
        model.observe(voter_index, project_id, reply)
    estimated = model.estimate_totals()
    selected = greedy_allocation(estimated, instance.projects, instance.budget)
    metrics = evaluate_world(instance, build_truth(instance), selected, view)
    metrics["queries_budget"] = query_budget
    trace = view.public_trace()
    trace["estimated_totals"] = {str(pid): round(estimated[pid], 9) for pid in instance.project_ids}
    trace["estimated_allocation"] = list(selected)
    return {
        "selected": list(selected),
        "totals": estimated,
        "view": view,
        "metrics": metrics,
        "trace": trace,
    }


def _round_metric(value: float | int | None) -> float | int | None:
    if value is None:
        return None
    return round(float(value), 9)


def collect_protocol_metadata(instances: list[Instance]) -> dict[str, Any]:
    source_path = ROOT / "data" / "source.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    by_file = {row["file"]: row for row in source["instances"]}
    rows = []
    for instance in instances:
        expected = by_file[instance.path.name]
        actual_hash = sha256_file(instance.path)
        if actual_hash != expected["sha256"]:
            raise ValueError(f"Raw data digest changed: {instance.path.name}")
        if instance.district != expected["district"]:
            raise ValueError("District mapping changed")
        rows.append(
            {
                "file": instance.path.name,
                "district": instance.district,
                "sha256": actual_hash,
                "bytes": instance.path.stat().st_size,
                "voters": len(instance.voters),
                "projects": len(instance.projects),
                "budget": float(instance.budget),
                "rule": "greedy",
                "vote_type": "approval",
            }
        )
    return {
        "schema": "pb-elicitation-protocol/v1",
        "study": "GNN Research Study 20: Participatory budgeting and preference discovery",
        "date": "2026-12-22",
        "release_boundary": "Local exploratory pilot only. No remote writes, publication, merge or deposit.",
        "data": {
            "source": "Pabulib, Toulouse 2022 municipal participatory-budgeting ballot sets",
            "retrieval_note": source["retrieved_utc"],
            "source_manifest_sha256": sha256_file(source_path),
            "instances": rows,
        },
        "allocation_rule": {
            "name": "greedy-approval",
            "ranking": "approval total descending; project_id ascending tie-break",
            "funding": "fund if project cost <= remaining budget; otherwise skip and keep scanning",
            "source_rule_label": "greedy",
        },
        "policies": list(POLICIES),
        "posterior_draws": POSTERIOR_DRAWS,
        "settings": list(SETTINGS),
        "seed_rule": "mask_seed=1000000+setting_index*100000+district*1000+replicate; policy_seed=2000000+same offset; paired policies share mask and policy seeds",
        "estimator": {
            "model": "bundle-aware empirical Bayes over observed complete ballot patterns",
            "compatibility": "observed ballots matching every revealed cell; if none, maximum-matching fallback",
            "smoothing": "Laplace (+1/+2) per project conditional on compatible observed ballots",
            "allocation_posterior": "draw complete compatible observed patterns for every hidden voter; recompute greedy allocation",
        },
        "evaluator_groups": {
            "small_preference_groups": "voters whose exact approval-pattern group contains at most 2 voters",
            "rare_projects": "lowest quartile of projects by complete approval count, project_id tie-break",
            "rare_project_supporters": "voters approving at least one rare project",
            "sealed_boundary": "group labels and complete ballots are read only by the evaluator and never passed to policies",
        },
        "missingness": "Monte Carlo ballot dropout independent of vote contents; not observed election abstention",
        "data_limitations": "No voter demographics, sampling frame for nonparticipants or real query costs; Toulouse 2022 is one city/year.",
    }


def allocation_checks(instances: list[Instance]) -> list[dict[str, Any]]:
    rows = []
    for instance in instances:
        truth = build_truth(instance)
        selected = tuple(truth.allocation)
        receipt = allocation_receipt(instance.computed_counts, instance.projects, instance.budget, selected)
        if not verify_receipt(receipt, instance.projects, instance.budget):
            raise AssertionError("Allocation receipt failed verification")
        rows.append(
            {
                "district": instance.district,
                "file": instance.path.name,
                "voters": len(instance.voters),
                "projects": len(instance.projects),
                "allocation": receipt,
                "small_group_voters": len(truth.small_group_indices),
                "rare_projects": sorted(truth.rare_project_ids),
                "rare_project_supporters": len(truth.rare_group_indices),
                "pattern_groups": len({voter.approvals for voter in instance.voters}),
            }
        )
    return rows


def run_grid(instances: list[Instance] | None = None) -> list[dict[str, Any]]:
    if instances is None:
        instances = load_corpus(DATA_DIR)
    rows: list[dict[str, Any]] = []
    for setting in SETTINGS:
        for instance in instances:
            for replicate in range(setting["replicates"]):
                mask_seed, policy_seed = seed_values(setting, instance.district, replicate)
                hidden = mask_ballots(len(instance.voters), setting["mask_rate"], mask_seed)
                # Both policies see the same paired world and start from the same seed.
                results = {}
                for policy in POLICIES:
                    results[policy] = run_world(
                        instance,
                        hidden,
                        setting["query_budget"],
                        policy,
                        policy_seed,
                        posterior_draws=POSTERIOR_DRAWS,
                    )
                for policy in POLICIES:
                    result = results[policy]
                    metrics = {key: _round_metric(value) for key, value in result["metrics"].items()}
                    rows.append(
                        {
                            "setting": setting["label"],
                            "role": setting["role"],
                            "mask_rate": setting["mask_rate"],
                            "query_budget": setting["query_budget"],
                            "district": instance.district,
                            "replicate": replicate,
                            "mask_seed": mask_seed,
                            "policy_seed": policy_seed,
                            "policy": policy,
                            "selected": result["selected"],
                            **metrics,
                        }
                    )
    return rows


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_setting: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_setting[row["setting"]].append(row)
    result: dict[str, Any] = {
        "schema": "pb-elicitation-analysis/v1",
        "unit_of_analysis": "district (20 Toulouse 2022 districts); replicates are paired simulation draws averaged within district",
        "interval": "two-sided 95% t interval across the 20 district-level paired differences (df=19)",
        "t_critical_df19": T_CRIT_DF19,
        "metric_notes": {
            "exact_match": "1 when estimated allocation equals complete-ballot greedy allocation",
            "jaccard": "Jaccard overlap of estimated and complete-ballot allocations (1 is perfect)",
            "all_voter_coverage_gap": "complete-allocation approval coverage minus estimated-allocation coverage; positive means estimated allocation covers less",
            "small_group_coverage_gap": "same coverage gap for voters in exact approval-pattern groups of size at most 2",
            "rare_group_coverage_gap": "same coverage gap for voters approving at least one bottom-quartile project",
            "small_query_share": "share of queries directed to small-group voters",
            "rare_query_share": "share of queries directed to rare-project supporters",
            "small_query_lift": "small_query_share divided by the hidden-voter share of that group (1 is proportional)",
            "rare_query_lift": "rare_query_share divided by the hidden-voter share of that group (1 is proportional)",
            "query_yes_rate": "share of queried cells answered yes; descriptive query cost/efficiency measure",
        },
        "settings": {},
    }
    for setting in SETTINGS:
        label = setting["label"]
        data = by_setting[label]
        districts = sorted({row["district"] for row in data})
        summaries: dict[str, Any] = {}
        district_rows: list[dict[str, Any]] = []
        for metric in METRICS:
            per_district: dict[int, dict[str, float]] = {}
            for district in districts:
                for policy in POLICIES:
                    values = [
                        row[metric]
                        for row in data
                        if row["district"] == district and row["policy"] == policy and row[metric] is not None
                    ]
                    if not values:
                        continue
                    per_district.setdefault(district, {})[policy] = statistics.fmean(values)
            usable = [
                district
                for district in districts
                if set(per_district.get(district, {})) == set(POLICIES)
            ]
            if len(usable) != len(districts):
                raise AssertionError(f"Missing paired metric {metric} in {label}")
            uniform_means = [per_district[d]["uniform"] for d in usable]
            uncertainty_means = [per_district[d]["uncertainty"] for d in usable]
            differences = [i - u for i, u in zip(uncertainty_means, uniform_means)]
            mean_difference = statistics.fmean(differences)
            sd = statistics.stdev(differences) if len(differences) > 1 else 0.0
            se = sd / math.sqrt(len(differences)) if differences else 0.0
            ci_low = mean_difference - T_CRIT_DF19 * se
            ci_high = mean_difference + T_CRIT_DF19 * se
            summaries[metric] = {
                "n_districts": len(usable),
                "uniform_mean": round(statistics.fmean(uniform_means), 9),
                "uncertainty_mean": round(statistics.fmean(uncertainty_means), 9),
                "difference_uncertainty_minus_uniform": round(mean_difference, 9),
                "difference_se": round(se, 9),
                "ci95_low": round(ci_low, 9),
                "ci95_high": round(ci_high, 9),
                "districts_positive": sum(value > 1e-12 for value in differences),
                "districts_negative": sum(value < -1e-12 for value in differences),
                "districts_tied": sum(abs(value) <= 1e-12 for value in differences),
            }
            for district in usable:
                district_rows.append(
                    {
                        "setting": label,
                        "district": district,
                        "metric": metric,
                        "uniform_mean": round(per_district[district]["uniform"], 9),
                        "uncertainty_mean": round(per_district[district]["uncertainty"], 9),
                        "difference_uncertainty_minus_uniform": round(
                            per_district[district]["uncertainty"] - per_district[district]["uniform"], 9
                        ),
                    }
                )
        result["settings"][label] = {
            "role": setting["role"],
            "mask_rate": setting["mask_rate"],
            "query_budget": setting["query_budget"],
            "replicates": setting["replicates"],
            "worlds_per_policy": len(data) // len(POLICIES),
            "summary": summaries,
            "district_rows": district_rows,
        }
    return result


def write_district_csv(path: Path, analysis: dict[str, Any]) -> None:
    fields = [
        "setting",
        "district",
        "metric",
        "uniform_mean",
        "uncertainty_mean",
        "difference_uncertainty_minus_uniform",
    ]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for label in analysis["settings"]:
            for row in analysis["settings"][label]["district_rows"]:
                writer.writerow(row)


def write_report(path: Path, analysis: dict[str, Any], checks: list[dict[str, Any]]) -> None:
    lines = [
        "# Participatory budgeting elicitation pilot",
        "",
        "Local exploratory evidence for GNN Research Study 20. No remote writes or public release occurred.",
        "",
        f"Data: {len(checks)} Toulouse 2022 Pabulib district ballot sets; "
        f"{sum(row['voters'] for row in checks)} recorded complete ballots; "
        f"{sum(row['projects'] for row in checks)} projects.",
        "",
        "Reference rule: greedy approval voting, approval total descending with `project_id` ascending tie-break, "
        "fund a project when its cost fits the remaining budget. Every reference allocation is checked against its budget in "
        "`allocation-checks.json`.",
        "",
        "## Primary comparison (mask rate 0.70, 200 queries, 8 paired replicates per district)",
        "",
        "| Metric | Uniform | Uncertainty-directed | Difference (I - U) | 95% t CI over 20 districts | Districts + / - / tie |",
        "|---|---:|---:|---:|---|---|",
    ]
    primary = analysis["settings"]["primary-mask0.70-budget200"]["summary"]
    for metric in METRICS:
        row = primary[metric]
        lines.append(
            f"| `{metric}` | {row['uniform_mean']:.6f} | {row['uncertainty_mean']:.6f} | "
            f"{row['difference_uncertainty_minus_uniform']:+.6f} | "
            f"[{row['ci95_low']:+.6f}, {row['ci95_high']:+.6f}] | "
            f"{row['districts_positive']} / {row['districts_negative']} / {row['districts_tied']} |"
        )
    lines.extend(
        [
            "",
            "## Sensitivity settings",
            "",
            "| Setting | Policy | Exact match | Jaccard | Small-group coverage gap | Rare-group coverage gap | Small query lift | Rare query lift |",
            "|---|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for setting in SETTINGS:
        label = setting["label"]
        summary = analysis["settings"][label]["summary"]
        for policy_key, name in (("uniform_mean", "Uniform"), ("uncertainty_mean", "Uncertainty-directed")):
            lines.append(
                f"| {label} | {name} | {summary['exact_match'][policy_key]:.4f} | "
                f"{summary['jaccard'][policy_key]:.4f} | {summary['small_group_coverage_gap'][policy_key]:+.4f} | "
                f"{summary['rare_group_coverage_gap'][policy_key]:+.4f} | "
                f"{summary['small_query_lift'][policy_key]:.3f} | {summary['rare_query_lift'][policy_key]:.3f} |"
            )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "The missingness generator is artificial Monte Carlo ballot dropout, independent of vote values. "
            "Group labels are evaluator-only and use complete ballots. Coverage gaps compare an estimated allocation "
            "with the complete-ballot allocation, not with a normative representation target. The pilot has one city "
            "and year, no voter demographics, no nonparticipant sampling frame and no real query costs. It does not "
            "establish a causal effect of voting rules or a population-representation claim.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def sample_traces(instances: list[Instance]) -> dict[str, dict[str, Any]]:
    setting = SETTINGS[0]
    instance = next(item for item in instances if item.district == 20)
    mask_seed, policy_seed = seed_values(setting, instance.district, 0)
    hidden = mask_ballots(len(instance.voters), setting["mask_rate"], mask_seed)
    traces = {}
    for policy in POLICIES:
        result = run_world(
            instance,
            hidden,
            setting["query_budget"],
            policy,
            policy_seed,
            posterior_draws=POSTERIOR_DRAWS,
        )
        traces[policy] = {
            "setting": setting["label"],
            "district": instance.district,
            "replicate": 0,
            "mask_seed": mask_seed,
            "policy_seed": policy_seed,
            "policy": policy,
            "metrics": {key: _round_metric(value) for key, value in result["metrics"].items()},
            "selected": result["selected"],
            "public_trace": result["trace"],
        }
    return traces


def generate_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=False)
    instances = load_corpus(DATA_DIR)
    protocol = collect_protocol_metadata(instances)
    checks = allocation_checks(instances)
    rows = run_grid(instances)
    analysis = summarize(rows)
    traces = sample_traces(instances)
    write_json(out_dir / "protocol.json", protocol)
    write_json(out_dir / "allocation-checks.json", checks)
    write_json(out_dir / "world-results.json", rows)
    write_json(out_dir / "analysis.json", analysis)
    write_district_csv(out_dir / "district-summary.csv", analysis)
    write_report(out_dir / "report.md", analysis, checks)
    write_json(out_dir / "sample-traces.json", traces)
    manifest_files = {}
    for path in sorted(out_dir.rglob("*")):
        if path.is_file() and path.name != "manifest.json":
            manifest_files[path.relative_to(out_dir).as_posix()] = {
                "sha256": sha256_file(path),
                "bytes": path.stat().st_size,
            }
    code_files = {}
    for path in sorted((ROOT / "pb_study").glob("*.py")):
        code_files[path.name] = sha256_file(path)
    manifest = {
        "schema": "pb-elicitation-manifest/v1",
        "created_by": "pb_study.study",
        "data_source_manifest_sha256": sha256_file(ROOT / "data" / "source.json"),
        "evidence_files": manifest_files,
        "code_files": code_files,
    }
    write_json(out_dir / "manifest.json", manifest)


def verify_existing() -> dict[str, Any]:
    existing = EVIDENCE_DIR
    if not existing.is_dir():
        raise ValueError("Evidence directory is missing; run the study first")
    protocol = json.loads((existing / "protocol.json").read_text(encoding="utf-8"))
    if protocol["settings"] != list(SETTINGS):
        raise ValueError("Stored protocol settings differ from current code")
    if protocol["policies"] != list(POLICIES) or protocol["posterior_draws"] != POSTERIOR_DRAWS:
        raise ValueError("Stored protocol differs from current code")
    manifest = json.loads((existing / "manifest.json").read_text(encoding="utf-8"))
    for relative, expected in manifest["evidence_files"].items():
        path = existing / relative
        if sha256_file(path) != expected["sha256"]:
            raise ValueError(f"Evidence file changed: {relative}")
    for name, digest in manifest["code_files"].items():
        if sha256_file(ROOT / "pb_study" / name) != digest:
            raise ValueError(f"Code file changed: {name}")
    if sha256_file(ROOT / "data" / "source.json") != manifest["data_source_manifest_sha256"]:
        raise ValueError("Data source manifest changed")
    with tempfile.TemporaryDirectory(prefix="pb-replay-") as folder:
        replay_dir = Path(folder) / "evidence"
        generate_all(replay_dir)
        for relative in (
            "protocol.json",
            "allocation-checks.json",
            "world-results.json",
            "analysis.json",
            "district-summary.csv",
            "report.md",
            "sample-traces.json",
        ):
            stored = (existing / relative).read_bytes()
            replayed = (replay_dir / relative).read_bytes()
            if stored != replayed:
                raise ValueError(f"Replay mismatch: {relative}")
    return {
        "ok": True,
        "evidence_files_checked": len(manifest["evidence_files"]),
        "replayed_files": 7,
        "manifest_sha256": sha256_file(existing / "manifest.json"),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="Generate evidence into a new output directory")
    run_parser.add_argument("--out", type=Path, default=EVIDENCE_DIR)
    sub.add_parser("verify", help="Verify hashes and deterministically replay all evidence")
    args = parser.parse_args()
    if args.command == "run":
        target = args.out.resolve()
        if target.exists():
            raise SystemExit(f"Refusing to overwrite existing evidence: {target}")
        generate_all(target)
        print(f"Wrote evidence to {target}")
    else:
        result = verify_existing()
        print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
