"""已发布采集集合的离线读取与整行比较；不导入tools或读取raw/pass。"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
from response_contract import load_json_bytes


def same_data(left: object, right: object) -> bool:
    return json.dumps(left, sort_keys=True, ensure_ascii=True, allow_nan=False) == json.dumps(right, sort_keys=True, ensure_ascii=True, allow_nan=False)


def load_collection(
    path: Path,
    endpoint: str,
    *,
    format: str = "ads-fixtures-v3",
) -> tuple[dict[str, object], dict[str, dict[str, object]], dict[str, dict[str, object]]]:
    root = path.parent
    manifest = load_json_bytes(path.read_bytes())
    assert manifest["source"] == "local_raw" and manifest["endpoint"] == endpoint
    assert manifest["format"] == format
    records, responses = {}, {}
    for record in manifest["samples"]:
        assert record["label"] not in records and record["http_status"] == 200
        path = root / record["fixture"]
        assert not path.is_symlink() and path.resolve().is_relative_to(root.resolve())
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == record["sha256"]
        fixture = load_json_bytes(data)
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == endpoint
        records[record["label"]], responses[record["label"]] = record, fixture["response"]
    return manifest, records, responses


def validate_fixture_inventory(
    manifest: dict[str, object],
    responses: dict[str, object],
    prefix: str,
) -> None:
    """Check public manifest bindings without a private collection registry."""
    from response_contract import ContractError

    samples = manifest["samples"]
    if not isinstance(samples, list):
        raise ContractError("difference", ["fixture manifest samples must be a list"])
    labels: set[str] = set()
    for sample in samples:
        if not isinstance(sample, dict):
            raise ContractError("difference", ["invalid fixture manifest entry"])
        label = sample.get("label")
        if type(label) is not str or label in labels or sample.get("fixture") != f"{prefix}-{label}.json":
            raise ContractError("difference", ["fixture label and filename do not correspond"])
        labels.add(label)
    if labels != responses.keys():
        raise ContractError("difference", ["fixture inventory does not match the response set"])
