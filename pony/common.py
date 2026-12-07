"""Small helpers shared by the screens."""
import streamlit as st

from . import repo, ui

CLASS_YEARS = ["Freshman", "Sophomore", "Junior", "Senior", "Graduate"]
BROWSE_ALL = "Browse all"
# Graduate students narrow to one kind of degree (stored as these level codes).
GRAD_DEGREES = {"Any graduate degree": "Any", "Master's": "Masters",
                "Professional degree": "Professional", "Research doctorate": "PhD"}
DEGREE_TO_PROGRAM_TYPES = {"Any": ["Masters", "Professional", "PhD"], "Masters": ["Masters"],
                           "Professional": ["Professional"], "PhD": ["PhD"]}
STATUS_CHOICES = {"Incoming or continuing": None, "Incoming student": "Incoming", "Continuing student": "Continuing"}
METHOD_HELP = {
    "Separate application": "you fill out the provider's own application",
    "Automatic with admission": "you are considered when you apply to the program",
    "Department nomination": "a department or faculty member nominates you",
    "Unconfirmed": "we have not confirmed this yet",
}
STATUS_HELP = {
    "Saved": "on your list to look at",
    "Applying": "you are getting the application ready",
    "Applied": "you submitted the provider's application",
    "Applied for admission": "you submitted the program application that triggers consideration",
    "Contacted department": "you asked the department or nominator about it",
}


def split_level(code):
    """'PhD' -> ('Graduate', 'PhD'); 'Junior' -> ('Junior', 'Any')."""
    if code in repo.GRAD_DEGREES:
        return "Graduate", code
    if code == "Graduate":
        return "Graduate", "Any"
    return code, "Any"


def join_level(year, degree):
    if year == "Graduate":
        return degree if degree in repo.GRAD_DEGREES else "Graduate"
    return year


def degree_label(code):
    return next((k for k, v in GRAD_DEGREES.items() if v == code), "Any graduate degree")


def programs_for(school_id, year, degree="Any"):
    """Programs offered in a school that fit the chosen class year."""
    if not school_id:
        return []
    if year in ("Freshman", "Sophomore", "Junior", "Senior"):
        kinds = ["Bachelor"]
    elif year == "Graduate":
        kinds = DEGREE_TO_PROGRAM_TYPES.get(degree, DEGREE_TO_PROGRAM_TYPES["Any"])
    else:
        kinds = ["Bachelor", "Masters", "Professional", "PhD"]
    return [p for p in repo.programs() if p["school_id"] == school_id and p["degree_type"] in kinds]


def page(name):
    return st.session_state["_pages"][name]


def user():
    return st.session_state.get("_user")


def is_student():
    u = user()
    return bool(u and u["role"] == "student")


def actions_for_viewer():
    """Save / Track callbacks for guests and students; admins only browse."""
    u = user()
    return dict(on_save=handle_save, on_track=handle_track) if (not u or is_student()) else {}


# ----- Save / Track buttons (used on several screens) -----
def handle_save(scholarship_id):
    _act("save", scholarship_id)


def handle_track(scholarship_id):
    _act("track", scholarship_id)


def _act(action, scholarship_id):
    u = user()
    if not u:
        st.session_state["pending_action"] = {"action": action, "scholarship_id": scholarship_id}
        st.session_state["go_to"] = "account"
        return
    if u["role"] != "student":
        ui.flash("info", "Admin accounts do not keep a saved list. Sign in as a student to save listings.")
        return
    perform(action, u["user_id"], scholarship_id)


def perform(action, user_id, scholarship_id):
    listing = repo.get_listing(scholarship_id)
    if not listing:
        ui.flash("warning", "That listing is no longer in the catalog.")
        return
    title = listing["title"]
    if action == "save":
        try:
            repo.save_listing(user_id, scholarship_id, "Saved")
            ui.flash("success", f"Saved “{title}” to My Applications.")
        except repo.AlreadySaved:
            ui.flash("info", f"“{title}” is already in your saved list.")
    else:
        try:
            result = repo.track_listing(user_id, scholarship_id)
        except repo.NotAllowed as e:
            ui.flash("info", str(e))
            return
        msg = {"added": f"Tracking your application for “{title}” (status: Applying).",
               "updated": f"Moved “{title}” to Applying.",
               "unchanged": f"You are already tracking “{title}”."}[result]
        ui.flash("success", msg)
    st.session_state["focus_id"] = scholarship_id
