"""Pre-release Feasibility Checklist gate validator for AquaGrid AI."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

REQUIRED_DIMENSIONS = (
    "technical",
    "operational",
    "economic",
    "schedule",
    "legal_security",
)


def evaluate_checklist(checklist_path: Path, output_path: Path) -> int:
    """Validate all 5 feasibility dimensions and write a release-gate status artifact."""
    data = json.loads(checklist_path.read_text(encoding="utf-8"))
    dimensions = data.get("dimensions", {})

    results: dict[str, dict[str, str]] = {}
    failures: list[str] = []

    for dim in REQUIRED_DIMENSIONS:
        entry = dimensions.get(dim)
        if not isinstance(entry, dict):
            results[dim] = {"status": "Missing", "reason": "Dimension absent from checklist"}
            failures.append(f"{dim} (missing)")
            continue

        status = str(entry.get("status", "")).strip()
        evidence = str(entry.get("evidence", "")).strip()

        if status != "Verified":
            results[dim] = {"status": status or "Pending", "reason": "Status is not Verified"}
            failures.append(f"{dim} (status={status or 'Pending'})")
        elif not evidence:
            results[dim] = {"status": status, "reason": "Verification evidence is empty"}
            failures.append(f"{dim} (missing evidence)")
        else:
            results[dim] = {"status": "Verified", "evidence": evidence}

    approved = len(failures) == 0
    release_status = {
        "project": data.get("project", "AquaGrid AI"),
        "gate": data.get("gate", "Initiation & Gate-Review Validation"),
        "target_release": data.get("target_release", "unspecified"),
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "decision": "APPROVED" if approved else "BLOCKED",
        "passed_count": len(REQUIRED_DIMENSIONS) - len(failures),
        "total_required": len(REQUIRED_DIMENSIONS),
        "failures": failures,
        "dimensions": results,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(release_status, indent=2) + "\n", encoding="utf-8")

    if approved:
        print(
            f"[RELEASE APPROVED] {release_status['passed_count']}/{release_status['total_required']} "
            f"feasibility gates verified for {release_status['target_release']} -> {output_path}"
        )
        return 0

    print(
        f"[RELEASE BLOCKED] {len(failures)} gate(s) failed for {release_status['target_release']}: "
        f"{', '.join(failures)} -> {output_path}"
    )
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate AquaGrid AI Feasibility Checklist before release."
    )
    parser.add_argument(
        "--checklist",
        type=Path,
        default=Path("feasibility_checklist.json"),
        help="Path to the feasibility checklist JSON file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("release_gate_status.json"),
        help="Path to write the release-gate status JSON artifact.",
    )
    args = parser.parse_args()
    return evaluate_checklist(args.checklist, args.output)


if __name__ == "__main__":
    sys.exit(main())