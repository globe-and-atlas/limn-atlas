import contextlib
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from execution import reconcile_preprint_supplement as reconcile


class BookmarkReconciliationTest(unittest.TestCase):
    def test_strict_mode_detects_each_bookmark_field_change(self):
        registry = reconcile.load_registry()
        rows = [
            {
                "record_id": record["acronym"],
                **{
                    column: reconcile.normalize(record.get(field))
                    for column, field in reconcile.FIELD_MAP.items()
                },
            }
            for record in registry
        ]
        fieldnames = list(rows[0])
        fields = {
            "bookmark_label": "Different site",
            "bookmark_latitude": "0",
            "bookmark_longitude": "0",
            "bookmark_zoom": "1",
            "bookmark_window_end_date": "1900-01-01",
        }
        self.assertEqual(set(fields), {field for field in fieldnames if field.startswith("bookmark_")})
        current = next(row for row in rows if row["record_id"] == "CSRC")
        for field in fields:
            self.assertTrue(current[field], f"Missing registry value for {field}")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            supplement = root / "fixture.csv"
            with patch.object(reconcile, "ROOT", root), patch.object(reconcile, "OUT_DIR", root):
                with patch.object(reconcile, "load_registry", return_value=registry):
                    for field, value in [(None, ""), *fields.items()]:
                        with self.subTest(field=field):
                            snapshot = [dict(row) for row in rows]
                            if field:
                                record = next(row for row in snapshot if row["record_id"] == "CSRC")
                                record[field] = value
                            with supplement.open("w", newline="", encoding="utf-8") as handle:
                                writer = csv.DictWriter(handle, fieldnames=fieldnames)
                                writer.writeheader()
                                writer.writerows(snapshot)
                            output = io.StringIO()
                            with patch.object(sys, "argv", ["reconcile", "--strict", "--supplement", str(supplement)]):
                                with contextlib.redirect_stdout(output):
                                    self.assertEqual(reconcile.main(), int(field is not None))
                            self.assertIn(f"Field drift: {int(field is not None)}", output.getvalue())
                            if field:
                                report = (root / "preprint_supplement_reconciliation.md").read_text()
                                self.assertIn(f"| CSRC | {field} |", report)
