#!/usr/bin/env python3
import json
import tempfile
from pathlib import Path

from databom import create, verify


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "data"
    root.mkdir()
    (root / "rows.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (root / "meta.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
    manifest_path = Path(tmp) / "databom.json"
    manifest = create(root, manifest_path, source="https://example.test/data", license_id="CC0-1.0")
    assert manifest["file_count"] == 2
    csv_entry = next(item for item in manifest["files"] if item["path"] == "rows.csv")
    assert csv_entry["columns"] == ["id", "name"] and csv_entry["data_rows"] == 2
    assert verify(manifest_path, root) == []
    (root / "rows.csv").write_text("id,name\n1,Changed\n", encoding="utf-8")
    assert verify(manifest_path, root) == ["changed: rows.csv"]

print("DataBOM check passed")
