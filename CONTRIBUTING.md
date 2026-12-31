# Submit an effect

Send a **source-only pull request** to this repository. For an idea without code,
[open an issue](https://github.com/alexknip-volgastimme/COMPUTE-community/issues/new?template=suggest-an-effect.yml).

## Getting started

The [LLFX SDK](https://github.com/alexknip-volgastimme/compute-blackbox/tree/main/sdk/llfx)
and the [stereo trim example](template/effect.c) are all you need to start.
The example multiplies both channels by LEVEL. At the [default value](template/module.json)
of 75, the output amplitude is 75% of the input.

Fork this repository on GitHub, then use Linux with Git, Python 3.12+, curl and xz.
Replace YOUR-ACCOUNT with your fork's owner. These commands use the same SDK
revision and JieLi compiler as the review workflow.

```sh
git clone https://github.com/YOUR-ACCOUNT/COMPUTE-community.git
cd COMPUTE-community
git switch -c my-effect
git clone https://github.com/alexknip-volgastimme/compute-blackbox.git ../compute-blackbox
git -C ../compute-blackbox checkout --detach "$(cat sdk-revision)"
JIELI_DEST="$PWD/build/jieli" sh ../compute-blackbox/tools/setup-toolchain.sh
export JIELI_TOOLCHAIN="$PWD/build/jieli/toolchain"
mkdir -p effects
cp -R template effects/my-effect
python3 ../compute-blackbox/sdk/llfx/build.py effects/my-effect/module.json effects/my-effect/effect.c build/preview.llfx
```

This first local preview uses the test identity. Replace it before sharing.
See [FRAMESYNTH](effects/framesynth) for an effect with a custom UI, attribution
and third-party notices. To rebuild it, use its directory in the last command.

## Choose a permanent identity

Check [registry.json](registry.json) and open an issue to agree on a free ID
with the maintainer. Use eight lowercase hexadecimal digits in
`0x60000000`–`0x6fffffff`. Never reuse reserved, active or retired identities.
`0x60000000` belongs to test-trim and `0x60000001` to FRAMESYNTH.
Use a short directory name starting with a lowercase letter, then lowercase
letters, digits or hyphens, at most 48 characters.

Set the same ID and positive integer version in the manifest and the registry.
Add a row to the entries array, substituting your agreed ID, directory name
and actual UTC date for this example. If the owner already reserved your ID,
update that row in place.

```json
{"id":"0x60000002","slug":"my-effect","status":"active","version":1,"addedAt":"2026-12-31T00:00:00Z"}
```

## Write the effect

Keep one directory under `effects/` for the lifetime of the effect.

| File | Contents |
| --- | --- |
| `module.json` | ID, version, name, [category tag](https://github.com/alexknip-volgastimme/compute-blackbox/blob/main/sdk/llfx/categories.json), ABI minor 4–6, state bytes, latency in frames and controls |
| `effect.c` | The 48 kHz processing entry point using the SDK's llfx.h |
| `module.ui.json` | Optional control layout and visibility rules |
| Local `.h` files, `tail.c` | Optional helpers and a declared split-processing tail |
| `NOTICE.md` | Credits, third-party terms and provenance where applicable |

Add a short musical `description`, an HTTPS `project` link and
`"license": "GPL-3.0-only"`. The optional **Developer** field comes from
`"developer": "Your Name"` in module.json. Use one nonblank line of at most
64 UTF-8 bytes or omit the key. It is embedded in the LLFX and shown in Details.

For each parameter, choose a name, minimum, maximum, step, default and enough
bits to represent the range. Keep the packed layout consistent with the C
reader. The example uses seven bits for 0–100. See the [control reference](https://github.com/alexknip-volgastimme/compute-blackbox/blob/main/sdk/llfx/CONTROLS.md).
Declare actual storage per instance and any required execution features.

## Test and open a PR

1. Rebuild with the command above after your edits. Check silence, bypass,
   peaks, stereo balance, extreme settings and parameter changes. To check the
   controls without hardware, open [Demo Editor](https://alexknip-volgastimme.github.io/compute-blackbox/demo.html),
   choose Library → Import LLFX / NAM and load your local build. The virtual
   pedal does not process audio. Use [COMPUMULATOR](https://github.com/alexknip-volgastimme/compute-blackbox/blob/main/docs/COMPUMULATOR.md)
   for execution and timing.
2. Run `python3 tests/registry_test.py` for the validator tests. Stage only
   `registry.json` and your effect directory. Use regular UTF-8 text with
   `// SPDX-License-Identifier: GPL-3.0-only` in the first five lines of C
   and header files. Leave out binaries, precompiled constants, archives,
   symlinks, submodules and build scripts.
3. Commit, push to your fork and open a PR against `main`. Complete the
   template with controls, levels, resources, test evidence and untested cases.
   Keep unrelated tooling or documentation edits separate.
4. The trusted workflow checks the registry against official and historical
   IDs, builds from source in isolation and checks ABI, metadata, memory,
   package integrity and execution on Legacy and Modern. Respond to findings
   on the same PR. The owner reviews rights, sound, safety and compatibility.
   Passing CI and merging do not publish a package. A [separate release](MAINTAINERS.md)
   requires the reviewed revision and deployment approval.

## Updates and rights

Increase the version in both files for every update. Keep the ID, slug, first
`addedAt`, parameter coordinates, presets and assignments stable. Document
any migration. A retired ID stays allocated forever.

Submit complete corresponding source you may distribute under GPL-3.0-only.
Preserve copyright and attribution notices. Document the provenance, license
and source of every borrowed component. Exclude proprietary models, dumps,
unlicensed data, hidden dependencies and generated machine code.
