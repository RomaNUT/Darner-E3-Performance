# Darner E3 Performance

[![Windows build](https://github.com/RomaNUT/Darner-E3-Performance/actions/workflows/trim4.yml/badge.svg)](https://github.com/RomaNUT/Darner-E3-Performance/actions/workflows/trim4.yml)

An experimental community patch for [Darner](https://git.gtahub.st/TrustNo1/Darner).
Trim4 changes how the renderer retires unused RAM buffers that hold texture snapshots.
The aim is to reduce long frames. The effect on frame times still needs in-game testing.

[Журнал разработки на русском](docs/DEVLOG.md) · [Session data](docs/sessions.csv) · [Long frames in the baseline run](docs/p1-frames.csv)

## What changes

Every 250 ms the background worker can release up to four empty, unreferenced chunks
while the pool is within budget. A lowered budget takes priority. Explicit calls to
make room retain the upstream full trim. Four chunks are a count, not a byte or time limit.
Holding empty chunks longer can increase transient memory use.

[Read the complete patch](trim4.patch). Look for `E3-Trim4 active` in the native log.
The optional `host_cache` setting is independent. Keep it identical in both builds
when comparing frame times. The executable does not edit your cache preference.

## Try a build

Open [Actions](https://github.com/RomaNUT/Darner-E3-Performance/actions/workflows/trim4.yml),
choose a successful run and download the Windows x64 artifact while signed in.
Tagged previews appear under [Releases](https://github.com/RomaNUT/Darner-E3-Performance/releases).
Verify the executable against `SHA256SUMS`. These are unsigned experimental builds.

Use a separate test copy of a working Darner v2026.12.30.01 installation.
Close Darner, back up your profile, and put `darner-trim4.exe` beside the original
launcher in the test copy. Use your usual launch arguments and the matching D3D12
runtime (Agility SDK 1.620) from your existing setup. The launcher extracts its own
native files when run. Keep the original installation for rollback. Private launcher
scripts with pinned executable hashes may reject a different build.

No game installation, personal logs, player profiles, mods or vendor SDKs are needed
to build. To play, supply your own lawfully obtained game files. Upstream includes
its documented fixed benchmark fixture in the settings advisor. This project is
independent of the upstream maintainers and game publishers.

## Build from source

The repository tracks the patch and build scripts. The build downloads Darner at
[ff37fe3](https://git.gtahub.st/TrustNo1/Darner/commit/ff37fe3ab4c2653c641c1792d7e5d363b0c464c4)
and checks its SHA-256 before extraction. It fails on a mismatch.
The resulting archive includes upstream source, the patch, notices and build scripts.

Use PowerShell 7 on Windows x64 with Git, Python 3.12+, Rust via rustup, Visual
Studio 2022 C++ Build Tools, and the Windows SDK with DXC. From the project root run

```powershell
rustup toolchain install 1.98.1-x86_64-pc-windows-msvc --profile minimal
pwsh -File ./build.ps1
```

Output goes to `dist/`. The script prints the temporary build directory.
To reuse the distributed source archive offline, place it
at `e3-build/upstream.tar.gz` in a fresh temporary directory,
set `RUNNER_TEMP` accordingly and provide the locked Cargo dependencies locally.
Use `-TestOnly` to run the three pool tests with simulated D3D12 allocation.
These test lifetime and budget behavior. They cannot establish GPU performance.

## License

Darner and these changes are licensed under [GPL-3.0-or-later](LICENSE).
See [upstream notices](https://git.gtahub.st/TrustNo1/Darner/src/commit/ff37fe3ab4c2653c641c1792d7e5d363b0c464c4/NOTICE.md)
for attribution and third-party terms. Trim4 changes the periodic cleanup and adds
a regression test and log marker in December 2026.
