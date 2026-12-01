"""Lexical discussion cues, never verified transfers or player sentiment."""

import json
import re
from decimal import Decimal

import pandas as pd


COLUMNS = [
    "comment_id", "video_id", "text_raw", "source_url", "topic_tags",
    "topic_triggers", "amount_raw", "amount_values", "unresolved_amount_raw", "money_context",
    "require_review", "evidence_status",
]
TOPICS = {
    "transfer preference": r"\b(?:sign|buy|sell|keep|retain|release|get rid)\b",
    "fee discussion": r"\b(?:fees?|price|worth|costs?|paid|spend|spent|bids?)\b",
    "loan": r"\b(?:loans?|loanees?)\b",
    "contract": r"\b(?:contracts?|extensions?|renew|renewal|expires?|expiry|expiring)\b",
    "playing time": r"\b(?:minutes|bench|benched|starts?|starter|starting|playing time|game time)\b",
    "performance": r"\b(?:goals?|assists?|tackles?|saves?|finishing|defending|brilliant|awful|excellent|poor|performance)\b",
}
TOPICS = {topic: re.compile(pattern, re.I) for topic, pattern in TOPICS.items()}
AMOUNT = re.compile(
    r"[£€$]\s*(?P<number>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)"
    r"(?:\s*(?P<unit>billion|million|thousand|k|m)\b)?"
    r"(?!\w|,\d|\.\d)", re.I,
)
UNRESOLVED_AMOUNT = re.compile(
    r"(?<![\w.,])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
    r"(?:\s*[-–—]\s*(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)?"
    r"\s*(?:billion|million|thousand|k|m)\b(?!\w|,\d|\.\d)", re.I,
)
SCALES = {"": 1, "k": 1000, "thousand": 1000, "m": 1000000,
          "million": 1000000, "billion": 1000000000}
WAGE_CUES = re.compile(
    r"\b(?:wages?|salary|salaries|weekly|monthly|annually|pw|per week|per month|per year)\b"
    r"|/\s*(?:week|wk|month|year)\b", re.I,
)
TRANSFER_CUES = re.compile(r"\b(?:transfers?|fees?|bids?|sign|buy|sell|net spend)\b", re.I)
OTHER_COST_CUES = re.compile(r"\b(?:tickets?|shirts?|subscriptions?|merchandise|merch)\b", re.I)
COMPARISON = re.compile(r"\b(?:better|worse|compared|versus|vs)\b|\b(?:more|less|rather) than\b|[<>]", re.I)


def extract_discussion(comments: pd.DataFrame) -> pd.DataFrame:
    """Return one row per input comment, with JSON arrays/maps for export.

    Amount values expand written units in their original currency; currencies
    are retained in amount_raw and never converted or attributed to a player.
    money_context describes comment-level cues, not any individual amount.
    Negation, comparisons and reported claims remain uninterpreted evidence.
    Unresolved number/unit text receives neither a currency nor numeric value.
    """
    records = []
    for comment in comments.to_dict("records"):
        raw = comment.get("text_raw", "")
        text = raw if isinstance(raw, str) else ""
        triggers = {
            topic: list(dict.fromkeys(match.group() for match in pattern.finditer(text)))
            for topic, pattern in TOPICS.items() if pattern.search(text)
        }
        amounts = list(AMOUNT.finditer(text))
        unresolved = [m.group() for m in UNRESOLVED_AMOUNT.finditer(text)
                      if not any(m.start() < a.end() and a.start() < m.end() for a in amounts)]
        values = []
        for match in amounts:
            value = Decimal(match["number"].replace(",", "")) * SCALES[(match["unit"] or "").lower()]
            values.append(int(value) if value == value.to_integral_value() else float(value))
        wage = bool(WAGE_CUES.search(text))
        transfer = bool(TRANSFER_CUES.search(text))
        context = "unclear"
        if amounts and not OTHER_COST_CUES.search(text):
            if wage and not transfer:
                context = "wage-like"
            elif transfer and not wage:
                context = "transfer-like"
        records.append({
            **{key: comment.get(key, "") for key in COLUMNS[:4]},
            "topic_tags": json.dumps(list(triggers), ensure_ascii=False),
            "topic_triggers": json.dumps(triggers, ensure_ascii=False),
            "amount_raw": json.dumps([match.group() for match in amounts], ensure_ascii=False),
            "amount_values": json.dumps(values),
            "unresolved_amount_raw": json.dumps(unresolved, ensure_ascii=False),
            "money_context": context,
            "require_review": bool(amounts or unresolved or COMPARISON.search(text)),
            "evidence_status": "lexical cues; unverified" + ("; unresolved number/unit text" if unresolved else ""),
        })
    result = pd.DataFrame(records, columns=COLUMNS)
    result["require_review"] = result["require_review"].astype(bool)
    return result
