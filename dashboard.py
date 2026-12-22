import os

import requests
import streamlit as st

# The page only talks to the REST API in api.py. It never opens the database.
API = os.environ.get("API_URL", "http://127.0.0.1:8000")

# result -> (badge color, icon, label), in the order they are listed in the status line
RESULTS = {
    "mismatch": ("red", "close", "Mismatch"),
    "verified": ("green", "check", "Verified"),
    "pending": ("orange", "schedule", "Pending"),
    "N/A": ("gray", "remove", "Not verifiable"),
}
REPORTS = ("10-K", "10-Q")


def api(method, path, **kwargs):
    r = requests.request(method, API + path, timeout=30, **kwargs)
    r.raise_for_status()
    return r.json()


def esc(text):
    # Streamlit reads $...$ as a math formula, and filings are full of dollar amounts.
    return text.replace("$", "\\$")


def label(text):
    return text.replace("_", " ")


def badge(result, count=None):
    color, icon, name = RESULTS.get(result, ("gray", "remove", result))
    text = name if count is None else f"{count} {name.lower()}"
    return f":{color}-badge[:material/{icon}: {text}]"


def lead(item):
    # process.py gives every 10-K and 10-Q the same fixed reason, so show the first summary sentence.
    # ponytail: one extra request per 10-K/10-Q in the digest; write a real reason in process.py to drop this.
    if item["form"] in REPORTS:
        summary = api("GET", f"/filings/{item['accession']}")["summary"]
        if summary:
            return summary[0]["sentence"]
    return item["reason"]


def nowrap(text):
    return text.replace(" ", "\u00a0").replace("-", "\u2011")


def amount(value, unit):
    if value is None:
        return "—"
    sign = "-" if value < 0 else ""
    value = abs(value)
    if unit == "%":
        return sign + f"{value:.2f}".rstrip("0").rstrip(".") + "%"
    if unit == "million":
        return f"{sign}${value:,.0f}M"
    return f"{sign}${value:,.2f}"


def show_filing(accession, ciks):
    f = api("GET", f"/filings/{accession}")
    url = (
        f"https://www.sec.gov/Archives/edgar/data/{int(ciks[f['ticker']])}/"
        f"{accession.replace('-', '')}/{accession}-index.html"
    )
    st.subheader(f"{f['ticker']} · {f['form']}")
    st.caption(
        f"Filed {f['filed_at']} · {label(f['category'])} · {f['importance']} importance · "
        f"[Original on SEC.gov]({url})"
    )
    checks = f["checks"]
    if checks:
        results = [c["result"] for c in checks]
        st.markdown("Key figures: " + " ".join(badge(r, results.count(r)) for r in RESULTS if r in results))
    if f["form"] not in REPORTS:
        st.markdown(esc(f["reason"]))

    if not f["summary"]:
        st.info("Low-importance filings are not summarized.")
        return

    st.markdown("##### Summary")
    for s in f["summary"]:
        st.markdown(esc(s["sentence"]))
        st.caption("Source: “" + esc(s["quote"]) + "”")

    st.markdown("##### Number checks")
    others = sum(n["metric"] == "other" for n in f["numbers"])
    if checks:
        rows = [
            "| Metric | Period | In\u00a0summary | SEC\u00a0official | Result |",
            "|---|---|--:|--:|---|",
        ]
        for c in checks:
            rows.append(
                f"| {label(c['metric']).capitalize()} | {nowrap(str(c['months']) + ' mo to ' + c['period_end'])} "
                f"| {amount(c['value'], c['unit'])} | {amount(c['xbrl_value'], c['unit'])} "
                f"| {badge(c['result'])} |"
            )
        st.markdown(esc("\n".join(rows)))
        verified = sum(c["result"] == "verified" for c in checks)
        note = f"{verified} of {len(checks)} key figures verified against SEC XBRL data."
    else:
        note = "This summary has no revenue, profit or margin figures to check."
    if others:
        note += f" {others} other figures (segments, per-share amounts, growth rates) have no XBRL record to compare with."
    st.caption(note)


