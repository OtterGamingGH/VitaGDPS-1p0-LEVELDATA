#!/usr/bin/env python3
"""Regenerate the seven archived Neptune v2 levels and verify portal-only changes.

Use after changing the deterministic converter. All original GMD exports remain untouched.
The script refuses to accept a non-target change in any level's geometry or metadata.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

IDS = [59767, 61982, 65106, 71485, 77879, 79275, 87960]
TARGET = {
    61982: {"old_x": "20715", "new_x": "20700", "y": "74", "object": "11"},
    79275: {"old_x": "22951", "new_x": "22936", "y": "76", "object": "11"},
}
ROOT = Path("levels")
INDEX = ROOT / "index.json"
REPORT = Path("conversion-reports/neptune-v2.json")


def pairs(s):
    v = s.split(",")
    if len(v) % 2:
        raise AssertionError("Invalid pair count")
    result = dict(zip(v[::2], v[1::2]))
    if len(result) * 2 != len(v):
        raise AssertionError("Duplicated object property")
    return result


def compare_level(level_id, old, new):
    # All metadata, including original creator attribution, must match exactly.
    assert set(old) == set(new), f"{level_id}: metadata fields changed"
    for field in old:
        if field != "data":
            assert old[field] == new[field], f"{level_id}: {field} changed"
    o_rows, n_rows = old["data"].split(";"), new["data"].split(";")
    assert len(o_rows) == len(n_rows), f"{level_id}: object count changed"
    edits = [(i, pairs(a), pairs(b)) for i, (a, b) in enumerate(zip(o_rows, n_rows))
             if a != b]
    if level_id not in TARGET:
        assert not edits, f"{level_id}: unexpected geometry change"
        return
    assert len(edits) == 1, f"{level_id}: expected exactly one geometry change"
    i, before, after = edits[0]
    target = TARGET[level_id]
    assert before["1"] == after["1"] == target["object"], f"{level_id}: wrong portal ID"
    assert before["2"] == target["old_x"] and after["2"] == target["new_x"], f"{level_id}: unexpected X"
    assert before["3"] == after["3"] == target["y"], f"{level_id}: unexpected Y"
    before["2"] = target["new_x"]
    assert before == after, f"{level_id}: properties other than X changed"
    print(f"Verified level {level_id}: portal at object row {i}, X {target['old_x']} -> {target['new_x']}",flush=True)


def main():
    old_index = json.loads(INDEX.read_text())
    old_report = json.loads(REPORT.read_text())
    old_catalog = (ROOT / "catalog.txt").read_bytes()
    archived = {}
    original_files = {}
    for level_id in IDS:
        path = ROOT / f"{level_id}.json"
        archived[level_id] = json.loads(path.read_text())
        original_files[level_id] = {
            "json": path.read_bytes(),
            "gd1": (ROOT / f"{level_id}.gd1").read_bytes(),
        }
    previous_ids = {row["id"] for row in old_index}
    assert all(str(i) in previous_ids for i in IDS)
    originals = {i: (Path("sources/neptune-v2") / f"{i}.gmd").read_bytes() for i in IDS}
    last_report = {entry["originalId"]: entry for entry in old_report}

    # Create a clean catalogue without just these seven IDs so that the normal
    # converter can refuse overwrite and regenerate its artifacts atomically.
    ID_STRINGS = {str(i) for i in IDS}
    baseline = [row for row in old_index if row["id"] not in ID_STRINGS]
    INDEX.write_text(json.dumps(baseline, separators=(",", ":"), ensure_ascii=False)+"\n")
    for level_id in IDS:
        (ROOT / f"{level_id}.json").unlink()
        (ROOT / f"{level_id}.gd1").unlink()

    subprocess.run([sys.executable,"tools/convert_neptune_v2.py"], check=True)

    latest = json.loads(INDEX.read_text())
    assert len(latest) == len(old_index), "Index entry count unexpectedly changed"
    assert [row["id"] for row in latest] == [row["id"] for row in old_index], "Index order changed"
    for before, after in zip(old_index,latest):
        allowed = {"digest"} if before["id"] in {"61982","79275"} else set()
        for key in set(before)|set(after):
            if key not in allowed:
                assert before.get(key) == after.get(key), f"Unexpected metadata change {before['id']}:{key}"

    for level_id in IDS:
        new = json.loads((ROOT / f"{level_id}.json").read_text())
        compare_level(level_id, archived[level_id], new)
        if level_id not in TARGET:
            for ext in ("json","gd1"):
                assert original_files[level_id][ext] == (ROOT / f"{level_id}.{ext}").read_bytes(), \
                       f"{level_id}: unrelated file changed"
    new_report = {entry["originalId"]: entry for entry in json.loads(REPORT.read_text())}
    for level_id in IDS:
        if level_id not in TARGET:
            assert new_report[level_id] == last_report[level_id], f"{level_id}: unrelated report changed"
        else:
            report = new_report[level_id]
            modifications = [p for p in report["padsToPortals"] if p.get("shiftX")]
            assert len(modifications) == 1, f"{level_id}: wrong pad count"
            assert modifications[0]["shiftX"] == -15
            assert str(modifications[0]["finalX"]) == TARGET[level_id]["new_x"]

    for level_id in IDS:
        assert (Path("sources/neptune-v2") / f"{level_id}.gmd").read_bytes() == originals[level_id]
    # The catalog is text-only; moving portals cannot change its title/author list.
    assert (ROOT/"catalog.txt").read_bytes() == old_catalog
    print("PASS: exactly two inverted gravity portals moved 15 units left; no other geometry modified.",flush=True)


if __name__ == "__main__":
    main()
