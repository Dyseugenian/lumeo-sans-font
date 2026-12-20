"""Audit FontBakery findings for English, Russian, digits and common symbols."""
from collections import defaultdict
import json
from pathlib import Path
import re
import string
import subprocess
import sys

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]

GROUPS = {
    "English": string.ascii_letters,
    "Russian": "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя",
    "Digits": string.digits,
    "ASCII punctuation": string.punctuation,
    "Common symbols": "№₽€£¥¢±−×÷≈≠≤≥°‰©®™§¶•·…–—«»“”‘’",
}
CHECKS = ("alt_caron", "contour_count", "math_signs_width", "overlapping_path_segments")


def names(code, message):
    if code == "contour-count":
        return re.findall(r"Glyph name: (\S+)", message)
    if code == "overlapping-path-segments":
        return re.findall(r"\* (\S+) \(U\+", message)
    if code == "width-outliers":
        return [name for line in re.findall(r"Width = \d+:\s*([^\n]+)", message)
                for name in line.split(", ")]
    if code == "decomposed-outline":
        return [message.split()[0]]
    raise ValueError(f"Unexpected FontBakery result: {code}")


def main():
    output = ROOT / "build"
    output.mkdir(exist_ok=True)
    report = output / "core-warnings.json"
    cmd = [sys.executable, "-X", "utf8", "-E", "-s", "-m", "fontbakery",
           "check-universal", "-F", "--json", str(report)]
    for check in CHECKS:
        cmd.extend(["-c", check])
    paths = sorted((ROOT / "fonts").glob("*/*.ttf"))
    assert len(paths) == 20
    with (output / "core-warnings.log").open("wb") as log:
        subprocess.run(cmd + [str(p) for p in paths], stdout=log, stderr=log, check=True)
    results = json.loads(report.read_text(encoding="utf8"))
    core = "".join(GROUPS.values())
    assert len(set(core)) == len(core) == 192
    affected = defaultdict(set)
    seen = set()
    glyphs = {}
    for path in paths:
        with TTFont(path) as font:
            cmap = font.getBestCmap()
            glyphs[path.name] = {c: cmap.get(ord(c)) for c in core}
    for section in results["sections"]:
        for item in section["checks"]:
            face = Path(item["filename"]).name
            check = item["module"]
            seen.add((face, check))
            assert item["result"] in {"SKIP", "PASS", "WARN"}, item["result"]
            if item["result"] == "SKIP":
                assert check == "contour_count" and "Variable" in face
                continue
            for log in item["logs"]:
                if log["status"] != "WARN":
                    continue
                msg = log["message"]
                flagged = set(names(msg["code"], msg["message"]))
                assert flagged and "more." not in msg["message"], (face, check)
                for char, name in glyphs[face].items():
                    if name in flagged:
                        affected[char, check].add(face)
    assert seen == {(p.name, check) for p in paths for check in CHECKS}
    for face, mapping in glyphs.items():
        for char, name in mapping.items():
            if not name:
                affected[char, "missing"].add(face)
    rows = []
    for group, chars in GROUPS.items():
        flagged = []
        for char in chars:
            for (c, check), faces in affected.items():
                if c == char:
                    flagged.append(c)
                    rows.append(dict(group=group, character=c, codepoint=f"U+{ord(c):04X}",
                                     check=check, files=sorted(faces)))
        print(group, len(set(flagged)), "/", len(chars), "".join(dict.fromkeys(flagged)))
    (output / "core-characters.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    return int(bool(rows))


if __name__ == "__main__":
    sys.exit(main())
