import json
import sqlite3
from fastapi import FastAPI
from pydantic import BaseModel

from db import conn, add_ticker

app = FastAPI()
conn.row_factory = sqlite3.Row

@app.get("/holdings")
def list_holdings():
    rows = conn.execute("SELECT * FROM holding").fetchall()
    result = []
    for r in rows:
        result.append(dict(r))
    return result

@app.get("/feed")
def get_feed(start_date = None, importance = None):
    sql = "SELECT accession, ticker, form, category, importance, reason, filed_at FROM summaries WHERE 1=1"
    params = []
    if start_date:
        sql += " AND filed_at >= ?"
        params.append(start_date)
    if importance:
        sql += " AND importance = ?"
        params.append(importance)
    sql += " ORDER BY filed_at DESC"
    rows = conn.execute(sql, params,).fetchall()
    result = []
    for r in rows:
        result.append(dict(r))
    return result

@app.get("/filings/{accession}")
def get_filing(accession):
    rows = conn.execute("SELECT * from summaries where accession=?",(accession,)).fetchone()
    row = dict(rows)
    row['summary'] = json.loads(row['summary'])
    row['numbers'] = json.loads(row['numbers'])
    checks = conn.execute("SELECT * FROM checks WHERE accession=?", (accession,)).fetchall()
    res = []
    for each in checks:
        res.append(dict(each))
    row['checks'] = res
    return row

class Ticker(BaseModel):
    ticker: str
@app.post("/holdings", status_code=201, summary="successful")
def add_holding(ticker: Ticker):
    add_ticker(ticker.ticker)
    return "ADDED"
@app.delete("/holdings/{ticker}")
def remove_holding(ticker):
    ticker = ticker.upper()
    conn.execute("DELETE FROM holding WHERE ticker = ?", (ticker,))
    conn.commit()
    return "DELETED"
@app.get("/digest")
def digest(date):
    rows = conn.execute("SELECT accession, ticker, form, category, importance, reason, filed_at FROM summaries WHERE 1=1 AND filed_at=? AND importance='high'", (date,)).fetchall()
    result = []
    for row in rows:
        result.append(dict(row))

    return result



