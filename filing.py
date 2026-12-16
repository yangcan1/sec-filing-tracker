from cik import get_cik, USER_AGENT
import requests
from bs4 import BeautifulSoup
from db import conn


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

def get_file(url):
    page = requests.get(url, headers={"User-Agent": f"{USER_AGENT}"})

    soup = BeautifulSoup(page.text, "html.parser")
    text = soup.get_text(" ")
    clean = " ".join(text.split())

    return clean

def get_mdna(text):
    start = text.lower().rfind("item 2. management")
    if start == -1:
        return  None
    end = text[start:].lower().find('item 3.')
    if end == -1 or end < 5000:
        return None


    return text[start: start + end]


if __name__ == "__main__":
    row = conn.execute("SELECT * from holding").fetchall()
    for each in row:
        cik = each[1]
        url = conn.execute("SELECT url FROM filings WHERE form = '10-Q' AND cik = ? ORDER BY filed_at DESC LIMIT 1", (cik,)).fetchone()
        print(url)
        paragraph = get_file(url[0])
        print(get_mdna(paragraph))
