# Sri Lanka wholesale vegetable prices

[![Check analysis](https://github.com/Akila-Weera/harti-price-analysis/actions/workflows/checks.yml/badge.svg)](https://github.com/Akila-Weera/harti-price-analysis/actions/workflows/checks.yml)

I collected **2,954 daily price bulletins** from Sri Lanka’s [Hector Kobbekaduwa Agrarian Research and Training Institute (HARTI)](https://www.harti.gov.lk/daily-price.php). I extracted the tables from PDF, cleaned the price ranges and built a master dataset covering **10 markets from June 2015 to March 2026**.

This was the data science project that preceded Farmey. This repository follows the data from the original tables to a question about five vegetables. **How often did Kandy report a higher wholesale price than Dambulla?**

[Explore the notebook](analysis.ipynb) · [Read the methodology](docs/methodology.md) · [Download the sample](data/sample.csv) · [View the results](reports/comparison.csv)

![Kandy had the higher quoted midpoint most often for green chillies at 79.7 percent and least often for beans at 51 percent.](reports/comparison.png)

## What stood out

Kandy’s midpoint for green chillies was higher in **1,838 of 2,306** comparable bulletins. For beans the split was much closer, with Kandy higher in **1,218 of 2,386**. Ties count in both denominators.

| Crop | Paired bulletins | Kandy higher | Median gap in LKR |
|---|---:|---:|---:|
| Green chillies | 2,306 | 79.7% | +35.00 |
| Tomato | 2,375 | 64.2% | +7.50 |
| Carrot | 2,301 | 62.4% | +5.00 |
| Leeks | 2,380 | 51.3% | +2.50 |
| Beans | 2,386 | 51.0% | +2.50 |

I calculated each gap by subtracting Dambulla’s range midpoint from Kandy’s in the same bulletin. Restricting the comparison to the **2,216 bulletins** with all ten quotes kept the same ranking. The green chilli share was 79.5% and the bean share was 50.9%.

## When did tomatoes peak?

![Monthly median tomato midpoints in Kandy and Dambulla with gaps for missing months.](reports/tomatoes.png)

Both series reached their highest monthly median in **February 2024**. Across 19 shared bulletins, the median was Rs 660 in Kandy and Rs 600 in Dambulla. February 2017, April 2020 and May 2020 have no pairs, so the lines break there.

These are nominal midpoints of wholesale quotes. Individual market columns can refer to different observation days within one bulletin. The figures describe published ranges and cannot establish actual sale prices, trading margins or causes of price changes.

## From PDFs to a master dataset

| Stage | Count | What it represents |
|---|---:|---|
| [Source links](data/bulletins.txt) | 2,993 | Historical English bulletin URLs |
| Archived PDFs | 2,954 | Unique filenames in the original collection |
| [Organized daily tables](data/panel-urls.txt) | 2,661 | CSV extracts used for reconstruction |
| Bulletin dates | 2,454 | Tables with rows matching the original market selection |
| Master rows | 773,607 | Unique date, source label and market combinations, including blanks |
| Usable quotes | 331,843 | Complete, positive, ordered ranges or single prices |

The rebuild matched all 773,607 keys in my saved master. Checking the original cells exposed 71 ambiguous strings and two reversed ranges. The [audit notes](docs/methodology.md) explain the corrections and the gaps in coverage.

## Run it locally

Use Python 3.13 or 3.14. From the repository root on Linux or macOS, run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m harti report data/sample.csv work/sample
python -m unittest discover -s tests -v
```

The 570-row sample covers five crops in two markets from January to March 2025. It runs offline after installation. Look in `work/sample/` for two figures and the audit and comparison tables. The sample contains **56 paired tomato bulletins**, with Kandy higher in 36.

The [notebook](analysis.ipynb) runs in Jupyter with the same environment and compares the sample with the [full-period monthly summaries](reports/monthly.csv). To work from your own PDFs or extracted tables, follow the [rebuild guide](docs/methodology.md#rebuild-from-local-files).

## Source and scope

HARTI’s Data Management Division publishes the [Daily Food Commodities Bulletin](https://www.harti.gov.lk/daily-price.php). This is an independent analysis by [Akila Weerathunga](https://github.com/Akila-Weera). The PDF archive, full row-level dataset and Farmey application are excluded. The sample and aggregates retain their source attribution. No redistribution rights over HARTI’s original publications are claimed.
