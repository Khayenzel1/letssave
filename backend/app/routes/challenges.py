from flask import Blueprint, request, g
from app.extensions import db
from app.models import Challenge, Pot, Transaction
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount, parse_date

challenges_bp = Blueprint("challenges", __name__, url_prefix="/api/challenges")


def _own(cid):
    return Challenge.query.filter_by(id=cid, user_id=g.current_user.id).first()


def _apply(ch, data, partial):
    if not partial or "name" in data:
        ch.name = (str(data.get("name") or "").strip() or "52-week challenge")[:80]
    if not partial or "start_date" in data:
        d = parse_date(data.get("start_date"))
        if not d:
            return "start_date must be YYYY-MM-DD"
        ch.start_date = d
    if not partial or "step" in data:
        n = to_amount(data.get("step"))
        if n is None or n <= 0:
            return "step must be a positive amount"
        ch.step = n
    if "weeks" in data:
        try:
            w = int(data["weeks"])
        except (TypeError, ValueError):
            return "weeks must be a whole number"
        if not 1 <= w <= 104:
            return "weeks must be between 1 and 104"
        ch.weeks = w
    if "reverse" in data:
        ch.reverse = bool(data["reverse"])
    if "flat" in data:
        ch.flat = bool(data["flat"])
    if "pot_id" in data:
        pid = data["pot_id"]
        if pid is not None and not Pot.query.filter_by(id=pid, user_id=g.current_user.id).first():
            return "Unknown pot"
        ch.pot_id = pid
    return None


@challenges_bp.get("/")
@auth_required
def list_challenges():
    """
    List savings challenges.
    ---
    tags:
      - Challenges
    """
    rows = Challenge.query.filter_by(user_id=g.current_user.id).order_by(Challenge.start_date).all()
    return success([c.to_dict() for c in rows])


@challenges_bp.post("/")
@auth_required
def create_challenge():
    """
    Start a savings challenge.
    ---
    tags:
      - Challenges
    """
    ch = Challenge(user_id=g.current_user.id)
    if problem := _apply(ch, request.get_json() or {}, partial=False):
        return error(problem)
    db.session.add(ch)
    db.session.commit()
    return success(ch.to_dict(), "Challenge started", 201)


@challenges_bp.put("/<int:cid>")
@auth_required
def update_challenge(cid):
    """
    Edit a savings challenge.
    ---
    tags:
      - Challenges
    """
    ch = _own(cid)
    if not ch:
        return error("Challenge not found", 404)
    if problem := _apply(ch, request.get_json() or {}, partial=True):
        db.session.rollback()
        return error(problem)
    db.session.commit()
    return success(ch.to_dict(), "Challenge saved")


@challenges_bp.delete("/<int:cid>")
@auth_required
def delete_challenge(cid):
    """
    Stop tracking a challenge. The money already moved stays in its pot.
    ---
    tags:
      - Challenges
    """
    ch = _own(cid)
    if not ch:
        return error("Challenge not found", 404)
    db.session.delete(ch)
    db.session.commit()
    return success(None, "Challenge removed")
