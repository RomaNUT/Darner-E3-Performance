# Darner E3 Performance

[![Windows build](https://github.com/RomaNUT/Darner-E3-Performance/actions/workflows/trim4.yml/badge.svg)](https://github.com/RomaNUT/Darner-E3-Performance/actions/workflows/trim4.yml)

An experimental community patch for [Darner](https://git.gtahub.st/TrustNo1/Darner).
Trim4 changes how the renderer retires unused RAM buffers that hold texture snapshots.
The aim is to reduce long frames. The effect on frame times still needs in-game testing.

[Журнал разработки на русском](docs/DEVLOG.md) · [Session data](docs/sessions.csv) · [Long frames in the baseline run](docs/p1-frames.csv)

## Performance 1.2.0 RC1

Based on Trim4 RC2. The Windows artifact includes the executable and source package.
To enable the experiment, set the following variables in the launching process.
Keep the saved host cache setting at 1024 MiB. The options leave the saved preference intact.

| Option | Test | Control | Larger cache |
| --- | --- | --- | --- |
| DARNER_E3_REUSE | 1 | 0 | 1 |
| DARNER_E3_CACHE | 1024 | 1024 | 4096 |
| DARNER_E3_TTL | 30 | 30 | 90 |

Without options the control policy applies. Intermediate settings of 2048 MiB and
60 seconds are supported. The cache option overrides only a 1024 MiB menu choice.
The menu shows the saved value. Read the actual budget from the native log.
The extra capacity is allocated on demand with a 4 GiB physical and commit reserve.
Idle cleanup can retain empty 16 MiB blocks for reuse while both have 4 GiB free.
Shrinking the budget or explicit reclamation overrides retention. This can increase
resident memory, driver work and pressure. An empty pool need not shrink to zero.
A reuse counter tracks allocations in previously empty blocks, including immediate reuse.

Press Scroll Lock in the foreground to write an E3 MARK line. This also toggles the
system's Scroll Lock state. Compare E3 pool release timestamps and counters with mapping
stalls and frame times. drop_us is CPU time spent dropping the selected references.
GPU completion may be later. No gameplay or performance gain is asserted.
A bounded 256-entry diagnostic scan was adapted from Darner v2027.01.01.01.
The RT budget policy, renderer and distance settings remain on the December baseline.

## Trim4 RC2 · Extended Preload

This build keeps the December 30 renderer and its cache format. The build reuses
the matching upstream PSO identifiers and descriptor list. See [preload.py](preload.py)
for the exact release and SHA-256 checks. No upstream executable is run at build time.
The 5,047 identifiers describe candidates. The log reports how many match,
are already in local history, and are actually requested.

The default 8,192 limit can rise to 12,288 with at least 30 GiB of installed
and 10 GiB of available physical RAM at launch. An explicit pipeline limit
still wins. On a 32 GiB PC the normal preload target is 15/16 of the limit.
The first 7,680 personal entries retain priority. Beyond the original personal
preload, at most 64 additional requests are issued per batch, with 6 GiB of
available RAM reserved and an allowance for pending work. Supplemental submission
ends after 20 seconds or on memory pressure. This is a startup guard, not a
guarantee of free RAM during gameplay.

Successful waits of at least 50 ms feed a local, bounded file
`e3-wait50-v1.bin` next to `drawn.bin` for priority on later launches.
Check `E3-RC2 preload` in the native log. Keep the executable path, GPU driver
and cache directory stable. Darner may check or finish missing pipelines on launch.
There is no need to clear existing caches. The driver can invalidate them.

## Control policy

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
put the included `usual.bin` and `render.pipelines` alongside the archive,
set `RUNNER_TEMP` accordingly and provide the locked Cargo dependencies locally.
Use `-TestOnly` to run the seven simulated pool tests and three preload policy tests.
These test lifetime and budget behavior. They cannot establish GPU performance.

## License

Darner and these changes are licensed under [GPL-3.0-or-later](LICENSE).
See [upstream notices](https://git.gtahub.st/TrustNo1/Darner/src/commit/ff37fe3ab4c2653c641c1792d7e5d363b0c464c4/NOTICE.md)
for attribution and third-party terms. Trim4 changes the periodic cleanup and adds
a regression test and log marker in December 2026.
