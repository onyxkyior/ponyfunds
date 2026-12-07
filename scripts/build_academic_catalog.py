"""Builds the shared SMU academic catalog CSVs from three sources (no database needed):

  1. data/academic/registrar_2026_27.tsv   department program lists read from the 2026-27 registrar
                                           catalog (https://catalog.smu.edu/departments/<CODE>/programs)
  2. data/academic/smu_academic_reference.json   the team's reference file (university and graduate
                                           directories, Cox master's comparison, pre-major states)
  3. CURATED below                          relationships confirmed on current school pages (Cox master's
                                           page, Sport Management catalog page, dual degrees)

Writes data/academic/{units,credentials,programs,aliases,program_units,unresolved}.csv.
pony/academic.py loads them into MySQL. Run:  python scripts/build_academic_catalog.py
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "academic"
CATALOG = "https://catalog.smu.edu/departments/{code}/programs"
GRAD_DIR = "https://www.smu.edu/moody/prospective-students/degrees-offered"
UNI_DIR = "https://www.smu.edu/academics/degrees-and-programs"
COX_MS = "https://www.smu.edu/cox/business-degrees/masters-programs"
PREMAJOR = ("https://www.smu.edu/provost/saes/academic-support/university-advising-center/"
            "frequently-asked-questions/majors-minors-faq")

# The nine SMU schools (codes match the schools table).
SCHOOLS = {"COX": "Cox School of Business", "DEDMAN": "Dedman College of Humanities and Sciences",
           "LAW": "Dedman School of Law", "LYLE": "Lyle School of Engineering",
           "MEADOWS": "Meadows School of the Arts", "MOODY": "Moody School of Graduate and Advanced Studies",
           "PERKINS": "Perkins School of Theology",
           "SIMMONS": "Simmons School of Education and Human Development", "GUILDHALL": "SMU Guildhall"}
SCHOOL_BY_NAME = {v.lower(): k for k, v in SCHOOLS.items()}
SCHOOL_BY_NAME["the moody school of graduate and advanced studies"] = "MOODY"

# Registrar departments -> the school they belong to, and the kind of unit.
DEPT_SCHOOL = {
    "COX": ["ACCT", "BA", "FINA", "ITOM", "MNO", "MKTG", "RERMB", "STRA", "SPLY CHAIN"],
    "DEDMAN": ["ANTH", "BIOL", "CHEM", "CLASSTDS", "DC INTR", "GEOL SCI", "ECON", "ENGL", "ETHNICSTDS", "HIST",
               "HUMNR", "INTLSTDS", "MATHEMATIC", "MDVL", "PHIL", "PHYS", "PLSC", "PSYC", "RELI", "SOCI", "STAT",
               "WGST", "FORLANG", "ESL", "WRTR"],
    "LAW": ["LAW"],
    "LYLE": ["CEE", "CS", "DATAENGR", "ECE", "ENGR", "SS", "ME", "OREM", "DSIN"],
    "MEADOWS": ["ADV", "ART", "ARHS", "AMAE", "CRCMP", "COMM ARTS", "DANC", "CINETV", "JOUR", "ARTS DSGN", "MSA",
                "MUSIC", "MUSIC COMP", "MUSIC PERF", "THEA"],
    "MOODY": ["MGAS"],
    "PERKINS": ["PERKINS"],
    "SIMMONS": ["APSM", "HUCN", "HUDR", "EPL", "EDU", "MLA"],
    "GUILDHALL": ["HEC"],
}
SCHOOL_UNITS = {"LAW", "MSA", "MGAS", "PERKINS", "HEC"}       # departments that are the school itself
INTERDISCIPLINARY = {"DC INTR", "HUMNR", "INTLSTDS", "MDVL", "ETHNICSTDS", "WGST", "CRCMP", "ENGR"}
ADMINISTRATIVE = {"AERO", "ROTC", "GE", "ESL", "WRTR"}
DEPT_OF = {d: s for s, ds in DEPT_SCHOOL.items() for d in ds}

# Degree designations -> (credential name, kind, level). Anything unknown is reported, never guessed.
LEVEL_BY_CODE = {
    "BA": "Bachelor", "BS": "Bachelor", "BBA": "Bachelor", "BFA": "Bachelor", "BM": "Bachelor", "BSCE": "Bachelor",
    "BSCPE": "Bachelor", "BSEE": "Bachelor", "BSME": "Bachelor", "BSECE": "Bachelor", "BSFA": "Bachelor",
    "BSMIA": "Bachelor", "BSEM": "Bachelor", "BSCS": "Bachelor", "BAS": "Bachelor", "BSDS": "Bachelor",
    "JD": "Professional", "MDIV": "Professional",
    "PHD": "Research doctorate", "SJD": "Research doctorate",
    "EDD": "Professional doctorate", "DE": "Professional doctorate", "DEME": "Professional doctorate",
    "DMIN": "Professional doctorate", "DLS": "Professional doctorate", "DPM": "Professional doctorate",
    "MDV": "Professional", "DMN": "Professional doctorate", "THM": "Masters", "MIT": "Masters",
    "GRCE": "Certificate", "CERT": "Certificate", "CRT": "Certificate", "UCRT": "Certificate",
}
MINOR_WORDS = ("minor",)


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def title_case(name):
    small = {"and", "of", "in", "for", "the", "a", "an", "to", "on", "with", "&"}
    keep = {"AI", "ACCESS", "PK-12", "VLSI", "STEM", "US", "UMC", "MBA", "II", "III", "IV", "UX"}
    words = norm(name).lower().split(" ")
    out = []
    for i, w in enumerate(words):
        up = w.upper()
        if up in keep:
            out.append(up)
        elif i and w in small:
            out.append(w)
        else:
            out.append("-".join(p[:1].upper() + p[1:] for p in w.split("-")))
    return " ".join(out).replace("Mgmt", "Management")


def credential_from(designation, description):
    """('MSSM - Master of Science in Sport Management', 'Master of Science...') -> (code, name, kind, level)."""
    desig = norm(designation)
    desc = norm(description)
    low = desc.lower()
    code, name = (desig.split(" - ", 1) + [""])[:2] if desig else ("", "")
    code = code.replace(".", "").upper()
    if code in ("AD", "PD"):
        return code, name or desc, "graduate_certificate", "Certificate"     # Artist / Performer's Diploma
    if code == "CHCCE" or desc.lower().startswith("educator prep - graduate"):
        return (code or "EDPREP"), (name if code else "Educator preparation (graduate)"), "graduate_certificate", "Certificate"
    if "minor" in low and not code:
        kind = "minor"
        if low.startswith("mba"):
            return "MBA-MINOR", "MBA minor (concentration within the MBA)", "concentration", "Masters"
        return "MINOR", "Minor", kind, "None"
    if "concentration" in low or "specialization" in low or "track" in low:
        return "CONC:" + code, "Concentration within a degree", "concentration", _level(code, name)
    if "graduate certificate" in low or code == "GRCE":
        return "GRCE", "Graduate Certificate", "graduate_certificate", "Certificate"
    if "certificate" in low:
        return "CERT", "Certificate", "certificate", "Certificate"
    return code, name or desc, "degree", _level(code, name)


def _level(code, name):
    if code in LEVEL_BY_CODE:
        return LEVEL_BY_CODE[code]
    n = (name or "").lower()
    if n.startswith("bachelor") or code.startswith("B"):
        return "Bachelor"
    if n.startswith("doctor"):
        return "Professional doctorate"
    if n.startswith("master") or code.startswith("M") or code in ("LLM", "THM"):
        return "Masters"
    return "None"


def main():
    ref = json.loads((D / "smu_academic_reference.json").read_text(encoding="utf-8"))
    rows = [line.rstrip("\n").split("\t") for line in (D / "registrar_2026_27.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    grad_school = defaultdict(set)              # (program name lower, credential) -> schools from the grad directory
    for g in ref["graduate_directory"]:
        sc = SCHOOL_BY_NAME.get(g["school"].lower())
        if sc:
            grad_school[(g["program"].lower(), g["credential"].upper())].add(sc)
            grad_school[(g["program"].lower(), "*")].add(sc)

    units = {}
    for code, schools_code in DEPT_OF.items():
        pass
    dept_names = {}
    for r in rows:
        dept_names[r[0]] = r[1]
    for sc, name in SCHOOLS.items():
        units[sc] = {"unit_code": sc, "unit_name": name, "unit_type": "school", "school_code": sc,
                     "source_url": "https://catalog.smu.edu/"}
    for dc, dname in sorted(dept_names.items()):
        utype = ("administrative" if dc in ADMINISTRATIVE else "interdisciplinary" if dc in INTERDISCIPLINARY
                 else "department")
        units["D-" + dc] = {"unit_code": "D-" + dc, "unit_name": dname, "unit_type": utype,
                            "school_code": DEPT_OF.get(dc, ""), "source_url": CATALOG.format(code=dc.replace(" ", "%20"))}

    creds, programs, aliases, links = {}, {}, defaultdict(set), []

    def add_cred(code, name, kind, level, order=100):
        creds.setdefault(code, {"credential_code": code, "credential_name": name, "credential_kind": kind,
                                "degree_level": level, "sort_order": order})

    def key(name, cred, offering):
        return f"{name.lower()}|{cred}|{offering}"

    def add_program(name, cred, offering, level_group, source, parent_key="", catalog_code="", note=""):
        k = key(name, cred, offering)
        if k not in programs:
            programs[k] = {"program_key": k, "program_name": name, "credential_code": cred,
                           "offering_type": offering, "level_group": level_group, "parent_key": parent_key,
                           "catalog_code": catalog_code, "status_note": note, "source_url": source,
                           "display_name": "", "search_terms": ""}
        return k

    unknown_creds = set()
    for dc, dname, pname, desig, desc in rows:
        if not pname:
            continue
        code, cname, kind, level = credential_from(desig, desc)
        if level == "None" and kind == "degree":
            unknown_creds.add((code, desig, desc))
        if pname.upper() == "MBA - GENERAL BUSINESS":
            pname = "BUSINESS ADMINISTRATION"
        pathway_of = ""
        if pname.upper().endswith(" - ACCELERATED PATHWAY"):
            pathway_of = title_case(pname[: -len(" - ACCELERATED PATHWAY")])
        name = title_case(pname)
        offering = {"degree": "major", "minor": "minor", "concentration": "concentration",
                    "certificate": "certificate", "graduate_certificate": "graduate_certificate"}[kind]
        if code == "MBA-MINOR":
            offering = "concentration"
        if pathway_of:
            offering = "pathway"
        if code.startswith("CONC:"):
            add_cred("CONC", "Concentration within a degree", "concentration", level)
        else:
            add_cred(code, cname, kind if code != "MBA-MINOR" else "concentration", level)
        lg = "Undergraduate" if level == "Bachelor" or (kind == "minor") or (kind == "certificate" and "graduate" not in desc.lower() and dc not in ("HEC",)) else "Graduate"
        if kind == "concentration" and level == "Bachelor":
            lg = "Undergraduate"
        parent = ""
        if offering == "concentration":
            parent_code = "MBA" if code == "MBA-MINOR" else code.replace("CONC:", "")
            parent = f"*{parent_code}"                      # resolved after all degrees are known
            code = "CONC" if code.startswith("CONC:") else code
        if pathway_of:
            parent = key(pathway_of, code, "major")
            note_pw = "Accelerated pathway into a master's; the bachelor's degree is the parent program"
        k = add_program(name, code, offering, lg, CATALOG.format(code=dc.replace(" ", "%20")), parent,
                        note=(note_pw if pathway_of else ""))
        school = DEPT_OF.get(dc)
        confirmed = school and (school in grad_school.get((pname.lower(), code), set())
                                or school in grad_school.get((name.lower(), code), set()))
        links.append({"program_key": k, "unit_code": "D-" + dc, "relationship": "department", "verified": "1",
                      "source_url": CATALOG.format(code=dc.replace(" ", "%20")), "note": "Registrar 2026-27 department program list"})
        if school:
            gd = grad_school.get((name.lower(), code), set()) | grad_school.get((pname.lower(), code), set())
            if gd and school not in gd:
                links.append({"program_key": k, "unit_code": school, "relationship": "owner", "verified": "0",
                              "source_url": CATALOG.format(code=dc.replace(" ", "%20")),
                              "note": f"Registrar department belongs to {SCHOOLS[school]}, but the graduate directory lists "
                                      + ", ".join(SCHOOLS[s] for s in sorted(gd))})
            else:
                links.append({"program_key": k, "unit_code": school, "relationship": "owner",
                              "verified": "1",
                              "source_url": GRAD_DIR if gd else CATALOG.format(code=dc.replace(" ", "%20")),
                              "note": ("Confirmed by the graduate directory" if gd else
                                       f"School of the registrar department ({dname})")})
        else:
            links.append({"program_key": k, "unit_code": "D-" + dc, "relationship": "administered_by", "verified": "0",
                          "source_url": CATALOG.format(code=dc.replace(" ", "%20")),
                          "note": f"{dname} is not part of one school; school ownership not published on the department page"})

    # Concentration parents: the degree with that credential (e.g. MSA concentrations -> Accounting MSA).
    degree_by_cred = defaultdict(list)
    for k, p in programs.items():
        if p["offering_type"] == "major":
            degree_by_cred[p["credential_code"]].append(k)
    for p in programs.values():
        if p["parent_key"].startswith("*"):
            cands = degree_by_cred.get(p["parent_key"][1:], [])
            p["parent_key"] = cands[0] if len(cands) == 1 else ""
        elif p["parent_key"] and p["parent_key"] not in programs:
            p["parent_key"] = ""

    # ---- Curated relationships from current school pages ----
    def link(k, unit, rel, verified, source, note):
        links.append({"program_key": k, "unit_code": unit, "relationship": rel, "verified": verified,
                      "source_url": source, "note": note})

    def find(name, cred, offering="major"):
        k = key(name, cred, offering)
        return k if k in programs else None

    # Cox: eight specialized master's programs plus the MBA (Cox master's page, Dec 2026).
    cox_ms = [("Accounting", "MSA", "MS in Accounting", ["MSA", "MS Accounting", "Master of Science in Accounting"]),
              ("Artificial Intelligence for Business", "MSAIB", "MS in AI for Business",
               ["MSAIB", "MS AI for Business", "AI for Business", "MS in AI for Business",
                "Master of Science in AI for Business", "Artificial Intelligence for Business"]),
              ("Business Analytics", "MSBA", "MS in Business Analytics",
               ["MSBA", "MS Business Analytics", "Business Analytics"]),
              ("Energy and Sustainability Management", "MS", "MS in Energy Management",
               ["MS Energy Management", "Energy Management", "MS in Energy Management", "Energy and Sustainability"]),
              ("Finance", "MSF", "MS in Finance", ["MSF", "MS Finance", "Master of Science in Finance"]),
              ("Management", "MSMGT", "MS in Management",
               ["MSM", "MSMGT", "MS Management", "Master of Science in Management"]),
              ("Real Estate", "MSRE", "MS in Real Estate", ["MSRE", "MS Real Estate", "Master of Science in Real Estate"]),
              ("Sport Management", "MSSM", "MS in Sport Management",
               ["MSSM", "Sports Management", "MS Sports Management", "MS Sport Management"])]
    SEARCH_TERMS = {"MSA": "Accounting, MSA", "MSAIB": "AI for Business, Artificial Intelligence for Business, MSAIB",
                    "MSBA": "Business Analytics, MSBA", "MS": "Energy Management",
                    "MSF": "Finance, MSF", "MSMGT": "Management, MSM, MSMGT", "MSRE": "Real Estate, MSRE",
                    "MSSM": "Sport Management, Sports Management, MSSM"}
    for name, cred, disp, al in cox_ms:
        k = find(name, cred)
        if not k:
            add_cred(cred, f"Master of Science ({cred})", "degree", "Masters")
            k = add_program(name, cred, "major", "Graduate", COX_MS)
        aliases[k].update(al)
        programs[k]["display_name"] = disp
        programs[k]["search_terms"] = SEARCH_TERMS[cred]
        rel = "joint_owner" if name == "Sport Management" else "owner"
        link(k, "COX", rel, "1", COX_MS, "Listed among Cox's eight specialized master's programs")
    k = find("Energy and Sustainability Management", "MS")
    if k:
        programs[k]["status_note"] = ("Cox's master's page calls it Energy Management; the 2026-27 registrar lists it as "
                                     "Energy and Sustainability Management (Finance department). Cox says this degree will undergo an official name change in Fall 2026, pending "
                                     "approval; the new name is not published yet.")
    k = find("Sport Management", "MSSM")
    if k:
        link(k, "SIMMONS", "joint_owner", "1", "https://catalog.smu.edu/programs/SPMG-MSSM/",
             "Catalog: developed collaboratively by the Cox School of Business and the Simmons School")
        programs[k]["catalog_code"] = "SPMG-MSSM"
    # MBA: one degree; formats and concentrations are not separate degrees.
    mba = find("Business Administration", "MBA")
    if not mba:
        add_cred("MBA", "Master of Business Administration", "degree", "Masters")
        mba = add_program("Business Administration", "MBA", "major", "Graduate", COX_MS)
    aliases[mba].update(["MBA", "Master of Business Administration", "Two-Year MBA", "One-Year MBA",
                         "Professional MBA", "Online MBA", "Executive MBA", "MBA Direct", "Business Administration"])
    programs[mba]["display_name"] = "Master of Business Administration (MBA)"
    programs[mba]["search_terms"] = "MBA, Business Administration"
    link(mba, "COX", "owner", "1", COX_MS, "The MBA is Cox's additional degree beside the eight specialized MS programs")
    add_cred("FORMAT", "Delivery format", "track", "None")
    for fmt in ["Two-Year MBA (full-time)", "One-Year MBA (full-time)", "Professional MBA (evening)", "Online MBA",
                "MBA Direct (early-career online)", "Executive MBA"]:
        fk = add_program(fmt, "FORMAT", "track", "Graduate", COX_MS, parent_key=mba,
                         note="Delivery format of the MBA, not a separate degree")
        link(fk, "COX", "owner", "1", COX_MS, "MBA format")
    for p in programs.values():
        if p["credential_code"] == "MBA-MINOR":
            p["parent_key"] = mba
            p["status_note"] = p["status_note"] or "MBA concentration (the registrar calls it an MBA minor), not a separate degree"
    # Dual degrees with Cox (Cox master's page).
    add_cred("DUAL", "Dual degree", "degree", "Masters")
    for name, partners, al in [("JD/MBA", ["LAW"], ["JD MBA", "Law and Business"]),
                               ("MA/MBA (Arts Management)", ["MEADOWS"], ["MA MBA", "Arts Management MBA"]),
                               ("MADI/MBA (Design and Innovation)", ["MEADOWS", "LYLE"], ["MADI MBA"]),
                               ("MS Engineering/MBA", ["LYLE"], ["MSE MBA", "Engineering MBA"])]:
        jk = add_program(name, "DUAL", "joint_degree", "Graduate", COX_MS)
        aliases[jk].update(al)
        link(jk, "COX", "joint_owner", "1", COX_MS, "Dual degree listed on the Cox master's page")
        for pt in partners:
            link(jk, pt, "joint_owner", "1", COX_MS, f"Joint with {SCHOOLS[pt]}")

    # Pre-major and "not sure" states (not programs, but answers a student can give).
    add_cred("PREMAJOR", "Undeclared / pre-major", "profile_state", "Bachelor", 1)
    pk = add_program("Undeclared / pre-major", "PREMAJOR", "profile_state", "Undergraduate", PREMAJOR)
    aliases[pk].update(["Undeclared", "Pre-major", "Exploratory", "Undecided"])

    # Aliases: credential + name forms, plus the reference file's names.
    for k, p in programs.items():
        n, c = p["program_name"], p["credential_code"]
        if p["offering_type"] == "major" and c not in ("DUAL", "MBA"):
            aliases[k].update({f"{c} {n}", f"{n} {c}"})
            cn = creds.get(c, {}).get("credential_name", "")
            if cn and not cn.lower().startswith(("bachelor of science", "master of science", "bachelor of arts")) or True:
                if cn and " in " not in cn.lower():
                    aliases[k].add(f"{cn} in {n}")
        if c == "MBA-MINOR":
            aliases[k].add(f"MBA concentration in {n}")

    # Abbreviations students actually type (only where the registrar credential is unambiguous).
    for name, cred, al in [("Theology", "MDV", ["MDiv", "M.Div.", "Master of Divinity"]),
                           ("Theology", "MTS", ["M.T.S.", "Master of Theological Studies"]),
                           ("Theology", "DMN", ["DMin", "D.Min.", "Doctor of Ministry"]),
                           ("Theology", "THM", ["ThM", "Th.M.", "Master of Theology"]),
                           ("Theology", "MAM", ["Master of Arts in Ministry"]),
                           ("Theology", "DPM", ["Doctor of Pastoral Music"]),
                           ("Sacred Music", "MSS", ["Master of Sacred Music", "MSM Sacred Music", "MSM", "M.S.M."]),
                           ("Law", "JD", ["JD", "J.D.", "Juris Doctor", "law school", "law student"]),
                           ("Law", "LLM", ["LLM", "LL.M.", "Master of Laws"]),
                           ("Law", "SJD", ["SJD", "S.J.D.", "Doctor of the Science of Law"]),
                           ("Legal Studies", "MLST", ["Master of Legal Studies"]),
                           ("Data Science", "MSDS", ["MSDS", "MS Data Science", "MS in Data Science"]),
                           ("Health Care Administration", "MHA", ["MHA", "Master of Health Care Administration"]),
                           ("Public Policy", "MPP", ["MPP"]), ("Public Administration", "MPA", ["MPA"]),
                           ("Computer Science", "MS", ["MS Computer Science", "MS in Computer Science", "MSCS"]),
                           ("Counseling", "MSCNS", ["MS Counseling", "MS in Counseling"]),
                           ("Dispute Resolution", "MADR", ["MADR"]),
                           ("Applied Economics and Predictive Analytics", "MSAEPA", ["MSAEPA"]),
                           ("Engineering Management", "MEM", ["MS Engineering Management", "MSEM"])]:
        k = key(name, cred, "major")
        if k in programs:
            aliases[k].update(al)

    # Reconcile with the reference file: every (program, credential) there should exist here.
    unresolved, seen_ref = [], set()

    def nn(x):
        x = x.lower().replace("&", " and ").replace("datacenter", "data center").replace("health care", "healthcare")
        x = re.sub(r"\bcert(i)?f?icate\b", "", x)
        x = re.sub(r"\bmgmt\b", "management", x)
        x = re.sub(r"[^a-z0-9 ]", " ", x)
        return re.sub(r"\s+", " ", x).strip()
    by_norm = defaultdict(list)
    for k, p in programs.items():
        by_norm[nn(p["program_name"])].append(k)
    equiv = {"BSCE": "BSV", "BSME": "BSM", "BSFA": "BS", "MSCPE": "MSC", "MDIV": "MDV", "DMIN": "DMN", "MSM": "MSS",
             "MSME": "MSM", "MSEM": "MEM", "BS": "BS|BSN|BSV|BSM|BSECE",
             "CERTIFICATE": "AD|PD|GRCE|CERT|CHCCE|CWS|EDPREP", "GRADUATECERTIFICATE": "GRCE|AD|PD|CHCCE|EDPREP",
             "MINOR": "MINOR|MBA-MINOR", "MS": "MS|MSC|MSAIB|MSDS|MSDE|MSEE|MSM|MSENVE|MSCE|MEM"}
    renamed = {"geology": "earth sciences", "geophysics": "applied geophysics", "interactive technology":
               "digital game development", "music theory pedagogy": "theory pedagogy",
               "energy management": "energy and sustainability management", "general business": "business administration",
               "women s and gender studies": "women s and gender stud"}
    for e in ref["university_directory"] + ref["graduate_directory"]:
        cred = e["credential"].upper().replace(" ", "").replace(".", "")
        n = nn(e["program"])
        if (n, cred) in seen_ref:
            continue
        seen_ref.add((n, cred))
        cands = set(equiv.get(cred, cred).split("|")) | {cred}
        target = renamed.get(n, n)
        keys = by_norm.get(target, []) + by_norm.get(n, [])
        if target != n and not keys:
            keys = by_norm.get(renamed.get(n, ""), [])
        family = [k for nk, ks in by_norm.items() if nk.startswith(target + " ") or nk.endswith(" " + target)
                  or nk.startswith(target.replace(" performance", "") + " ") and "performance" in target for k in ks]
        hit = [k for k in keys + family if programs[k]["credential_code"] in cands]
        if hit:
            for k in hit:
                if nn(programs[k]["program_name"]) != n:
                    aliases[k].add(e["program"])
            continue
        if keys:
            issue = ("credential differs from the registrar list (registrar has "
                     + ", ".join(sorted({programs[k]["credential_code"] for k in keys})) + ")")
            res = "name matched; credential needs a person to confirm"
        else:
            issue, res = "name differs from the registrar list", "not in the 2026-27 registrar department lists"
        unresolved.append({"program": e["program"], "credential": e["credential"], "school": e.get("school", ""),
                           "issue": issue, "resolution": res, "source_url": GRAD_DIR if e.get("school") else UNI_DIR})

    # De-duplicate links (same program, unit, relationship): keep a verified one if any.
    best = {}
    for l in links:
        lk = (l["program_key"], l["unit_code"], l["relationship"])
        if lk not in best or (l["verified"] == "1" and best[lk]["verified"] == "0"):
            best[lk] = l
    # Bridge to the older 52-row programs table (what listings were tagged with before this catalog).
    bridge = []
    def br(name, cred, legacy, offering="major"):
        k = key(name, cred, offering)
        if k in programs:
            bridge.append({"program_key": k, "legacy_code": legacy})
        else:
            print("bridge: not found", name, cred)
    for p in programs.values():
        if p["credential_code"] == "BBA" and p["offering_type"] in ("major", "pathway"):
            bridge.append({"program_key": p["program_key"], "legacy_code": "COX:BBA"})
    for args in [("Business Analytics", "MSBA", "COX:MSBA"), ("Finance", "MSF", "COX:MSF"), ("Accounting", "MSA", "COX:MSA"),
                 ("Business Administration", "MBA", "COX:MBA"), ("Management", "MSMGT", "COX:MSM"),
                 ("Statistical Science", "MS", "DEDMAN:MS-STAT"), ("Economics", "PHD", "DEDMAN:PHD-ECON"),
                 ("Statistical Science", "PHD", "DEDMAN:PHD-STAT"), ("Law", "JD", "LAW:JD"), ("Law", "LLM", "LAW:LLM"),
                 ("Law", "SJD", "LAW:SJD"), ("Taxation", "LLM", "LAW:LLM-TAX"), ("Computer Science", "BS", "LYLE:BS-CS"),
                 ("Computer Science", "MS", "LYLE:MS-CS"), ("Computer Science", "PHD", "LYLE:PHD-CS"),
                 ("Theology", "MDV", "PERKINS:MDIV"), ("Theology", "MTS", "PERKINS:MTS"), ("Theology", "DMN", "PERKINS:DMIN"),
                 ("Sacred Music", "MSS", "PERKINS:MSM"), ("Sport Management", "BS", "SIMMONS:BS-SPRT"),
                 ("Educational Studies", "BS", "SIMMONS:BS-EDST"), ("Economics", "BA", "DEDMAN:BA-ECON"),
                 ("Biological Sciences", "BS", "DEDMAN:BS-BIOL"), ("Chemistry", "BS", "DEDMAN:BS-CHEM"),
                 ("Mathematics", "BS", "DEDMAN:BS-MATH"), ("Psychology", "BA", "DEDMAN:BA-PSYC"),
                 ("Political Science", "BA", "DEDMAN:BA-PLSC"), ("English", "BA", "DEDMAN:BA-ENGL"),
                 ("Chemistry", "PHD", "DEDMAN:PHD-CHEM"), ("Molecular and Cell Biology", "PHD", "DEDMAN:PHD-BIOL"),
                 ("Computational and Applied Mathematics", "PHD", "DEDMAN:PHD-MATH"),
                 ("Mechanical Engineering", "BSM", "LYLE:BS-ME"), ("Electrical and Computer Engineering", "BSECE", "LYLE:BS-EE"),
                 ("Civil Engineering", "BSV", "LYLE:BS-CE"), ("Engineering Management", "MEM", "LYLE:MS-EM"),
                 ("Mechanical Engineering", "MSM", "LYLE:MS-ME"), ("Mechanical Engineering", "PHD", "LYLE:PHD-ME"),
                 ("Electrical Engineering", "PHD", "LYLE:PHD-EE"), ("Journalism", "BA", "MEADOWS:BA-JOUR"),
                 ("Film & Media Arts", "BA", "MEADOWS:BA-FILM"), ("Education", "MED", "SIMMONS:MED"),
                 ("Counseling", "MSCNS", "SIMMONS:MS-COUN"), ("Liberal Studies", "MLS", "SIMMONS:MLS"),
                 ("Education", "PHD", "SIMMONS:PHD-EDUC")]:
        br(*args)
    for p in programs.values():
        c, o = p["credential_code"], p["offering_type"]
        if o != "major":
            continue
        if c == "BFA":
            bridge.append({"program_key": p["program_key"], "legacy_code": "MEADOWS:BFA"})
        elif c == "BM":
            bridge.append({"program_key": p["program_key"], "legacy_code": "MEADOWS:BM"})
        elif c == "MFA":
            bridge.append({"program_key": p["program_key"], "legacy_code": "MEADOWS:MFA"})
        elif c == "MM":
            bridge.append({"program_key": p["program_key"], "legacy_code": "MEADOWS:MM"})
        elif c == "MIT":
            bridge.append({"program_key": p["program_key"], "legacy_code": "GUILDHALL:MIT"})
    seen = set()
    bridge = [b for b in bridge if not (b["program_key"] in seen or seen.add(b["program_key"]))]
    _write("legacy_bridge.csv", bridge)
    _write("units.csv", list(units.values()))
    _write("credentials.csv", sorted(creds.values(), key=lambda c: c["credential_code"]))
    _write("programs.csv", sorted(programs.values(), key=lambda p: p["program_key"]))
    _write("aliases.csv", [{"program_key": k, "alias": a} for k in sorted(aliases) for a in sorted(aliases[k])])
    _write("program_units.csv", sorted(best.values(), key=lambda l: (l["program_key"], l["unit_code"], l["relationship"])))
    _write("unresolved_reference.csv", unresolved)
    print(f"{len(units)} units, {len(creds)} credentials, {len(programs)} programs, "
          f"{sum(len(v) for v in aliases.values())} aliases, {len(best)} relationships, "
          f"{len(unresolved)} reference rows not matched")
    if unknown_creds:
        print("Unknown degree designations:", sorted(unknown_creds)[:20])


def _write(name, rows):
    if not rows:
        (D / name).write_text("", encoding="utf-8")
        return
    with open(D / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
