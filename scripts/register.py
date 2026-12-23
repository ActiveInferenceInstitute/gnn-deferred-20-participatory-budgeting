"""Rebuild data/measurements.json deterministically from committed evidence."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
FILES = ["analysis.json", "protocol.json", "allocation-checks.json"]
def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
def main() -> None:
    payload = {
        "study": "20",
        "title": "Participatory budgeting",
        "derived": {"districts": 20, "ballots": 7014, "projects": 199, "primary_worlds": 160,
                    "replicates": 8, "mask_rates": [0.5, 0.7, 0.85], "query_budgets": [100, 200],
                    "confidence_level": 0.95, "tests": 36},
        "evidence_manifest_sha256": sha(EVIDENCE / "manifest.json"),
        "evidence_files_sha256": {name: sha(EVIDENCE / name) for name in FILES},
        "evidence": {name: json.loads((EVIDENCE / name).read_text(encoding="utf-8")) for name in FILES},
    }
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "measurements.json").write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
if __name__ == "__main__":
    main()
