import datetime
import sqlite3
from cik import get_cik

DB_PATH = "tracker.db"

conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.execute("""
             CREATE TABLE IF NOT EXISTS holding (ticker TEXT PRIMARY KEY, 
                                                 cik TEXT, 
                                                 added_at TEXT)            
""")
conn.execute("""
             CREATE TABLE IF NOT EXISTS filings (accession TEXT PRIMARY KEY, cik TEXT, ticker TEXT,
                                                  form TEXT, items TEXT, 
                                                  filed_at TEXT, url TEXT, status TEXT,
                                                report_date TEXT)
""")
conn.execute("""
    CREATE TABLE IF NOT EXISTS summaries (accession TEXT PRIMARY KEY, ticker TEXT, form TEXT, category TEXT, importance TEXT, reason TEXT,
                                        summary TEXT, numbers TEXT, filed_at TEXT, model TEXT, created_at TEXT)
""")
conn.execute("""
    CREATE TABLE IF NOT EXISTS checks(accession TEXT, ticker TEXT, form TEXT, metric TEXT, value REAL, unit TEXT, months INTEGER, quote TEXT, 
                                      xbrl_accession TEXT, xbrl_value REAL, period_start TEXT, period_end TEXT, result TEXT, filed_at TEXT)
""")

def add_ticker(ticker):
    ticker = ticker.upper()
    cik = get_cik(ticker)
    now = datetime.datetime.now().isoformat()
    conn.execute("INSERT OR IGNORE INTO holding VALUES (?, ?, ?)", (ticker, cik, now))
    conn.commit()

if __name__ == '__main__':
    add_ticker('nvda')
    add_ticker('msft')
    add_ticker('SPCX')
    add_ticker('ant')

    for row in conn.execute("SELECT * FROM holding"):
        print(row)
