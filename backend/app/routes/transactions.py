from flask import Blueprint, request, g
from sqlalchemy import or_
from app.extensions import db
from app.models import Transaction, Category, Pot, Rule
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, parse_date, to_amount, is_month, month_bounds, normalise_party

transactions_bp = Blueprint("transactions", __name__, url_prefix="/api/transactions")

VALID_KINDS = {"expense", "income", "move"}
VALID_SOURCES = {"manual", "sms", "statement", "csv", "plan", "chama", "goal"}
MAX_BULK = 1000


def _owned_ids(model):
    return {row.id for row in model.query.with_entities(model.id).filter_by(user_id=g.current_user.id)}


def validate(data, cat_ids, pot_ids, partial=False):
    """Returns (clean dict, error string)."""
    clean = {}
    if not partial or "kind" in data:
        if data.get("kind") not in VALID_KINDS:
            return None, f"kind must be one of {VALID_KINDS}"
        clean["kind"] = data["kind"]
    if not partial or "date" in data:
        d = parse_date(data.get("date"))
        if not d:
            return None, "date must be YYYY-MM-DD"
        clean["date"] = d
    if not partial or "amount" in data:
        n = to_amount(data.get("amount"))
        if n is None or n == 0:
            return None, "amount must be a non-zero number"
        clean["amount"] = n
    if "category_id" in data:
        cid = data["category_id"]
        if cid is not None and cid not in cat_ids:
            return None, "Unknown category"
        clean["category_id"] = cid
    if "pot_id" in data:
        pid = data["pot_id"]
        if pid is not None and pid not in pot_ids:
            return None, "Unknown pot"
        clean["pot_id"] = pid
    for field, size in (("party", 160), ("note", 255)):
        if field in data:
            clean[field] = str(data[field] or "")[:size]
    if "source" in data:
        clean["source"] = data["source"] if data["source"] in VALID_SOURCES else "manual"
    if "ref" in data:
        clean["ref"] = (str(data["ref"]).strip()[:64] or None) if data["ref"] else None
    return clean, None


def _finalise(tx):
    """Keep the kind-specific fields consistent."""
    if tx.kind in ("expense", "income"):
        tx.amount = abs(tx.amount)
        tx.pot_id = None
    if tx.kind != "expense":
        tx.category_id = None
    if tx.kind == "move" and not tx.pot_id:
        return "A move needs a pot"
    return None


@transactions_bp.get("/")
@auth_required
def list_transactions():
    """
    List transactions. Filter with month=YYYY-MM, or from/to dates, q (search), category_id, kind.
    ---
    tags:
      - Transactions
    """
    query = Transaction.query.filter_by(user_id=g.current_user.id)
    month = request.args.get("month")
    if month:
        if not is_month(month):
            return error("month must be YYYY-MM")
        start, end = month_bounds(month)
        query = query.filter(Transaction.date >= start, Transaction.date < end)
    if d := parse_date(request.args.get("from")):
        query = query.filter(Transaction.date >= d)
    if d := parse_date(request.args.get("to")):
        query = query.filter(Transaction.date <= d)
    if q := (request.args.get("q") or "").strip():
        like = f"%{q}%"
        query = query.filter(or_(Transaction.party.ilike(like), Transaction.note.ilike(like)))
    if cid := request.args.get("category_id", type=int):
        query = query.filter_by(category_id=cid)
    if kind := request.args.get("kind"):
        query = query.filter_by(kind=kind)
    items = query.order_by(Transaction.date.desc(), Transaction.id.desc()).limit(5000).all()
    return success([t.to_dict() for t in items])


@transactions_bp.post("/")
@auth_required
def create_transaction():
    """
    Add a transaction.
    ---
    tags:
      - Transactions
    """
    clean, problem = validate(request.get_json() or {}, _owned_ids(Category), _owned_ids(Pot))
    if problem:
        return error(problem)
    if clean.get("ref") and Transaction.query.filter_by(user_id=g.current_user.id, ref=clean["ref"]).first():
        return error("That transaction is already recorded", 409)
    tx = Transaction(user_id=g.current_user.id, **clean)
    if problem := _finalise(tx):
        return error(problem)
    db.session.add(tx)
    db.session.commit()
    return success(tx.to_dict(), "Saved", 201)


