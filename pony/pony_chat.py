"""Ask Pony: the chat assistant that sits on every page.

What it does in one turn:
  1. Optional resume: reads a PDF or Word file in memory only (never saved to disk or the database),
     pulls out degree, program, school, expected graduation, GPA and interests with plain rules.
  2. Finds matching opportunities in MySQL with the same forgiving search as the Scholarship
     Explorer (pony/smart_search.py: parameterized SQL, typo fixes, follow-ups).
  3. Retrieves the most relevant passages from the Pony Funds guides (RAG, pony/assistant.py).
  4. Writes the reply. With an Anthropic API key, Claude writes it from ONLY those listings and
     passages, citing [L1] / [G1]. Without a key, a template writes it from the same facts.
Every listing in a reply comes from the database, with its status and official link.
"""
import html
import io
import re
import zipfile
from datetime import date

from . import assistant, config, repo, smart_search

MAX_FILE_BYTES = 3 * 1024 * 1024
MAX_PAGES = 6
RESUME_TYPES = ["pdf", "docx", "txt"]
STATUS_ORDER = {"open": 0, "upcoming": 1, "recurring_unconfirmed": 2, "unknown": 3, "closed": 4, None: 5}
STATUS_WORDS = {"open": "Accepting applications", "upcoming": "Upcoming (not open yet)",
                "recurring_unconfirmed": "Recurs; this cycle unconfirmed", "unknown": "Cycle status unknown",
                "closed": "Closed for this cycle"}
STARTERS = ["What funding can I apply for as a current SMU graduate student?",
            "What's accepting applications right now?",
            "How do I apply for an award that needs a nomination?",
            "Which awards can help pay tuition?"]


# ---------------------------------------------------------------------------
# 1. Reading a resume (in memory only)
# ---------------------------------------------------------------------------
class ResumeError(ValueError):
    pass


def extract_text(filename, data):
    """Text of a PDF, Word (.docx) or .txt file given as bytes. Nothing is written anywhere."""
    if not data:
        raise ResumeError("The file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ResumeError("That file is over 3 MB. Please upload a shorter resume.")
    name = (filename or "").lower()
    try:
        if name.endswith(".pdf") or data[:5] == b"%PDF-":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((p.extract_text() or "") for p in reader.pages[:MAX_PAGES])
        elif name.endswith(".docx") or data[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                xml = z.read("word/document.xml").decode("utf-8", "ignore")
            xml = re.sub(r"</w:p>|<w:br/>|<w:tab/>", "\n", xml)
            text = html.unescape(re.sub(r"<[^>]+>", "", xml))
        else:
            text = data.decode("utf-8", "ignore")
    except ResumeError:
        raise
    except Exception:
        raise ResumeError("I couldn't read that file. Try a PDF or Word (.docx) version.")
    text = re.sub(r"[ \t ]+", " ", text)
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(text) < 40:
        raise ResumeError("I couldn't find text in that file. If it's a scanned image, try a PDF exported "
                          "from Word or Google Docs.")
    return text


DEGREES = [  # (pattern, level, words for the student). Checked in this order.
    (r"\bph\.?\s?d\b|doctor of philosophy|doctoral", "PhD", "Ph.D."),
    (r"\bj\.?\s?d\b|juris doctor|\bll\.?\s?m\b|\bm\.?\s?div\b|master of divinity|\bs\.?j\.?d\b",
     "Professional", "professional degree"),
    (r"\bmsba\b|\bmba\b|\bmsa\b|\bmsf\b|\bmfa\b|\bm\.?\s?ed\b|\bm\.?\s?s\.?\b(?!\s*(word|excel|office|teams))|"
     r"\bm\.?\s?a\.?\b(?=\s|,|$)|master'?s?\b|master of", "Masters", "master's"),
    (r"\bb\.?\s?s\.?\b|\bb\.?\s?a\.?\b(?=\s|,|$)|\bbba\b|\bbfa\b|bachelor'?s?\b|bachelor of", "Bachelor",
     "bachelor's"),
]
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                      "nov", "dec"], start=1)}
EXPECTED_WORDS = re.compile(r"expected|anticipated|candidate|in progress|present|current|pursuing|exp\.", re.I)
YEAR_RE = re.compile(r"\b(20\d\d)\b")
GPA_RES = [re.compile(r"(?:gpa|grade point average)\D{0,15}([0-4]\.\d{1,2})", re.I),
           re.compile(r"\b([0-4]\.\d{1,2})\s*/\s*4(?:\.0+)?\b")]
