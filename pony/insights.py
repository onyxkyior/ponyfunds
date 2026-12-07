"""Insights: the numbers behind the public Insights page, and one small model.

Every count and total comes from MySQL (pony/sql_templates.py, INSIGHTS_*).
The model groups open awards by two things a student cares about: how much
money, and how soon the deadline is. It is k-means clustering, written out
here in a few lines of NumPy so every step can be read and explained.
"""
import math
from datetime import date

import numpy as np

from . import db
from . import sql_templates as q

GROUPS = {
    "All students": [],
    "Undergraduates": ["Freshman", "Sophomore", "Junior", "Senior"],
    "Graduate students": ["Graduate", "Masters", "Professional", "PhD"],
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# Same population as the student pages (repo.search_catalog): listings hidden from students in the
# funding review (jobs without a named stipend or tuition benefit) are left out of every chart.
SHOWN_ONLY = ("\n   AND NOT EXISTS (SELECT 1 FROM listing_details ld_hidden"
              " WHERE ld_hidden.scholarship_id = s.scholarship_id AND ld_hidden.shown_to_students = 0)")


def _condition(group):
    codes = GROUPS[group]
    if not codes:
        return SHOWN_ONLY, []
    return SHOWN_ONLY + q.INSIGHTS_LEVEL_CONDITION.format(placeholders=q.placeholders(len(codes))), list(codes)


def sql_for(template, group):
    """The SQL text exactly as MySQL receives it (values still separate), for the "Show the SQL" boxes."""
    cond, params = _condition(group)
    return template.format(level_condition=cond).strip(), params


def run(template, group, leading=()):
    """leading: values for %s markers that come before the class-year condition (e.g. the day window)."""
    sql, params = sql_for(template, group)
    # Some queries use the class-year condition more than once (one per UNION half or subquery).
    params = list(leading) + params * sql.count("sl.level_code IN")
    return db.fetch_all(sql, params)


def load(group):
    """Everything the Insights page shows, in one dict."""
    return {name: run(getattr(q, f"INSIGHTS_{name.upper()}"), group)
            for name in ("summary", "by_level", "by_school", "by_month", "by_type", "upcoming", "most_saved",
                         "funnel", "model_points", "coverage", "amount_bands", "by_method", "by_source",
                         "by_program", "by_week", "completeness")}


def deadline_window(group, days):
    return run(q.INSIGHTS_DEADLINE_WINDOW, group, leading=(int(days),))


def story(d):
    """Plain sentences about what the data shows. Every number comes from the query results in d."""
    s, out = d["summary"][0], []
    n = int(s["open_awards"] or 0)
    if not n:
        return out
    schools = [r for r in d["by_school"] if r["school"] != "Open to all SMU schools" and r["awards"]]
    allsch = next((int(r["awards"]) for r in d["by_school"] if r["school"] == "Open to all SMU schools"), 0)
    if schools:
        top = schools[0]
        out.append(f"**{top['school']}** has the most school-specific listings ({int(top['awards'])}), and "
                   f"**{allsch} of {n}** open listings are open to students in every SMU school.")
    if d["by_level"]:
        lv = max(d["by_level"], key=lambda r: r["awards"])
        out.append(f"**{lv['level_label']}** is the most represented class year ({int(lv['awards'])} listings).")
    if d["by_month"]:
        busy = max(d["by_month"], key=lambda r: r["awards"])
        out.append(f"Deadlines cluster in **{month_label(busy['deadline_year'], busy['deadline_month'])}** "
                   f"({int(busy['awards'])} listings due).")
    if d["by_method"]:
        m = d["by_method"][0]
        out.append(f"The most common process is **{m['consideration_method'].lower()}** "
                   f"({int(m['awards'])} of {n}).")
    c = d["completeness"][0]
    out.append(f"Information gaps: {int(c['no_amount'])} listing(s) publish no amount, {int(c['no_deadline'])} no "
               f"deadline, and {int(c['needs_verification'])} still need their eligibility verified.")
    return out


def month_label(year, month):
    return f"{MONTHS[int(month) - 1]} {int(year)}"


# ---------------------------------------------------------------------------
# The model: k-means clustering on (award amount, days until the deadline)
# ---------------------------------------------------------------------------
def features(points):
    """Two columns per award, put on the same footing so neither one dominates:
    amount on a "times bigger" scale (log10, so $500 -> $5,000 counts the same as
    $5,000 -> $50,000), then both columns scaled to average 0 and spread 1."""
    raw = np.array([[math.log10(max(float(p["award_amount"]), 1.0)), float(p["days_left"])] for p in points])
    mean, std = raw.mean(axis=0), raw.std(axis=0)
    std[std == 0] = 1.0
    return (raw - mean) / std


def kmeans(x, k, seed=6265, restarts=20, iterations=100):
    """Plain k-means. Returns (group number for each row, total spread inside the groups).

    1. pick k starting centers (k-means++: spread out on purpose)
    2. give each award to its nearest center
    3. move each center to the middle of its awards
    4. repeat 2-3 until nothing moves; keep the best of several fresh starts
    Same seed = same answer every time, so the demo is repeatable."""
    n = len(x)
    k = max(1, min(k, n))
    rng = np.random.default_rng(seed)
    best_labels, best_spread = None, None
    for _ in range(restarts):
        centers = [x[rng.integers(n)]]
        while len(centers) < k:
            d2 = np.min([((x - c) ** 2).sum(axis=1) for c in centers], axis=0)
            total = d2.sum()
            centers.append(x[rng.choice(n, p=d2 / total)] if total > 0 else x[rng.integers(n)])
        centers = np.array(centers)
        labels = np.zeros(n, dtype=int)
        for _ in range(iterations):
            dist = ((x[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
            new = dist.argmin(axis=1)
            new_centers = np.array([x[new == j].mean(axis=0) if (new == j).any() else centers[j] for j in range(k)])
            if (new == labels).all() and np.allclose(new_centers, centers):
                break
            labels, centers = new, new_centers
        spread = float(((x - centers[labels]) ** 2).sum())
        if best_spread is None or spread < best_spread - 1e-9:
            best_labels, best_spread = labels.copy(), spread
    return best_labels, best_spread


def spread_by_k(x, max_k=6):
    """How tight the groups are for 1..max_k groups (the "elbow" check)."""
    return [(k, kmeans(x, k)[1]) for k in range(1, min(max_k, len(x)) + 1)]


# Named by where the group's middle sits compared with the middle of all awards.
TAGS = {(True, True): "Bigger awards, due sooner", (False, True): "Smaller awards, due sooner",
        (True, False): "Bigger awards, due later", (False, False): "Smaller awards, due later"}


def group_awards(points, k=3):
    """Runs the model and names each group in plain words.

    Returns (rows, groups). Each row is a point plus its "group" name. Groups are
    ordered by how soon their deadlines are on average (Group A = soonest)."""
    if len(points) < k or len(points) < 2:
        return [], []
    x = features(points)
    labels, _ = kmeans(x, k)
    stats = []
    for j in range(max(labels) + 1):
        members = [p for p, lab in zip(points, labels) if lab == j]
        if not members:
            continue
        center = x[labels == j].mean(axis=0)   # 0 = the middle of all awards on that measure
        stats.append({"label": j, "count": len(members),
                      "bigger": bool(center[0] >= 0), "sooner": bool(center[1] < 0),
                      "avg_amount": sum(float(p["award_amount"]) for p in members) / len(members),
                      "avg_days": sum(int(p["days_left"]) for p in members) / len(members),
                      "min_amount": min(float(p["award_amount"]) for p in members),
                      "max_amount": max(float(p["award_amount"]) for p in members),
                      "first_deadline": min(p["deadline"] for p in members),
                      "last_deadline": max(p["deadline"] for p in members),
                      "saves": sum(int(p["saves"]) for p in members)})
    stats.sort(key=lambda g: (g["avg_days"], -g["avg_amount"]))
    names = {}
    for i, g in enumerate(stats):
        g["tag"] = TAGS[(g["bigger"], g["sooner"])]
        g["name"] = f"Group {'ABCDEFGH'[i]}: {g['tag']}"
        names[g["label"]] = g["name"]
    rows = [{**p, "group": names[lab]} for p, lab in zip(points, labels)]
    return rows, stats


def describe(g):
    """One plain sentence about a group."""
    weeks = max(1, round(g["avg_days"] / 7))
    return (f"{g['count']} award{'s' if g['count'] != 1 else ''} of about ${g['avg_amount']:,.0f} on average "
            f"(${g['min_amount']:,.0f} to ${g['max_amount']:,.0f}), due in about {weeks} week{'s' if weeks != 1 else ''} "
            f"({g['first_deadline']:%b %d} to {g['last_deadline']:%b %d}). Students have saved these {g['saves']} times.")


def change_log(limit=25):
    return db.fetch_all(q.CHANGE_LOG, (limit,))


def today():
    return date.today()
