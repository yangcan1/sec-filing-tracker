import json
from cik import get_fact
from db import conn

TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"],
    "gross_profit": ["GrossProfit"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss"]
}
def get_official_metric(ticker, tag, end_date, months):
    if tag == 'gross_margin':
        gross_profit = get_official_metric(ticker, 'gross_profit', end_date, months)
        revenue = get_official_metric(ticker, 'revenue', end_date, months)
        if gross_profit and revenue:
            return gross_profit[0] / revenue[0] * 100, gross_profit[1], gross_profit[2]

    if tag not in TAGS:
        return None
    for each in TAGS[tag]:
        r = get_fact(ticker, each, end_date, months)
        if r is not None:
            val, start, accn = r
            return val / 1000000, start, accn

def verify(official_metric, llm_numbers, ticker, filed_at):
    if official_metric is None:
        if is_report_filed(ticker, filed_at):
            return 'N/A'
        else:
            return 'pending'

    if llm_numbers['unit'] == "%":
        tolerance = 0.06
    else:
        tolerance = abs(official_metric[0]) * 0.01

    if abs(official_metric[0] - llm_numbers['value']) <= tolerance:
        return 'verified'
    else:
        return 'mismatch'

def is_report_filed(ticker, filed_at):
    row = conn.execute("SELECT 1 FROM filings WHERE ticker = ? AND form IN ('10-K', '10-Q') AND filed_at >= ? LIMIT 1 ", (ticker, filed_at)).fetchone()
    return row is not None


if __name__ == "__main__":
    row = conn.execute("SELECT accession, ticker, form, numbers, filed_at, category FROM summaries").fetchall()
    for r in row:
        numbers = json.loads(r[3])
        conn.execute("DELETE FROM checks WHERE accession = ?", (r[0],))
        for each in numbers:
            if each['metric'] == 'other':
                continue
            official_metric = get_official_metric(r[1], each['metric'], each['period_end'], each['months'])
            if official_metric is None:
                value, start, accn = None, None, None
            else:
                value, start, accn = official_metric
            conn.execute("INSERT OR IGNORE INTO checks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (r[0], r[1], r[2], each['metric'], each['value'], each['unit'], each['months'], each['quote'], accn, value, start, each['period_end'], verify(official_metric, each, r[1], r[4]), r[4]))
    conn.commit()

    print(is_report_filed('NVDA', '2026-11-17'))  # True：12 月 9 日有 10-Q
    print(is_report_filed('NVDA', '2026-12-10'))  # False：之后还没有新的财报
    print(is_report_filed('AAPL', '2026-11-04'))  # False
    print(is_report_filed('ANT', '2026-01-01'))  # False