import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from harti.analysis import compare, read_panel, usable
from harti.pipeline import build, bulletin_date, download, parse_price, table_rows

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_prices(self):
        self.assertEqual(parse_price(" 95.5 – 100 "), (95.5, 100, 97.75))
        self.assertEqual(parse_price("50"), (50, 50, 50))
        for value in ("-", "", "100 130", "20-30 40-50", "Dec-14", "-5", "nan"):
            with self.subTest(value=value):
                self.assertEqual(parse_price(value), (None, None, None))

    def test_bulletin_dates(self):
        self.assertEqual(bulletin_date(Path("daily_03-08-2015.pdf")), "2015-08-03")
        for path in ("daily_30-02-2016.pdf", "other.pdf"):
            with self.assertRaises(ValueError):
                bulletin_date(Path(path))

    def test_multiline_header_and_short_row(self):
        table = [["Variety", "2025.01.15", "2025.01.14"],
                 [None, "Kandy\nMarket", "Dambulla Market"], ["Beans", "250- 300"]]
        rows = list(table_rows(table, "2025-01-15"))
        self.assertEqual(rows[0], ["Date", "Variety", "Kandy Market", "Dambulla Market"])
        self.assertEqual(rows[1], ["2025-01-15", "Beans", "250- 300", ""])
        with self.assertRaises(ValueError):
            list(table_rows([["Variety", "not a header"]], "2025-01-15"))

    def test_daily_extract_matches_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "panel.csv"
            build(ROOT / "tests/fixtures", path)
            actual = read_panel(path)
            sample = read_panel(ROOT / "data/sample.csv")
            expected = sample[sample.date == "2025-01-15"].reset_index(drop=True)
            pd.testing.assert_frame_equal(actual, expected)

    def test_sample_comparison_and_filters(self):
        frame = read_panel(ROOT / "data/sample.csv")
        self.assertEqual(frame.date.max(), pd.Timestamp("2025-03-28"))
        self.assertEqual(len(usable(frame)), 565)
        summary, months = compare(usable(frame))
        tomato = summary.set_index("variety").loc["Tomato"]
        self.assertEqual(tuple(tomato[["paired_dates", "kandy_higher", "equal",
                                       "dambulla_higher"]]), (56, 36, 6, 14))
        self.assertEqual(months.paired_dates.sum(), summary.paired_dates.sum())
        frame.loc[0, ["price_min", "price_max", "price_mid"]] = [400, 300, 350]
        frame.loc[1, "price_mid"] = 999
        self.assertEqual(len(usable(frame)), 563)

    def test_day_first_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "panel.csv"
            frame = pd.read_csv(ROOT / "data/sample.csv").head(1)
            frame["date"] = "02/03/2025"
            frame.to_csv(path, index=False)
            self.assertEqual(read_panel(path).date.iloc[0], pd.Timestamp("2025-03-02"))
            pd.concat([frame, frame]).to_csv(path, index=False)
            with self.assertRaises(ValueError):
                read_panel(path)

    @patch("harti.pipeline.requests.get")
    def test_download_rejects_html_and_stops_on_access_denied(self, get):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            get.return_value.content = b"<html>error</html>"
            get.return_value.status_code = 200
            with self.assertRaises(SystemExit):
                download(ROOT / "data/panel-urls.txt", out, 1)
            self.assertFalse(list(out.glob("*.pdf")))
            get.return_value.status_code = 403
            with self.assertRaisesRegex(SystemExit, "403"):
                download(ROOT / "data/panel-urls.txt", out, 2)
            self.assertEqual(get.call_count, 2)


if __name__ == "__main__":
    unittest.main()
