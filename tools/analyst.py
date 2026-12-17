"""Run the five analyst workflows against a private, reproducible campus study."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from analyst_audit import reconcile
from analyst_model import DIGEST, ORIGINAL, ROOT, Release, parse, require
from analyst_reports import reports
from release_manifest import require_digest, sha256_file


def encode(obj: object) -> str:
    """Retain full numeric precision and reject non-finite output."""
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def build(raw: bytes, folder: Path) -> None:
    """Derive all files in the study from the same literal inputs and source."""
    request = parse(raw)
    release = Release()
    plan = release.prepare(request)
    for i, case in enumerate(plan["cases"]):
        file = folder / f"case-{i:02d}.xlsx"
        values = release.write(file, case, plan)
        reconcile(release, case, values)
        case.update(workbook=file.name, sha256=sha256_file(file))
        del values
    require_digest(ORIGINAL, DIGEST)
    plan.update(
        request=request,
        source=DIGEST,
        request_sha256=hashlib.sha256(raw).hexdigest(),
        environment=dict(
            python=platform.python_version(),
            packages={
                name: version(name) for name in ("numpy", "numpy-financial", "lxml", "openpyxl", "markdown-it-py")
            },
            tools={p.name: sha256_file(p) for p in sorted((ROOT / "tools").glob("*.py"))},
            lock=sha256_file(ROOT / "uv.lock"),
        ),
    )
    (folder / "request.json").write_bytes(raw)
    for name, content in reports(plan).items():
        (folder / name).write_text(content, encoding="utf-8")
    (folder / "analysis.json").write_text(encode(plan), encoding="utf-8")
    files = {f.name: sha256_file(f) for f in sorted(folder.iterdir())}
    (folder / "receipt.json").write_text(encode(files), encoding="utf-8")


def require_direct_path(dest: Path) -> None:
    """Reject links anywhere in a study path before reading or creating files."""
    require(not any(p.is_symlink() for p in [dest, *dest.parents]), "Use a direct destination without symlinks")


def run(raw: bytes, dest: Path) -> None:
    """Reserve a new directory exclusively. Move a complete receipt last."""
    require_direct_path(dest)
    actual = dest.resolve()
    for ancestor in actual.parents:
        if ancestor.exists() and ancestor.samefile(ROOT):
            parts = actual.relative_to(ancestor).parts
            require(len(parts) > 1 and parts[0] == "private", "Use a new folder under private/ or outside the checkout")
            break
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    moved = []
    try:
        with TemporaryDirectory(dir=dest) as stage:
            folder = Path(stage)
            build(raw, folder)
            for file in sorted(folder.iterdir(), key=lambda f: f.name == "receipt.json"):
                target = dest / file.name
                os.link(file, target)
                moved.append(target)
    except BaseException:
        for target in moved:
            target.unlink(missing_ok=True)
        if not any(dest.iterdir()):
            dest.rmdir()
        raise


def verify(raw: bytes, dest: Path) -> None:
    """Reproduce from a separately supplied request. Never execute an imported workbook."""
    require_direct_path(dest)
    require(dest.is_dir(), "Missing study folder")
    saved = {p.name: p for p in dest.iterdir() if p.name != ".DS_Store"}
    require(all(not p.is_symlink() and p.is_file() for p in saved.values()), "Unexpected file in the study")
    require((dest / "request.json").read_bytes() == raw, "The request differs from the saved study")
    receipt = (dest / "receipt.json").read_bytes()
    recorded = json.loads(receipt)
    require(isinstance(recorded, dict) and set(saved) == set(recorded) | {"receipt.json"}, "Study inventory changed")
    for name, digest in recorded.items():
        require(sha256_file(saved[name]) == digest, "Changed study file")
    with TemporaryDirectory() as stage:
        folder = Path(stage)
        build(raw, folder)
        require(set(saved) == {p.name for p in folder.iterdir()}, "Unexpected study inventory")
        for file in sorted(folder.iterdir()):
            other = dest / file.name
            require(
                not other.is_symlink() and other.is_file() and sha256_file(other) == sha256_file(file),
                f"Missing or changed study file {file.name}",
            )
    require((dest / "receipt.json").read_bytes() == receipt, "Study changed during verification")


def main() -> None:
    """Keep the interface local and the console free of submitted commercial terms."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="action")
    commands.add_parser("fields", help="List supported inputs and units").add_argument(
        "--deal", type=int, required=True
    )
    for command in ("run", "verify"):
        sub = commands.add_parser(command)
        sub.add_argument("request", type=Path)
        sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "fields":
            print(encode(Release().fields(args.deal)))
            return
        raw = args.request.read_bytes()
        if args.action == "verify":
            verify(raw, args.out)
            print("Reproduced all saved case files. Review audit.md for financial exceptions.")
        else:
            run(raw, args.out)
            print("Created a private study. Start with memo.md and read the exceptions in audit.md.")
    except (OSError, ValueError, RuntimeError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
