"""Offline triage of small-size glyphs. No renderer or network access here."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import platform
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build/shape-analysis.json"
HISTORY = ROOT / "build/shape-recoveries.json"

# Reviewed recovery from d52dc704. Keep this guard on clean checkouts too.
RECOVERED = {("Regular250", 12, "gray", 2, "ы")}
# Each entry used to fail at all three horizontal origins. Protect each
# origin independently, even if the failure would no longer rank as repeated.
DETAILS = json.loads((ROOT / "tests/recovered-details.json").read_text("utf8"))
RECOVERED.update((face, int(px), "gray", phase, char)
                 for face, sizes in DETAILS.items() for px, chars in sizes.items()
                 for char in chars for phase in range(3))
TIERS = ("repeat", "all positions", "position dependent", "RGB differs",
         "threshold sensitive", "monochrome", "check reference")


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, encoding="utf8", newline="\n", delete=False) as f:
        f.write(text)
    Path(f.name).replace(path)


def fingerprint(files):
    """Only the quick analysis may reuse a cached result."""
    digest = sha256()
    digest.update(str((platform.platform(), sys.version_info[:3])).encode())
    for path in sorted(set(files)):
        digest.update(path.name.encode())
        digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def protected(path=HISTORY):
    previous = set()
    if path.exists():
        previous = set(map(tuple, json.loads(path.read_text("utf8"))))
    return RECOVERED | previous


def remember(report, path=HISTORY):
    """A failed or incomplete run must never teach the next run anything."""
    if report["failures"] or report["shape_samples"] != 245760:
        return
    resolved = protected(path) | set(map(tuple, report["resolved_shapes"]))
    save(path, json.dumps(sorted(resolved), ensure_ascii=False) + "\n")


def reduce_mask(bitmap, phase, scale=12):
    """Box-filter on the original baseline with zero padding at fractional edges."""
    if phase not in (0, 1, 2) or scale < 3 or scale % 3:
        raise ValueError("The oversampling grid must support thirds of a pixel")
    left, top, width, data = bitmap
    x, offset_x = divmod(left + phase * (scale // 3), scale)
    y, offset_y = divmod(top, scale)
    cols = (offset_x + width + scale - 1) // scale
    rows = (offset_y + len(data) // width + scale - 1) // scale
    sums = [0] * (rows * cols)
    for j in range(len(data) // width):
        row = data[j*width:(j+1)*width]
        dest = ((offset_y + j) // scale) * cols
        for i in range(cols):
            start = i * scale - offset_x
            sums[dest+i] += sum(row[max(0, start):start+scale])
    area = scale * scale
    return x, y, cols, bytes((value + area//2) // area for value in sums)


def complete_cases(evidence):
    """Require the same grayscale symptom and no RGB recovery in all phases."""
    phases = defaultdict(set)
    for (label, px, mode, phase, char), (reason, ref_ok, rgb_ok) in evidence.items():
        if mode == "gray" and ref_ok and not rgb_ok and reason != "threshold sensitive":
            phases[char, label, px, reason].add(phase)
    return {case for case, origins in phases.items() if len(origins) == 3}


def rank(evidence, faces, new, returned, controls=None):
    """Group by character, slope and renderer. Keep each raw identity for audit."""
    new, returned = set(map(tuple, new)), set(map(tuple, returned))
    # Require the same symptom in all three phases. Thin and ExtraLight
    # share the same drawing, so they cannot corroborate each other.
    complete = complete_cases(evidence)
    controls = controls or {}
    corroboration = {(char, *faces[label], px, reason) for char, label, px, reason in complete}

    groups, counts = defaultdict(list), Counter()
    for tag, (reason, ref_ok, rgb_ok) in sorted(evidence.items()):
        label, px, mode, phase, char = tag
        slope, weight = faces[label]
        if not ref_ok:
            tier = "check reference"
        elif mode == "mono":
            tier = "monochrome"
        elif reason == "threshold sensitive":
            tier = reason
        elif rgb_ok:
            tier = "RGB differs"
        elif (char, label, px, reason) not in complete:
            tier = "position dependent"
        elif any((char, slope, weight+dw, px+dp, reason) in corroboration
                 for dw, dp in ((0, -1), (0, 1), (-50, 0), (50, 0))):
            tier = "repeat"
        else:
            tier = "all positions"
        status = "returned" if tag in returned else "new" if tag in new else "known"
        sample = dict(face=label, px=px, phase=phase, signal=tier, symptom=reason, status=status)
        if tag in controls:
            sample["control"] = controls[tag]
        groups[char, slope, mode].append(sample)
        counts[tier] += 1

    def order(row):
        weight = faces[row["face"]][1]
        return (row["status"] == "known", TIERS.index(row["signal"]),
                not row.get("control", False), abs(weight-400), -row["px"], row["face"], row["phase"])

    ranked = []
    for (char, slope, mode), rows in groups.items():
        rows.sort(key=order)
        ranked.append(dict(char=char, slope=slope, mode=mode, samples=rows))
    ranked.sort(key=lambda g: (order(g["samples"][0]), -len(g["samples"]), g["char"]))
    repeats = [g for g in ranked if any(s["signal"] == "repeat" for s in g["samples"])]
    recovered = sum(any(s["signal"] == "repeat" and s.get("control") for s in g["samples"])
                    for g in repeats)
    return dict(flags=len(evidence), counts=dict(counts), groups=ranked,
                repeated_groups=len(repeats), control_groups=recovered)


def glyph(char):
    text = {"|": "&#124;", "`": "&#96;", "<": "&lt;", "&": "&amp;", "\\": "&#92;"}.get(char, char)
    return f"{text} U+{ord(char):04X}"


def markdown(result):
    groups = result["groups"]
    lines = ["# Lumeo Sans · Shape review", "",
             f"{result['flags']:,} flagged samples in {len(groups)} character, slope and rendering groups.",
             f"**{len(result['new'])} new · {len(result['returned'])} returned · "
             f"{len(result['resolved'])} resolved since the reference**", "",
             "A sample is one rendering. A group can contain several different symptoms. "
             "The ranking helps choose what to inspect. It cannot determine reading accuracy.", "",
             "## Evidence", "", "| Signal | Samples |", "| --- | ---: |"]
    for tier in TIERS:
        lines.append(f"| {tier} | {result['counts'].get(tier, 0):,} |")
    lines.extend(["", "Repeated cases persist at three positions in grayscale and averaged RGB "
                  "and recur at an adjacent size or weight. The reference check uses 64 px. "
                  "Threshold-sensitive cases recover between the five standard cutoffs.", ""])
    if result["new"] or result["returned"]:
        lines.extend(["## Regressions", "", "The first 20 exact cases are listed below.", ""])
        for state in ("returned", "new"):
            for label, px, mode, phase, char in result[state][:20]:
                lines.append(f"- {state.capitalize()} · U+{ord(char):04X} · {label} · "
                             f"{px} px · {mode} · offset {phase}/3 px")
        lines.append("")
    lines.extend(["", "## Inspect first", "",
                  "These groups repeat across positions and a neighboring size or weight. "
                  "The control column counts repeated samples where rendering at 12× and "
                  "averaging back onto the same grid recovered the expected shape. "
                  "A recovery suggests that a different fit may help. Neither result proves a defect.", "",
                  "| Glyph | Slope | Example | Size | Symptom at half coverage | Control recoveries |",
                  "| --- | --- | --- | --- | --- | ---: |"])
    for group in groups:
        repeated = [s for s in group["samples"] if s["signal"] == "repeat"]
        if not repeated:
            continue
        row = repeated[0]
        recovered = sum(s.get("control", False) for s in repeated)
        lines.append(f"| {glyph(group['char'])} | {group['slope']} | {row['face']} | "
                     f"{row['px']} px | {row['symptom']} | {recovered} / {len(repeated)} |")
    lines.append("")
    for title, subset in (("Letters and digits", [g for g in groups if g["char"].isalnum()]),
                          ("Symbols", [g for g in groups if not g["char"].isalnum()])):
        lines.extend([f"## {title}", "", "One example per group, ordered by review priority.", "",
                      "| Glyph | Face | Size | Mode | Offset | Signal | Symptom at half coverage | Samples |",
                      "| --- | --- | ---: | --- | --- | --- | --- | ---: |"])
        for g in subset:
            row = g["samples"][0]
            char = g["char"]
            lines.append(f"| {glyph(char)} | {row['face']} | {row['px']} | "
                         f"{g['mode']} | {row['phase']}/3 | {row['signal']} | "
                         f"{row['symptom']} | {len(g['samples'])} |")
        lines.append("")
    return "\n".join(lines)


def publish(result, output=OUTPUT):
    save(output, json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
    save(output.with_suffix(".md"), markdown(result))


def summary(result):
    return (f"{result['flags']:,} flagged samples in {len(result['groups'])} groups. "
            f"{result['repeated_groups']} recurring groups, {result['control_groups']} with a control recovery. "
            f"{len(result['new'])} new, {len(result['returned'])} returned. "
            "See build/shape-analysis.md")


def cached(key, known, output=OUTPUT):
    if not output.exists():
        return None
    try:
        result = json.loads(output.read_text("utf8"))
        if result["fingerprint"] != key:
            return None
        # A successful run may have protected additional absent samples.
        previous = set(map(tuple, result["protected"]))
        if not previous <= known or not (known - previous) <= set(map(tuple, result["resolved"])):
            return None
        if not output.with_suffix(".md").exists():
            save(output.with_suffix(".md"), markdown(result))
        return result
    except (ValueError, TypeError, KeyError):
        return None
