import re
from datetime import date
from flask import jsonify


# ── Response helpers ──────────────────────────────────────────────────────────

def success(data=None, message="OK", status=200):
    return jsonify({"success": True, "message": message, "data": data}), status


def error(message="Error", status=400, detail=None):
    body = {"success": False, "error": message}
    if detail:
        body["detail"] = detail
    return jsonify(body), status


# ── Parsing ───────────────────────────────────────────────────────────────────

MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def parse_date(value):
    """Parse YYYY-MM-DD, return None on failure."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def is_month(value):
    return bool(value and MONTH_RE.match(str(value)))


def to_amount(value):
    """Parse a money amount, return None if it isn't a number."""
    try:
        n = round(float(str(value).replace(",", "")), 2)
    except (TypeError, ValueError):
        return None
    return n


def month_bounds(month):
    """'2027-03' -> (date(2027,3,1), date(2027,4,1))"""
    y, m = int(month[:4]), int(month[5:7])
    start = date(y, m, 1)
    end = date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    return start, end


def normalise_party(party):
    """Key used for learned categorisation rules: upper case, no digits or masks."""
    p = re.sub(r"[\d*]+", " ", str(party or "")).upper()
    return re.sub(r"\s+", " ", p).strip()[:120]
