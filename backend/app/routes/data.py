from datetime import datetime, timezone
from flask import Blueprint, request, g
from app.extensions import db
from app.models import BudgetSettings, Category, Pot, Transaction, Goal, PlanItem, Rule, Challenge
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, parse_date

data_bp = Blueprint("data", __name__, url_prefix="/api/data")

MODELS = (Transaction, PlanItem, Goal, Rule, Category, Pot)


def _wipe(uid):
    Challenge.query.filter_by(user_id=uid).delete()  # before pots: it points at one
    for model in MODELS:
        model.query.filter_by(user_id=uid).delete()
    BudgetSettings.query.filter_by(user_id=uid).delete()


@data_bp.get("/export")
@auth_required
def export_data():
    """
    Everything in your budget as one JSON backup.
    ---
    tags:
      - Data
    """
    u = g.current_user
    uid = u.id

    def rows(model):
        return [r.to_dict() for r in model.query.filter_by(user_id=uid).all()]

    return success({
        "app": "letssave",
        "version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "settings": u.settings.to_dict() if u.settings else None,
        "categories": rows(Category),
        "pots": [p.to_dict() for p in Pot.query.filter_by(user_id=uid).all()],
        "goals": rows(Goal),
        "plan": rows(PlanItem),
        "rules": rows(Rule),
        "challenges": rows(Challenge),
        "transactions": rows(Transaction),
    })


@data_bp.post("/import")
@auth_required
def import_data():
    """
    Replace your budget with a JSON backup made by /export.
    ---
    tags:
      - Data
    """
    backup = request.get_json() or {}
    if backup.get("app") != "letssave" or not backup.get("settings"):
        return error("That file isn't a LetsSave backup")
    uid = g.current_user.id
    _wipe(uid)

    s = backup["settings"]
    db.session.add(BudgetSettings(user_id=uid, **{k: s[k] for k in BudgetSettings().to_dict() if k in s}))

    cat_map, pot_map = {}, {}
    for c in backup.get("categories", []):
        cat = Category(user_id=uid, name=c["name"], monthly_limit=c.get("monthly_limit", 0),
                       group=c.get("group", "variable"), color=c.get("color", "#7cc4ff"), position=c.get("position", 0))
        db.session.add(cat)
        db.session.flush()
        cat_map[c["id"]] = cat.id
    for p in backup.get("pots", []):
        pot = Pot(user_id=uid, name=p["name"], kind=p.get("kind", "save"), target=p.get("target", 0),
                  is_goals_fund=p.get("is_goals_fund", False), position=p.get("position", 0))
        db.session.add(pot)
        db.session.flush()
        pot_map[p["id"]] = pot.id

    goal_map, plan_map = {}, {}
    for gl in backup.get("goals", []):
        goal = Goal(user_id=uid, name=gl["name"], cost=gl.get("cost", 0), target_month=gl.get("target_month"),
                    bought_on=parse_date(gl.get("bought_on")), price_paid=gl.get("price_paid"),
                    position=gl.get("position", 0))
        db.session.add(goal)
        db.session.flush()
        goal_map[gl["id"]] = goal.id
    for i in backup.get("plan", []):
        item = PlanItem(user_id=uid, month=i["month"], label=i["label"], amount=i.get("amount", 0),
                        pot_id=pot_map.get(i.get("pot_id")), done=i.get("done", False),
                        paid_elsewhere=i.get("paid_elsewhere", False), position=i.get("position", 0))
        db.session.add(item)
        db.session.flush()
        plan_map[i["id"]] = item.id

    challenge_map = {}
    for c in backup.get("challenges", []):
        ch = Challenge(user_id=uid, name=c["name"], start_date=parse_date(c["start_date"]), step=c["step"],
                       weeks=c["weeks"], reverse=c.get("reverse", False), flat=c.get("flat", False),
                       pot_id=pot_map.get(c.get("pot_id")))
        db.session.add(ch)
        db.session.flush()
        challenge_map[str(c["id"])] = ch.id

    def remap_target(target):
        if target.startswith("c:"):
            new = cat_map.get(int(target[2:]))
            return f"c:{new}" if new else None
        if target.startswith("p:"):
            new = pot_map.get(int(target[2:]))
            return f"p:{new}" if new else None
        return target

    for r in backup.get("rules", []):
        target = remap_target(r["target"])
        if target:
            db.session.add(Rule(user_id=uid, pattern=r["pattern"], target=target))

    def remap_ref(ref):
        # plan:<id> and goal:<id> refs point at rows that just got new ids
        if ref and ref.startswith("plan:"):
            return f"plan:{plan_map.get(int(ref[5:]), ref[5:])}"
        if ref and ref.startswith("goal:"):
            return f"goal:{goal_map.get(int(ref[5:]), ref[5:])}"
        if ref and ref.startswith("wk-"):  # wk-<challenge id>-<week>
            _, cid, week = ref.split("-")
            return f"wk-{challenge_map.get(cid, cid)}-{week}"
        return ref

    for t in backup.get("transactions", []):
        db.session.add(Transaction(
            user_id=uid, date=parse_date(t["date"]), amount=t["amount"], kind=t["kind"],
            category_id=cat_map.get(t.get("category_id")), pot_id=pot_map.get(t.get("pot_id")),
            party=t.get("party", ""), note=t.get("note", ""), source=t.get("source", "manual"),
            ref=remap_ref(t.get("ref"))))

    db.session.commit()
    return success(None, "Backup restored")


@data_bp.delete("/")
@auth_required
def reset_data():
    """
    Delete the whole budget but keep the account, so you can start again.
    ---
    tags:
      - Data
    """
    _wipe(g.current_user.id)
    db.session.commit()
    return success(None, "Budget deleted")
