"""Strict reader for the three-section Pabulib ``.pb`` approval format."""

from __future__ import annotations

import csv
import io
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

DISTRICT_RE = re.compile(r"_(\d+)_-")


@dataclass(frozen=True)
class Project:
    project_id: int
    cost: Decimal
    reported_votes: int
    name: str = ""


@dataclass(frozen=True)
class Voter:
    voter_id: str
    approvals: frozenset[int]


@dataclass(frozen=True)
class Instance:
    path: Path
    district: int
    meta: dict[str, str]
    projects: dict[int, Project]
    voters: tuple[Voter, ...]
    budget: Decimal
    computed_counts: dict[int, int]

    @property
    def project_ids(self) -> tuple[int, ...]:
        return tuple(sorted(self.projects))

    @property
    def voter_ids(self) -> tuple[str, ...]:
        return tuple(v.voter_id for v in self.voters)


def _sections(text: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    current: str | None = None
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.rstrip("\r")
        if line in {"META", "PROJECTS", "VOTES"}:
            if line in found:
                raise ValueError(f"Duplicate section {line} at line {number}")
            current = line
            found[current] = []
            continue
        if current is None:
            if line.strip():
                raise ValueError(f"Content before META at line {number}")
            continue
        found[current].append(line)
    if set(found) != {"META", "PROJECTS", "VOTES"}:
        raise ValueError("Pabulib file must contain META, PROJECTS and VOTES")
    return found


def _meta(lines: list[str]) -> dict[str, str]:
    meta: dict[str, str] = {}
    for line in lines:
        if not line.strip():
            continue
        if ";" not in line:
            raise ValueError(f"Malformed META line: {line!r}")
        key, value = line.split(";", 1)
        key = key.strip()
        if not key or key in meta:
            raise ValueError(f"Duplicate or empty META key: {key!r}")
        meta[key] = value.strip()
    return meta


def _rows(lines: list[str]) -> list[dict[str, str]]:
    nonempty = [line for line in lines if line.strip()]
    if not nonempty:
        raise ValueError("Empty CSV section")
    reader = csv.DictReader(io.StringIO("\n".join(nonempty)), delimiter=";")
    if not reader.fieldnames:
        raise ValueError("Missing header row")
    rows = []
    for row in reader:
        if None in row:
            raise ValueError("More fields than header columns")
        if any(value is None for value in row.values()):
            raise ValueError("Fewer fields than header columns")
        rows.append({key: value.strip() for key, value in row.items()})
    return rows


def parse_vote(text: str) -> frozenset[int]:
    text = text.strip()
    if not text:
        return frozenset()
    values = [int(part.strip()) for part in text.split(",") if part.strip()]
    if len(values) != len(set(values)):
        raise ValueError(f"Repeated project approval in vote: {text!r}")
    return frozenset(values)


def parse_pb(path: str | Path) -> Instance:
    path = Path(path)
    sections = _sections(path.read_text(encoding="utf-8"))
    meta = _meta(sections["META"])
    if meta.get("vote_type") != "approval":
        raise ValueError("Only approval vote_type is supported")
    if meta.get("rule") != "greedy":
        raise ValueError("Only the fixed greedy allocation rule is supported")
    for key in ("num_votes", "num_projects", "budget"):
        if key not in meta:
            raise ValueError(f"Missing META field {key}")

    project_rows = _rows(sections["PROJECTS"])
    projects: dict[int, Project] = {}
    for row in project_rows:
        pid = int(row["project_id"])
        if pid in projects:
            raise ValueError(f"Duplicate project_id {pid}")
        cost = Decimal(row["cost"])
        if cost < 0:
            raise ValueError(f"Negative cost for {pid}")
        reported = int(row["votes"])
        if reported < 0:
            raise ValueError(f"Negative reported votes for {pid}")
        projects[pid] = Project(pid, cost, reported, row.get("name", ""))
    if len(projects) != int(meta["num_projects"]):
        raise ValueError("PROJECTS row count differs from META num_projects")

    vote_rows = _rows(sections["VOTES"])
    if len(vote_rows) != int(meta["num_votes"]):
        raise ValueError("VOTES row count differs from META num_votes")
    min_length = int(meta.get("min_length", "0") or 0)
    max_length = int(meta.get("max_length", "999999") or 999999)
    voters: list[Voter] = []
    seen_voters: set[str] = set()
    for row in vote_rows:
        voter_id = row["voter_id"]
        if not voter_id or voter_id in seen_voters:
            raise ValueError(f"Missing or duplicate voter_id: {voter_id!r}")
        seen_voters.add(voter_id)
        approvals = parse_vote(row.get("vote", ""))
        unknown = approvals - set(projects)
        if unknown:
            raise ValueError(f"Unknown approved project(s): {sorted(unknown)}")
        if not (min_length <= len(approvals) <= max_length):
            raise ValueError(
                f"Vote length {len(approvals)} outside [{min_length}, {max_length}]"
            )
        voters.append(Voter(voter_id, approvals))

    counts = {pid: 0 for pid in projects}
    for voter in voters:
        for pid in voter.approvals:
            counts[pid] += 1
    for pid, project in projects.items():
        if counts[pid] != project.reported_votes:
            raise ValueError(
                f"Project {pid} reported {project.reported_votes} votes, "
                f"ballots give {counts[pid]}"
            )

    budget = Decimal(meta["budget"])
    if budget <= 0:
        raise ValueError("Budget must be positive")
    match = DISTRICT_RE.search(path.name)
    district = int(match.group(1)) if match else 0
    return Instance(
        path=path,
        district=district,
        meta=meta,
        projects=projects,
        voters=tuple(voters),
        budget=budget,
        computed_counts=counts,
    )


def load_corpus(directory: str | Path) -> list[Instance]:
    directory = Path(directory)
    paths = list(directory.glob("France_Toulouse_2022_*.pb"))
    instances = [parse_pb(path) for path in paths]
    instances.sort(key=lambda item: (item.district, item.path.name))
    if len(instances) != 20:
        raise ValueError(f"Expected 20 Toulouse 2022 instances, found {len(instances)}")
    if [item.district for item in instances] != list(range(1, 21)):
        raise ValueError("Expected districts 1 through 20 exactly once")
    approvals = Counter(len(v.approvals) for item in instances for v in item.voters)
    if approvals and 0 in approvals:
        raise ValueError("Empty ballots are outside this pilot's declared domain")
    return instances
