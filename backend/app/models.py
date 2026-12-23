from datetime import datetime, timezone
from app.extensions import db


def _now():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    email_confirmed = db.Column(db.Boolean, default=True)  # False until a new account opens its link
    token_version = db.Column(db.Integer, default=0)  # goes up on a reset, which ends older sign-ins
    created_at = db.Column(db.DateTime, default=_now)

    settings = db.relationship("BudgetSettings", backref="owner", uselist=False, cascade="all, delete-orphan")
    categories = db.relationship("Category", backref="owner", lazy=True, cascade="all, delete-orphan")
    pots = db.relationship("Pot", backref="owner", lazy=True, cascade="all, delete-orphan")
    transactions = db.relationship("Transaction", backref="owner", lazy=True, cascade="all, delete-orphan")
    goals = db.relationship("Goal", backref="owner", lazy=True, cascade="all, delete-orphan")
    plan_items = db.relationship("PlanItem", backref="owner", lazy=True, cascade="all, delete-orphan")
    rules = db.relationship("Rule", backref="owner", lazy=True, cascade="all, delete-orphan")
    challenges = db.relationship("Challenge", backref="owner", lazy=True, cascade="all, delete-orphan")
    password_resets = db.relationship("PasswordReset", backref="owner", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {"id": self.id, "email": self.email, "username": self.username,
                "configured": self.settings is not None}


class PasswordReset(db.Model):
    """One emailed link, to reset a password or confirm an email. Only a hash of its token is kept. Times are UTC."""
    __tablename__ = "password_resets"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    kind = db.Column(db.String(10), default="reset")  # reset | confirm
    token_hash = db.Column(db.String(64), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False, nullable=False)


class BudgetSettings(db.Model):
    __tablename__ = "budget_settings"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    income = db.Column(db.Float, default=0)
    currency = db.Column(db.String(8), default="KES")
    chama_contribution = db.Column(db.Float, default=0)  # per round
    chama_rounds = db.Column(db.Integer, default=0)      # rounds per month
    chama_members = db.Column(db.Integer, default=0)
    alert_pct = db.Column(db.Integer, default=80)        # warn when a category reaches this %
    payday_day = db.Column(db.Integer, default=5)        # payday checklist due by this day
    pace_alerts = db.Column(db.Boolean, default=True)
    salary_day = db.Column(db.Integer, default=25)       # usual payday, starts each pay period
    pay_dates = db.Column(db.JSON, default=dict)         # real paydays: {"2026-12": "2026-12-22"}

    def to_dict(self):
        return {
            "income": self.income,
            "currency": self.currency,
            "chama_contribution": self.chama_contribution,
            "chama_rounds": self.chama_rounds,
            "chama_members": self.chama_members,
            "alert_pct": self.alert_pct,
            "payday_day": self.payday_day,
            "pace_alerts": self.pace_alerts,
            "salary_day": self.salary_day or 25,
            "pay_dates": self.pay_dates or {},
        }


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    monthly_limit = db.Column(db.Float, default=0)
    group = db.Column(db.String(10), default="variable")  # variable | fixed
    color = db.Column(db.String(9), default="#7cc4ff")
    position = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "monthly_limit": self.monthly_limit,
                "group": self.group, "color": self.color, "position": self.position}


class Pot(db.Model):
    """A savings pot (emergency fund, goals fund), a bill being saved for (fees) or a debt being paid off."""
    __tablename__ = "pots"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    kind = db.Column(db.String(10), default="save")  # save | bill | debt
    target = db.Column(db.Float, default=0)
    is_goals_fund = db.Column(db.Boolean, default=False)  # purchases are paid from this pot
    position = db.Column(db.Integer, default=0)

    def to_dict(self, balance=0):
        return {"id": self.id, "name": self.name, "kind": self.kind, "target": self.target,
                "is_goals_fund": self.is_goals_fund, "position": self.position,
                "balance": round(balance, 2)}


