"""Prepare optional offline references for examples/index.html in ignored build/."""
import argparse
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "build" / "comparison"
BASE = "7133251b53022d16062833ee449822925d0244eb"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("inter", "inter-italic", "roboto", "roboto-italic", "golos"):
        parser.add_argument("--" + key, type=Path, help="Original variable TTF file")
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    for style in ("Regular", "Italic"):
        source = f"{BASE}:web/variable/LumeoSansVariable-{style}.woff2"
        data = subprocess.check_output(["git", "show", source], cwd=ROOT)
        (DEST / f"original-{style}.woff2").write_bytes(data)
    for key, path in vars(args).items():
        if path:
            shutil.copyfile(path, DEST / (key.replace("_", "-") + ".ttf"))
    print("Comparison fonts in", DEST)


if __name__ == "__main__":
    main()
