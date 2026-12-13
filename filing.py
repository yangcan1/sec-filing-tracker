from cik import get_cik, USER_AGENT
import requests
from bs4 import BeautifulSoup


def get_filing(ticker):
    cik = get_cik(ticker.upper())
    r = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json", headers={"User-Agent": f"{USER_AGENT}"}).json()
    filings = r['filings']['recent']
    idx = filings['form'].index('10-K')
    accessionNumber, primaryDocument = filings['accessionNumber'], filings['primaryDocument']


    url = "https://www.sec.gov/Archives/edgar/data"
    page = requests.get(f"{url}/{cik.lstrip('0')}/{accessionNumber[idx].replace('-', '')}/{primaryDocument[idx]}", headers={"User-Agent": f"{USER_AGENT}"})

    soup = BeautifulSoup(page.text, "html.parser")
    target_idx = soup.get_text(" ").find("Gross Margin")
    prompt = soup.get_text(" ")[target_idx: target_idx + 1500]

    return prompt


if __name__ == "__main__":
    print(get_filing('aapl'))