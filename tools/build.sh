#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Arguments: pinned upstream checkout, validated source tree, fresh output directory.
set -euo pipefail
sdk=$(realpath "$1")
input=$(realpath "$2")
site=$(realpath -m "$3")
here=$(dirname "$(realpath "$0")")
outer=$(mktemp -d)
trap 'rm -rf "$outer"' EXIT
work="$outer/inputs"
mkdir "$work"
: "${JIELI_TOOLCHAIN:?Run the upstream setup-toolchain.sh first}"
image=node:22-trixie@sha256:797b650165d4bcb42a5b09cf1322cd75269a46d9aa4c7dcfae4442f30b0380ea
# Bootstrap only trusted dependencies here. Never copy a checkout, .git, a
# Docker socket, runner variables, credentials or author build scripts.
mkdir -p "$work/upstream"/{sdk,tools,web/firmware}
cp -rL "$JIELI_TOOLCHAIN" "$work/toolchain"
cp -r "$sdk/sdk/llfx" "$work/upstream/sdk/"
cp "$sdk/tools/compumulator.sh" "$sdk/tools/pxpkg.py" "$work/upstream/tools/"
cp -r "$sdk/tools/compumulator" "$work/upstream/tools/"
cp "$sdk/web/"{*.js,package.json} "$work/upstream/web/"
version=$(cd "$sdk" && node --input-type=module -e 'import {defaultVersion} from "./web/catalog.js"; console.log(defaultVersion)')
cp -r "$sdk/web/firmware/$version" "$work/upstream/web/firmware/"
(cd "$sdk" && python3 - "$work" <<'PY'
from pathlib import Path
from tools.compumulator.build import binary, BUILD
import shutil, sys
for modern in (False, True):
    exe = binary(modern)
    dest = Path(sys.argv[1]) / "cache" / exe.relative_to(BUILD)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(exe, dest)
PY
)
cp "$here/catalog.mjs" "$work/"
cp -r "$input" "$work/input"
chmod -R a+rX "$work"/*
# No writable host mounts. Copy out regular files only after successful checks.
mkdir "$site"
chmod 711 "$work"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --user 65534:65534 --pids-limit 96 --memory 2g --cpus 2 --ulimit fsize=134217728:134217728 \
  --tmpfs /tmp:rw,exec,nosuid,nodev,size=512m --mount type=bind,src="$work",dst=/inputs,readonly \
  --tmpfs /site:rw,noexec,nosuid,nodev,size=256m \
  "$image" env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/tmp LANG=C.UTF-8 JIELI_TOOLCHAIN=/inputs/toolchain sh -ec '
    cp -R /inputs/upstream /tmp/compute
    mkdir /tmp/compute/build
    cp -R /inputs/cache /tmp/compute/build/compumulator
    node /inputs/catalog.mjs /tmp/compute /inputs/input /site >&2
    tar -C /site -cf - .
  ' > "$outer/output.tar"
python3 - "$outer/output.tar" "$site" <<'PY'
import sys, tarfile
from pathlib import PurePosixPath
with tarfile.open(sys.argv[1]) as archive:
    for item in archive:
        path = PurePosixPath(item.name)
        if path.is_absolute() or ".." in path.parts or not (item.isfile() or item.isdir()):
            raise ValueError("unexpected build output")
        archive.extract(item, sys.argv[2], filter="data")
PY
cp "$here/index.html" "$site/index.html"
