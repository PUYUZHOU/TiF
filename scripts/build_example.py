"""Build the AXL public reference panel from SEC filings and US Treasury observations."""
from datetime import date, datetime, timedelta
from fractions import Fraction
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data/example"
FIELDS = ("consolidated_net_income", "interest_expense", "income_tax_expense", "depreciation_amortization")


def load(name):
    return json.loads((ROOT / "sources" / name).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def instant(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def read_quarters():
    quarters = sorted(load('quarterly_reports.json'), key=lambda q: q['end'])
    previous = None
    for q in quarters:
        start, end = (date.fromisoformat(q[k]) for k in ('start', 'end'))
        require(previous is None or start == previous + timedelta(days=1), 'Fiscal quarter gap or overlap')
        previous = end
        sources = q['public_filing_components']
        require(all(s['currency'] == 'USD' and type(s['USD']) is int for s in sources),
                f'Expected integer USD components for {q["quarter"]}')
        if q['quarter'].endswith('Q4'):
            annual, nine = sources
            require((annual['months'], nine['months']) == (12, 9)
                    and annual['start'] == nine['start'] == f'{end.year}-01-01'
                    and annual['end'] == q['end'] and annual['regime'] == nine['regime']
                    and date.fromisoformat(nine['end']) + timedelta(days=1) == start,
                    f'Incompatible FY and nine-month components for {q["quarter"]}')
            amount = annual['USD'] - nine['USD']
        else:
            source, = sources
            require((source['start'], source['end'], source['months']) == (q['start'], q['end'], 3),
                    f'Invalid standalone quarter for {q["quarter"]}')
            amount = source['USD']
        accepted = max(instant(s['acceptance_UTC']) for s in sources)
        require(amount == q['net_sales_USD'] and accepted == instant(q['most_recent_acceptance_UTC']),
                f'Amount or component timestamp mismatch for {q["quarter"]}')
    return quarters


def annual_margins(reports, lag):
    annual = {}
    for row in reports:
        year, values = row['FY'], row['values']
        sale = Fraction(values['revenue'])
        require(sale > 0 and row['currency_unit'] == 'USD millions', 'Invalid annual target denominator or scale')
        margin = float(100 * sum(Fraction(values[k]) for k in FIELDS) / sale)
        available = date.fromisoformat(row['end']) + timedelta(days=lag)
        accepted = max(instant(s['accepted_UTC']) for s in row['source'])
        require(accepted == instant(row['EDGAR_known_by_UTC']) and accepted.date() < available,
                f'Annual availability mismatch for FY{year}')
        require(year not in annual, f'Duplicate annual report for FY{year}')
        annual[year] = (margin, available, accepted)
    return annual


def build_cases(reports, quarters, origin_cutoffs, annual_lag, quarterly_lag):
    annual = annual_margins(reports, annual_lag)
    cases = {}
    for origin, cutoff in sorted(origin_cutoffs.items()):
        when = date.fromisoformat(origin)
        market = instant(cutoff)
        history = [annual[fy] for fy in sorted(annual) if annual[fy][1] <= when][-3:]
        window = [q for q in quarters if date.fromisoformat(q['end']) + timedelta(days=quarterly_lag) <= when][-8:]
        require(len(window) == 8 and history
                and all(accepted <= market for _, _, accepted in history)
                and all(instant(q['most_recent_acceptance_UTC']) <= market for q in window),
                f'Insufficient or unavailable input at {origin}')
        x = [None] * (3 - len(history)) + [margin for margin, _, _ in history]
        target, available, published = annual[when.year + 1]
        require(available > when and published > market, f'Target was not a future filing at {origin}')
        a_mask = [int(v is not None) for v in x]
        quarterly_sales = [q['net_sales_USD'] for q in window]
        q_mask = [1] * len(quarterly_sales)
        cases[origin] = {
            'A': {'x': x, 'mask': a_mask},
            'AQ': {'x': x + quarterly_sales, 'mask': a_mask + q_mask},
            'Q': {'x': quarterly_sales, 'mask': q_mask},
            'Q_L4': {'x': quarterly_sales[-4:], 'mask': q_mask[-4:]},
            'quarter_ids': [q['quarter'] for q in window],
            'target_pp': target, 'target_available': available,
            'target_published': published, 'market_cutoff': market,
        }
    return cases


def main():
    geometry = load("frozen_folds.json")
    cases = build_cases(load("annual_reports.json"), read_quarters(), geometry["market_cutoffs_UTC"], 180, 90)
    rates = load("treasury_bills.json")
    split = {r["origin"]: r["split"] for r in geometry["folds"]}
    panel = []
    for origin, case in cases.items():
        cutoff = case["market_cutoff"].date()
        dates = sorted(d for d in rates if date.fromisoformat(d) + timedelta(days=60) <= cutoff)[-24:]
        require(len(dates) == 24, "Monthly history incomplete")
        panel.append({
            "issuer": "AXL", "origin": origin, "cutoff": cutoff.isoformat(),
            "annual": case["A"]["x"], "quarterly": [v / 1e6 for v in case["Q"]["x"]],
            "monthly": [rates[d] for d in dates], "months": dates, "quarters": case["quarter_ids"],
            "target_pp": case["target_pp"], "target_available": case["target_available"].isoformat(),
            "split": split.get(origin, "history"),
        })
    (ROOT / "panel.json").write_text(json.dumps(panel, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
