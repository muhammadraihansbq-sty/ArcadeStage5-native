# Initial D Arcade Stage 5 — PC Port (clean source)

This repository contains the clean PC-port source layer: the Windows launcher,
Linux Loader configuration/scripts, supporting Rust experiments, patches, and
documentation.

It does **not** contain Initial D game data. You must supply your own legally
obtained Initial D Arcade Stage 5 dump. The package layout, build steps,
controls, save/card notes, custom-music notes, troubleshooting, and update
instructions are documented in:

- [`launcher/README_PORT.md`](launcher/README_PORT.md) — main EN/ID guide
- [`linuxloader/README_ID5.md`](linuxloader/README_ID5.md) — Linux Loader notes

## Repository hygiene

The following are intentionally excluded from Git:

- the original game dump (`original/`, `dump/`, ELF/CRD/AFS game files);
- temporary captures, logs, screenshots, and local experiment output;
- build caches and generated binaries (`target/`, PyInstaller output, etc.);
- release ZIP/Setup artifacts (publish those as GitHub Release assets);
- the bundled third-party Linux Loader runtime binaries.

Local Linux Loader source changes are preserved as
[`patches/linuxloader-local-changes.patch`](patches/linuxloader-local-changes.patch)
instead of vendoring the whole upstream `ll-src/` checkout.

## Updating

Once a GitHub Release is published with
`AS5Launcher-Port-Setup-<version>.exe` attached, launcher versions from 0.3.6
onward can use the in-launcher **UPDATE** button to download, install, and
reopen the newer version automatically.
