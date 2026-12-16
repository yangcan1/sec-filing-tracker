import datetime
import requests
import os
from dotenv import load_dotenv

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

def get_financials(ticker):
    try:
        cik = get_cik(ticker.upper())
    except KeyError:
        print("Not a valid ticker, please try again")
        exit()

    r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", headers={"User-Agent": f"{USER_AGENT}"}).json()
    gross = r['facts']['us-gaap']['GrossProfit']['units']['USD']
    revenue = r['facts']['us-gaap']['RevenueFromContractWithCustomerExcludingAssessedTax']['units']['USD']
    grossProfitMargin, grossprofit, rev = {}, {}, {}
    for each in gross:
        start = datetime.date.fromisoformat(each['start'])
        end = datetime.date.fromisoformat(each['end'])
        if each['form'] == '10-K' and 360 < (end - start).days < 380:
            grossprofit[(end.year)] = each['val']

    for each in revenue:
        start = datetime.date.fromisoformat(each['start'])
        end = datetime.date.fromisoformat(each['end'])
        if each['form'] == '10-K' and 360 < (end - start).days < 380:
            rev[(end.year)] =  each['val']
    for key in grossprofit.keys():
        if key in rev:
            grossProfitMargin[key] = round(grossprofit[key] / rev[key] * 100, 2)

    return grossprofit, rev, grossProfitMargin

def main():
    print(get_cik('AAPL'))
    print(get_financials(ticker='aapl'))

if __name__ == '__main__':
    main()
