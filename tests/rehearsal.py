"""Rehearse two source PR merges and removal in disposable Git history."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from validate import stage


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, "-c", "user.name=Local test",
                                    "-c", "user.email=test@example.invalid", *args], text=True).strip()


def rehearse(repo, sdk, official, editor, work):
    git(repo, "init", "-q", "-b", "main")
    shutil.copy(ROOT / "LICENSE", repo)
    row = dict(id="0x60000000", slug="test-trim", status="reserved", version=0)

    def commit(title):
        (repo / "registry.json").write_text(json.dumps(dict(format=1, entries=[row])))
        git(repo, "add", "--", ".")
        git(repo, "commit", "-qm", title)

    commit("Reserve fixture identity")
    src = repo / "effects/test-trim"
    for version in (1, 2):
        branch = f"proposal-{version}"
        base = git(repo, "rev-parse", "HEAD")
        git(repo, "switch", "-qc", branch)
        if version == 1:
            shutil.copytree(ROOT / "template", src)
        else:
            file = src / "module.json"
            spec = json.loads(file.read_bytes())
            spec["version"] = version
            spec["parameters"][0]["default"] = 80
            file.write_text(json.dumps(spec))
        row.update(status="active", version=version, addedAt="2026-01-01T00:00:00Z")
        commit("Submit source")
        git(repo, "switch", "-q", "main")
        git(repo, "merge", "--no-ff", "-qm", "Simulated PR merge", branch)
        candidate = work / f"source-{version}"
        stage(repo, base, official, candidate)
        stage(repo, git(repo, "rev-parse", "HEAD"), official, work / f"release-{version}")
        subprocess.run(["bash", ROOT / "tools/build.sh", sdk, candidate, work / f"v{version}"], check=True)

    subprocess.run([sys.executable, ROOT / "tests/editor.py", editor, work / "v1", work / "v2"], check=True)
    base = git(repo, "rev-parse", "HEAD")
    shutil.rmtree(src)
    row["status"] = "retired"
    commit("Retire the ID")
    stage(repo, base, official, work / "retired")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "offered.llfx").write_bytes((work / "v1/modules/test-trim-v1.llfx").read_bytes())
    commit("Reject binary")
    try:
        stage(repo, base, official, work / "invalid")
    except ValueError as error:
        if "source-only" not in str(error):
            raise
    else:
        raise AssertionError("accepted an author binary")
    print("PASS source proposals, both release histories, retirement and binary refusal")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("sdk", type=Path)
    cli.add_argument("official", type=Path)
    cli.add_argument("editor_web", type=Path)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        repo = work / "candidate"
        repo.mkdir()
        rehearse(repo, args.sdk.resolve(), args.official.resolve(), args.editor_web.resolve(), work)
