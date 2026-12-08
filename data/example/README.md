# AXL public example panel

Each row of `panel.json` represents **one issuer at one annual forecast origin**. The 14 rows cover American Axle & Manufacturing Holdings (CIK 1062231), at the ends of 2010–2023. Multiple historical rows from this issuer can enter a later training fold. Overlapping windows are never counted as extra samples at a single origin. This small panel exercises the code and permits paired comparisons on identical rows. Three test outcomes from one issuer support only a descriptive comparison.

| Branch | Slots, oldest first | Input per slot | Availability convention |
|---|---:|---|---|
| Annual | 3 fiscal years | Filing-based EBITDA margin, percentage points | Fiscal end plus 180 days, with source filing accepted by the cutoff |
| Quarterly | 8 fiscal quarters | Standalone consolidated net sales, USD millions | Quarter end plus 90 days, with all component filings accepted by the cutoff |
| Monthly | 24 calendar months | Average interest rate on outstanding marketable US Treasury bills, percent | Treasury record date plus an assumed 60-day delay |

Each branch also receives a binary observation mask. Early annual windows are left-padded with nulls. The issuer, dates, source identifiers, split and future target serve as metadata. The target is **next fiscal year's EBITDA margin**, measured as 100 times the sum of consolidated net income, interest expense, income tax expense and depreciation/amortization divided by consolidated revenue. Annual inputs use the same definition for earlier years.

## Sources and reconstruction

The bundled annual and quarterly inputs are numeric transcriptions of public SEC reports, drawn from the JKM AXL filing example. Each entry in `sources/annual_reports.json` and `sources/quarterly_reports.json` includes the source URL, accession and acceptance timestamp. Q4 sales are annual sales less the first nine months. The builder checks fiscal periods, units, timing and arithmetic. Cutoffs and forecast roles are in `sources/frozen_folds.json`. [SEC issuer filings](https://www.sec.gov/edgar/browse/?CIK=1062231)

Monthly observations come from US Treasury Fiscal Data, *Average Interest Rates on U.S. Treasury Securities*. The snapshot keeps `record_date` and `avg_interest_rate_amt` for `security_desc=Treasury Bills`, January 2008 through December 2024. The series measures a market-wide financing condition. Every issuer would see the same value in a given month. The snapshot contains current historical observations. Historical release vintages were unavailable, so the delay is an example assumption. [Treasury source query](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates?filter=security_desc:eq:Treasury%20Bills,record_date:gte:2008-01-01,record_date:lte:2024-12-31&page%5Bsize%5D=500&sort=record_date)

Run `python scripts/build_example.py` from the repository root to regenerate the processed panel entirely offline. All example sources and the processed panel are included. The paper used licensed Compustat fundamentals and monthly security records. The public example uses its own stated windows and features. The exact feature selection and sample mapping used in the original runs could not be verified. The older inventories under `data/schema` list source columns.

## Forecast protocol

At each cutoff, preprocessing and fitting use only earlier origin rows whose target has matured. Validation origins are 2017, 2018 and 2019; test origins are 2021, 2022 and 2023. Their expanding training sizes are 6/7/8 and 10/11/12. The 2020 row can enter a later fit after its target matures. Each model selects its setting on pooled validation RMSE before testing. Later test fits may use newly matured historical targets. Scoring uses the original target in percentage points.

The reconstruction standardizes each input feature across observed training slots and fills missing standardized values with zero. For training only, it clips the response to the fold's 5th and 95th percentiles. The neural model uses a real FFT along time and keeps a low-frequency prefix up to 95% of the one-sided Parseval energy, capped at 2/4/8 bins for A/Q/M (including DC). The inverse transform returns a sequence for the branch CNN. Three branch embeddings are fused by a learned sample-specific softmax. To test a different encoding, replace the filtering operation in `TiF.forward` and keep the mask, CNN, gate and fitting routine fixed. The included identity setting is a worked control.

The neural candidates train for 10, 25 or 50 full-batch Adam updates at 0.003 with seed 42. Ridge uses the flattened standardized inputs and masks, an unpenalized intercept and alpha in {0.1, 1, 10}. Ties choose the smaller setting. The example runs on CPU.
