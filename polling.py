import requests
from dotenv import load_dotenv
from cik import get_cik
import os
from db import conn

load_dotenv()  # Reads variables from a local .env file
SEC_HEADER = os.getenv("SEC_HEADER")

def poll(ticker):
    cik = get_cik(ticker.upper())
    r = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json", headers={"User-Agent": f"{SEC_HEADER}"}).json()

    accessionNumber = r['filings']['recent']['accessionNumber']
    form = r['filings']['recent']['form']
    items =r['filings']['recent']['items']
    filingDate = r['filings']['recent']['filingDate']
    primaryDocument = r['filings']['recent']['primaryDocument']
    reportDate = r['filings']['recent']['reportDate']

    for aN, f, i, fD, pD, rD in zip(accessionNumber, form, items, filingDate, primaryDocument, reportDate):
        if fD < "2026-01-01":
            continue
        if f not in ["10-K", "10-Q", "8-K"]:
            continue

        url = f"https://www.sec.gov/Archives/edgar/data/{cik.lstrip('0')}/{aN.replace('-', '')}/{pD}"
        conn.execute("INSERT OR IGNORE INTO filings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (aN, cik, ticker.upper(), f, i, fD, url, 'new', rD))
    conn.commit()

def poll_all():
    before = conn.total_changes
    for ticker, cik, _ in conn.execute("SELECT * FROM holding"):
        poll(ticker)
    print("new rows:", conn.total_changes - before)

if __name__ == '__main__':
    # poll('aapl')
    poll_all()