INTEREST_WORDS = {  # resume words -> interest tags used for ranking (soft)
    "research": "Research", "data science": "Data Science", "machine learning": "Data Science",
    "analytics": "Data Science", "python": "Data Science", "sql": "Data Science",
    "first-generation": "First-Generation", "first generation": "First-Generation",
    "leadership": "Leadership", "president": "Leadership", "captain": "Leadership",
    "volunteer": "Community Service", "community service": "Community Service",
    "pre-med": "Pre-Health", "premed": "Pre-Health", "pre-health": "Pre-Health",
    "pre-law": "Pre-Law", "public service": "Public Service", "nonprofit": "Community Service",
    "engineering": "STEM", "computer science": "STEM", "mathematics": "STEM", "statistics": "STEM",
}


def _class_year(grad_year, grad_month, today):
    """Undergraduate class year from the expected graduation date (May-style academic years)."""
    end_of_this_year = today.year + (1 if today.month >= 6 else 0)   # spring graduation of this school year
    years_left = grad_year - end_of_this_year + (1 if (grad_month or 5) > 8 else 0)
    return {0: "Senior", 1: "Junior", 2: "Sophomore", 3: "Freshman"}.get(max(0, min(3, years_left)), "Senior")


def read_profile(text, lk=None, today=None):
    """Plain-rule reading of a resume. Returns a dict with what was found and a search filter set.

    Missing things stay None; nothing is guessed. The 'education' snippet is what the search reads."""
    lk = lk or smart_search.lookups()
    today = today or date.today()
    lines = text.splitlines()
    low = [ln.lower() for ln in lines]
    mentions = []
    for i, ln in enumerate(low):
        for pat, level, words in DEGREES:
            if re.search(pat, ln):
                window = " ".join(low[max(0, i - 1): i + 3])
                years = [int(y) for y in YEAR_RE.findall(window)]
                month = next((MONTHS[m[:3]] for m in re.findall(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b",
                                                                  window)), None)
                mentions.append({"line": i, "level": level, "words": words, "years": years, "month": month,
                                 "expected": bool(EXPECTED_WORDS.search(window)),
                                 "smu": bool(re.search(r"southern methodist|\bsmu\b", window))})
                break
    rank = {"PhD": 4, "Professional": 3, "Masters": 2, "Bachelor": 1}
    future = [m for m in mentions if m["expected"] or (m["years"] and max(m["years"]) >= today.year)]
    current = max(future, key=lambda m: (max(m["years"] or [0]), rank[m["level"]])) if future else None
    highest = max(mentions, key=lambda m: rank[m["level"]]) if mentions else None
    pick = current or highest
    prof = {"degree": None, "level": None, "class_year": None, "grad_year": None, "smu": False,
            "current": bool(current), "gpa": None, "interests": [], "school": None, "program": None,
            "snippet": ""}
    if pick:
        prof.update(degree=pick["words"], level=pick["level"], smu=pick["smu"] or bool(
            re.search(r"southern methodist|\bsmu\b", text.lower())))
        if pick["years"]:
            prof["grad_year"] = max(pick["years"])
        if pick["level"] == "Bachelor" and current and prof["grad_year"]:
            prof["class_year"] = _class_year(prof["grad_year"], pick["month"], today)
        snippet = " ".join(lines[max(0, pick["line"] - 1): pick["line"] + 3])
    else:
        snippet = " ".join(ln for ln in lines if re.search(r"southern methodist|\bsmu\b|major|gpa", ln, re.I))[:400]
    for rx in GPA_RES:   # GPA near the degree first, then anywhere
        m = rx.search(snippet) or rx.search(text)
        if m:
            g = float(m.group(1))
            if 0 < g <= 4.0:
                prof["gpa"] = g
                break
    tl = text.lower()
    prof["interests"] = sorted({tag for w, tag in INTEREST_WORDS.items() if re.search(r"\b" + re.escape(w) + r"\b", tl)})
    words = {"PhD": "phd", "Professional": "professional", "Masters": "masters"}.get(prof["level"]) or ""
    if prof["class_year"]:
        words = prof["class_year"].lower()
    elif prof["level"] == "Bachelor":
        words = "undergraduate"
    if prof["smu"] and prof["current"]:
        words += " current student"
    prof["snippet"] = re.sub(r"\s+", " ", f"{words} {snippet}").strip()[:480]
    filters, _notes, _fixes, _reset = smart_search.parse(prof["snippet"], lk)
    filters["keywords"] = []
    filters["topics"] = [t for t in prof["interests"] if t in lk["interests"]]
    if prof["gpa"] is not None:
        filters["gpa"] = prof["gpa"]
    if prof["level"] in ("Masters", "PhD", "Professional"):
        filters.update(level_group="Graduate", degree=prof["level"], year=None)
    progs = {p["program_code"]: p["program_name"] for p in lk["programs"]}
    schools = {s["school_code"]: s["school_name"] for s in lk["schools"]}
    prof["program"] = progs.get(filters.get("program"))
    prof["school"] = schools.get(filters.get("school"))
    prof["filters"] = filters
    return prof


