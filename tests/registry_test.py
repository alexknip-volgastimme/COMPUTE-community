"""Allocation lifecycle, source-only submissions and release policy."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from validate import history, ledger, manifest, parse

SPEC = json.loads((Path(__file__).resolve().parents[1] / "template/module.json").read_bytes())
ACTIVE = dict(id=SPEC["id"], slug="test-trim", version=1, status="active", addedAt="2026-01-01T00:00:00Z")


def registry(*records, official=()):
    return ledger(json.dumps(dict(format=1, entries=records)).encode(), official)


class TestCommunity(unittest.TestCase):
    def test_namespace(self):
        registry(ACTIVE, dict(ACTIVE, id="0x6fffffff", slug="last"))
        for ident in ["0x5fffffff", "0x70000000", "0x600000000", "0x6000000A"]:
            self.assertRaises(ValueError, registry, dict(ACTIVE, id=ident))
        self.assertRaises(ValueError, registry, ACTIVE, official=[0x60000000])
        self.assertRaises(ValueError, registry, ACTIVE, dict(ACTIVE, slug="other"))
        self.assertRaises(ValueError, registry, ACTIVE, dict(ACTIVE, id="0x60000001"))
        self.assertRaises(ValueError, parse, b'{"id":1,"id":2}')

    def test_lifecycle(self):
        first = registry(ACTIVE)
        second = registry(dict(ACTIVE, version=2))
        dead = registry(dict(ACTIVE, status="retired"))
        changed = {"test-trim"}
        history(first, second, changed)
        history(first, dead, changed)
        history(dead, dead, set())
        for old, new in [(first, first), (second, first), (first, {}), (dead, {}), (dead, second),
                         (first, registry(dict(ACTIVE, id="0x60000002", version=2)))]:
            self.assertRaises(ValueError, history, old, new, changed)

    def test_manifest(self):
        manifest(SPEC, ACTIVE)
        for key, value in [("version", True), ("version", 0), ("id", "0x60000001"), ("license", ""),
                           ("state_bytes", 0x3e001), ("project", "javascript:void(0)"),
                           ("abi_minor", 7), ("sample_rate", 96000), ("description", ""),
                           ("split", {"tail": "../scripts/worker.c"})]:
            self.assertRaises(ValueError, manifest, {**SPEC, key: value}, ACTIVE)


if __name__ == "__main__":
    unittest.main()
