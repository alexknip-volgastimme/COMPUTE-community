"""Validate the complete Community tree and compare allocations with the PR base."""
import argparse
import datetime
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def parse(data):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "duplicate JSON key")
        return obj
    def reject_constant(value):
        raise ValueError(f"invalid JSON number {value}")

    return json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)


def official_ids(root):
    ids = set()
    for name in ("web/modules", "web/compat/abi14", "archive/llfx/legacy"):
        catalog = parse((root / name / "catalog.json").read_bytes())
        rows = catalog["modules"]
        require(catalog["format"] == 1 and rows and len({m["id"] for m in rows}) == len(rows),
                f"{name}: invalid official catalog")
        ids.update(m["id"] for m in rows)
    for path in (root / "modules").rglob("*.json"):
        spec = parse(path.read_bytes())
        if isinstance(spec, dict) and "id" in spec and "parameters" in spec:
            ids.add(int(str(spec["id"]), 0))
    for folder in ("web", "archive"):
        for path in (root / folder).rglob("*.llfx"):
            image = path.read_bytes()
            if image.startswith(b"LLFX"):
                ids.add(int.from_bytes(image[12:16], "little"))
    require(not any(0x60000000 <= i <= 0x6fffffff for i in ids), "Official ID in Community range")
    return ids


def ledger(data, official):
    doc = parse(data)
    require(set(doc) == {"format", "entries"} and doc["format"] == 1 and
            isinstance(doc["entries"], list), "invalid registry format")
    rows, used = {}, set(official)
    for row in doc["entries"]:
        slug, status, version = row["slug"], row["status"], row["version"]
        require(re.fullmatch(r"[a-z][a-z0-9-]{0,47}", slug) and slug not in rows, "invalid or duplicate slug")
        require(re.fullmatch(r"0x6[0-9a-f]{7}", row["id"]), f"{slug}: ID outside Community range")
        ident = int(row["id"], 16)
        require(ident not in used, f"{slug}: duplicate LLFX ID")
        require(status in ("reserved", "active", "retired") and type(version) is int and
                0 <= version <= 0xffffffff and (status != "active" or version > 0) and
                (status != "reserved" or version == 0), f"{slug}: invalid status or version")
        fields = {"slug", "status", "id", "version"}
        if version:
            fields.add("addedAt")
            datetime.datetime.strptime(row["addedAt"], "%Y-%m-%dT%H:%M:%SZ")
        require(set(row) == fields, f"{slug}: unexpected registry fields")
        rows[slug] = row
        used.add(ident)
    return rows


def history(before, after, changed):
    for slug, old in before.items():
        new = after.get(slug)
        require(new and new["id"] == old["id"], f"{slug}: keep every allocation including retired IDs")
        if old["status"] == "retired":
            require(new == old, f"{slug}: retired allocation")
        if old["status"] == "active":
            require(new["status"] != "reserved" and new["addedAt"] == old["addedAt"], f"{slug}: changed identity")
            if new["status"] == "retired" or slug not in changed:
                require(new["version"] == old["version"], f"{slug}: version without source change")
            else:
                require(new["version"] > old["version"], f"{slug}: increase module version")


def manifest(spec, row):
    slug = row["slug"]
    require(spec["id"] == row["id"] and type(spec["version"]) is int and
            spec["version"] == row["version"], f"{slug}: registry mismatch")
    require(type(spec["abi_minor"]) is int and spec["abi_minor"] in (4, 5, 6)
            and spec.get("sample_rate", 48000) == 48000, f"{slug}: unsupported ABI or sample rate")
    require(type(spec["state_bytes"]) is int and 0 <= spec["state_bytes"] <= 0x3e000 and
            type(spec["latency_frames"]) is int and 0 <= spec["latency_frames"] <= 65535,
            f"{slug}: invalid resource declaration")
    require(isinstance(spec["parameters"], list) and isinstance(spec["category"], str) and
            isinstance(spec["name"], str) and 0 < len(spec["name"].strip()) <= 80,
            f"{slug}: invalid module metadata")
    require(spec["license"] == "GPL-3.0-only", f"{slug}: missing or unsupported license")
    require(isinstance(spec["description"], str) and spec["description"].strip() and
            len(spec["description"].encode()) <= 1000, f"{slug}: supply a short description")
    url = urlsplit(spec["project"])
    require(url.scheme == "https" and url.hostname and url.username is None and
            not re.search(r"[\\\s\x00-\x1f]", spec["project"]), f"{slug}: HTTPS project URL required")
    # The SDK reads additional files only for split effects. Permit a local C tail,
    # never precompiled constants, arbitrary paths or external build instructions.
    if "split" in spec:
        require(spec["split"].get("tail") == "tail.c" and "constants" not in spec["split"],
                f"{slug}: only source tails are supported")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args])


