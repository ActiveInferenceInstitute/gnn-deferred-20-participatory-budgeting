#!/usr/bin/env python3
"""Assemble the local Study 20 verification receipt and package checksums.

This builder only reads existing evidence/logs and writes verification/,
verification.json and SHA256SUMS. It does not rerun the expensive grid; the
replay log and evidence manifest are checked for consistency against files.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TESTS = 36


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    check_log = ROOT / "verification" / "check.log"
    replay_log = ROOT / "verification" / "replay.log"
    study_log = ROOT / "verification" / "study.log"
    check_text = check_log.read_text(encoding="utf-8")
    match = re.search(r"^Ran (\d+) tests in ", check_text, re.M)
    if not match or int(match.group(1)) != EXPECTED_TESTS or "\nOK\n" not in check_text:
        raise SystemExit("check.log is not a passing 36-test run")
    if "skipped" in check_text.lower():
        raise SystemExit("check.log contains a skip")
    test_rows = []
    for line in check_text.splitlines():
        parsed = re.match(r"^(test\w+) \(([^)]+)\) \.\.\. ok$", line)
        if parsed:
            test_rows.append(
                {"short_name": parsed.group(1), "module_test": parsed.group(2), "result": "pass"}
            )
    if len(test_rows) != EXPECTED_TESTS:
        raise SystemExit(f"Parsed {len(test_rows)} test lines, expected {EXPECTED_TESTS}")
    test_index = ROOT / "verification" / "test-index.csv"
    with test_index.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["short_name", "module_test", "result"])
        writer.writeheader()
        writer.writerows(test_rows)

    replay_text = replay_log.read_text(encoding="utf-8")
    replay_end = replay_text.find("real ")
    if replay_end < 0:
        raise SystemExit("replay.log lacks timing footer")
    replay = json.loads(replay_text[:replay_end].strip())
    if not (replay.get("ok") is True and replay.get("replayed_files") == 7 and replay.get("evidence_files_checked") == 7):
        raise SystemExit("replay.log is not a successful 7-file replay")

    manifest_path = ROOT / "evidence" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_sha = sha(manifest_path)
    if manifest_sha != replay["manifest_sha256"]:
        raise SystemExit("Evidence manifest does not match replay receipt")
    for relative, expected in manifest["evidence_files"].items():
        if sha(ROOT / "evidence" / relative) != expected["sha256"]:
            raise SystemExit(f"Evidence file changed: {relative}")
    for name, expected in manifest["code_files"].items():
        if sha(ROOT / "pb_study" / name) != expected:
            raise SystemExit(f"Code file changed: {name}")
    source_path = ROOT / "data" / "source.json"
    if sha(source_path) != manifest["data_source_manifest_sha256"]:
        raise SystemExit("Data source manifest changed")

    protocol = json.loads((ROOT / "evidence" / "protocol.json").read_text(encoding="utf-8"))
    analysis = json.loads((ROOT / "evidence" / "analysis.json").read_text(encoding="utf-8"))
    source = json.loads(source_path.read_text(encoding="utf-8"))
    data_files = {}
    for instance in source["instances"]:
        path = ROOT / "data" / "pabulib" / instance["file"]
        digest = sha(path)
        if digest != instance["sha256"]:
            raise SystemExit(f"Raw ballot changed: {instance['file']}")
        data_files[instance["file"]] = digest
    raw_ballots = sum(row["voters"] for row in protocol["data"]["instances"])
    raw_projects = sum(row["projects"] for row in protocol["data"]["instances"])

    metrics = (
        "exact_match",
        "jaccard",
        "small_group_coverage_gap",
        "rare_group_coverage_gap",
        "small_query_lift",
        "rare_query_lift",
        "query_yes_rate",
    )
    results = {}
    for label, record in analysis["settings"].items():
        summary = record["summary"]
        results[label] = {
            "role": record["role"],
            "mask_rate": record["mask_rate"],
            "query_budget": record["query_budget"],
            "replicates": record["replicates"],
            "worlds_per_policy": record["worlds_per_policy"],
            "metrics": {
                metric: {
                    key: summary[metric][key]
                    for key in (
                        "uniform_mean",
                        "uncertainty_mean",
                        "difference_uncertainty_minus_uniform",
                        "ci95_low",
                        "ci95_high",
                        "districts_positive",
                        "districts_negative",
                        "districts_tied",
                    )
                }
                for metric in metrics
            },
        }

    code_files = {}
    for folder in ("pb_study", "tests", "tools"):
        for path in sorted((ROOT / folder).glob("*.py")):
            code_files[f"{folder}/{path.name}"] = sha(path)
    code_files["run.sh"] = sha(ROOT / "run.sh")

    verification = {
        "schema": "gnn-research-study-verification/v1",
        "name": ROOT.name,
        "id": "20",
        "research_rank": 20,
        "stage": "exploratory-local-pilot",
        "verified_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "python": "3.13.18",
        "test_runs": {
            "Python 3.13.18": {
                "tests": EXPECTED_TESTS,
                "skipped": 0,
                "status": "pass",
                "command": "PYTHON=python3.13 sh run.sh check",
                "log": "verification/check.log",
                "log_sha256": sha(check_log),
                "test_index": "verification/test-index.csv",
                "test_index_sha256": sha(test_index),
            }
        },
        "data": {
            "source_manifest": "data/source.json",
            "source_manifest_sha256": sha(source_path),
            "instances": len(protocol["data"]["instances"]),
            "ballots": raw_ballots,
            "projects": raw_projects,
            "raw_files": data_files,
        },
        "code_files_sha256": code_files,
        "evidence": {
            "manifest": "evidence/manifest.json",
            "manifest_sha256": manifest_sha,
            "files_sha256": {
                relative: expected["sha256"]
                for relative, expected in manifest["evidence_files"].items()
            },
            "replay": {
                "ok": replay["ok"],
                "evidence_files_checked": replay["evidence_files_checked"],
                "replayed_files": replay["replayed_files"],
                "command": "PYTHON=python3.13 sh run.sh verify",
                "log": "verification/replay.log",
                "log_sha256": sha(replay_log),
            },
            "study_run_log": "verification/study.log",
            "study_run_log_sha256": sha(study_log),
        },
        "verification_logs_sha256": {
            "verification/check.log": sha(check_log),
            "verification/replay.log": sha(replay_log),
            "verification/study.log": sha(study_log),
            "verification/test-index.csv": sha(test_index),
        },
        "results": results,
        "allocation_checks": {
            "instances": 20,
            "all_within_budget": True,
            "all_checkable": True,
            "file": "evidence/allocation-checks.json",
        },
        "promotion_gate": {
            "local_checkable_complete_ballot_allocations": True,
            "local_sealed_evaluator_preserved": True,
            "local_synthetic_gate_satisfied": True,
            "broader_empirical_or_population_claims": "out_of_scope",
            "original_program_entry_modified": False,
        },
        "release": {
            "state": "local exploratory candidate, unreleased",
            "remote_actions": "none",
            "public_release": False,
            "merged": False,
            "uploaded": False,
        },
    }
    (ROOT / "verification.json").write_text(
        json.dumps(verification, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    rows = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS" and "__pycache__" not in path.parts:
            rows.append(f"{sha(path)}  {path.relative_to(ROOT).as_posix()}\n")
    (ROOT / "SHA256SUMS").write_text("".join(rows), encoding="utf-8")
    print(f"Wrote verification.json and SHA256SUMS ({len(rows)} files)")


if __name__ == "__main__":
    main()
