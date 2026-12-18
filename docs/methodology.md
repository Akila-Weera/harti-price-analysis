# Reconstructing the HARTI price panel

## Provenance

The starting point was a saved list of 2,993 English [HARTI daily bulletin](https://www.harti.gov.lk/daily-price.php) links. Of these, 2,954 had a PDF in the local archive. A second directory organized the same PDFs by year and month. Each filename counts once.

The historical workflow selected the first table on page two with pdfplumber, located the row containing market headers and flattened line breaks. It stored one wide CSV per bulletin. The organized collection contained 2,661 tables. There were 293 other PDF filenames outside this collection. That difference includes changes in filenames and formats. The archive does not establish a reason for each omission.

The public implementation preserves the original ten exact market headers. It accepts dates in `DD-MM-YYYY` filenames and stores ISO dates. Some later files use dotted dates and a different layout. Those files fall outside this panel. Of the 2,661 tables, 207 yielded no retained rows. A missing header, an unrecognized spelling or a merged column can reduce coverage. For example, the historical selection omitted Pettah and did not treat Kappetipola as Keppetipola.

I compared an earlier 822,526-row export against the final master. Removing eleven labels accounts for all 48,919 rows of difference. These include four dates, two fruit-size subrows and five truncated fruit labels. The exact list is in [pipeline.py](../harti/pipeline.py). This reconstructs the historical selection and may remove legitimate subcategories. Other section headings and irregular labels remain in the panel. Only 53 of 73 labels have usable quotes.

## Reconciliation

| Check | Result |
|---|---:|
| Unique keys in both versions | 773,607 |
| Missing or extra keys | 0 |
| Numeric midpoints in the original | 331,916 |
| Ambiguous numeric cells excluded by strict parsing | 71 |
| Numeric midpoints in the rebuild | 331,845 |
| Reversed ranges excluded from analysis | 2 |
| Usable quotes | 331,843 |

The old parser could accept the first range in a cell containing several ranges. The new parser requires a complete match. The two reversed ranges were Kandy capsicum quotes of `280.00- 270.00` on 24 and 25 February 2021. They stay visible in the rebuilt panel and fail the quality filter.

The rebuild also recovered 210 raw strings that differ from the saved export. For example, `12- 14` appeared as `Dec-14` in the master. The original daily extracts retain the source text. Differences in these strings did not change the corresponding numeric prices.

Re-extracting four archived bulletins dated 22 June 2015, 3 August 2015, 15 January 2025 and 27 March 2026 reproduced all 1,390 corresponding panel rows. The full reconstruction used the saved daily tables. A fresh extraction of every live PDF has not been verified.

## Fields

| Column | Meaning |
|---|---|
| `date` | Bulletin filename date in ISO format. The original master used day/month/year. |
| `variety` | Source row label, preserving spelling and qualifiers. |
| `market` | Exact matched header with the trailing word “Market” removed. |
| `price_min`, `price_max` | Range endpoints as printed. A single value fills both fields. |
| `price_mid` | Arithmetic midpoint rounded to two decimals. No transaction weights. |
| `raw_value` | Flattened source cell before parsing, including dashes and ambiguous text. |

A blank, dash or unparsable string produces missing numeric values. A usable quote has a positive lower bound, a non-decreasing range and a consistent midpoint. No values are filled forward or replaced by zero. Fruit rows may carry different units. Comparisons keep the crop label fixed and report nominal Sri Lankan rupees in the quoted unit.

## Comparing markets

[Market coverage](../reports/coverage.csv) varies. Dambulla and Kandy have usable quotes on 2,436 and 2,405 bulletin dates respectively, the two largest counts. For each of the five selected vegetable labels, the analysis pairs only bulletins with valid prices in both markets. Each bulletin receives one vote, including ties. The median gap is the median of the paired differences. Monthly plots use each market’s median over the same pairs.

The [notebook](../analysis.ipynb) also restricts the comparison to dates with all five crops in both markets. On the full panel that leaves 2,216 bulletins. Requiring complete coverage helps check sensitivity to missing dates, though omissions can still be systematic.

The date is a publication date. In the 15 January 2025 bulletin, Meegoda and Veyangoda columns were dated 14 January. Quotes can recur across consecutive bulletins. Results do not assume independent daily trades. Reporting gaps, market coverage, variety, quality, inflation and seasonality can all affect comparisons.

## Rebuild from local files

Install the [requirements](../requirements.txt) first. Use separate empty output directories so old extractions cannot enter a new run. Place your own compatible English PDFs in `work/pdfs/`. If you have daily CSVs, start at the second command.

```bash
python -m harti extract work/pdfs work/daily
python -m harti build work/daily work/rebuilt.csv
python -m harti report work/rebuilt.csv work/results
```

Inspect `work/daily/extraction.log` and `work/rebuilt.log` for skipped inputs. The report requires a pair for at least one study crop. The [example wide table](../tests/fixtures/daily_15-01-2025.csv) demonstrates the input layout for the build step. A source master with the same seven columns can be checked with

```bash
python -m harti reconcile work/rebuilt.csv work/original.csv
```

The public snapshot includes [aggregate checks](../reports/audit.json) and the sample. The full CSV and PDF collection are local. The original master’s SHA-256 digest is `91f51e77b94fe34978675df6d5681daa00a1c0ad44f90d1321a9fb4031842fe0`.

## Optional download

The [panel URL list](../data/panel-urls.txt) maps the 2,661 organized CSV filenames back to their historical HARTI URLs. The [original list](../data/bulletins.txt) also contains files outside the panel. These lists record provenance. Availability may change.

```bash
python -m harti download data/panel-urls.txt work/pdfs --limit 1
```

This requests just the first file. The downloader skips existing files, spaces requests by at least one second and stops on HTTP 401, 403 or 429. A live check returned **HTTP 403**. Respect the publisher’s access rules and use the offline sample or locally held bulletins if the server declines the request. No network access is needed by the tests.
