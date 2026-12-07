"""Insights: a public page (no sign-in) with charts about the catalog, and one simple model.

Only totals are shown. No names, no notes, nothing that says who saved what.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import insights, ui
from . import sql_templates as q

# Colors: one hue (SMU blue) for single-series charts; a checked colorblind-safe set for the model's groups.
LIGHT = {"main": "#354CA1", "soft": "#9AA7D6", "groups": ["#354CA1", "#F47230", "#00B894", "#F2A600", "#EE7FAC"],
         "grid": "rgba(128,128,128,0.22)", "text": "#4A5361"}
DARK = {"main": "#7C90E0", "soft": "#4E5C8F", "groups": ["#7C90E0", "#E76624", "#00A888", "#D28E05", "#E24D8B"],
        "grid": "rgba(200,200,200,0.18)", "text": "#AEB6C6"}
SYMBOLS = ["circle", "diamond", "square", "triangle-up", "x"]
CHART_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def _pal():
    return DARK if ui.display_mode() == "Dark" else LIGHT


def _layout(fig, height=340, showlegend=False, **kw):
    p = _pal()
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=12, b=8), plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(size=14, color=p["text"]),
                      hoverlabel=dict(font_size=14), bargap=0.25, showlegend=showlegend, **kw)
    fig.update_xaxes(gridcolor=p["grid"], zeroline=False)
    fig.update_yaxes(gridcolor=p["grid"], zeroline=False)
    return fig


def _show_sql(template, group, note=None):
    sql, params = insights.sql_for(template, group)
    with st.expander("Show the SQL"):
        st.code(sql, language="sql")
        times = sql.count("sl.level_code IN")
        st.caption(f"Values sent separately: {tuple(params * times) if params else 'none'}. "
                   + (note or "MySQL does the counting; the page only draws the result."))


def _money(v):
    return f"${float(v):,.0f}"


def _hbar(labels, values, hover, height=None):
    p = _pal()
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=p["main"],
                           marker_line_width=0, text=values, textposition="outside", cliponaxis=False,
                           customdata=hover, hovertemplate="%{y}<br>%{customdata}<extra></extra>"))
    _layout(fig, height or max(220, 38 * len(labels) + 40))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(showticklabels=False, showgrid=False, range=[0, max(values or [1]) * 1.18])
    return fig


def _vbar(labels, values, hover, height=300, ytitle="Listings"):
    p = _pal()
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=p["main"], customdata=hover,
                           hovertemplate="%{x}<br>%{customdata}<extra></extra>"))
    _layout(fig, height)
    fig.update_yaxes(title=ytitle)
    return fig


def _chart(fig, key, group=None, dim=None, values=None, rows_fn=None, label_fn=None):
    """Draws a chart. With dim (or rows_fn), every bar is clickable: clicking one lists the listings behind it
    right under the chart. Double-click the chart (or click the bar again) to clear."""
    if not (dim or rows_fn):
        st.plotly_chart(fig, width="stretch", config=CHART_CONFIG, key=key)
        return
    fig.update_layout(clickmode="event+select", dragmode=False)
    ev = st.plotly_chart(fig, width="stretch", config=CHART_CONFIG, key=key, on_select="rerun",
                         selection_mode="points")
    pts = []
    try:
        pts = list(ev["selection"]["points"]) if ev else []
    except (KeyError, TypeError):
        pts = []
    if not pts:
        st.caption("Click any bar to see the listings behind it.")
        return
    p0 = pts[0]
    idx = p0.get("point_index", p0.get("point_number"))
    if idx is None or idx >= len(values):
        return
    value = values[idx]
    label = label_fn(value) if label_fn else str(value)
    found = rows_fn(value) if rows_fn else insights.drill(insights.listings(group), dim, value)
    _listing_panel(label, found)


def _listing_panel(label, rows):
    """The listings behind one bar or one number, with links to their official pages."""
    with st.container(border=True):
        st.markdown(f"**{ui.html.escape(label)}: {len(rows)} listing{'s' if len(rows) != 1 else ''}**")
        if not rows:
            st.write("None.")
            return
        st.dataframe(pd.DataFrame([{
            "Listing": r["title"], "Provider": r.get("provider", ""), "Type": r.get("funding_type", ""),
            "Amount": ui.money(r.get("award_amount")), "Deadline": ui.deadline_text(r.get("deadline")),
            "How considered": r.get("consideration_method", ""), "Official page": r.get("info_url") or None}
            for r in rows]), hide_index=True, width="stretch",
            column_config={"Official page": st.column_config.LinkColumn("Official page", display_text="Open ↗")})
        st.caption("Open the Scholarship Explorer or Match Me to save these or see how they fit you.")


def _metric(col, label, value, dim, group, help=None, days=None):
    """A stat with a button under it that lists the listings it counts."""
    col.metric(label, value, help=help)
    key = f"insm_{dim}_{label}"
    if col.button("See the listings", key=key, type="tertiary", icon=":material/list:"):
        cur = st.session_state.get("ins_metric")
        st.session_state["ins_metric"] = None if cur and cur[0] == key else (key, label, dim, days)


def _awards_hover(rows):
    return [f"{int(r['awards'])} listings, {_money(r['funding'])} in listed amounts" for r in rows]


def insights_page():
    st.title("Insights")
    st.write("What Pony Funds has gathered in one place: where the opportunities are, how big they are, when "
             "they're due, and how students apply. Anyone can see this page. Every number is counted live in MySQL, "
             "and each chart has a **Show the SQL** button.")
    group = st.segmented_control("Show listings for", list(insights.GROUPS), default="All students",
                                 key="ins_group") or "All students"
    data = insights.load(group)
    s, cov = data["summary"][0], data["coverage"][0]
    if not s["open_awards"]:
        st.info("No open listings for this group yet.")
        return
    n_sample = int(data["completeness"][0]["sample_listings"] or 0)
    if n_sample and n_sample >= int(s["open_awards"]):
        st.markdown('<div class="pf-notice"><b>Sample data.</b> The catalog currently holds fictional listings made '
                    'for our class demo, so these charts show how Pony Funds works, not real SMU totals.</div>',
                    unsafe_allow_html=True)
    elif n_sample:
        st.markdown(f'<div class="pf-notice"><b>Mixed data.</b> {n_sample} of these listings are fictional samples '
                    'made for our class demo; the rest are real SMU scholarships copied from official SMU pages. '
                    'Most real SMU listings do not publish a dollar amount or a dated deadline, so amount and '
                    'deadline charts lean on the samples.</div>', unsafe_allow_html=True)

    c = st.columns(4)
    _metric(c[0], "Open opportunities", int(s["open_awards"]), "all", group,
            help="Listings whose deadline is today or later, or not published yet.")
    _metric(c[1], "Listed award amounts", _money(s["published_total"]), "amount", group,
            help="The sum of award amounts providers publish. It is NOT money available, guaranteed, or awarded. "
                 f"{int(s['amount_unknown'])} listing(s) publish no amount and are not counted.")
    _metric(c[2], "Typical listed amount", _money(s["average_amount"] or 0), "amount", group,
            help="Average of the published amounts.")
    _metric(c[3], "Due in the next 60 days", int(s["due_60_days"] or 0), "due", group, days=60)
    c = st.columns(4)
    _metric(c[0], "SMU schools named", int(cov["schools_named"] or 0), "has_school", group,
            help="Schools that at least one listing is limited to. Many listings are open to every school.")
    _metric(c[1], "Programs named", int(cov["programs_named"] or 0), "has_program", group)
    _metric(c[2], "For undergraduates", int(cov["for_undergrads"] or 0), "undergrad", group)
    _metric(c[3], "For graduate students", int(cov["for_grads"] or 0), "grad", group)
    pick = st.session_state.get("ins_metric")
    if pick:
        _, label, dim, days = pick
        _listing_panel(label, insights.drill(insights.listings(group), dim, days=days))
    st.caption("Listed award amounts add up what providers publish for open listings. They are not money available "
               "or awarded, and a student can't receive them all. Unpublished amounts are left out, never guessed.")
    _show_sql(q.INSIGHTS_SUMMARY, group, "The second row comes from INSIGHTS_COVERAGE in pony/sql_templates.py.")

    st.subheader("What the data shows")
    for line in insights.story(data):
        st.markdown(f"- {line}")
    st.caption("These sentences are written from the query results above, not typed by hand, so they change "
               "when the catalog changes.")

    # ---- Where the opportunities are -----------------------------------------
    st.subheader("Where the opportunities are")
    measure = st.segmented_control("Measure", ["Number of listings", "Listed amounts"], default="Number of listings",
                                   key="ins_measure") or "Number of listings"
    dollars = measure == "Listed amounts"
    left, right = st.columns(2)
    for col, key, title, rows, label, tmpl, note, dim in [
        (left, "ch_school", "By school", [r for r in data["by_school"] if r["awards"]], "school", q.INSIGHTS_BY_SCHOOL,
         "A listing open to several schools counts once for each school.", "school"),
        (right, "ch_level", "By class year", data["by_level"], "level_label", q.INSIGHTS_BY_LEVEL,
         "A listing open to several class years counts once for each year.", "level")]:
        with col:
            st.markdown(f"**{title}**")
            fig = _hbar([r[label] for r in rows],
                        [round(float(r["funding"])) if dollars else int(r["awards"]) for r in rows], _awards_hover(rows))
            if dollars:
                fig.update_traces(texttemplate="$%{x:,.0f}")
            _chart(fig, f"{key}_{'usd' if dollars else 'n'}", group, dim, [r[label] for r in rows])
            st.caption(note)
            _show_sql(tmpl, group)
    st.markdown("**By program** (listings limited to a specific program)")
    rows = data["by_program"]
    if rows:
        names = [f"{r['program_name']} ({r['school_code']})" for r in rows]
        _chart(_hbar(names, [int(r["awards"]) for r in rows], [f"{int(r['awards'])} listings" for r in rows]),
               "ch_program", group, "program", names)
    else:
        st.write("No program-specific listings for this group.")
    _show_sql(q.INSIGHTS_BY_PROGRAM, group)

    # ---- What kind of funding ---------------------------------------------------
    st.subheader("What kind of funding")
    left, right = st.columns(2)
    with left:
        st.markdown("**Listed amount ranges**")
        rows = data["amount_bands"]
        _chart(_vbar([r["band"] for r in rows], [int(r["awards"]) for r in rows],
                     [f"{int(r['awards'])} listings" for r in rows]), "ch_bands", group, "band",
               [r["band"] for r in rows])
        st.caption("'Not published' is its own bar, so missing amounts are never hidden or guessed.")
        _show_sql(q.INSIGHTS_AMOUNT_BANDS, group)
    with right:
        st.markdown("**Funding type**")
        rows = data["by_type"]
        _chart(_hbar([r["funding_type"] for r in rows], [int(r["awards"]) for r in rows], _awards_hover(rows),
                     height=300), "ch_type", group, "type", [r["funding_type"] for r in rows])
        _show_sql(q.INSIGHTS_BY_TYPE, group)
    left, right = st.columns(2)
    with left:
        st.markdown("**How students are considered**")
        rows = data["by_method"]
        _chart(_hbar([r["consideration_method"] for r in rows], [int(r["awards"]) for r in rows],
                     _awards_hover(rows), height=260), "ch_method", group, "method",
               [r["consideration_method"] for r in rows])
        st.caption("Separate application = you fill out a form. Automatic = you're considered when you apply "
                   "for admission. Nomination = a department picks you.")
        _show_sql(q.INSIGHTS_BY_METHOD, group)
    with right:
        st.markdown("**Who runs it**")
        rows = data["by_source"]
        _chart(_hbar([r["source"] for r in rows], [int(r["awards"]) for r in rows], _awards_hover(rows),
                     height=200), "ch_source", group, "source", [r["source"] for r in rows])
        st.caption("'Run by an SMU school' means the listing names an administering SMU school. Everything else "
                   "is run by an outside provider or open university-wide.")
        _show_sql(q.INSIGHTS_BY_SOURCE, group)

    _deadline_section(data, group)
    _what_if_section()
    _saving_section(data, group)
    _model_section(data["model_points"], group)
    _completeness_section(data, group)


def _deadline_section(data, group):
    st.subheader("Deadline intelligence")
    window = st.segmented_control("Closing within", ["7 days", "14 days", "30 days", "60 days", "90 days"],
                                  default="30 days", key="ins_window") or "30 days"
    days = int(window.split()[0])
    rows = insights.deadline_window(group, days)
    week = [r for r in rows if r["days_left"] <= 7]
    left, right = st.columns([1, 1.6])
    with left:
        with st.container(border=True):
            st.markdown("**Closing this week**")
            week_all = insights.deadline_window(group, 7)
            if week_all:
                for r in week_all:
                    st.markdown(f"- **{ui.html.escape(r['title'])}**: {ui.deadline_text(r['deadline'])} "
                                f"({int(r['days_left'])} days left)")
            else:
                st.write("Nothing closes in the next 7 days.")
        st.metric(f"Closing within {days} days", len(rows))
        if not rows:
            nxt = next((r for r in data["by_week"]), None)
            if nxt:
                st.caption(f"The next deadlines are in the week of {nxt['week_start']:%b %d, %Y}.")
    with right:
        st.markdown("**Deadlines by week** (all upcoming)")
        p = _pal()
        wk = data["by_week"]
        cutoff = insights.today().toordinal() + days
        colors = [p["main"] if r["week_start"].toordinal() <= cutoff else p["soft"] for r in wk]
        fig = go.Figure(go.Bar(x=[r["week_start"] for r in wk], y=[int(r["awards"]) for r in wk], marker_color=colors,
                               customdata=[_money(r["funding"]) for r in wk],
                               hovertemplate="Week of %{x|%b %d}: %{y} listings due<br>%{customdata} listed"
                                             "<extra></extra>"))
        _layout(fig, 280)
        fig.update_yaxes(title="Listings due", dtick=1)
        fig.update_xaxes(tickformat="%b %d")
        _chart(fig, "ch_weeks", group, "week", [r["week_start"] for r in wk],
               label_fn=lambda d: f"Due the week of {d:%b %d, %Y}")
        st.caption(f"Darker bars fall inside your {days}-day window.")
    if rows:
        st.dataframe(pd.DataFrame([{"Listing": r["title"], "Type": r["funding_type"],
                                    "How considered": r["consideration_method"], "Amount": ui.money(r["award_amount"]),
                                    "Deadline": ui.deadline_text(r["deadline"]), "Days left": int(r["days_left"])}
                                   for r in rows]), hide_index=True, width="stretch")
    _show_sql(q.INSIGHTS_DEADLINE_WINDOW, group, f"The first value is the window ({days} days).")
    del week


def _what_if_section():
    from . import matching, profile
    st.subheader("What if? Explore by profile")
    st.write("Change the profile and watch the groups move. This is the same shared profile and the same rules as "
             "**Find funding for me**, so the two always agree.")
    with st.container(border=True):
        m = profile.editor("wi")
        types = st.multiselect("Funding type", repo_types(), key="wi-types", placeholder="All types")
    groups = matching.classify(m, types=types or None)
    counts = {g: len(v) for g, v in groups.items()}
    p = _pal()
    colors = [p["main"]] * 3 + [p["soft"]] * 3
    fig = go.Figure(go.Bar(x=list(counts), y=list(counts.values()), marker_color=colors,
                           text=list(counts.values()), textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y} current listings<extra></extra>"))
    _layout(fig, 280)
    fig.update_yaxes(title="Current listings", range=[0, max(counts.values() or [1]) * 1.2])
    _chart(fig, "ch_whatif", rows_fn=lambda g: groups[g], values=list(counts))
    st.caption("The six groups add up to every current funding listing (shown to students, deadline not passed). "
               "None of them is an eligibility decision; the provider decides.")


def repo_types():
    from . import repo
    return repo.funding_types()


def _saving_section(data, group):
    st.subheader("What students are saving")
    st.caption("Totals across all student accounts. Nothing here shows who saved what.")
    left, right = st.columns([1.4, 1])
    with left:
        st.markdown("**Most-saved open listings**")
        rows = data["most_saved"]
        if rows:
            _chart(_hbar([r["title"] for r in rows], [int(r["saves"]) for r in rows],
                         [f"{int(r['saves'])} saves: {int(r['applying'])} applying, {int(r['applied'])} applied"
                          for r in rows]), "ch_saved", rows_fn=lambda t: [x for x in insights.listings(group)
                                                                          if x["title"] == t],
                   values=[r["title"] for r in rows])
        else:
            st.write("No saves yet.")
        _show_sql(q.INSIGHTS_MOST_SAVED, group)
    with right:
        st.markdown("**From saving to applying**")
        f = data["funnel"][0]
        stages = [("On a student's list", int(f["on_a_list"])), ("Started applying", int(f["started"])),
                  ("Applied", int(f["applied"]))]
        if stages[0][1]:
            p = _pal()
            fig = go.Figure(go.Funnel(y=[a for a, _ in stages], x=[b for _, b in stages],
                                      marker_color=[p["main"]] * 3, textinfo="value+percent initial",
                                      hovertemplate="%{y}: %{x}<extra></extra>"))
            _layout(fig, 300)
            _chart(fig, "ch_funnel")
            st.caption(f"Separate-application listings only. Of {stages[0][1]} saves, "
                       f"{stages[2][1] / stages[0][1]:.0%} have reached Applied. Demo accounts are fictional.")
        else:
            st.write("No saves of separate-application listings yet.")
        _show_sql(q.INSIGHTS_FUNNEL, group)


def _completeness_section(data, group):
    st.subheader("Where information is missing")
    c = data["completeness"][0]
    total = int(c["total"]) or 1
    items = [("No published amount", int(c["no_amount"])), ("No published deadline", int(c["no_deadline"])),
             ("Eligibility needs verification", int(c["needs_verification"])),
             ("Process not confirmed", int(c["method_unconfirmed"])),
             ("No official link on file", int(c["no_official_link"]))]
    fig = _hbar([a for a, _ in items], [b for _, b in items], [f"{b} of {total} open listings" for _, b in items],
                height=260)
    _chart(fig, "ch_missing", group, "missing", [a for a, _ in items])
    st.caption("Pony Funds shows missing details as 'Not published' instead of guessing. Admins see every gap "
               "under Admin Management > Needs review. Sample listings have no official links on purpose.")
    _show_sql(q.INSIGHTS_COMPLETENESS, group)


def _model_section(points, group):
    st.subheader("Model: which awards belong together?")
    st.write("We group open awards by the two things students ask first: **how much money** and **how soon it "
             "is due**. The computer finds the groups on its own (a method called k-means clustering), so "
             "similar awards land together. Group A has the soonest deadlines, so start there.")
    if len(points) < 4:
        st.info("The model needs at least 4 open awards with a published amount and deadline.")
        return
    k = st.slider("Number of groups", 2, 5, 3, key="ins_k",
                  help="Try 2 to 5. The chart in 'How the model works' shows why 3 is a good choice.")
    rows, groups = insights.group_awards(points, k)
    p = _pal()
    fig = go.Figure()
    for i, g in enumerate(groups):
        members = [r for r in rows if r["group"] == g["name"]]
        fig.add_scatter(x=[int(r["days_left"]) for r in members], y=[float(r["award_amount"]) for r in members],
                        mode="markers", name=g["name"],
                        marker=dict(size=[10 + 3 * min(int(r["saves"]), 6) for r in members],
                                    color=p["groups"][i], symbol=SYMBOLS[i], opacity=0.9,
                                    line=dict(width=2, color="rgba(255,255,255,0.9)")),
                        customdata=[[r["title"], ui.deadline_text(r["deadline"]), int(r["saves"])] for r in members],
                        hovertemplate=("<b>%{customdata[0]}</b><br>$%{y:,.0f}, due %{customdata[1]} "
                                       "(%{x} days)<br>%{customdata[2]} saves<extra>" + g["name"] + "</extra>"))
    _layout(fig, 420, showlegend=True, legend=dict(orientation="h", y=-0.22, x=0))
    fig.update_xaxes(title="Days until the deadline")
    fig.update_yaxes(title="Award amount (log scale)", type="log", tickprefix="$", tickformat=",.0f",
                     tickvals=[250, 500, 1000, 2500, 5000, 10000, 25000, 50000])
    fig.update_layout(clickmode="event+select", dragmode=False)
    ev = st.plotly_chart(fig, width="stretch", config=CHART_CONFIG, key="ch_model", on_select="rerun",
                         selection_mode="points")
    st.caption("Each dot is one award. Bigger dots have been saved more often. Click a dot to see that award.")
    try:
        picked = {pt["customdata"][0] for pt in ev["selection"]["points"] if pt.get("customdata")} if ev else set()
    except (KeyError, TypeError):
        picked = set()
    if picked:
        _listing_panel("Selected award", [x for x in insights.listings(group) if x["title"] in picked])
    cols = st.columns(len(groups))
    for col, g, color in zip(cols, groups, p["groups"]):
        with col.container(border=True):
            st.markdown(f'<div style="border-left:5px solid {color};padding-left:8px"><b>{ui.html.escape(g["name"])}'
                        f'</b></div>', unsafe_allow_html=True)
            st.write(insights.describe(g))

    elbow = insights.spread_by_k(insights.features(points), 6)
    cut = f"{1 - elbow[2][1] / elbow[0][1]:.0%}" if len(elbow) >= 3 and elbow[0][1] else "a lot"
    with st.expander("How the model works, in plain words"):
        st.markdown("""
