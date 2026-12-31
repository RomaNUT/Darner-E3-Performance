"""Validate the Windows launcher and the two embedded native components."""
import hashlib
from pathlib import Path
import shutil
import zlib

target = Path("x86_64-pc-windows-msvc/release")
tree = Path("darner")
launcher = Path("launcher-target") / target / "darner.exe"


def windows_x64(path):
    data = path.read_bytes()
    offset = int.from_bytes(data[60:64], "little")
    if data[:2] != b"MZ" or data[offset:offset+6] != b"PE\0\0d\x86" or data[offset+24:offset+26] != b"\x0b\x02":
        raise SystemExit(f"Not a Windows x64 image: {path}")
    return data


exe = windows_x64(launcher)
if b"v2026.12.30.01-E3-Trim4" not in exe:
    raise SystemExit("Missing build label")
for name in ["darner_native.dll", "darner-native.exe"]:
    part = windows_x64(Path("native-target") / target / name)
    if name.endswith(".dll") and b"E3-Trim4 active" not in part:
        raise SystemExit("Missing patch marker")
    blobs = (Path("launcher-target") / target / "build").glob(f"darner-*/out/packed/{name}.z")
    for blob in blobs:
        data = blob.read_bytes()
        if data in exe and zlib.decompress(data, -15) == part:
            break
    else:
        raise SystemExit(f"Missing or mismatched embedded {name}")
    print(f"Verified {name}")

root = Path(__file__).resolve().parent
out = root / "dist"
out.mkdir(exist_ok=False)
shutil.copyfile(launcher, out / "darner-trim4.exe")
shutil.copyfile("upstream.tar.gz", out / "Darner-v2026.12.30.01.tar.gz")
for filename in ["LICENSE", "trim4.patch", "README.md", "build.ps1", "prepare.py", "verify.py", "test_pool.py"]:
    shutil.copyfile(root / filename, out / filename)
for filename in ["NOTICE.md", "THIRD-PARTY-NOTICES.md", "CREDITS.md"]:
    shutil.copyfile(tree / filename, out / filename)
with (out / "SHA256SUMS").open("w", encoding="ascii", newline="\n") as hashes:
    for path in sorted(out.iterdir()):
        if path.name != "SHA256SUMS":
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name, sep="  ", file=hashes)