@transactions_bp.put("/<int:tx_id>")
@auth_required
def update_transaction(tx_id):
    """
    Edit a transaction.
    ---
    tags:
      - Transactions
    """
    tx = Transaction.query.filter_by(id=tx_id, user_id=g.current_user.id).first()
    if not tx:
        return error("Transaction not found", 404)
    data = request.get_json() or {}
    data.pop("ref", None)  # refs tie a row to M-Pesa, a plan item or a goal: not editable
    clean, problem = validate(data, _owned_ids(Category), _owned_ids(Pot), partial=True)
    if problem:
        return error(problem)
    for key, value in clean.items():
        setattr(tx, key, value)
    if problem := _finalise(tx):
        db.session.rollback()
        return error(problem)
    db.session.commit()
    return success(tx.to_dict(), "Saved")


@transactions_bp.delete("/<int:tx_id>")
@auth_required
def delete_transaction(tx_id):
    """
    Delete a transaction.
    ---
    tags:
      - Transactions
    """
    tx = Transaction.query.filter_by(id=tx_id, user_id=g.current_user.id).first()
    if not tx:
        return error("Transaction not found", 404)
    data = tx.to_dict()
    db.session.delete(tx)
    db.session.commit()
    return success(data, "Deleted")


@transactions_bp.post("/known-refs")
@auth_required
def known_refs():
    """
    Which of these M-Pesa receipt codes are already saved? Used to flag duplicates before an import.
    ---
    tags:
      - Transactions
    """
    refs = [str(r)[:64] for r in (request.get_json() or {}).get("refs", [])][:MAX_BULK]
    if not refs:
        return success([])
    rows = Transaction.query.with_entities(Transaction.ref).filter(
        Transaction.user_id == g.current_user.id, Transaction.ref.in_(refs)).all()
    return success([r.ref for r in rows])


@transactions_bp.post("/bulk")
@auth_required
def bulk_import():
    """
    Import many transactions at once (M-Pesa SMS, statement or CSV).
    Rows whose ref is already saved are skipped. Each row may carry "learn": true
    to remember its payee -> category/pot/income for next time.
    ---
    tags:
      - Transactions
    """
    rows = (request.get_json() or {}).get("transactions", [])
    if not isinstance(rows, list) or not rows:
        return error("transactions must be a non-empty list")
    if len(rows) > MAX_BULK:
        return error(f"At most {MAX_BULK} transactions per import")

    uid = g.current_user.id
    cat_ids, pot_ids = _owned_ids(Category), _owned_ids(Pot)
    seen = {r.ref for r in Transaction.query.with_entities(Transaction.ref).filter(
        Transaction.user_id == uid, Transaction.ref.isnot(None))}
    rules = {r.pattern: r for r in Rule.query.filter_by(user_id=uid)}
    created, skipped, problems = [], 0, []

    for i, row in enumerate(rows):
        clean, problem = validate(row, cat_ids, pot_ids)
        if problem:
            problems.append(f"Row {i + 1}: {problem}")
            continue
        if clean.get("ref") and clean["ref"] in seen:
            skipped += 1
            continue
        tx = Transaction(user_id=uid, **clean)
        if problem := _finalise(tx):
            problems.append(f"Row {i + 1}: {problem}")
            continue
        db.session.add(tx)
        created.append(tx)
        if tx.ref:
            seen.add(tx.ref)

        pattern = normalise_party(tx.party)
        if row.get("learn") and pattern:
            target = ("income" if tx.kind == "income" else
                      f"p:{tx.pot_id}" if tx.kind == "move" else
                      f"c:{tx.category_id}" if tx.category_id else None)
            if target:
                if pattern in rules:
                    rules[pattern].target = target
                else:
                    rules[pattern] = Rule(user_id=uid, pattern=pattern, target=target)
                    db.session.add(rules[pattern])

    db.session.commit()
    return success({"created": len(created), "skipped": skipped, "problems": problems[:20],
                    "transactions": [t.to_dict() for t in created]},
                   f"Imported {len(created)} transactions", 201)
