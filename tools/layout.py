"""Read and write the GPOS values that differ between weights.

All upright faces share the OpenType structure in sources/layout/Regular.ttx and
all italic faces share Italic.ttx. The other faces store only kerning values and
anchor positions in sources/layout/<style>.json. Kerning omits zero values.
"""
import json

FIELDS = ("XPlacement", "YPlacement", "XAdvance", "YAdvance")


def subtables(table):
    for i, lookup in enumerate(table.LookupList.Lookup):
        for j, sub in enumerate(lookup.SubTable):
            yield f"{i}.{j}", getattr(sub, "ExtSubTable", sub)


def fields(value):
    return [f for f in FIELDS if hasattr(value, f)] if value else []


def get(value):
    numbers = [getattr(value, f) for f in fields(value)]
    return numbers[0] if len(numbers) == 1 else numbers


def put(value, data):
    names = fields(value)
    numbers = data if isinstance(data, list) else [data]
    if len(names) != len(numbers):
        raise ValueError("kerning value does not match the shared value format")
    for name, number in zip(names, numbers):
        setattr(value, name, number)


def pair(record):
    if fields(getattr(record, "Value2", None)):
        raise ValueError("kerning that moves the second glyph is not supported")
    return get(record.Value1)


def anchor(value):
    return [value.XCoordinate, value.YCoordinate] if value else None


def put_anchor(value, data):
    if bool(value) != bool(data):
        raise ValueError("anchor set does not match the shared layout")
    if value:
        value.XCoordinate, value.YCoordinate = data


def marks(sub):
    """Return name, record and anchor attribute for both sides of a mark lookup."""
    if sub.LookupType == 4:
        yield "marks", zip(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord), "MarkAnchor"
        yield "bases", zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord), "BaseAnchor"
    else:
        yield "marks", zip(sub.Mark1Coverage.glyphs, sub.Mark1Array.MarkRecord), "MarkAnchor"
        yield "bases", zip(sub.Mark2Coverage.glyphs, sub.Mark2Array.Mark2Record), "Mark2Anchor"


def dump(table):
    result = {}
    for key, sub in subtables(table):
        kind = (sub.LookupType, sub.Format)
        if kind == (1, 1):
            result[key] = {"all": get(sub.Value)}
        elif kind == (2, 1):
            result[key] = {first: {r.SecondGlyph: pair(r) for r in group.PairValueRecord}
                           for first, group in zip(sub.Coverage.glyphs, sub.PairSet)}
        elif kind == (2, 2):
            result[key] = {str(i): {str(j): pair(r) for j, r in enumerate(row.Class2Record) if pair(r)}
                           for i, row in enumerate(sub.Class1Record)}
        elif sub.LookupType in (4, 6):
            rows = result[key] = {}
            for side, records, attribute in marks(sub):
                for name, record in records:
                    value = getattr(record, attribute)
                    rows[f"{side}/{name}"] = anchor(value) if attribute == "MarkAnchor" else [anchor(v) for v in value]
        else:
            raise ValueError(f"GPOS lookup {key}: unsupported type {kind}")
    return result


def load(table, data):
    keys = [key for key, _ in subtables(table)]
    if list(data) != keys:
        raise ValueError("GPOS lookups differ from the shared layout")
    for key, sub in subtables(table):
        rows = data[key]
        kind = (sub.LookupType, sub.Format)
        if kind == (1, 1):
            put(sub.Value, rows["all"])
        elif kind == (2, 1):
            if list(rows) != list(sub.Coverage.glyphs):
                raise ValueError(f"GPOS lookup {key}: first glyphs differ from the shared layout")
            for first, group in zip(sub.Coverage.glyphs, sub.PairSet):
                if list(rows[first]) != [r.SecondGlyph for r in group.PairValueRecord]:
                    raise ValueError(f"GPOS lookup {key}, {first}: pairs differ from the shared layout")
                for record in group.PairValueRecord:
                    put(record.Value1, rows[first][record.SecondGlyph])
        elif kind == (2, 2):
            for i, row in enumerate(sub.Class1Record):
                values = rows[str(i)]
                if not set(values) <= set(map(str, range(sub.Class2Count))):
                    raise ValueError(f"GPOS lookup {key}, class {i}: unknown second class")
                for j, record in enumerate(row.Class2Record):
                    put(record.Value1, values.get(str(j), 0))
        else:
            expected = set()
            for side, records, attribute in marks(sub):
                for name, record in records:
                    expected.add(f"{side}/{name}")
                    values = rows[f"{side}/{name}"]
                    if attribute == "MarkAnchor":
                        put_anchor(record.MarkAnchor, values)
                    else:
                        for value, point in zip(getattr(record, attribute), values, strict=True):
                            put_anchor(value, point)
            if expected != set(rows):
                raise ValueError(f"GPOS lookup {key}: anchors differ from the shared layout")


def write(path, data):
    lines = ["{"]
    for i, (key, rows) in enumerate(data.items()):
        lines.append(f"  {json.dumps(key)}: {{")
        lines += [f"    {json.dumps(k)}: {json.dumps(v)}" + ("," if j < len(rows) - 1 else "")
                  for j, (k, v) in enumerate(rows.items())]
        lines.append("  }" + ("," if i < len(data) - 1 else ""))
    lines.append("}\n")
    path.write_text("\n".join(lines), encoding="utf8", newline="\n")
