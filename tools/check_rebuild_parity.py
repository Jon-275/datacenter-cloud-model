"""Check the tracked workbook, report, and previews against two clean builds."""

from __future__ import annotations

import argparse
from pathlib import Path

from release_manifest import ARTIFACT_SOURCES, sha256_file

GENERATED_ARTIFACTS = tuple(relative for relative in ARTIFACT_SOURCES.values() if relative != "LICENSE")


def verify_rebuild_parity(tracked: Path, first: Path, second: Path) -> None:
    """Require every generated artifact to match across all three directories."""
    errors: list[str] = []
    bundles = {"tracked": tracked, "first rebuild": first, "second rebuild": second}
    for relative in GENERATED_ARTIFACTS:
        digests: dict[str, str] = {}
        for label, bundle in bundles.items():
            try:
                digests[label] = sha256_file(bundle / relative)
            except FileNotFoundError:
                errors.append(f"Missing {label} artifact: {relative}")
            except OSError as error:
                errors.append(f"Could not read {label} artifact: {relative} ({error.strerror})")
        tracked_digest = digests.get("tracked")
        first_digest = digests.get("first rebuild")
        second_digest = digests.get("second rebuild")
        if first_digest and second_digest and first_digest != second_digest:
            errors.append(f"Rebuilds differ: {relative} (first {first_digest}, second {second_digest})")
        if tracked_digest and first_digest and tracked_digest != first_digest:
            errors.append(
                f"Tracked artifact differs from rebuild: {relative} (tracked {tracked_digest}, first {first_digest})"
            )
    if errors:
        raise ValueError("\n".join(errors))


def main() -> None:
    """Verify bundles built in directories mirroring the tracked artifact paths."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path, help="Root of the first clean build")
    parser.add_argument("second", type=Path, help="Root of the second clean build")
    parser.add_argument("--tracked", type=Path, default=Path(__file__).resolve().parents[1], help="Repository root")
    args = parser.parse_args()
    try:
        verify_rebuild_parity(args.tracked, args.first, args.second)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(f"Verified {len(GENERATED_ARTIFACTS)} generated release artifacts against two clean builds.")


if __name__ == "__main__":
    main()