def profile_summary(p):
    """One line, in plain words, of what was read from the resume."""
    bits = []
    if p["level"]:
        lvl = p["class_year"] or {"Bachelor": "Undergraduate"}.get(p["level"], p["degree"].capitalize())
        bits.append(f"{lvl} student" + (f" ({p['program']})" if p["program"] else ""))
    if p["school"]:
        bits.append(p["school"])
    if p["smu"]:
        bits.append("at SMU")
    if p["grad_year"]:
        bits.append(f"{'graduating' if p['current'] else 'degree'} {p['grad_year']}")
    if p["gpa"] is not None:
        bits.append(f"GPA {p['gpa']:.2f}")
    if p["interests"]:
        bits.append("interests: " + ", ".join(p["interests"]))
    return "; ".join(bits) or "I couldn't find a degree, GPA, or school in it"


# ---------------------------------------------------------------------------
# 2. Matching and reasons
# ---------------------------------------------------------------------------
def reasons(r, f, prof=None):
    out = []
    if r.get("_group"):
        g = r["_group"]
        if g == "Conditional" and r.get("_conditions"):
            return [f"conditional: {r['_conditions'][0]}"]
        if g == "Needs an answer from you" and r.get("_missing"):
            return [f"depends on {' and '.join(r['_missing'])}, which you haven't told me"]
        out.append(g.lower() if g != "Open to all SMU students" else "open to all SMU students")
    levels = (r.get("levels") or "")
    if f.get("level_group") == "Graduate" and "Graduate" in levels:
        out.append("open to graduate students")
    elif f.get("year") and f["year"] in levels:
        out.append(f"open to {f['year'].lower()}s")
    me = (r.get("masters_eligibility") or "")
    if f.get("degree") in ("Masters", "Professional") and me.lower().startswith("names"):
        out.append("names master's and professional students")
    if r.get("eligible_programs") and prof and prof.get("program") and prof["program"] in r["eligible_programs"]:
        out.append(f"names your program ({prof['program']})")
    if not r.get("eligible_schools"):
        out.append("open to every SMU school")
    out += [w for w in r.get("_why", []) if w not in out and not w.startswith("mentions")]
    if r.get("helps_with_tuition") == "Yes":
        out.append("can go toward tuition")
    return out[:4]


def _order(rows):
    return sorted(rows, key=lambda r: STATUS_ORDER.get(r.get("cycle_status"), 5))


def find_matches(filters, lk):
    """Same rules and same population as Find funding for me (pony/matching.classify), so one profile
    gets the same opportunity IDs in the chat as on that page. Known exclusions are left out."""
    res = smart_search.profile_search(filters, lk)
    return res["rows"], res


