from cik import USER_AGENT
import requests
from bs4 import BeautifulSoup
from db import conn

def get_file(url):
    if not url:
        return None
    page = requests.get(url, headers={"User-Agent": f"{USER_AGENT}"})

    soup = BeautifulSoup(page.text, "html.parser")
    text = soup.get_text(" ")
    clean = " ".join(text.split())

    return clean

def get_mdna(text, form):
    if form == '10-Q':
        s, e = "item 2. management", "item 3."
    else:
        s, e = "item 7. management", "item 7a."
    start = text.lower().rfind(s)
    if start == -1:
        return  None
    end = text[start:].lower().find(e)
    if end == -1 or end < 5000:
        return None


    return text[start: start + end]

def get_attachment_link(url, accn):
    attachment_url = url.rsplit("/", 1)[0]
    attachment_url += f"/{accn}-index.html"
    page = requests.get(attachment_url, headers={"User-Agent": f"{USER_AGENT}"})

    soup = BeautifulSoup(page.text, "html.parser")
    for row in soup.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) > 1 and cells[3].get_text() == 'EX-99.1':
            link = row.find('a')['href']
            return "https://www.sec.gov" + link


if __name__ == "__main__":

    r = get_attachment_link("https://www.sec.gov/Archives/edgar/data/1045810/000104581026000088/0001045810-26-000088-index.html", '0001045810-26-000088')
    print(r)
