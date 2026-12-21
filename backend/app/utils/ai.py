"""
Claude calls for the AI coach and for sorting imported M-Pesa transactions.

Both need ANTHROPIC_API_KEY on the server. Fallbacks are on: if the model
declines a request, the API retries it on a fallback model in the same call.
"""
import json
import anthropic
from flask import current_app

COACH_SYSTEM = (
    "You are a warm but direct budgeting coach for someone in Kenya who earns a salary, "
    "pays in Kenyan shillings (mostly through M-Pesa) and is building the habit of saving. "
    "You get their budget data as JSON. Use their real numbers. Be specific: name categories "
    "and KES amounts. Keep answers under 200 words, plain text, short paragraphs or '-' lists, "
    "no headings. Do not recommend specific investment products, funds or shares; if asked, say "
    "you're not a licensed adviser and suggest talking to one."
)

SORT_SYSTEM = (
    "You sort M-Pesa transactions into a person's budget categories. For each transaction pick "
    "the single best option id from the list you are given, judging by the payee name and amount. "
    "Use an empty string when you can't tell (for example a transfer to a private person)."
)


class AIUnavailable(Exception):
    pass


def _client():
    key = current_app.config.get("ANTHROPIC_API_KEY")
    if not key:
        raise AIUnavailable("AI isn't set up on this server (ANTHROPIC_API_KEY is missing).")
    return anthropic.Anthropic(api_key=key)


def _create(**kwargs):
    response = _client().beta.messages.create(
        model=current_app.config["ANTHROPIC_MODEL"],
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        **kwargs,
    )
    if response.stop_reason == "refusal":
        raise AIUnavailable("The AI declined to answer that one. Try rephrasing.")
    return "".join(b.text for b in response.content if b.type == "text").strip()


def coach(summary, question=""):
    ask = question.strip() or (
        "Review my month: what's going well, the two or three biggest leaks with exact KES "
        "figures, and three concrete things to do for the rest of the month."
    )
    return _create(
        max_tokens=4000,
        system=COACH_SYSTEM,
        output_config={"effort": "medium"},
        messages=[{"role": "user",
                   "content": f"My budget data:\n{json.dumps(summary, ensure_ascii=False)}\n\n{ask[:1000]}"}],
    )


def sort_transactions(rows, options):
    """rows: [{i, party, amount, kind}], options: [{id, name}] -> {i: option id}"""
    valid = {str(o["id"]) for o in options}
    text = _create(
        max_tokens=8000,
        system=SORT_SYSTEM,
        output_config={
            "effort": "low",
            "format": {
                "type": "json_schema",
                "schema": {
                    "type": "object",
                    "properties": {
                        "rows": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {"i": {"type": "integer"}, "id": {"type": "string"}},
                                "required": ["i", "id"],
                                "additionalProperties": False,
                            },
                        }
                    },
                    "required": ["rows"],
                    "additionalProperties": False,
                },
            },
        },
        messages=[{"role": "user", "content": json.dumps({"options": options, "transactions": rows},
                                                         ensure_ascii=False)}],
    )
    result = json.loads(text)
    return {r["i"]: r["id"] for r in result.get("rows", []) if r.get("id") in valid}
