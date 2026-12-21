"""
Starting data for a new budget.

"plan2027" is the full 2027 plan: KES 103,000 take-home, fixed costs of 37,200,
a 25,000 variable budget, debt cleared in January, fees paid Jan-Apr and the
seven purchase goals. "fresh" scales the same categories to any income.
"""

VARIABLE = [
    ("Groceries", 10000, "#7cc4ff"),
    ("Eating out", 4000, "#f2a65a"),
    ("Bolt & taxis", 2000, "#ff8fb1"),
    ("Shopping & fun", 4000, "#c3a6ff"),
    ("Toiletries & household", 2000, "#5ed6d0"),
    ("Airtime & data", 1000, "#e6d36b"),
    ("Extra help for home", 2000, "#9fd38a"),
    ("Other & M-Pesa charges", 0, "#9fb3a6"),
]

FIXED = [
    ("Rent", 23500),
    ("Water & garbage", 700),
    ("Electricity", 1500),
    ("Wi-Fi", 1500),
    ("Fare", 4000),
    ("Sending home (fixed)", 4000),
    ("Chama", 2000),
]

GOALS_2027 = [
    ("Driving school", 20000, "2027-05"),
    ("Monitor", 18000, "2027-05"),
    ("Phone", 35000, "2027-06"),
    ("Trip 1", 50000, "2027-08"),
    ("TV", 35000, "2027-11"),
    ("Trip 2", 50000, "2027-12"),
    ("Art for the house", 10000, "2027-12"),
]

SETUP_CHECKLIST = [
    "Open a separate savings account (different bank or M-Shwari Lock Savings)",
    "Set a standing order so savings leave on payday",
    "Cancel subscriptions you don't use",
    "Put December's leftovers toward the debt",
]


def plan_2027_items(pots):
    """pots: dict of key -> Pot. Returns [(month, label, amount, pot_id)]"""
    items = [("2026-12", label, 0, None) for label in SETUP_CHECKLIST]
    for m in range(1, 13):
        month = f"2027-{m:02d}"
        items.append((month, "Fixed costs (rent, bills, fare, home, chama)", 37200, None))
        if m == 1:
            items.append((month, "Clear the debt", 11000, pots["debt"].id))
        if m <= 4:
            items.append((month, "School fees (Jan-Apr)", 15000, pots["fees"].id))
        items.append((month, "Emergency fund", 10000, pots["em"].id))
        goals_amount = 4800 if m == 1 else 15800 if m <= 4 else 30800
        items.append((month, "Goals fund", goals_amount, pots["gf"].id))
    return items
