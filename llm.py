import requests
import json
import anthropic
import os
from dotenv import load_dotenv

load_dotenv()  # Reads variables from a local .env file
API_KEY = os.getenv("ANTHROPIC_API_KEY")


def llm_response(question, passage):
    client = anthropic.Anthropic()

    message = client.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        system=(
            "Follow this rules strictly: 只根据下面的文字回答，每个数字附原文出处"
        ),
        messages=[# type: ignore
            {
                "role": "user",
                "content": f"question: {question}\n{passage}"
            }
        ],
        output_config={ # type: ignore
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "answer": {"type": "string"},
                        "numbers": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "metric": {"type": "string", "enum": ["Total gross margin", "Total gross margin percentage", "other"]},
                                    "fiscal_year": {"type": "integer"},
                                    "value": {"type": "number"},
                                    "unit": {"type": "string", "enum": ["%", "million"]},
                                    "quote": {"type": "string"},
                                },
                                "required": ["metric", "fiscal_year", "value", "unit", "quote"],
                                "additionalProperties": False,
                            }
                        },
                    },
                    "required": ["answer", "numbers"],
                    "additionalProperties": False,
                },
            }
        }
    )

    text = next(block.text for block in message.content if block.type == "text")
    data = json.loads(text)
    return data
