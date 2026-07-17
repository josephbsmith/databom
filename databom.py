#!/usr/bin/env python3
"""Generate and verify dataset bills of materials."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def structure(path: Path) -> dict[str, Any]:
    try:
        if path.suffix.lower() == ".csv":
            with path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.reader(handle)
                header = next(reader, [])
                return {"format": "csv", "columns": header, "data_rows": sum(1 for _ in reader)}
        if path.suffix.lower() == ".json":
            value = json.loads(path.read_text(encoding="utf-8"))
            result: dict[str, Any] = {"format": "json", "top_level": type(value).__name__}
            if isinstance(value, list):
                result["items"] = len(value)
            elif isinstance(value, dict):
                result["keys"] = sorted(value)
            return result
    except (OSError, UnicodeError, csv.Error, json.JSONDecodeError) as exc:
        return {"inspection_error": str(exc)}
    return {}


def files_under(root: Path, ignored: set[Path] | None = None) -> list[Path]:
    ignored = {path.resolve() for path in (ignored or set())}
    candidates = [root] if root.is_file() else [p for p in root.rglob("*") if p.is_file()]
    return sorted((p for p in candidates if p.resolve() not in ignored), key=lambda p: str(p))


def create(
    root: str | Path,
    out: str | Path,
    name: str | None = None,
    source: str | None = None,
    license_id: str | None = None,
) -> dict[str, Any]:
    root_path, out_path = Path(root), Path(out)
    if not root_path.exists():
        raise FileNotFoundError(root_path)
    base = root_path.parent if root_path.is_file() else root_path
    entries = []
    for path in files_under(root_path, {out_path}):
        entries.append(
            {
                "path": path.relative_to(base).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": digest(path),
                "media_type": mimetypes.guess_type(path.name)[0] or "application/octet-stream",
                **structure(path),
            }
        )
    manifest = {
        "schema": "databom/v1",
        "name": name or root_path.name,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "license": license_id,
        "files": entries,
        "file_count": len(entries),
        "total_bytes": sum(item["bytes"] for item in entries),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify(manifest_path: str | Path, root: str | Path) -> list[str]:
    manifest_file, root_path = Path(manifest_path), Path(root)
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    if manifest.get("schema") != "databom/v1":
        return ["unsupported manifest schema"]
    base = root_path.parent if root_path.is_file() else root_path
    expected = {item["path"]: item for item in manifest["files"]}
    actual_paths = {
        path.relative_to(base).as_posix(): path for path in files_under(root_path, {manifest_file})
    }
    problems = [f"missing: {name}" for name in sorted(set(expected) - set(actual_paths))]
    problems += [f"unexpected: {name}" for name in sorted(set(actual_paths) - set(expected))]
    for name in sorted(set(expected) & set(actual_paths)):
        path, item = actual_paths[name], expected[name]
        if path.stat().st_size != item["bytes"] or digest(path) != item["sha256"]:
            problems.append(f"changed: {name}")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("create")
    make.add_argument("root")
    make.add_argument("--out", default="databom.json")
    make.add_argument("--name")
    make.add_argument("--source")
    make.add_argument("--license", dest="license_id")
    check = commands.add_parser("verify")
    check.add_argument("manifest")
    check.add_argument("--root", required=True)
    args = parser.parse_args()
    if args.command == "create":
        result = create(args.root, args.out, args.name, args.source, args.license_id)
        print(f"wrote {result['file_count']} files to {args.out}")
    else:
        problems = verify(args.manifest, args.root)
        if problems:
            print("\n".join(problems))
            raise SystemExit(1)
        print("DataBOM verified")


if __name__ == "__main__":
    main()

