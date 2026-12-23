from datetime import date
from flask import Blueprint, request, g
from app.extensions import db
from app.models import PlanItem, Pot, Transaction
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount, is_month

plan_bp = Blueprint("plan", __name__, url_prefix="/api/plan")


def _own(item_id):
    return PlanItem.query.filter_by(id=item_id, user_id=g.current_user.id).first()


def _ref(item):
    return f"plan:{item.id}"


def _pot_ok(pot_id):
    return pot_id is None or Pot.query.filter_by(id=pot_id, user_id=g.current_user.id).first() is not None


def _sync_move(item):
    """A ticked item with a pot has exactly one move into that pot, unless it was paid elsewhere; an unticked one has none."""
    uid = g.current_user.id
    Transaction.query.filter_by(user_id=uid, ref=_ref(item)).delete()
    if item.done and item.pot_id and item.amount and not item.paid_elsewhere:
        today = date.today()
        when = today if today.strftime("%Y-%m") == item.month else date(int(item.month[:4]), int(item.month[5:]), 1)
        db.session.add(Transaction(user_id=uid, date=when, amount=item.amount, kind="move",
                                   pot_id=item.pot_id, party=item.label, note="Payday plan",
                                   source="plan", ref=_ref(item)))


@plan_bp.get("/")
@auth_required
def list_plan():
    """
    Payday checklist items. Filter with month=YYYY-MM or year=YYYY.
    ---
    tags:
      - Plan
    """
    query = PlanItem.query.filter_by(user_id=g.current_user.id)
    if month := request.args.get("month"):
        query = query.filter_by(month=month)
    elif year := request.args.get("year"):
        query = query.filter(PlanItem.month.like(f"{year}-%"))
    items = query.order_by(PlanItem.month, PlanItem.position, PlanItem.id).all()
    return success([i.to_dict() for i in items])


@plan_bp.post("/")
@auth_required
def create_item():
    """
    Add a checklist item to a month.
    ---
    tags:
      - Plan
    """
    data = request.get_json() or {}
    label = (data.get("label") or "").strip()
    amount = to_amount(data.get("amount", 0))
    if not is_month(data.get("month")):
        return error("month must be YYYY-MM")
    if not label:
        return error("label is required")
    if amount is None or amount < 0:
        return error("amount must be a positive number")
    if not _pot_ok(data.get("pot_id")):
        return error("Unknown pot")
    item = PlanItem(user_id=g.current_user.id, month=data["month"], label=label[:160], amount=amount,
                    pot_id=data.get("pot_id"), position=999)
    db.session.add(item)
    db.session.commit()
    return success(item.to_dict(), "Item added", 201)


@plan_bp.put("/<int:item_id>")
@auth_required
def update_item(item_id):
    """
    Edit a checklist item.
    ---
    tags:
      - Plan
    """
    item = _own(item_id)
    if not item:
        return error("Item not found", 404)
    data = request.get_json() or {}
    if "label" in data:
        if not (data["label"] or "").strip():
            return error("label is required")
        item.label = data["label"].strip()[:160]
    if "amount" in data:
        n = to_amount(data["amount"])
        if n is None or n < 0:
            return error("amount must be a positive number")
        item.amount = n
    if "pot_id" in data:
        if not _pot_ok(data["pot_id"]):
            return error("Unknown pot")
        item.pot_id = data["pot_id"]
    if "paid_elsewhere" in data and bool(data["paid_elsewhere"]) != bool(item.paid_elsewhere):
        item.paid_elsewhere = item.done = bool(data["paid_elsewhere"])
    _sync_move(item)
    db.session.commit()
    return success(item.to_dict(), "Item saved")


@plan_bp.delete("/<int:item_id>")
@auth_required
def delete_item(item_id):
    """
    Delete a checklist item (and the money move it made, if ticked).
    ---
    tags:
      - Plan
    """
    item = _own(item_id)
    if not item:
        return error("Item not found", 404)
    Transaction.query.filter_by(user_id=g.current_user.id, ref=_ref(item)).delete()
    db.session.delete(item)
    db.session.commit()
    return success(None, "Item deleted")


@plan_bp.post("/<int:item_id>/toggle")
@auth_required
def toggle_item(item_id):
    """
    Tick or untick an item. Ticking an item with a pot moves its amount into the pot.
    ---
    tags:
      - Plan
    """
    item = _own(item_id)
    if not item:
        return error("Item not found", 404)
    item.done = not item.done
    item.paid_elsewhere = False
    _sync_move(item)
    db.session.commit()
    return success(item.to_dict(), "Done" if item.done else "Not done")


@plan_bp.post("/copy")
@auth_required
def copy_month():
    """
    Copy one month's checklist (unticked) into other months that have no items yet.
    ---
    tags:
      - Plan
    """
    data = request.get_json() or {}
    source, targets = data.get("from"), data.get("to") or []
    if not is_month(source) or not all(is_month(t) for t in targets):
        return error("from and to must be YYYY-MM")
    uid = g.current_user.id
    items = PlanItem.query.filter_by(user_id=uid, month=source).order_by(PlanItem.position).all()
    copied = 0
    for month in targets[:24]:
        if month == source or PlanItem.query.filter_by(user_id=uid, month=month).first():
            continue
        for i in items:
            db.session.add(PlanItem(user_id=uid, month=month, label=i.label, amount=i.amount,
                                    pot_id=i.pot_id, position=i.position))
        copied += 1
    db.session.commit()
    return success({"months": copied}, f"Copied to {copied} months")
