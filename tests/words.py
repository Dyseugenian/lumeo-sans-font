"""Optional word-level visual comparison using Diffenator2 0.5.0."""
from argparse import ArgumentParser
from pathlib import Path

from diffenator2.font import DFont
from diffenator2.renderer import PixelDiffer

ROOT = Path(__file__).resolve().parents[1]
WORDS = {
    "Cyrl": "Применим масштаб Время встречи Новый вклад Зал Заказ Этаж Йошкар-Ола Ёжик выезжаем четверг восемь меню цифры",
    "Latn": "Typography Office Review Default Settings Save changes AVATAR Window Navigation Design Volume Today",
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    args = parser.parse_args()
    failures = []
    count = 0
    for path in sorted((ROOT / "fonts/static").glob("*.ttf")):
        a = DFont(str((args.baseline / path.name).resolve()), suffix="old")
        b = DFont(str(path), suffix="new")
        for size in (10, 12, 14, 16, 24, 32):
            diff = PixelDiffer(a, b, font_size=size)
            for script, words in WORDS.items():
                diff.set_script(script)
                for word in words.split():
                    score, _ = diff.diff(word)
                    count += 1
                    if score:
                        failures.append(f"{path.stem} {word} {size}px {score}")
    if not count:
        raise SystemExit("No static fonts")
    print(f"{len(failures)} differences across {count} word renders")
    if failures:
        raise SystemExit("\n".join(failures[:20]))


if __name__ == "__main__":
    main()
