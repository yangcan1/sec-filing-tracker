from llm import llm_response
from cik import get_financials
from filing import get_filing
import json

TICKER = input("Please enter ticker: ")
QUESTION = input("Please enter your question: ")

LLM_OUTPUT = "llm_output.json"  # delete this file to ask Claude again

grossprofit, rev, grossProfitMargin = get_financials(TICKER)

passage = get_filing(TICKER)
llm_data = llm_response(QUESTION, passage)
print(json.dumps(llm_data, indent=2, ensure_ascii=False))


for each in llm_data['numbers']:
    metric, value, fiscal_year = each['metric'], each['value'], each['fiscal_year']

    if metric == "Total gross margin":
        tolerance = 0.6
        sec_value = grossprofit[fiscal_year] / 1000000 if fiscal_year in grossprofit else None
    elif metric == "Total gross margin percentage":
        tolerance = 0.06
        sec_value = grossProfitMargin.get(fiscal_year, None)
    else:
        sec_value = None

    if sec_value is None:
        result = 'Unknown'
    elif abs(sec_value - value) <= tolerance:
        result = 'Pass'
    else:
        result = 'Fail'
    print(f"in {fiscal_year} of metric {metric}, llm VS. sec: {value} and {sec_value}. Result is {result}")
