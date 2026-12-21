from flask import Blueprint, request, g
from app.extensions import db
from app.models import BudgetSettings, Category, Pot, Goal, PlanItem
from app.middleware.auth import auth_required
from app.utils.helpers import success, error, to_amount
from app.utils.presets import VARIABLE, FIXED, GOALS_2027, plan_2027_items

setup_bp = Blueprint("setup", __name__, url_prefix="/api/setup")


@setup_bp.post("/")
@auth_required
def setup():
    """
    Create a budget from a preset: "plan2027" (the full 2027 plan) or "fresh" (scaled to an income).
    ---
    tags:
      - Setup
    """
    user = g.current_user
    if user.settings is not None:
        return error("This account already has a budget. Reset it in Settings first.", 409)

    data = request.get_json() or {}
    preset = data.get("preset", "fresh")
    if preset == "plan2027":
        income = 103000
    else:
        income = to_amount(data.get("income"))
        if not income or income <= 0:
            return error("Enter your monthly take-home pay")
    scale = income / 103000

    db.session.add(BudgetSettings(
        user_id=user.id, income=income,
        chama_contribution=1000 if preset == "plan2027" else 0,
        chama_rounds=2 if preset == "plan2027" else 0,
        chama_members=4 if preset == "plan2027" else 0,
    ))

    for i, (name, limit, color) in enumerate(VARIABLE):
        db.session.add(Category(user_id=user.id, name=name, monthly_limit=round(limit * scale, -2),
                                group="variable", color=color, position=i))
    for i, (name, limit) in enumerate(FIXED):
        db.session.add(Category(user_id=user.id, name=name,
                                monthly_limit=limit if preset == "plan2027" else 0,
                                group="fixed", color="#6f8579", position=100 + i))

    variable_budget = sum(round(v[1] * scale, -2) for v in VARIABLE)
    pots = {
        "em": Pot(user_id=user.id, name="Emergency fund", kind="save",
                  target=120000 if preset == "plan2027" else round(variable_budget * 3, -3), position=0),
        "gf": Pot(user_id=user.id, name="Goals fund", kind="save", is_goals_fund=True,
                  target=sum(gl[1] for gl in GOALS_2027) if preset == "plan2027" else 0, position=1),
    }
    if preset == "plan2027":
        pots["fees"] = Pot(user_id=user.id, name="School fees (Jan-Apr)", kind="bill", target=60000, position=2)
        pots["debt"] = Pot(user_id=user.id, name="Debt", kind="debt", target=11000, position=3)
    db.session.add_all(pots.values())
    db.session.flush()

    if preset == "plan2027":
        for i, (name, cost, month) in enumerate(GOALS_2027):
            db.session.add(Goal(user_id=user.id, name=name, cost=cost, target_month=month, position=i))
        for i, (month, label, amount, pot_id) in enumerate(plan_2027_items(pots)):
            db.session.add(PlanItem(user_id=user.id, month=month, label=label, amount=amount,
                                    pot_id=pot_id, position=i))

    db.session.commit()
    return success(user.to_dict(), "Budget created", 201)
