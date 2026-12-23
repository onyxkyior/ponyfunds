"""Scholarship Assistant: retrieval-augmented generation (RAG).

1. The short guide documents in /guides are split into passages and stored in a
   ChromaDB vector store. A small language model (all-MiniLM-L6-v2) turns each passage
   into numbers that capture its meaning, so "How do winners get picked?" finds the
   passage on "selection factors" (semantic search).
2. SQL does the matching: the same catalog query as Find Scholarships picks the
   open awards for the class year, school, program, and incoming/continuing
   choices on the screen. ChromaDB retrieves the guide passages for the question.
3. Only that public context is sent to the LLM, which explains eligibility and
   next steps. No account data (name, email, interests, notes, saved items) is sent.
4. If the LLM is not configured or fails, the page still shows the passages and
   the listings, so the catalog stays usable.
"""
import hashlib
import logging
import math
import re
from pathlib import Path

import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from . import config, repo

log = logging.getLogger(__name__)
GUIDES_DIR = Path(__file__).resolve().parent.parent / "guides"
DIM = 512
WORD_RE = re.compile(r"[a-z0-9']+")
STOP = set("a an and are as at be by can do for from has have how i if in is it its of on or our so "
           "that the their them then there these this to was we what when which who will with you your".split())

TOPICS = {
    "Which awards fit me?": "Which awards am I eligible for with my class year, school, and program?",
    "How am I considered for these awards?": "Is there a separate application, is it automatic with admission, or is it a department nomination?",
    "What do I do next?": "What is my next step: apply on the provider's site, read the admissions details, or ask about a nomination?",
    "What is the difference between eligibility, selection, and renewal?": "What are eligibility requirements, selection factors, and renewal requirements?",
}


