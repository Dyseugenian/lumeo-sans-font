"""Regression tests for offline ranking, cache invalidation and recovery tracking."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import shape_analysis as qa
from legibility import diagnose, rgb_average, shape, shape_changes, samples


class PixelTests(unittest.TestCase):
    def test_between_standard_thresholds(self):
        # Only cutoffs 101..110 recover the counter.
        bitmap = (0, -3, 3, bytes([255, 110, 255, 255, 100, 255, 255, 255, 255]))
        self.assertFalse(shape(bitmap, (1, 1)))
        self.assertEqual(diagnose(bitmap, (1, 1)), "threshold sensitive")
        filled = (0, -3, 3, bytes([255]*9))
        self.assertEqual(diagnose(filled, (1, 1)), "missing opening")

    def test_average_preserves_pixel_geometry(self):
        self.assertEqual(rgb_average((-1, -5, 2, bytes([0, 0, 255, 100, 101, 101]))),
                         (-1, -5, 2, bytes([85, 101])))

    def test_control_uses_original_baseline_and_phase(self):
        solid = (-1, 0, 3, bytes([255]*9))
        self.assertEqual(qa.reduce_mask(solid, 0, 3), (-1, 0, 2, bytes([85, 170])))
        self.assertEqual(qa.reduce_mask(solid, 1, 3), (0, 0, 1, bytes([255])))
        self.assertEqual(qa.reduce_mask(solid, 2, 3), (0, 0, 2, bytes([170, 85])))
        self.assertEqual(qa.reduce_mask((0, -2, 3, solid[3]), 0, 3), (0, -1, 1, bytes([170, 85])))

    def test_control_is_relevant_to_the_repeated_cases_only(self):
        cases = {("Regular", px, "gray", phase, "ы"): ("joined strokes", True, False)
                 for phase in range(3) for px in (11, 12)}
        recovered = ("Regular", 11, "gray", 2, "ы")
        result = qa.rank(cases, {"Regular": ("upright", 400)}, [], [], {recovered: True})
        self.assertEqual((result["repeated_groups"], result["control_groups"]), (1, 1))
        self.assertEqual(result["groups"][0]["samples"][0]["phase"], 2)
        self.assertIn("1 / 6", qa.markdown(dict(result, new=[], returned=[], resolved=[])))

    def test_repetition_needs_independent_evidence(self):
        faces = {label: ("italic", w) for label, w in (("ThinItalic", 200),
                 ("ExtraLightItalic", 200), ("Italic250", 250))}
        cases = {(label, 10, "gray", phase, "ы"): ("joined strokes", True, False)
                 for label in faces for phase in range(3)}
        cases.pop(("Italic250", 10, "gray", 2, "ы"))
        result = qa.rank(cases, faces, [], [])
        self.assertEqual(len(result["groups"]), 1)
        self.assertEqual(result["counts"], {"all positions": 6, "position dependent": 2})
        cases["Italic250", 10, "gray", 2, "ы"] = ("joined strokes", True, False)
        self.assertEqual(qa.rank(cases, faces, [], [])["counts"], {"repeat": 9})

    def test_disagreement_and_regression_priority(self):
        faces = {"Regular": ("upright", 400)}
        tags = [("Regular", 12, "gray", i, "O") for i in range(3)]
        mono = ("Regular", 9, "mono", 0, "ф")
        evidence = {tags[0]: ("split strokes", False, False),
                    tags[1]: ("split strokes", True, True),
                    tags[2]: ("threshold sensitive", True, False),
                    mono: ("extra opening", True, False)}
        result = qa.rank(evidence, faces, [], [mono])
        self.assertEqual(result["groups"][0]["samples"][0]["status"], "returned")
        self.assertEqual(result["counts"], {"monochrome": 1, "threshold sensitive": 1,
                                             "RGB differs": 1, "check reference": 1})


class HistoryTests(unittest.TestCase):
    def test_replaced_flag_is_visible_at_constant_total(self):
        ref = {label: [["", "", "", ""] for _ in range(10)] for label, _, _ in samples(True)}
        ref["Regular"][0][1] = "a"
        added, removed = shape_changes([("Regular", 9, "gray", 0, "b")], ref)
        self.assertEqual(added, [("Regular", 9, "gray", 0, "b")])
        self.assertEqual(removed, [("Regular", 9, "gray", 0, "a")])

    def test_failed_or_short_runs_cannot_update_recoveries(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "history.json"
            tag = ("Regular", 10, "gray", 1, "a")
            report = dict(failures=["failed"], shape_samples=245760, resolved_shapes=[tag])
            qa.remember(report, path)
            self.assertFalse(path.exists())
            report.update(failures=[], shape_samples=0)
            qa.remember(report, path)
            self.assertFalse(path.exists())
            report.update(shape_samples=245760)
            qa.remember(report, path)
            report.update(resolved_shapes=[])
            qa.remember(report, path)
            self.assertIn(tag, qa.protected(path))
            self.assertIn(("Regular250", 12, "gray", 2, "ы"), qa.protected(path))

    def test_cache_is_bound_to_content_and_recovery_history(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "input"
            output = Path(folder) / "report.json"
            source.write_bytes(b"one")
            key = qa.fingerprint([source])
            result = dict(fingerprint=key, protected=[], resolved=[], new=[], returned=[],
                          counts={}, groups=[], flags=0, failures=[])
            qa.publish(result, output)
            self.assertEqual(qa.cached(key, set(), output), result)
            self.assertIsNone(qa.cached(key, {("Italic", 12, "gray", 2, "a")}, output))
            source.write_bytes(b"two")
            self.assertIsNone(qa.cached(qa.fingerprint([source]), set(), output))
            output.write_text("broken", encoding="utf8")
            self.assertIsNone(qa.cached(key, set(), output))


if __name__ == "__main__":
    unittest.main()
