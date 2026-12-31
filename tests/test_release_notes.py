"""Guard release notes against accidental GitHub contributor mentions."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from package import check_mentions


class ReleaseNotesTests(unittest.TestCase):
    def test_changelog(self):
        check_mentions((ROOT / "CHANGELOG.md").read_text(encoding="utf8"))

    def test_accidental_mentions(self):
        for sample in ("italic @o have", "(@A)", "@1", "`@o` and @other-name", "`@o"):
            with self.subTest(sample=sample), self.assertRaisesRegex(ValueError, "backticks"):
                check_mentions(sample)

    def test_literal_samples(self):
        check_mentions("Italic `@o`, `@A` and `@1`\nThe @ symbol and mail@example.org")


if __name__ == "__main__":
    unittest.main()
