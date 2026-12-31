# Review and publication

## Identity

The [registry](registry.json) is authoritative. Allocate one ID per effect.
Moving from reserved to active sets the first date and version. Retire a
module by deleting its source directory and changing the row to `retired`.
Preserve the slug, ID, last version and original date forever. A different
effect needs a fresh identity. Review the project before allowing ownership
changes. The validator compares the PR against its base and replays main
history for release.

The initial official inventory at `484033d4f02e1d322a9e6cbac18dc76b278c7af7`
contained 188 unique IDs across sources, current and compatibility catalogs,
and archived packages. They ranged from `0x41434554` to `0x5a52464d`.
The Community range avoids these, the generated NAM range beginning with
`0x3`, and older high-bit NAM IDs. Each verification reads the latest
official inventory independently of the [pinned SDK](sdk-revision).

## Trust boundary

Accept source changes only through pull requests. Require an up-to-date
branch, the verify check and owner review. Keep repository secrets empty.
Review changes to the builder, templates and workflow separately from
submissions. The source check intentionally rejects mixed PRs.
The base checkout supplies the validator, compiler selection and build
commands. Git exports regular, size-limited text blobs from the merge revision.
The runner prepares the upstream JieLi toolchain and both COMPUMULATOR targets
before mounting input read-only. The unprivileged container has no network,
credentials, writable host directories or publisher access. Its temporary
storage, CPU, file size, process count and memory are bounded.

Only generated LLFX pass through the upstream reader, CRC, ABI, identity and
memory checks. Strict COMPUMULATOR must see execution, positive slack and no
diagnostics on Recommended Legacy with MINIMAL and Modern with DMA 16.
Review output levels and state declarations manually. Model coverage cannot
prove native code safe on every input. The output contains versioned packages,
SHA-256, registry, matching source and license. Never install an author binary.

## Rehearsal

Use Python 3.12+, Rust/Cargo, Node 22+, Docker, Chromium and Python Playwright.
Install the pinned JieLi toolchain as in [the guide](CONTRIBUTING.md). Use a
second current official checkout for the inventory and the editor under test.
Use the pinned revision for ../compute-blackbox and set JIELI_TOOLCHAIN.
Run from this checkout.

```sh
python3 tests/registry_test.py
python3 tests/rehearsal.py ../compute-blackbox ../official ../official/web
```

The test creates temporary Git branches and merge commits for both versions,
runs the production builder and serves its output to Chromium. It simulates a
damaged directory entry for Repair. It tests both sources and viewports,
empty and unreachable catalogs, retirement, retaining installed copies and
rejection of an offered LLFX. It never writes to GitHub.
For a release rehearsal on main use the Actions dispatch with an empty SHA.

To check a locally generated FRAMESYNTH launch site in the virtual pedal,
run `python3 tests/editor.py ../official/web /path/to/site`. Set
`COMMUNITY_SCREENSHOTS` to an output directory for optional screenshots.

## Community Alpha publication

This release is independent of firmware releases. Configure GitHub Pages with GitHub Actions as its source and the
`github-pages` environment for main only. Set the owner as a required deployment reviewer.
For a solo owner who runs the workflow, allow the initiator to approve it.
Confirm the pinned public SDK revision and the catalog URL expected by
Sound Editor. Enable the `COMMUNITY_PUBLICATION` repository variable with the
value `enabled` only after release approval.

1. Review the submission, PR checks and rights. Merge the reviewed source only.
   Check the resulting full main revision. Confirm test-trim remains reserved. Run **Review and
   release LLFX** manually on main, entering that full SHA in **approve**.
2. Inspect the new build and approve the protected environment. Only the
   deploy job receives Pages permissions. It never checks out source or runs
   submitted code. PRs and ordinary pushes cannot publish.
3. Verify the deployed `modules/catalog.json`, cross-origin reads, each hash,
   downloadable sources and license. Check the listing in Sound Editor on both
   desktop and mobile. For rollback, dispatch a new
   reviewed revision that retires the affected entry or fixes it with a
   higher version. Never recycle IDs.