1. **The data.** MySQL returns every open award that publishes both an amount and a deadline (the SQL is below).
2. **Making it fair.** Dollars and days are on very different scales, so we put both on the same footing.
   Amounts are compared as "how many times bigger" ($500 to $5,000 counts the same as $5,000 to $50,000).
3. **Finding groups.** The computer drops a few starting points, gives each award to its nearest point,
   moves each point to the middle of its awards, and repeats until nothing moves. It tries 20 fresh starts
   and keeps the tightest result, with a fixed seed so you see the same answer every time.
4. **Naming the groups.** Groups are sorted by deadline, so Group A is always the most urgent.

**Why 3 groups?** The chart below shows how spread out awards are inside their groups. Going from 1 group
to 3 cuts the spread by __CUT__; each extra group after that helps much less (this bend is called the "elbow").

**Limits.** It only uses amount and deadline. It does not know your eligibility, so use Match Me or the Scholarship Explorer
for that. Awards without a published amount or deadline are left out.
""".replace("__CUT__", cut))
        fig = go.Figure(go.Scatter(x=[a for a, _ in elbow], y=[round(b, 1) for _, b in elbow], mode="lines+markers",
                                   line=dict(color=p["main"], width=2), marker=dict(size=9),
                                   hovertemplate="%{x} groups: spread %{y}<extra></extra>"))
        _layout(fig, 260)
        fig.update_xaxes(title="Number of groups", dtick=1)
        fig.update_yaxes(title="Spread inside groups")
        st.plotly_chart(fig, width="stretch", config=CHART_CONFIG, key="ch_elbow")
        st.caption(f"Used {len(points)} awards.")
    with st.expander("See the awards in each group (table)"):
        st.dataframe(pd.DataFrame([{"Group": r["group"], "Award": r["title"], "Type": r["funding_type"],
                                    "Amount": ui.money(r["award_amount"]), "Deadline": ui.deadline_text(r["deadline"]),
                                    "Days left": int(r["days_left"]), "Student saves": int(r["saves"])}
                                   for r in sorted(rows, key=lambda r: (r["group"], r["days_left"]))]),
                     hide_index=True, width="stretch")
    _show_sql(q.INSIGHTS_MODEL_POINTS, group, "MySQL picks the awards; the grouping runs in Python (pony/insights.py).")