class Transaction(db.Model):
    """
    expense: money spent, counted against a category.
    income:  money received.
    move:    money into (+) or out of (-) a pot. For a debt pot, + is a repayment.
    """
    __tablename__ = "transactions"
    __table_args__ = (db.UniqueConstraint("user_id", "ref", name="uq_tx_user_ref"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    kind = db.Column(db.String(10), nullable=False)  # expense | income | move
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    pot_id = db.Column(db.Integer, db.ForeignKey("pots.id", ondelete="SET NULL"), nullable=True)
    party = db.Column(db.String(160), default="")
    note = db.Column(db.String(255), default="")
    source = db.Column(db.String(12), default="manual")  # manual | sms | statement | csv | plan | chama | goal
    ref = db.Column(db.String(64), nullable=True)  # M-Pesa receipt code, plan:<id>, goal:<id> - unique per user
    created_at = db.Column(db.DateTime, default=_now)

    def to_dict(self):
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "amount": self.amount,
            "kind": self.kind,
            "category_id": self.category_id,
            "pot_id": self.pot_id,
            "party": self.party,
            "note": self.note,
            "source": self.source,
            "ref": self.ref,
        }


class Goal(db.Model):
    __tablename__ = "goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    cost = db.Column(db.Float, default=0)
    target_month = db.Column(db.String(7), nullable=True)  # YYYY-MM
    bought_on = db.Column(db.Date, nullable=True)
    price_paid = db.Column(db.Float, nullable=True)
    position = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "cost": self.cost, "target_month": self.target_month,
                "bought_on": self.bought_on.isoformat() if self.bought_on else None,
                "price_paid": self.price_paid, "position": self.position}


class PlanItem(db.Model):
    """One line of a month's payday checklist. Ticking an item with a pot moves the money into that pot."""
    __tablename__ = "plan_items"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    month = db.Column(db.String(7), nullable=False, index=True)  # YYYY-MM
    label = db.Column(db.String(160), nullable=False)
    amount = db.Column(db.Float, default=0)
    pot_id = db.Column(db.Integer, db.ForeignKey("pots.id", ondelete="SET NULL"), nullable=True)
    done = db.Column(db.Boolean, default=False)
    paid_elsewhere = db.Column(db.Boolean, default=False)  # done, but the money was logged another way: no move
    position = db.Column(db.Integer, default=0)

    def to_dict(self):
        return {"id": self.id, "month": self.month, "label": self.label, "amount": self.amount,
                "pot_id": self.pot_id, "done": self.done, "paid_elsewhere": bool(self.paid_elsewhere),
                "position": self.position}


class Rule(db.Model):
    """Learned M-Pesa categorisation: payee -> category, pot or income."""
    __tablename__ = "rules"
    __table_args__ = (db.UniqueConstraint("user_id", "pattern", name="uq_rule_user_pattern"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    pattern = db.Column(db.String(120), nullable=False)
    target = db.Column(db.String(24), nullable=False)  # c:<category id> | p:<pot id> | income

    def to_dict(self):
        return {"id": self.id, "pattern": self.pattern, "target": self.target}


class Challenge(db.Model):
    """
    A weekly savings challenge. Each week has an aim: step * n (the classic 52-week ladder),
    step * (weeks + 1 - n) when reversed, or just step when flat. What was really saved that
    week is a move into the pot with the ref "wk-<challenge id>-<n>", of any amount.
    """
    __tablename__ = "challenges"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False, default="52-week challenge")
    start_date = db.Column(db.Date, nullable=False)
    step = db.Column(db.Float, nullable=False, default=100)
    weeks = db.Column(db.Integer, nullable=False, default=52)
    reverse = db.Column(db.Boolean, default=False)
    flat = db.Column(db.Boolean, default=False)  # True: the same aim (step) every week
    pot_id = db.Column(db.Integer, db.ForeignKey("pots.id", ondelete="SET NULL"), nullable=True)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "start_date": self.start_date.isoformat(),
                "step": self.step, "weeks": self.weeks, "reverse": self.reverse, "flat": bool(self.flat),
                "pot_id": self.pot_id}
