"""Fail closed on unexpected packages, known OSV advisories or floating actions."""
from importlib import metadata
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import Request, urlopen

from install_freetype import VERSION

ROOT = Path(__file__).resolve().parents[1]


def canonical(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def locked():
    packages = {}
    for file in ("tools/package.txt", "tools/requirements.txt", "tests/requirements.txt",
                 "tests/fontbakery.txt"):
        text = (ROOT / file).read_text("utf8").replace("\\\n", " ")
        for line in text.splitlines():
            if not line or line in ("--require-hashes", "--only-binary=:all:") or line.startswith("-r "):
                continue
            match = re.fullmatch(r"([\w.-]+)==([\w.]+)(?:\s+--hash=sha256:[a-f0-9]{64})+", line)
            if not match:
                raise ValueError(f"Invalid locked dependency in {file}: {line}")
            name, version = match.groups()
            key = canonical(name)
            if key in packages:
                raise ValueError(f"Duplicate lock for {name}")
            packages[key] = version
    return packages


def main():
    import freetype
    if sys.prefix == sys.base_prefix or ".".join(map(str, freetype.version())) != VERSION:
        raise SystemExit("Recreate the virtual environment and install patched FreeType")
    if not Path(freetype.raw.filename).resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise SystemExit("FreeType loaded outside the virtual environment")
    packages = locked()
    actual = {canonical(d.name): d.version for d in metadata.distributions()}
    if actual != packages:
        raise SystemExit(f"Unexpected environment: {sorted(set(actual.items()) ^ set(packages.items()))}")
    subprocess.run([sys.executable, "-I", "-m", "pip", "check"], check=True)
    for file in (ROOT / ".github/workflows").glob("*.y*ml"):
        for ref in re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*(\S+)", file.read_text("utf8")):
            if not re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", ref):
                raise ValueError(f"Unpinned action: {ref}")
    queries = [{"package": {"ecosystem": "PyPI", "name": k}, "version": v}
               for k, v in packages.items()]
    request = Request("https://api.osv.dev/v1/querybatch", json.dumps({"queries": queries}).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=60) as response:
        results = json.load(response)["results"]
    findings = [(name, v["id"]) for name, result in zip(packages, results, strict=True)
                for v in result.get("vulns", [])]
    if findings:
        raise SystemExit(f"Review OSV advisories: {findings}")
    print(f"Verified {len(packages)} locked packages, OSV, FreeType {VERSION} and Actions pins")


if __name__ == "__main__":
    main()
