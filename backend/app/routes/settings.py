from flask import Blueprint, request, g
from app.extensions import db
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount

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
                          ("alert_pct", 10, 100), ("payday_day", 1, 28)):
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

    db.session.commit()
    return success(s.to_dict(), "Settings saved")
