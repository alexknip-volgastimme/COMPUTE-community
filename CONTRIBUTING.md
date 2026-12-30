# Submit an effect

1. Read the [upstream SDK](https://github.com/alexknip-volgastimme/compute-blackbox/tree/main/sdk/llfx).
   Check [registry.json](registry.json) and coordinate a free ID with a maintainer.
   Use eight lowercase hexadecimal digits between `0x60000000` and `0x6fffffff`.
   Keep the same ID and directory through every release. Never take a retired ID.
2. Copy `template/` to `effects/your-slug/`. Use lowercase letters, digits and
   hyphens, beginning with a letter. Replace the test identity and attribution.
   Set a positive integer version, an SDK category, your HTTPS project URL,
   a short description and `"license": "GPL-3.0-only"`. Optional `developer` is a
   single line of up to 64 UTF-8 bytes. Omit the key to leave it blank.
3. Add a row to the registry in the same PR, for example
   `{"id":"0x60000001","slug":"your-slug","status":"active","version":1,"addedAt":"2026-12-01T00:00:00Z"}`.
   Use your actual UTC date. A reservation has version zero and no date.
   To update, increase the version in both places. Preserve the first date,
   stable parameter coordinates, presets and assignments. Document migrations.
4. Implement `effect.c`. Submit UTF-8 text only. Optional files are
   `module.ui.json`, local headers, a source `tail.c` for split processing and
   `NOTICE.md` for credits. Use the existing SDK headers, 48 kHz, ABI 1.4–1.6.
   Include the GPL-3.0-only SPDX line in source and headers. Do not include
   binaries, binary constants, archives, symlinks, submodules or build scripts.
5. Build locally with the pinned SDK from the repository root.

```sh
git clone https://github.com/alexknip-volgastimme/compute-blackbox.git ../compute-blackbox
git -C ../compute-blackbox checkout --detach "$(cat sdk-revision)"
JIELI_DEST="$PWD/build/jieli" sh ../compute-blackbox/tools/setup-toolchain.sh
export JIELI_TOOLCHAIN="$PWD/build/jieli/toolchain"
python3 ../compute-blackbox/sdk/llfx/build.py effects/your-slug/module.json effects/your-slug/effect.c build/preview.llfx
```

6. Test bypass, extreme settings, silence, stereo levels and changes during
   playback. Open a source PR against `main` and complete the template.
   A passing build is not permission to publish. Maintainers review DSP,
   safety, rights and compatibility before a separate manual release.

## Rights

Submit only complete corresponding source you may distribute under
GPL-3.0-only. Keep copyright and attribution notices. Document the provenance,
license and source of every borrowed component. No proprietary models, dumps,
unlicensed data, hidden dependencies or generated machine code. A license
string is only an automated check. The maintainer reviews actual rights and
the ability to reproduce the module from the submitted files.
