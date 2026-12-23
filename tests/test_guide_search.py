"""How well does the guide search (RAG retrieval) find the right passage?

Asks each question and checks whether a correct passage is in the top 3, for the semantic
model and for the word-matching backup. No database or API key needed:

    python tests/test_guide_search.py

SET_A was written on Dec 22, 2026 to measure the word-matching search. SET_B was written
before the semantic search was first run, and uses everyday words that differ from the guides'.
"""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# assistant.py imports these two for its listings half, which needs a database. The guide half does not.
import pony  # noqa: E402
for _n in ("config", "repo"):
    _m = types.ModuleType(f"pony.{_n}")
    sys.modules[f"pony.{_n}"] = _m
    setattr(pony, _n, _m)
from pony import assistant  # noqa: E402

DEGREE_GROUPS = "Master's, professional, and research doctorate"
SET_A = [
    ("Do I have to pay a scholarship back?", ["Scholarship", "Grant"]),
    ("What's the difference between a grant and a fellowship?", ["Grant", "Fellowship"]),
    ("Do I need to fill out a form for awards that come with admission?", ["Automatic with admission"]),
    ("How do nominations work?", ["Department nomination"]),
    ("How early should I ask for recommendation letters?", ["Recommendation letters", "Planning backward"]),
    ("What GPA do I need to keep my award?", ["Renewal requirements", "GPA requirement"]),
    ("I'm on an F-1 visa, can I get merit money?", ["Merit scholarships are open to every citizenship"]),
    ("Can international students get need-based aid?", ["Need-based and federal aid need U.S. status"]),
    ("What does not published mean?", ["When details are not published", "Reading deadlines"]),
    ("What documents do most applications ask for?", ["Common materials"]),
    ("What should I write in my essay?", ["Essays"]),
    ("How many hours does a teaching assistant work?", ["Assistantship"]),
    ("What counts as full time?", ["Enrollment status"]),
    ("Is an MBA a professional degree or a master's?", [DEGREE_GROUPS]),
    ("I haven't declared my major yet, can I still apply?", ["Major or field of study"]),
    ("What happens after I submit?", ["After you submit"]),
    ("How do winners get picked?", ["Selection factors"]),
    ("What time are applications due on the last day?", ["Reading deadlines"]),
    ("Does an internship affect my visa?", ["Paid work, internships and stipends"]),
    ("What if nobody knows how students are chosen for an award?", ["Not confirmed yet"]),
]
SET_B = [
    ("Will I lose the money if my grades drop?", ["Renewal requirements", "GPA requirement"]),
    ("Can I nominate myself?", ["Department nomination"]),
    ("Who should vouch for me?", ["Recommendation letters"]),
    ("My family can't afford tuition, what kind of aid looks at that?", ["Financial need", "Grant"]),
    ("I'm a brand new student who hasn't started yet, which group am I in?", ["Incoming and continuing students"]),
    ("Is there a job on campus that helps cover grad school?", ["Assistantship"]),
    ("Can I reuse the same personal statement everywhere?", ["Essays"]),
    ("How far ahead should I start working on this?", ["Planning backward"]),
    ("Do I count as a junior?", ["Class year"]),
    ("Does meeting the requirements mean I win?", ["Selection factors"]),
    ("Who do I contact about work permission as a foreign student?", ["Paid work, internships and stipends"]),
    ("What funding covers living expenses while I do research?", ["Fellowship", "Research doctorate tips", "Graduate tips"]),
    ("The website and Pony Funds say different things, which one is right?", ["Start with the official source"]),
    ("I'm in my final year, what should I look for?", ["Senior tips"]),
    ("How do I keep track of where I've applied?", ["Using your saved list", "After you submit"]),
    ("Is there money for law students?", ["Professional degree tips"]),
    ("The page doesn't say how much it pays. What do I do?", ["When details are not published"]),
    ("Which awards do I get without doing anything extra?", ["Automatic with admission"]),
    ("Are there awards just for people from abroad?", ["Awards made for international students"]),
    ("Am I allowed to apply at all?", ["Eligibility requirements"]),
]
TIPS = {"Freshman": "Freshman tips", "Sophomore": "Sophomore tips", "Junior": "Junior tips", "Senior": "Senior tips",
        "Graduate": "Graduate tips", "Masters": "Master's tips", "Professional": "Professional degree tips",
        "PhD": "Research doctorate tips"}


def score(col, questions, show=False):
    first = top3 = 0
    for q, right in questions:
        got = [m["section"] for m in col.query(query_texts=[q], n_results=3)["metadatas"][0]]
        first += got[0] in right
        top3 += any(g in right for g in got)
        if show and not any(g in right for g in got):
            print(f"    missed: {q} -> {got}")
    return first, top3


def main():
    sections = {p["section"] for p in assistant.load_passages()}
    assert all(s in sections for _q, right in SET_A + SET_B for s in right), "a test answer is not in the guides"
    semantic = assistant.build_index()
    if semantic.name != "ponyfunds_guides_semantic":
        sys.exit("FAIL: the semantic model did not load, so the app would use the word-matching backup.")
    words = assistant._build("ponyfunds_guides_words", assistant.HashingEmbedding())
    results = {}
    for label, col in (("words", words), ("semantic", semantic)):
        for name, qs in (("A", SET_A), ("B", SET_B)):
            print(f"  {label}, set {name}:")
            f, t = results[label, name] = score(col, qs, show=True)
            print(f"  {label}, set {name}: right passage first {f}/{len(qs)}, in top 3 {t}/{len(qs)}")
    ok = True
    for year, tip in TIPS.items():
        got = assistant.retrieve(semantic, year, "What do I do next?")[0]["section"]
        if got != tip:
            ok = False
            print(f"  FAIL: class-year tip for {year} -> {got}")
    for name in "AB":
        ok &= results["semantic", name][1] >= results["words", name][1]
    # the backup: if the model can't load, the search still answers
    real = assistant.ONNXMiniLM_L6_V2
    assistant.ONNXMiniLM_L6_V2 = lambda **k: (_ for _ in ()).throw(OSError("no network"))
    backup = assistant.build_index()
    assistant.ONNXMiniLM_L6_V2 = real
    ok &= backup.name == "ponyfunds_guides_words" and len(assistant.retrieve(backup, "Masters", "deadlines")) >= 2
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