st.set_page_config(page_title="SEC Filing Tracker", layout="wide")

try:
    holdings = api("GET", "/holdings")
except requests.ConnectionError:
    st.error(f"Cannot reach the API at {API}. Start it with: uvicorn api:app")
    st.stop()

ciks = {h["ticker"]: h["cik"] for h in holdings}

st.title("SEC Filing Tracker")
st.caption(
    "New 10-K, 10-Q and 8-K filings for your holdings, summarized by Claude. "
    "Key figures are checked against the SEC's XBRL data."
)

feed_tab, digest_tab, holdings_tab = st.tabs(["Feed", "Daily digest", "Holdings"])

# Filings of a removed holding stay in the database; the page shows current holdings only.
with feed_tab:
    c1, c2, c3, _ = st.columns([2, 2, 2, 6])
    importance = c1.selectbox("Importance", ["All", "High", "Medium", "Low"])
    ticker = c2.selectbox("Ticker", ["All"] + sorted(ciks))
    since = c3.date_input("Filed since", value=None)

    params = {}
    if importance != "All":
        params["importance"] = importance.lower()
    if since:
        params["start_date"] = since.isoformat()
    feed = [
        f for f in api("GET", "/feed", params=params)
        if f["ticker"] in ciks and ticker in ("All", f["ticker"])
    ]

    if not feed:
        st.info("No filings match these filters.")
    else:
        left, right = st.columns([5, 6], gap="large")
        with left:
            picked = st.dataframe(
                [{**f, "category": label(f["category"])} for f in feed],
                column_order=["filed_at", "ticker", "form", "category", "importance"],
                column_config={
                    "filed_at": "Filed", "ticker": "Ticker", "form": "Form",
                    "category": "Category", "importance": "Importance",
                },
                hide_index=True,
                width="stretch",
                height=min(520, 38 + 35 * len(feed)),
                on_select="rerun",
                selection_mode="single-row",
                key=f"feed-{importance}-{ticker}-{since}",
            )
            st.caption(f"{len(feed)} filings. Select a row to read it.")
        rows = picked.selection.rows
        with right:
            show_filing(feed[rows[0] if rows else 0]["accession"], ciks)

with digest_tab:
    c1, _ = st.columns([2, 10])
    latest = max((f["filed_at"] for f in api("GET", "/feed") if f["ticker"] in ciks), default="today")
    day = c1.date_input("Date", value=latest)
    items = [d for d in api("GET", "/digest", params={"date": day.isoformat()}) if d["ticker"] in ciks]
    if not items:
        st.info("No important filings on this day.")
    cards, _ = st.columns([7, 5])
    for d in items:
        with cards.container(border=True):
            st.markdown(f"**{d['ticker']}** · {d['form']} · {label(d['category'])}")
            st.markdown(esc(lead(d)))

with holdings_tab:
    col, _ = st.columns([4, 8])
    with col:
        for h in holdings:
            name, added, remove = st.columns([2, 4, 1], vertical_alignment="center")
            name.markdown(f"**{h['ticker']}**")
            added.caption(f"Added {h['added_at'][:10]}")
            if remove.button(":material/close:", key="remove-" + h["ticker"], help=f"Remove {h['ticker']}", type="tertiary"):
                api("DELETE", f"/holdings/{h['ticker']}")
                st.rerun()
        if not holdings:
            st.caption("No holdings yet.")

        with st.form("add", clear_on_submit=True, border=False):
            new = st.text_input("Add a ticker", placeholder="e.g. GOOGL").strip().upper()
            if st.form_submit_button("Add") and new:
                try:
                    with st.spinner("Looking up the company at the SEC…"):
                        api("POST", "/holdings", json={"ticker": new})
                    st.rerun()
                except requests.HTTPError:
                    st.error(f"Could not add {new}. Check the ticker symbol.")
        st.caption("Filings for a new holding appear after the next run of polling.py, process.py and check.py.")
