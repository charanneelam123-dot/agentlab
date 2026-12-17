from pathlib import Path
import hashlib
import zipfile
import urllib.request

p = Path("runtime.zip")
if not p.exists():
    urllib.request.urlretrieve(
        "https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.2/python-3.15.2-wasi_sdk-33.zip",
        p,
    )
if (
    hashlib.sha256(p.read_bytes()).hexdigest()
    != "b8a63559c56760bbdc310dedb74fd69d10bcbafae26b705bea0ad353ad256888"
):
    raise ValueError("Unexpected runtime digest")
zipfile.ZipFile(p).extractall("runtime")
