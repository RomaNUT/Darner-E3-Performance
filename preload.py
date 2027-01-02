"""Reproduce the two data inputs of Darner v2026.12.30.01. No upstream code is executed."""
from pathlib import Path
import hashlib
import subprocess
import sys
import zlib

URL = "https://git.gtahub.st/TrustNo1/Darner/releases/download/v2026.12.30.01/darner.exe"
RELEASE = "10e2be88d255610645ba0de22007c2ef467d7689828574c399b92e1bae2d0713"
NATIVE = "ffcf2ec370157c77317954ac43c10fa9bd76036419c23902e5176ed521d72d90"
USUAL = "e6cf56cbfcb99044e0ae31a1cc2f5b2770525969104026d7e5aa9c21a5662951"
LIST = "4399f6dd99542d71bc5a6005cd1a050e39039e70608557315580cc03955e7f21"


def checked(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit("Incorrect release or preload input. No fallback to empty lists.")
    return data


def prepare(work):
    names, table = work / "usual.bin", work / "render.pipelines"
    if not (names.is_file() and table.is_file()):
        release = work / "base.exe"
        if not release.is_file():
            subprocess.run(["curl.exe" if sys.platform == "win32" else "curl",
                            "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                            "--retry", "3", "--max-time", "240", URL, "-o", str(release)], check=True)
        data = checked(release.read_bytes(), RELEASE)
        # Exact byte ranges only for the SHA-256 above. Upstream apps/darner/build.rs
        # embeds raw deflate members. Only the two public PSO data tables are reused.
        native = checked(zlib.decompress(data[0xc2f330:0x1767d21], -15), NATIVE)
        standard = checked(native[0x10cfd28:0x10e3898], USUAL)
        pipelines = checked(zlib.decompress(data[0xb6d660:0xc2f2df], -15), LIST)
        names.write_bytes(standard)
        table.write_bytes(pipelines)
    ids = checked(names.read_bytes(), USUAL)
    pipelines = checked(table.read_bytes(), LIST)
    if len(ids) != 5047 * 16 or len(set(ids[i:i+16] for i in range(0, len(ids), 16))) != 5047:
        raise SystemExit("Non-unique or truncated PSO names")
    if not pipelines.startswith(b"VICPSOS1"):
        raise SystemExit("Invalid descriptor list")
    print("Verified 5,047 unique usual IDs and matching upstream pipeline table.")
    render = work / "darner/native/crates/darner-pc/src/render"
    code = (render / "e3_preload.rs").read_text(encoding="utf-8")
    (work / "preload_test.rs").write_text("mod preload {\n" + code + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
