"""Package a tested Lumeo Sans tag into reproducible GitHub Release assets."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/release"


def package(tag):
    if not re.fullmatch(r"v[0-9]+\.[0-9]{3}", tag):
        raise ValueError("Expected a tag such as v1.016")
    version = tag[1:]
    desktop = sorted((ROOT / "fonts/static").glob("*.ttf"))
    web = sorted((ROOT / "web/static").glob("*.woff2"))
    if not desktop or [f.stem for f in desktop] != [f.stem for f in web]:
        raise ValueError("Desktop and web styles must match")
    for path in desktop + web:
        with TTFont(path) as face:
            if face["name"].getDebugName(5) != "Version " + version:
                raise ValueError(f"Version mismatch in {path.name}")
    css = ROOT / "web/static/static.css"
    for path in web:
        if path.name not in css.read_text(encoding="utf8"):
            raise ValueError(f"Missing CSS rule for {path.name}")
    web.append(css)
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf8")
    match = re.search(r"^## " + re.escape(version) + r"\s*\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if not match or not match[1].strip():
        raise ValueError("Missing release notes")
    OUT.mkdir(parents=True, exist_ok=True)
    notes = f"""**Lumeo Sans {version}** brings Latin and Cyrillic UI text to desktop apps and the web.

| Download | Contents |
| --- | --- |
| [Desktop](LumeoSans-Desktop.zip) | TrueType fonts for local installation |
| [Web](LumeoSans-Web.zip) | Self-hosted WOFF2 fonts and CSS |
| [Complete](LumeoSans-Complete.zip) | Both packages and an offline specimen |

## What's new

{match[1].strip()}

## Getting started

For desktop use, install the TTF files and select **Lumeo Sans**. To preview the family without installing it, extract the Complete archive and open `examples/index.html`.

Each archive includes the SIL Open Font License. Verify downloads with `SHA256SUMS.txt`.
"""
    sums = []
    for kind, paths in {
        "Desktop": desktop,
        "Web": web,
        "Complete": desktop + web + [ROOT / "examples/index.html"],
    }.items():
        dest = OUT / f"LumeoSans-{kind}.zip"
        notes = notes.replace(f"]({dest.name})", f"](https://github.com/Dyseugenian/lumeo-sans-font/releases/download/{tag}/{dest.name})")
        members = {p.relative_to(ROOT).as_posix(): p.read_bytes() for p in [ROOT / "OFL.txt", *paths]}
        with ZipFile(dest, "w") as archive:
            for name, data in members.items():
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(dest) as archive:
            if archive.testzip() or {n: archive.read(n) for n in archive.namelist()} != members:
                raise ValueError(f"Invalid archive {dest.name}")
        sums.append(f"{sha256(dest.read_bytes()).hexdigest()}  {dest.name}")
    (OUT / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii", newline="\n")
    (OUT / "notes.md").write_text(notes, encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    package(parser.parse_args().tag)
