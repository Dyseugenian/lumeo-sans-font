"""Package a tested Lumeo Sans tag into reproducible GitHub Release assets."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from fontTools.ttLib import TTFont

from masters import SLOPES, STYLES

VARIABLE = tuple(SLOPES)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/release"


def check_mentions(markdown):
    """Keep glyph samples out of GitHub's release contributor list."""
    for number, line in enumerate(markdown.splitlines(), 1):
        # Release notes use single-line code spans. Leave email addresses
        # and a standalone at sign alone.
        prose = re.sub(r"(?<![\\`])`[^`]+`(?!`)", " ", line)
        mention = re.search(r"(?<![a-zA-Z0-9_])@[a-zA-Z0-9][a-zA-Z0-9-]*", prose)
        if mention:
            raise ValueError(
                f"Possible GitHub mention {mention[0]} on line {number}. "
                "Wrap the glyph sample in backticks to avoid crediting an account."
            )


def collect(version):
    """Return the desktop and web files after checking that the family is complete."""
    names = {"static": [f"LumeoSans-{style}" for style in STYLES],
             "variable": [f"LumeoSansVariable-{base}" for base in VARIABLE]}
    result = []
    for folder, suffix in (("fonts", ".ttf"), ("web", ".woff2")):
        files = []
        for kind, expected in names.items():
            found = {p.stem: p for p in (ROOT / folder / kind).glob("*" + suffix)}
            if set(found) != set(expected):
                raise ValueError(f"{folder}/{kind} differs from the required set: "
                                 f"{sorted(set(found) ^ set(expected))}")
            files += [found[name] for name in expected]
        for path in files:
            with TTFont(path) as face:
                if face["name"].getDebugName(5) != "Version " + version:
                    raise ValueError(f"Version mismatch in {path.name}")
                if face["name"].getDebugName(6) != path.stem:
                    raise ValueError(f"Name mismatch in {path.name}")
                italic = path.stem.endswith("Italic")
                if bool(face["OS/2"].fsSelection & 1) != italic:
                    raise ValueError(f"Wrong slope in {path.name}")
                if path.parent.name == "variable":
                    axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in face["fvar"].axes]
                    if axes != [("wght", 100, 400, 900), ("opsz", 16, 16, 48)]:
                        raise ValueError(f"Wrong axis range in {path.name}: {axes}")
                elif face["OS/2"].usWeightClass != STYLES[path.stem.split("-")[1]]:
                    raise ValueError(f"Wrong weight in {path.name}")
        if len(files) != 20:
            raise ValueError(f"Expected 20 fonts in {folder}, found {len(files)}")
        result.append(files)
    return result


def package(tag):
    if not re.fullmatch(r"v[0-9]+\.[0-9]{3}", tag):
        raise ValueError("Expected a tag such as v1.018")
    version = tag[1:]
    desktop, web = collect(version)
    for kind in ("static", "variable"):
        css = ROOT / f"web/{kind}/{kind}.css"
        for path in web:
            if path.parent == css.parent and path.name not in css.read_text(encoding="utf8"):
                raise ValueError(f"Missing CSS rule for {path.name}")
    web += [ROOT / "web/static/static.css", ROOT / "web/variable/variable.css"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf8")
    match = re.search(r"^## " + re.escape(version) + r"\s*\n(.*?)(?=^## |\Z)", changelog, re.M | re.S)
    if not match or not match[1].strip():
        raise ValueError("Missing release notes")
    OUT.mkdir(parents=True, exist_ok=True)
    notes = f"""**Lumeo Sans {version}** brings Latin and Cyrillic UI text to desktop apps and the web.

| Download | Contents |
| --- | --- |
| [Desktop](LumeoSans-Desktop.zip) | 20 TrueType fonts for local installation: 18 static styles and 2 variable fonts |
| [Web](LumeoSans-Web.zip) | The same 20 fonts as self-hosted WOFF2 with CSS |
| [Complete](LumeoSans-Complete.zip) | Both packages and an offline specimen |

## What's new

{match[1].strip()}

## Getting started

For desktop use, install the TTF files in `fonts/static` and select **Lumeo Sans**. The variable fonts install as **Lumeo Sans Variable**. To preview the family without installing it, extract the Complete archive and open `examples/index.html`.

Each archive includes the SIL Open Font License. Verify downloads with `SHA256SUMS.txt`.
"""
    check_mentions(notes)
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
            fonts = [n for n in archive.namelist() if n.endswith((".ttf", ".woff2"))]
            if len(fonts) != (40 if kind == "Complete" else 20):
                raise ValueError(f"{dest.name} has {len(fonts)} fonts")
            if archive.testzip() or {n: archive.read(n) for n in archive.namelist()} != members:
                raise ValueError(f"Invalid archive {dest.name}")
        sums.append(f"{sha256(dest.read_bytes()).hexdigest()}  {dest.name}")
    (OUT / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii", newline="\n")
    (OUT / "notes.md").write_text(notes, encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    package(parser.parse_args().tag)
