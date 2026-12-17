from cik import USER_AGENT
import requests
from bs4 import BeautifulSoup
from db import conn

def get_file(url):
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


if __name__ == "__main__":
    row = conn.execute("SELECT * from holding").fetchall()
    for each in row:
        cik = each[1]
        url = conn.execute("SELECT url FROM filings WHERE form = '10-Q' AND cik = ? ORDER BY filed_at DESC LIMIT 1", (cik,)).fetchone()
        print(url)
        paragraph = get_file(url[0])
        print(get_mdna(paragraph, "10-Q"))
