"""Captured Double Fibre criterion columns against a literal pair and the PoA record.

The eight named checks of test_double_fibre_stitch.py take their expected
answers from the captured rows. Here the BCC pair is checked against the literal
(0, 1), and every captured pair against a separate PoA history record taken after
capture; that second check detects a column exchange inside capture but uses the
same PoA producer, so it is not an independent table.
"""
from pathlib import Path
import unittest

import double_fibre_stitch as production

HERE = Path(__file__).resolve().parent


class CapturedCriteriaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = production.load_sources(HERE)
        cls.rows = production.capture(cls.data)["rows"]

    def test_bcc_keeps_the_composite_without_uninterrupted_preservation(self):
        # BCC loses the covector at its C switches; its composite map preserves it.
        row = self.rows["BCC"]
        self.assertEqual((row["uninterrupted"], row["composite"]), (0, 1),
                         "SELECTOR_TARGET_CAPTURE: BCC")

    def test_columns_follow_the_poa_history_records(self):
        for word in production.poa.CATALOGUE:
            native = production.poa.history_record(self.data, word)
            with self.subTest(word=word):
                self.assertEqual(
                    (self.rows[word]["uninterrupted"], self.rows[word]["composite"]),
                    (int(native["P_eta_uninterrupted"]), int(native["P_eta_composite_admitted"])),
                    "SELECTOR_TARGET_CAPTURE: " + word)


if __name__ == "__main__":
    unittest.main()
