# DataBOM

Create and verify a portable bill of materials for a dataset or corpus. The manifest records every
file's path, byte size, SHA-256 digest, media type, and lightweight structural metadata for CSV and
JSON files.

## Run

```sh
python3 databom.py create path/to/dataset --out databom.json --name example-corpus
python3 databom.py verify databom.json --root path/to/dataset
```

Verification fails on missing, changed, or unexpected files. The manifest deliberately records
provenance and licensing as user-supplied fields; it does not guess either from filenames.

```sh
python3 databom.py create data --out databom.json \
  --source https://example.org/dataset --license CC-BY-4.0
```

## Check

```sh
python3 test_databom.py
```

