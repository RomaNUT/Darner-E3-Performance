"""Validate the Windows launcher and the two embedded native components."""
import hashlib
from preload import checked, LIST, USUAL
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
if b"v2026.12.30.01-E3-1.2.0-RC1" not in exe:
    raise SystemExit("Missing build label")
for name in ["darner_native.dll", "darner-native.exe"]:
    part = windows_x64(Path("native-target") / target / name)
    if name.endswith(".dll") and any(token not in part for token in [b"E3-120-RC1", b"E3 pool release", b"E3 MARK", b"E3 pool counters"]):
        raise SystemExit("Missing patch marker")
    if name.endswith(".dll"):
        ids = checked(Path("usual.bin").read_bytes(), USUAL)
        if ids not in part or b"E3-RC2 preload" not in part:
            raise SystemExit("Missing RC2 preload or missing popularity table")
    blobs = (Path("launcher-target") / target / "build").glob(f"darner-*/out/packed/{name}.z")
    for blob in blobs:
        data = blob.read_bytes()
        if data in exe and zlib.decompress(data, -15) == part:
            break
    else:
        raise SystemExit(f"Missing or mismatched embedded {name}")
    print(f"Verified {name}")

table = checked(Path("render.pipelines").read_bytes(), LIST)
for packed in (Path("launcher-target") / target / "build").glob("darner-*/out/packed/render.pipelines.z"):
    blob = packed.read_bytes()
    if blob in exe and zlib.decompress(blob, -15) == table:
        break
else:
    raise SystemExit("Descriptor list absent from executable")
print("Confirmed RC2 marker, all 5,047 IDs and the descriptor table inside the shipped binaries")
root = Path(__file__).resolve().parent
out = root / "dist"
out.mkdir(exist_ok=False)
shutil.copyfile(launcher, out / "darner-trim4.exe")
shutil.copyfile("upstream.tar.gz", out / "Darner-v2026.12.30.01.tar.gz")
for filename in ["LICENSE", "trim4.patch", "README.md", "build.ps1", "prepare.py", "verify.py", "test_pool.py", "preload.py"]:
    shutil.copyfile(root / filename, out / filename)
for filename in ["usual.bin", "render.pipelines"]:
    shutil.copyfile(filename, out / filename)
for filename in ["NOTICE.md", "THIRD-PARTY-NOTICES.md", "CREDITS.md"]:
    shutil.copyfile(tree / filename, out / filename)
with (out / "SHA256SUMS").open("w", encoding="ascii", newline="\n") as hashes:
    for path in sorted(out.iterdir()):
        if path.name != "SHA256SUMS":
            print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name, sep="  ", file=hashes)
