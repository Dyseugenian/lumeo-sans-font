"""Run the local Windows font workflow with compact output and per-stage logs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic

from jobs import workers

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "build" / "dev"


def browser(name):
    override = os.getenv("LUMEO_" + name.upper())
    if override:
        return override
    relative = {"chrome": "Google/Chrome/Application/chrome.exe",
                "firefox": "Mozilla Firefox/firefox.exe"}[name]
    for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if os.getenv(key):
            path = Path(os.environ[key]) / relative
            if path.is_file():
                return str(path)
    return shutil.which(name) or name


def run(step):
    name, *args = step
    log = LOGS / (name + ".log")
    start = monotonic()
    with log.open("w", encoding="utf8") as out:
        result = subprocess.run([sys.executable, "-X", "utf8", "-u", *args], cwd=ROOT,
                                env={**os.environ, "PYTHONUTF8": "1", "PYTHONOPTIMIZE": "0",
                                     "PYTHONPATH": "", "PYTHONNOUSERSITE": "1"},
                                stdout=out, stderr=subprocess.STDOUT)
    elapsed = round(monotonic() - start, 1)
    if result.returncode:
        tail = log.read_text("utf8", errors="replace").splitlines()[-6:]
        print(f"FAIL {name} ({elapsed}s) see build/dev/{log.name}\n" +
              "\n".join(tail)[-700:], flush=True)
        return False
    if name == "audit":
        report = json.loads((ROOT / "build/audit.json").read_text("utf8"))
        if report["review"]:
            print(f"REVIEW {len(report['review'])} items in build/audit.json", flush=True)
            return False
    if name == "check":
        report = json.loads((ROOT / "build/legibility.json").read_text("utf8"))
        data = report["operators"]
        print(f"DirectWrite: {data['pairs']:,} operator steps, peak {data['peak']:.2%}. "
              f"Shape flags: {len(report['new_shapes'])} new, "
              f"{len(report['returned_shapes'])} returned, {len(report['resolved_shapes'])} resolved, {len(report['review']):,} total. "
              "See build/shape-analysis.md", flush=True)
    print(f"OK {name} {elapsed}s", flush=True)
    return True


def main():
    if sys.argv[1:2] == ["probe"]:
        sys.path.insert(0, str(ROOT / "tests"))
        from probe import main as probe
        return probe(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use probe --help for glyph metrics and Git comparisons.")
    parser.add_argument("mode", choices=["verify", "check", "ui", "artwork", "analyze"],
                        help="verify builds then checks, check uses existing files, ui tests the specimen, artwork renders README images, analyze ranks shape flags offline")
    parser.add_argument("--package", action="store_true", help="refresh README images and local ZIPs after successful checks")
    args = parser.parse_args()
    if args.package and args.mode not in ("verify", "check"):
        parser.error("--package requires verify or check")
    if sys.platform != "win32" and args.mode in ("verify", "check", "analyze"):
        parser.error("Complete checks require Windows DirectWrite")
    if args.mode == "analyze":
        return subprocess.call([sys.executable, "-X", "utf8", "-E", "-s",
                                "tests/legibility.py", "--analyze"], cwd=ROOT)
    LOGS.mkdir(parents=True, exist_ok=True)
    if args.package and not run(("security", "tools/security.py")):
        return 1
    if args.mode == "artwork":
        return 0 if run(("artwork", "tools/artwork.py")) else 1
    if args.mode == "verify" and not run(("build", "tools/build.py")):
        return 1
    jobs = [("ui", "tests/browser.py", browser("chrome"), "--specimen")]
    if args.mode != "ui":
        jobs += [("audit", "tests/audit.py"), ("check", "tests/check.py"),
                 ("weights", "tests/weight_steps.py"),
                 ("chrome", "tests/browser.py", browser("chrome")),
                 ("firefox", "tests/browser.py", browser("firefox"))]
    with ThreadPoolExecutor(max_workers=workers()) as pool:
        passed = list(pool.map(run, jobs))
    if not all(passed):
        return 1
    if args.mode in ("verify", "check"):
        sys.path.append(str(ROOT / "tests"))
        import shape_analysis
        shape_analysis.remember(json.loads((ROOT / "build/legibility.json").read_text("utf8")))
    if args.package:
        if not run(("artwork", "tools/artwork.py")):
            return 1
        from build import VERSION
        if not run(("package", "tools/package.py", "v" + VERSION)):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