def _stem(w):
    for suf in ("ships", "ship", "ings", "ing", "ies", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


class HashingEmbedding(EmbeddingFunction):
    """The backup: a small, offline embedding that matches words, not meaning.

    Used only when the semantic model can't be downloaded or loaded, so the
    assistant keeps working on any host.
    """

    def __init__(self):
        pass

    @staticmethod
    def name():
        return "ponyfunds-hashing"

    def get_config(self):
        return {}

    @staticmethod
    def build_from_config(config):
        return HashingEmbedding()

    def __call__(self, input: Documents) -> Embeddings:
        out = []
        for text in input:
            words = [_stem(w) for w in WORD_RE.findall(text.lower()) if w not in STOP]
            feats = words + [a + "_" + b for a, b in zip(words, words[1:])]
            vec = [0.0] * DIM
            for f in feats:
                h = int(hashlib.md5(f.encode()).hexdigest(), 16)
                vec[h % DIM] += 1.0 if (h >> 9) & 1 else -1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


def load_passages():
    passages = []
    for path in sorted(GUIDES_DIR.glob("*.md")):
        doc_title, section, buf = path.stem, None, []
        for line in path.read_text(encoding="utf-8").splitlines() + ["## END"]:
            if line.startswith("# "):
                doc_title = line[2:].strip()
            elif line.startswith("## "):
                if section and buf:
                    passages.append({"id": f"{path.stem}:{section}", "doc": doc_title,
                                     "section": section, "text": " ".join(buf).strip()})
                section, buf = line[3:].strip(), []
            elif line.strip():
                buf.append(line.strip())
    return passages


_index = None
_index_lock = __import__("threading").Lock()


def get_index():
    """The guide index, built once per server process (the warm-up builds it at start)."""
    global _index
    with _index_lock:
        if _index is None:
            _index = build_index()
        return _index


def build_index():
    """Semantic index of the guides. Falls back to word matching if the model is unavailable."""
    try:
        # Runs on the CPU with onnxruntime, which chromadb already installs. The model file
        # (about 80 MB) is downloaded once per machine.
        return _build("ponyfunds_guides_semantic", ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"]))
    except Exception as e:  # keep the page usable no matter what
        log.warning("Semantic model unavailable (%s: %s). Guide search is matching words instead.", type(e).__name__, e)
        return _build("ponyfunds_guides_words", HashingEmbedding())


def _build(name, embedding):
    client = chromadb.EphemeralClient()
    col = client.get_or_create_collection(name, embedding_function=embedding,
                                          metadata={"hnsw:space": "cosine"})
    ps = load_passages()
    for i in range(0, len(ps), 4):   # a few at a time keeps the model's memory use low on small hosts
        part = ps[i:i + 4]
        col.add(ids=[p["id"] for p in part],
                documents=[f"{p['section']}. {p['text']}" for p in part],
                metadatas=[{"doc": p["doc"], "section": p["section"]} for p in part])
    return col


def retrieve(col, class_year, topic, k=3):
    """Top passages for the question, plus the best tip passage for the class year."""
    topic_hits = col.query(query_texts=[TOPICS.get(topic, topic)], n_results=k)
    label = {"Masters": "Master's", "Professional": "Professional degree", "PhD": "Research doctorate"}.get(
        class_year, class_year)
    level_hits = col.query(query_texts=[f"{label} tips"], n_results=1)
    out, seen = [], set()
    for res in (level_hits, topic_hits):
        for pid, d, m in zip(res["ids"][0], res["documents"][0], res["metadatas"][0]):
            if pid not in seen:
                seen.add(pid)
                out.append({"doc": m["doc"], "section": m["section"], "text": d})
    return out


def describe_choices(year, degree, school_name, program_name, status_label):
    """The on-screen choices, in words. This is all the model learns about the student."""
    parts = [year if degree == "Any" else f"Graduate ({ {'Masters': 'master' + chr(39) + 's', 'Professional': 'professional degree', 'PhD': 'research doctorate'}[degree]})"]
    parts.append(school_name or "any SMU school")
    if program_name:
        parts.append(program_name)
    parts.append(status_label.lower())
    return ", ".join(parts)


def matching_listings(m, limit=8):
    """The listings for a shared-profile match (pony/profile.to_match): every group except known
    exclusions, in the same order Find funding for me shows them, so both screens agree."""
    from . import matching
    res = matching.classify(m)
    rows = [r for g in matching.GROUPS if g != matching.EXCLUDED for r in res[g]]
    return rows[:limit], res


def _criteria_words(r, ctype):
    out = []
    for c in r.get("criteria", {}).get(ctype, []):
        if c["min_gpa"] is not None:
            out.append(f"{c['description']} {c['min_gpa']:.2f}")
        else:
            out.append(c["description"])
    return "; ".join(out) or "not published"


def _listing_context(rows):
    lines = []
    for i, r in enumerate(rows, start=1):
        award = f"${r['award_amount']:,.0f}" if r["award_amount"] is not None else "amount not published"
        dl = r["deadline"].isoformat() if r["deadline"] else "deadline not published"
        sample = " [FICTIONAL SAMPLE LISTING, no links]" if r["is_sample"] else " [REAL LISTING]"
        how = r["consideration_method"]
        if how == "Automatic with admission":
            how += f" (triggered by {r['admission_trigger'] or 'not confirmed'})"
        elif how == "Department nomination":
            how += f" (nominated by {r['nominator'] or 'not confirmed'})"
        grp = ""
        if r.get("_group"):
            grp = f" | Pony Funds group for this student: {r['_group']}"
            if r.get("_conditions"):
                grp += f" (condition: {'; '.join(r['_conditions'])})"
            if r.get("_missing"):
                grp += f" (missing answer: {' and '.join(r['_missing'])})"
        elif r.get("decisive_condition"):
            grp = f" | decisive condition: {r['decisive_condition']}"
        lines.append(
            f"[L{i}] {r['title']}{sample}{grp} | provider: {r['provider']} | class years: {r['levels']} | "
            f"schools: {r['eligible_schools'] or 'all SMU schools'} | programs: {r['eligible_programs'] or 'any'} | "
            f"students: {r['student_status']} | amount: {award} | deadline: {dl} | considered by: {how} | "
            f"eligibility requirements: {_criteria_words(r, 'Eligibility')} | "
            f"selection factors: {_criteria_words(r, 'Selection')} | "
            f"renewal requirements (to KEEP the award, not to win it): {_criteria_words(r, 'Renewal')} | "
            f"eligibility details: {r['eligibility_status']} | about: {r['description']}"
            + (f" | who can apply (source wording): {r['eligible_levels_source']} | pays for: {r.get('funding_use')} "
               f"({r.get('amount_terms') or 'no amount terms'}) | helps with tuition: {r['helps_with_tuition']} | "
               f"application status: {r['cycle_status']} for {r.get('cycle') or 'cycle not stated'} as of "
               f"{r['checked_on']} | how to apply: {r.get('application_route') or 'see official page'} | "
               f"notes: {r.get('cycle_notes') or 'none'} | official source: {r.get('info_url') or 'none'}"
               if r.get("source_key") else ""))
    return "\n".join(lines) or "(no open listings match)"


SYSTEM_PROMPT = """You are the Pony Funds Scholarship Assistant for SMU students. Pony Funds is a
student-built class project, not an official SMU service. Use ONLY the guide passages and listings in
the user message.
Rules:
- Plain, friendly language. No jargon. Under 230 words. Use the exact listing titles.
- For each listing you mention, say how the student is considered (separate application, automatic
  with admission, department nomination, or not confirmed) and the matching next step.
- Keep eligibility requirements, selection factors, and renewal requirements apart. A renewal GPA is
  what it takes to KEEP an award; never describe it as a GPA needed to win or apply.
- If an amount, deadline, or rule is "not published" or "not confirmed", say so. Do not guess.
- Say an award is accepting applications only if its application status is "open". "upcoming" means a
  next cycle is announced but not open; "recurring_unconfirmed" means it usually recurs but this cycle is
  not confirmed; "unknown" means Pony Funds couldn't verify the cycle (not that it is closed). Say whether
  it helps with tuition only as the listing states it; "Not stated" is not a yes.
- Give the official source link for each listing you mention when the listing has one.
- Never estimate chances or probability of receiving an award.
- Each listing may carry its Pony Funds group for this student. Keep the groups apart: "Made for your
  program", "For your school" and "Open to all SMU students" fit every rule we can check; "Conditional"
  depends on the condition named (say that condition first, e.g. "Requires participation in SMU-in-Japan");
  "Needs an answer from you" depends on the missing answer named (ask for it). A school-wide listing alone
  does not prove eligibility, and a listing open to any program is not "made for" the student's program.
- If listings are marked FICTIONAL SAMPLE LISTING, say once that they are sample listings for a demo.
- Cite where each fact comes from: [L1], [L2] for listings and [G1], [G2] for guide passages, using the
  labels in the user message. Never cite anything that is not in the user message.
- If the material does not answer the question, say plainly that Pony Funds doesn't have reliable
  information on it and point to the official source or SMU's financial aid office.
- End by reminding the student to confirm details on the official source."""


def explain(profile, topic, passages, rows):
    """Calls the LLM. Returns (text, None) or (None, reason it is unavailable).

    profile is only the on-screen choices in words (for example
    "Graduate (master's), Cox School of Business, MSBA, incoming student")."""
    s = config.llm_settings()
    if not s["api_key"]:
        return None, "The AI explanation is turned off because no LLM API key is configured."
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=s["api_key"], timeout=45.0, max_retries=1)
        guide = "\n".join(f"[G{i}] ({p['doc']} / {p['section']}) {p['text']}" for i, p in enumerate(passages, start=1))
        user = (f"Student's choices on screen: {profile}\nQuestion: {topic}\n\n"
                f"GUIDE PASSAGES:\n{guide}\n\nMATCHING OPEN LISTINGS FROM THE CATALOG (found by SQL):\n"
                f"{_listing_context(rows)}")
        resp = client.beta.messages.create(
            model=s["model"], max_tokens=2000, system=SYSTEM_PROMPT,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content": user}])
        if resp.stop_reason == "refusal":
            return None, "The assistant could not answer this one."
        text = "".join(b.text for b in resp.content if b.type == "text").strip()
        return (text, None) if text else (None, "The assistant returned an empty answer.")
    except Exception as e:  # keep the page usable no matter what
        return None, f"The assistant is unavailable right now ({type(e).__name__})."