def stage(repo, base, official, out):
    """Export regular text blobs only. No PR tools, workflow files or git metadata."""
    ids = official_ids(official)
    info = git(repo, "ls-tree", "HEAD", "--", "registry.json").decode()
    require(info.startswith("100644 blob "), "registry must be a regular file")
    files = git(repo, "ls-tree", "-r", "--name-only", "-z", "HEAD").decode().split("\0")
    require(not any(f.lower().endswith((".llfx", ".elf", ".bin", ".o", ".a", ".so", ".fwsc", ".zip"))
                    for f in files), "source-only repository required")
    rows = ledger(git(repo, "show", "HEAD:registry.json"), ids)
    changes = git(repo, "diff", "--name-only", "--no-renames", "-z", base, "HEAD").decode().split("\0")[:-1]
    allowed = r"effects/([a-z][a-z0-9-]{0,47})/(module(?:\.ui)?\.json|effect\.c|tail\.c|[a-z0-9_-]+\.h|NOTICE\.md)"
    changed = set()
    for path in changes:
        if path != "registry.json":
            match = re.fullmatch(allowed, path)
            require(match, f"source-only pull request required: {path!r}")
            changed.add(match[1])
    history(ledger(git(repo, "show", base + ":registry.json"), ids), rows, changed)
    # A release dispatch has no PR diff. Replay the first-parent changes so
    # a direct edit cannot erase a retired ID or publish a stale version.
    if base == git(repo, "rev-parse", "HEAD").decode().strip():
        commits = git(repo, "log", "--first-parent", "--reverse", "--format=%H", "--",
                      "registry.json", "effects").decode().splitlines()
        previous = {}
        for rev in commits:
            current = ledger(git(repo, "show", rev + ":registry.json"), ids)
            names = []
            if previous:
                names = git(repo, "diff", "--name-only", "--no-renames", rev + "^1", rev,
                            "--", "effects").decode().splitlines()
            history(previous, current, {name.split("/")[1] for name in names})
            previous = current
    out.mkdir(parents=True, exist_ok=False)
    (out / "registry.json").write_bytes(git(repo, "show", "HEAD:registry.json"))
    (out / "LICENSE").write_bytes(git(repo, "show", "HEAD:LICENSE"))
    require((out / "LICENSE").read_bytes() == (official / "LICENSE").read_bytes(), "GPL license text missing")
    for item in git(repo, "ls-tree", "-rz", "HEAD", "--", "effects").decode().split("\0")[:-1]:
        info, path = item.split("\t", 1)
        match = re.fullmatch(allowed, path)
        require(info.startswith("100644 blob ") and match, f"not regular source: {path!r}")
        require(rows[match[1]]["status"] == "active", "unregistered source")
        require(int(git(repo, "cat-file", "-s", info.split()[2])) <= 524288, "source file too large")
        data = git(repo, "show", "HEAD:" + path)
        text = data.decode("utf-8")
        require(text.strip() and not re.search(r"[\x00-\x08\x0b-\x1f]", text.replace("\r", "")), "binary or empty source")
        target = out / path
        if target.suffix in (".c", ".h"):
            require("// SPDX-License-Identifier: GPL-3.0-only" in text.splitlines()[:5], f"{path}: missing SPDX")
        if target.suffix == ".json":
            parse(data)
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(data)
    for slug, row in rows.items():
        if row["status"] != "active":
            continue
        directory = out / "effects" / slug
        spec = parse((directory / "module.json").read_bytes())
        manifest(spec, row)
        require((directory / "effect.c").is_file(), f"{slug}: missing source")
        require(("split" in spec) == (directory / "tail.c").is_file(), f"{slug}: tail source mismatch")
    print(f"Checked {len(ids)} official IDs and {len(rows)} Community registry entries")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("repo", type=Path)
    cli.add_argument("base")
    cli.add_argument("official", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    stage(args.repo, args.base, args.official, args.out)
