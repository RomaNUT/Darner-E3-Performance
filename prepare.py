"""Reproduce the two patched files from the pinned upstream tree."""
from pathlib import Path
import hashlib
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parent
REV = "ff37fe3ab4c2653c641c1792d7e5d363b0c464c4"
SHA = "b7c6b51e392f8756f3d5c603cc73bbc11697e599f6207e6e766854ac2e5381df"
URL = f"https://git.gtahub.st/TrustNo1/Darner/archive/{REV}.tar.gz"


def prepare(work):
    work.mkdir(parents=True, exist_ok=True)
    archive = work / "upstream.tar.gz"
    if not archive.exists():
        subprocess.run(["curl.exe" if sys.platform == "win32" else "curl",
                        "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                        "--retry", "3", "--max-time", "180", URL, "-o", str(archive)], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise SystemExit("Unexpected upstream archive. Check the pinned version and checksum.")
    if (work / "darner").exists():
        raise SystemExit("Use a fresh build directory.")
    with tarfile.open(archive) as source:
        source.extractall(work, filter="data")
    patch = ROOT / "trim4.patch"
    subprocess.run(["git", "apply", "--check", "--directory=darner", str(patch)], cwd=work, check=True)
    subprocess.run(["git", "apply", "--directory=darner", str(patch)], cwd=work, check=True)
    render = work / "darner/native/crates/darner-pc/src/render"
    for filename, marker in [("files.rs", "E3-Trim4 active"), ("files_card.rs", "fn snapshot_trim_batch")]:
        if marker not in (render / filename).read_text(encoding="utf-8"):
            raise SystemExit(f"Patch missing from {filename}")
    print("Verified upstream revision and applied Trim4.")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