# ---------------------------------------------------------------------------
# 3 + 4. One chat turn
# ---------------------------------------------------------------------------
SEARCH_HINTS = re.compile(r"fund|scholar|fellow|grant|award|money|apply|applica|accept|eligible|qualif|tuition|open|deadline|"
                          r"closing|match|gpa|student|msba|mba|phd|cox|lyle|meadows|dedman|simmons|perkins|"
                          r"law|grad|undergrad|freshman|sophomore|junior|senior|resume|cv|what can i", re.I)
GREETING = re.compile(r"^\s*(hi|hello|hey|yo|sup|good (morning|afternoon|evening)|help|thanks|thank you)\W*$", re.I)
WELCOME = ("Hi! I'm Ask Pony. I can find SMU funding that fits you and explain how to apply. Try:\n\n"
           "- *What funding can I apply for as a current SMU graduate student?*\n"
           "- *I'm a junior in Lyle with a 3.4 GPA*\n"
           "- *How do nominations work?*\n\n"
           "Or attach your resume (PDF or Word) with the paperclip and I'll match it. "
           "It's read in memory only and never saved.")
HOW_HINTS = re.compile(r"^\s*(how|what is|what's the difference|what are|why|when|explain|difference)", re.I)


def _rag(question, class_year, k=2):
    try:
        col = assistant.get_index()
        hits = assistant.retrieve(col, class_year or "Graduate", question, k=k)
        # the topic passages answer the question; the class-year tip goes last
        return sorted(hits, key=lambda p: p["section"].lower().endswith("tips"))[:k + 1]
    except Exception:
        return []


def _line(i, r, f, prof):
    title = html.escape(r["title"])
    link = r.get("info_url")
    name = f"[{r['title']}]({link})" if link else f"**{title}**"
    status = STATUS_WORDS.get(r.get("cycle_status"), "Status not recorded")
    why = reasons(r, f, prof)
    amount = f"${float(r['award_amount']):,.0f}" if r.get("award_amount") is not None else "amount not published"
    return (f"{i}. {name}: **{status}**, {amount}."
            + (f" Why: {'; '.join(why)}." if why else ""))


def _guide_line(p):
    return (f"**From our guide ({p['section']}):** {p['text'][:420].rstrip()}"
            + ("..." if len(p["text"]) > 420 else ""))


def _template_reply(intro, rows, f, prof, passages, total, guide_first=False):
    parts = [intro] if intro else []
    if guide_first and passages:
        parts.append(_guide_line(passages[0]))
        passages = []
    if rows:
        order = "biggest amounts first" if (f or {}).get("sort") == "amount" else (
            "soonest deadlines first" if (f or {}).get("sort") == "deadline" else "best fit first, then accepting applications")
        from collections import Counter
        by = Counter(r.get("_group") for r in rows if r.get("_group"))
        split = (" (" + ", ".join(f"{n} {g.lower()}" for g, n in by.items()) + ")") if by else ""
        parts.append(f"I found **{total}** opportunit{'ies' if total != 1 else 'y'} that may fit{split}, {order}:")
        parts.append("\n".join(_line(i, r, f, prof) for i, r in enumerate(rows[:5], start=1)))
        if total > 5:
            parts.append(f"The other {total - 5} are on Find funding for me, with the same groups.")
    elif total == 0 and f is not None:
        parts.append("Nothing in the catalog matches all of that. Try fewer details, or browse the Scholarship Explorer.")
    if passages:
        parts.append(_guide_line(passages[0]))
    parts.append("_Always confirm details on the official page before you apply._")
    return "\n\n".join(parts)


LLM_SYSTEM = assistant.SYSTEM_PROMPT + """
You are now the always-available Ask Pony chat. Keep replies under 180 words, use a short numbered
list for listings (title as a markdown link to its official source, then its application status and
one reason it may fit). If a resume summary is given, use it only to explain fit; never repeat
personal contact details. Do not invent awards that are not in the listings."""


