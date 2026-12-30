# COMPUTE Community Library

Source and review queue for third-party LLFX. The library stays disabled before
COMPUTE 1.0. No user accounts, upload service or separate SDK are required.

- [Develop an effect](CONTRIBUTING.md)
- [Permanent ID registry](registry.json)
- [Publication and release checks](MAINTAINERS.md)
- [Minimal stereo trim](template/effect.c) and [manifest](template/module.json)
- [Suggest an effect](../../issues/new?template=suggest-an-effect.yml)

The reviewed catalog is generated as `modules/catalog.json` in the Pages
artifact. The checkout contains source only. The reserved test effect is never
included in the live catalog. All contributions here use [GPL-3.0-only](LICENSE).
The [upstream LLFX SDK](https://github.com/alexknip-volgastimme/compute-blackbox/tree/main/sdk/llfx)
retains its own licenses and exclusions.
