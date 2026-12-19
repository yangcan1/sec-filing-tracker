import datetime
import json
from db import conn
from filing import get_file, get_mdna, get_attachment_link
from llm import llm_classify, llm_abstract, llm_get_numbers, MODEL


def process(row):
    accession, cik, ticker, form, items, filed_at, url, status, report_date = row
    text = get_file(url)
    if form == '8-K' and '2.02' in items:
        link = get_attachment_link(url, accession)
        if link is not None:
            text = get_file(link)

    if form in ('10-K', '10-Q'):
        category = 'earnings'
        importance = 'high'
        reason = "This is an annually report" if form == '10-K' else "This is a quarterly report"

    else:
        r = llm_classify(form, items, text[:3000])
        category, importance, reason = r['category'], r['importance'], r['reason']

    if importance != 'low':
        if form in ('10-K', '10-Q'):
            mdna = get_mdna(text, form)
            if mdna is None:
                conn.execute("UPDATE filings SET status = 'failed' WHERE accession = ?;", (accession,))
                conn.commit()
                return
            summary = llm_abstract(mdna)['summary']
        else:
            summary = llm_abstract(text)['summary']
        number = llm_get_numbers(summary, form, report_date)['numbers']
    else:
        summary = []
        number = []

    conn.execute("INSERT OR IGNORE INTO summaries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (accession, ticker, form, category, importance, reason, json.dumps(summary), json.dumps(number), filed_at, MODEL, datetime.datetime.now().isoformat()))
    conn.execute("UPDATE filings SET status = 'done' WHERE accession = ?;", (accession,))
    conn.commit()

if __name__ == "__main__":
    row = conn.execute("SELECT * FROM filings WHERE status = 'new' and ticker = 'AAPL' ORDER BY filed_at DESC LIMIT 5").fetchall()
    for r in row:
        process(r)
