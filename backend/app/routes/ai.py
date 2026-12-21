import anthropic
from flask import Blueprint, request, current_app
from app.middleware.auth import auth_required
from app.utils.helpers import success, error
from app.utils.ai import coach, sort_transactions, AIUnavailable

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


def _fail(e):
    if isinstance(e, AIUnavailable):
        return error(str(e), 503)
    if isinstance(e, anthropic.RateLimitError):
        return error("The AI is busy right now. Try again in a minute.", 429)
    if isinstance(e, anthropic.APIStatusError):
        current_app.logger.warning(f"Anthropic API error {e.status_code}: {e.message}")
        return error("The AI service returned an error. Try again later.", 502)
    if isinstance(e, anthropic.APIConnectionError):
        return error("Couldn't reach the AI service. Try again later.", 502)
    raise e


@ai_bp.get("/status")
@auth_required
def status():
    """
    Is the AI coach available on this server?
    ---
    tags:
      - AI
    """
    return success({"enabled": bool(current_app.config.get("ANTHROPIC_API_KEY"))})


@ai_bp.post("/coach")
@auth_required
def ask_coach():
    """
    Ask the AI coach about your month. Send a summary of the month and an optional question.
    ---
    tags:
      - AI
    """
    data = request.get_json() or {}
    summary = data.get("summary")
    if not isinstance(summary, dict):
        return error("summary is required")
    if len(str(summary)) > 30000:
        return error("summary is too large")
    try:
        answer = coach(summary, str(data.get("question") or ""))
    except Exception as e:  # noqa: BLE001 - mapped to a clean response in _fail
        return _fail(e)
    return success({"answer": answer})


@ai_bp.post("/categorize")
@auth_required
def categorize():
    """
    Suggest a category for imported transactions the rules couldn't place.
    ---
    tags:
      - AI
    """
    data = request.get_json() or {}
    rows, options = data.get("rows") or [], data.get("options") or []
    if not rows or not options:
        return error("rows and options are required")
    rows = [{"i": int(r["i"]), "party": str(r.get("party", ""))[:120], "amount": r.get("amount"),
             "kind": r.get("kind")} for r in rows[:300]]
    options = [{"id": str(o["id"])[:24], "name": str(o["name"])[:80]} for o in options[:80]]
    try:
        picks = sort_transactions(rows, options)
    except Exception as e:  # noqa: BLE001
        return _fail(e)
    return success({"picks": picks})
