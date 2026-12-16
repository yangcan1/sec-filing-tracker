import datetime
import sqlite3
from cik import get_cik

DB_PATH = "tracker.db"

conn = sqlite3.connect(DB_PATH)
conn.execute("""
             CREATE TABLE IF NOT EXISTS holding (ticker TEXT PRIMARY KEY, 
                                                 cik TEXT, 
                                                 added_at TEXT)            
""")
conn.execute("""
             CREATE TABLE IF NOT EXISTS filings (accession TEXT PRIMARY KEY, cik TEXT, 
                                                  form TEXT, items TEXT, 
                                                  filed_at TEXT, url TEXT, status TEXT)
""")

def add_ticker(ticker):
    ticker = ticker.upper()
    cik = get_cik(ticker)
    now = datetime.datetime.now().isoformat()
    conn.execute("INSERT OR IGNORE INTO holding VALUES (?, ?, ?)", (ticker, cik, now))
    conn.commit()

if __name__ == '__main__':
    add_ticker('tsla')
    for row in conn.execute("SELECT * FROM holding"):
        print(row)
