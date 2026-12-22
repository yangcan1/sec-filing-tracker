# SEC Filing Tracker

A backend that follows the SEC filings of the stocks you hold. It summarizes each new 10-K, 10-Q and 8-K with Claude, then checks the key figures in every summary against the SEC's official XBRL data.

An LLM can turn a 100-page filing into five sentences, but it can also copy a number wrong or mix up the period. Here the model only reads text. A separate piece of code compares each figure with the SEC's structured data and labels it, so a wrong number is flagged instead of trusted.

![Dashboard: the feed on the left, a summarized 10-Q with its check status on the right](docs/dashboard.jpg)

## Demo

<!-- TODO: add the screen recording here (a GIF, or a link to the video) -->

The demo walks through three situations an investor runs into.

### 1. A company reports earnings

Open a 10-Q in the feed.

- The summary is three to five sentences. Under each sentence is the quote from the filing that supports it. Follow **Original on SEC.gov** and search for the quote to see it in the source.
- **Key figures** under the title shows the check status at a glance.
- **Number checks** at the bottom lists each figure next to the official one:

  | Metric | Period | In summary | SEC official | Result |
  |---|---|--:|--:|---|
  | Revenue | 3 mo to 2026-10-25 | $115,800M | $115,844M | Verified |
  | Gross margin | 3 mo to 2026-10-25 | 74.8% | 74.82% | Verified |

Then open the earnings press release for the same quarter. Companies publish it as an 8-K (Item 2.02) days or weeks before the 10-Q. At that point the SEC has no structured data for the quarter, so the figures are marked **Pending**. When the 10-Q arrives, the next run checks them against it.

### 2. A company files an unscheduled 8-K

Open an 8-K that reports an executive change (Item 5.02).

- Claude classifies each filing and rates it high, medium or low, with a one-sentence reason.
- The summary quotes the filing for who is leaving and when.
- Low-importance filings, such as routine shareholder vote results, are classified but not summarized. This keeps the cost down.

### 3. The daily digest

The **Daily digest** tab lists the filings rated high on a given day. A day with nothing important shows nothing.

## How a number is checked

| Result | Meaning |
|---|---|
| Verified | The figure matches the SEC's XBRL record for the same metric and period. Amounts may differ by up to 1%, percentages by 0.06 points, to allow for rounding. |
| Mismatch | An official record exists and the figure is outside that tolerance. |
| Pending | No official record yet, and the company has not filed a 10-Q or 10-K since. The figure is checked again on later runs. |
| Not verifiable | The SEC has no matching record. One example is a fourth-quarter figure, because companies report the full year in the 10-K and not the quarter on its own. |

Checks cover revenue, gross profit, gross margin, operating income and net income. Other figures in a summary, such as segment revenue, per-share amounts and growth rates, are extracted and counted as not covered.

## How it works

```mermaid
flowchart LR
    SEC["SEC EDGAR"] --> P["polling.py<br/>find new filings"]
    P --> F["filing.py<br/>download and parse"]
    F --> L["process.py, llm.py<br/>classify, summarize,<br/>extract numbers"]
    L --> C["check.py<br/>compare with XBRL"]
    C --> DB[("SQLite")]
    DB --> A["api.py<br/>FastAPI"]
    A --> D["dashboard.py<br/>Streamlit"]
```

- **Data.** Everything comes from four public SEC EDGAR endpoints: the ticker list, each company's filing list, the filing documents, and the XBRL company facts. No market data provider is involved.
- **LLM.** Claude makes three calls per filing, each with structured JSON output: classify and rate importance, summarize with one quote per sentence, and extract the figures from the summary.
- **Checking.** Plain Python. It never calls the model.
- **API.** Six REST endpoints for holdings, the feed, a single filing with its checks, and the daily digest.
- **Dashboard.** One Streamlit page that only calls the API and never opens the database.

## Run it locally

Developed with Python 3.12. You need an Anthropic API key.

```bash
pip install requests beautifulsoup4 python-dotenv anthropic fastapi uvicorn streamlit
```

Create a `.env` file in the project folder:

```
ANTHROPIC_API_KEY=your-key
SEC_HEADER=Your Name your-email@example.com
```

The SEC asks every client to identify itself with a name and email in the User-Agent header. `SEC_HEADER` is sent as that header.

Start the API and the dashboard in two terminals:

```bash
uvicorn api:app
```

```bash
streamlit run dashboard.py
```

Add your tickers on the **Holdings** tab, then run the pipeline:

```bash
python polling.py
python process.py
python check.py
```

`polling.py` finds new filings, `process.py` sends up to 20 unprocessed filings to Claude per run, and `check.py` checks every extracted figure again. Reload the dashboard to see the results.

## Status

Working: fetching and storing filings, parsing, classification and summaries, number checks including the pending state for press releases, the REST API and the dashboard.

Next:

- Evaluation: accuracy of the importance rating against hand labels, detection rate when figures are deliberately corrupted, share of quotes found in the source text, check coverage by form type, and cost per filing.
- A scheduled run, so the three pipeline steps do not have to be started by hand.

## Disclaimer

Summaries are generated by an AI model and can be wrong. This project is for learning and is not investment advice. Read the original filing before acting on anything here.
