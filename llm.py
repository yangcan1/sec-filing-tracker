import json
import anthropic
import os
from dotenv import load_dotenv
from db import conn
from filing import get_file, get_mdna

load_dotenv()  # Reads variables from a local .env file
API_KEY = os.getenv("ANTHROPIC_API_KEY")
MODEL = "claude-opus-5-5"

def llm_classify(form, items, text):
    client = anthropic.Anthropic()

    message = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=(
            """You classify SEC filings for an individual investor who holds the company's stock. The investor cannot read every filing and wants to know which ones could change their view of the company.
        
            You are given the form type, the 8-K item numbers (empty for 10-K and 10-Q), and the beginning of the filing text. The item numbers are the company's own labels and are a strong hint, but read the text before you decide.
        
            Category (choose one):
            - earnings: quarterly or annual results. All 10-K and 10-Q filings, and 8-K filings that release results (Item 2.02).
            - management_change: an executive officer or director leaves, joins or changes role, or their compensation arrangement changes (Item 5.02).
            - finance: new debt, credit facilities, note or bond offerings, share issuance or share buybacks (Items 2.03, 3.02).
            - governance: shareholder vote results, amendments to the charter or bylaws, changes to shareholder rights (Items 5.07, 5.03, 3.03).
            - other: anything that fits none of the above, such as acquisitions, material contracts, litigation or product announcements.
        
            Importance:
            - high: earnings results; the CEO or CFO leaves or is appointed; a major acquisition or sale of a business; a large new debt.
            - medium: other executive or director changes; ordinary material contracts; refinancing of existing debt.
            - low: annual meeting vote results; charter or bylaw amendments; investor conference notices; routine compensation adjustments.
        
            Category and importance are separate decisions. A major acquisition is category "other" with importance "high".
        
            In reason, give one sentence that names the specific fact in the filing that decided the importance."""
        ),
        messages=[# type: ignore
            {
                "role": "user",
                "content": f"Generate a formated output with category, importance, reason based on form: \n{form}, items: \n{items}, filing text:\n {text}"
            }
        ],
        output_config={ # type: ignore
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": ["earnings", "management_change", "finance", "governance", "other"]},
                        "importance": {"type": "string", "enum": ["high", "medium", "low"]},
                        "reason": {"type": "string"},
                    },
                    "required": ["category", "importance", "reason"],
                    "additionalProperties": False,
                },
            }
        }
    )

    text = next(block.text for block in message.content if block.type == "text")
    data = json.loads(text)
    return data

def llm_abstract(text):
    client = anthropic.Anthropic()

    message = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=(
            """You summarize one SEC filing for an individual investor who holds the company's stock.
        
            Write three to five sentences covering what matters most to that investor: what happened, the key figures and how they changed from the prior period, and the reasons management gives. If the filing is very short, fewer sentences are fine. Use only what the filing text says. Do not add outside knowledge or opinions.
            
            If the filing reports financial results, state in the first sentence the exact period they cover, including its last day as written in the filing, for example "the quarter ended September 26, 2026".
        
            For each sentence, give one quote from the filing text that supports it. Copy the quote exactly, character for character, as one continuous passage of at most 40 words. Do not shorten it with ellipses, correct its wording or join separate passages."""
        ),
        messages=[# type: ignore
            {
                "role": "user",
                "content": f"filing text: \n{text}"
            }
        ],
        output_config={ # type: ignore
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "summary": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "sentence": {"type": "string"},
                                    "quote": {"type": "string"},
                                },
                                "required": ["sentence", "quote"],
                                "additionalProperties": False,
                            }
                        },
                    },
                    "required": ["summary"],
                    "additionalProperties": False,
                },
            }
        }
    )

    text = next(block.text for block in message.content if block.type == "text")
    data = json.loads(text)
    return data

def llm_get_numbers(summary, form, report_ddl):
    client = anthropic.Anthropic()

    message = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=(
            """You extract the financial figures from a summary of an SEC filing so that each one can be checked against the company's official data.
        
            You are given the form type, the last day of the filing's reporting period, and the summary sentences, each with the quote from the filing that supports it. Return one entry for every figure that states a financial amount or ratio. Skip dates, share counts and counts of people or products.
        
            Metric (choose one):
            - revenue: total company revenue or net sales. Not a segment, product line or region.
            - gross_profit: total gross profit in dollars. Some companies call this gross margin.
            - gross_margin: total gross margin as a percentage of revenue.
            - operating_income: total operating income or loss.
            - net_income: total net income or loss.
            - other: any other figure, including segment or product figures, growth rates and per-share amounts.
        
            Value and unit:
            - For dollar amounts, use unit "million" and give the value in millions of US dollars. $94.9 billion is 94900.
            - For percentages, use unit "%" and give the number only. 46.2% is 46.2.
            - For per-share amounts such as earnings per share or dividends per share, use unit "USD" and give the amount in dollars. $2.70 per share is 2.7.
            - A loss is a negative value.
        
            Period:
            - period_end is the last day of the period the figure covers, written as YYYY-MM-DD.
            - months is the length of that period: 3 for one quarter, 6 or 9 for year-to-date figures, 12 for a full year.
            - If the sentence and quote do not state the period, use the filing's reporting period: for a 10-Q that is the 3 months ending on the given date, for a 10-K the 12 months ending on it.
            - A figure for the prior-year period gets that earlier period's end date.
        
            In quote, copy the part of the given quote or sentence where the figure appears."""
        ),
        messages=[# type: ignore
            {
                "role": "user",
                "content": f"form: {form}\nreporting period ends: {report_ddl}\n\nsummary:\n{json.dumps(summary, indent=2)}"
            }
        ],
        output_config={ # type: ignore
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "numbers": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "metric": {"type": "string", "enum": ["revenue","gross_profit", "gross_margin", "operating_income", "net_income", "other"]},
                                    "value": {"type": "number"},
                                    "unit": {"type": "string", "enum": ["%", "million", "USD"]},
                                    "period_end": {"type": "string"},
                                    "months": {"type": "integer"},
                                    "quote": {"type": "string"},
                                },
                                "required": ["metric", "value", "unit", "period_end", "months", "quote"],
                                "additionalProperties": False,
                            }
                        },
                    },
                    "required": ["numbers"],
                    "additionalProperties": False,
                },
            }
        }
    )

    text = next(block.text for block in message.content if block.type == "text")
    data = json.loads(text)
    return data

if __name__ == '__main__':
    row = conn.execute("SELECT * from filings where form = '10-Q'").fetchone()

    # r = llm_classify(row[2], row[3], get_file(row[5])[:3000])
    text = get_mdna(get_file(row[5]))
    r = llm_abstract(text)

    # for step in r["summary"]:
    #     print(step["sentence"])
    #     print(step["quote"] in text)

    r1 = llm_get_numbers(r["summary"], "10-Q", "2026-06-27")
    print(json.dumps(r1, indent=2))