def _llm_reply(question, prof_line, rows, passages, history, live=None):
    """live: optional function that shows the answer while it is written. It gets the pieces and returns
    the full text (or None if it failed)."""
    s = config.llm_settings()
    if not s["api_key"]:
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=s["api_key"], timeout=40.0, max_retries=1)
        guide = "\n".join(f"[G{i}] ({p['doc']} / {p['section']}) {p['text']}" for i, p in enumerate(passages, 1))
        convo = "\n".join(f"{m['role']}: {m['text'][:300]}" for m in history[-4:])
        user = (f"Earlier in this chat:\n{convo or '(nothing yet)'}\n\nStudent (from their resume, if any): "
                f"{prof_line or 'not given'}\nQuestion: {question}\n\nGUIDE PASSAGES:\n{guide or '(none)'}\n\n"
                f"MATCHING LISTINGS FROM THE CATALOG (found by SQL, best first):\n"
                f"{assistant._listing_context(rows[:6])}")
        request = dict(model=s["model"], max_tokens=900, system=LLM_SYSTEM, output_config={"effort": "low"},
                       betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                       messages=[{"role": "user", "content": user}])
        if live is not None:
            from . import llm_stream
            return (live(llm_stream.stream_text(client, **request)) or "").strip() or None
        resp = client.beta.messages.create(**request)
        if resp.stop_reason == "refusal":
            return None
        text = "".join(b.text for b in resp.content if b.type == "text").strip()
        return text or None
    except Exception:
        return None


def reply(message, state, resume=None, lk=None, live=None):
    """One turn. state is a dict kept in the visitor's session (filters, profile line, history).

    resume: optional (filename, bytes). Returns {"text", "rows", "source", "profile"}; never raises."""
    lk = lk or smart_search.lookups()
    message = (message or "").strip()[:500]
    intro, prof = None, state.get("profile")
    if resume:
        try:
            text = extract_text(*resume)
            prof = read_profile(text, lk)
            del text
            state["profile"] = {k: v for k, v in prof.items() if k != "snippet"}
            state["filters"] = prof["filters"]
            intro = (f"I read your resume in memory only (it is not saved). Here's what I found: "
                     f"**{profile_summary(prof)}**.")
            if not message:
                message = "What funding can I apply for?"
        except ResumeError as e:
            return {"text": str(e), "rows": [], "source": "rules", "profile": None}
    if not resume and GREETING.match(message or "hi"):
        return {"text": WELCOME, "rows": [], "source": "rules", "profile": None}
    base = state.get("filters")
    parsed = smart_search.parse(message, lk)[0] if message else smart_search.empty_filters()
    refines = base is not None and parsed != smart_search.empty_filters() and any(
        parsed[k] for k in ("open_only", "tuition", "sort", "due_within_days", "types", "methods", "gpa"))
    wants_search = (bool(SEARCH_HINTS.search(message)) or bool(resume) or refines
                    or bool(parsed.get("catalog_programs")))
    is_how = bool(HOW_HINTS.search(message)) and not resume
    rows, total, f = [], 0, None
    if wants_search and not (is_how and not re.search(r"fund|scholar|award|open|apply for|can i", message, re.I)):
        if resume:
            f = base
        else:
            ans = smart_search.answer(message, previous=base, use_llm=False, lk=lk)
            f = ans["filters"]
        state["filters"] = f
        rows, _res = find_matches(f, lk)
        total = len(rows)
    class_year = (prof or {}).get("class_year") or ((prof or {}).get("level") if (prof or {}).get("level") != "Bachelor" else None)
    passages = _rag(message, class_year) if (is_how or not rows) else _rag(message, class_year, k=1)
    history = state.setdefault("history", [])
    prof_line = profile_summary(prof) if prof else None
    text = _llm_reply(message, prof_line, rows, passages, history, live=live)
    source = "ai" if text else "rules"
    if text:
        if intro:
            text = intro + "\n\n" + text
        text += "\n\n_Always confirm details on the official page before you apply._"
    else:
        text = _template_reply(intro, rows, f if f is not None else ({} if wants_search else None), prof,
                               passages if (is_how or not rows) else passages[:0], total, guide_first=is_how)
    history += [{"role": "student", "text": message}, {"role": "assistant", "text": text[:400]}]
    state["history"] = history[-8:]
    return {"text": text, "rows": rows[:5], "source": source, "profile": prof_line}
