from flask import Blueprint, request, g
from app.extensions import db
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount, parse_date

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")


@settings_bp.get("/")
@auth_required
def get_settings():
    """
    Get income, chama and alert settings.
    ---
    tags:
      - Settings
    """
    s = g.current_user.settings
    if s is None:
        return error("No budget yet", 404)
    return success(s.to_dict())


@settings_bp.put("/")
@auth_required
def update_settings():
    """
    Update income, chama and alert settings.
    ---
    tags:
      - Settings
    """
    s = g.current_user.settings
    if s is None:
        return error("No budget yet", 404)
    data = request.get_json() or {}

    for field in ("income", "chama_contribution"):
        if field in data:
            n = to_amount(data[field])
            if n is None or n < 0:
                return error(f"{field} must be a positive number")
            setattr(s, field, n)
    for field, lo, hi in (("chama_rounds", 0, 31), ("chama_members", 0, 100),
                          ("alert_pct", 10, 100), ("payday_day", 1, 28),
                          ("salary_day", 1, 31)):
        if field in data:
            try:
                n = int(data[field])
            except (TypeError, ValueError):
                return error(f"{field} must be a whole number")
            if not lo <= n <= hi:
                return error(f"{field} must be between {lo} and {hi}")
            setattr(s, field, n)
    if "pace_alerts" in data:
        s.pace_alerts = bool(data["pace_alerts"])

    if "pay_dates" in data:
        # {"YYYY-MM": "YYYY-MM-DD"} sets the real payday of a month, null goes back to the usual day
        if not isinstance(data["pay_dates"], dict):
            return error("pay_dates must be an object")
        dates = dict(s.pay_dates or {})
        for month, day in data["pay_dates"].items():
            if day is None:
                dates.pop(month, None)
                continue
            d = parse_date(day)
            if d is None or d.isoformat()[:7] != month:
                return error("A payday must be a date in its own month")
            dates[month] = d.isoformat()
        s.pay_dates = dates

    db.session.commit()
    return success(s.to_dict(), "Settings saved")
