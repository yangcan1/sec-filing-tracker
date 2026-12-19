import datetime
import requests
import os
from dotenv import load_dotenv
from functools import lru_cache

load_dotenv()  # Reads variables from a local .env file
USER_AGENT = os.getenv("SEC_HEADER")

def get_cik(ticker):
    ticker = ticker.upper()
    URL = "https://www.sec.gov/files/company_tickers.json"
    r = requests.get(URL, headers={"User-Agent": f"{USER_AGENT}"}).json()

    data = list(r.values())
    cik = ''

    for each in data:
        if each['ticker'] == ticker:
            cik = str(each['cik_str'])
    if not cik:
        print("NOT a valid ticker")
        raise KeyError
    while len(cik) < 10:
        cik = '0' + cik
    return cik

@lru_cache
def load_data(ticker):
    cik = get_cik(ticker.upper())
    r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", headers={"User-Agent": f"{USER_AGENT}"}).json()
    return r['facts']['us-gaap']

def get_fact(ticker, tag, end_date, months):
    data = load_data(ticker)
    if tag not in data:
        return None
    values = data[tag]['units']['USD']
    for each in values:
        if end_date == each['end'] and each['form'] in ('10-K', '10-Q'):
            start = datetime.date.fromisoformat(each['start'])
            end = datetime.date.fromisoformat(each['end'])
            if (months * 30 - 20) < (end - start).days < (months * 30 + 20):
                return each['val'], each['start'], each['accn']
    return None

if __name__ == '__main__':
    f1 = get_fact('aapl', 'GrossProfit', '2026-06-27', 3)
    f2 = get_fact('aapl', 'RevenueFromContractWithCustomerExcludingAssessedTax', '2026-09-26', 12)
    f3 = get_fact('aapl', 'Revenues', '2026-09-26', 12)
    print(f1, f2, f3)
