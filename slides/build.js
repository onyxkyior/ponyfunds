const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const OUT = process.argv[2] || "Pony_Funds_Team5_Slides.pptx";
const BLUE = "354CA1", RED = "CC0035", INK = "1F2433", TINT = "EEF1FA", GRAY = "5B6478", WHITE = "FFFFFF";

const THEME = {
  name: "Pony Funds",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: INK, lt1: WHITE, dk2: BLUE, lt2: TINT,
    accent1: BLUE, accent2: RED, accent3: "5D6E8C", accent4: "9AA7D6", accent5: "7C90E0", accent6: "A3A9B6",
    hlink: BLUE, folHlink: "6B4FA1",
  },
};

async function icon(Comp, color, size = 256) {
  const svg = RDS.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.title = "Pony Funds - Team 5 project presentation";
  pres.author = "Team 5: Jessica Ogwuru and Raissa Umwali";
  pres.subject = "ITOM6265 Database Design for Business";
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  pres.defineSlideMaster({
    title: "Pony Dark",
    background: { color: C.accent1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.9, y: 2.2, w: 11.5, h: 1.4, fontSize: 60, bold: true, color: C.background1, fontFace: "Cambria", valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.9, y: 3.8, w: 11.0, h: 1.0, fontSize: 24, color: C.background1, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "Pony Content",
    background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: 0.6, y: 0.38, w: 8, h: 0.35, fontSize: 12, bold: true, color: C.accent2, charSpacing: 2, margin: 0, valign: "middle" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.72, w: 12.1, h: 0.8, fontSize: 34, bold: true, color: C.accent1, fontFace: "Cambria", margin: 0, valign: "middle", align: "left" }, text: "" } },
      { text: { text: "Pony Funds  |  Team 5  |  ITOM6265 Database Design", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent3, margin: 0, valign: "middle" } } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
  });

  const content = (section, kicker, title) => {
    const s = pres.addSlide({ masterName: "Pony Content", sectionTitle: section });
    s.addText(kicker, { placeholder: "kicker" });
    s.addText(title, { placeholder: "title" });
    return s;
  };
  const circleIcon = async (s, Comp, x, y, d, fill, name) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: name + " circle" });
    const p = d * 0.25;
    s.addImage({ data: await icon(Comp, WHITE), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: name + " icon" });
  };
  const numCircle = (s, n, x, y, d, fill, name) => {
    s.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, color: C.background1, bold: true, fontSize: 16, align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: name });
  };
  const card = (s, x, y, w, h, name, fill) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || C.background2 }, line: { type: "none" }, objectName: name });
  };

  // ================= 1. Title =================
  pres.addSection({ title: "Project overview" });
  let s = pres.addSlide({ masterName: "Pony Dark", sectionTitle: "Project overview" });
  s.addText("Pony Funds", { placeholder: "title" });
  s.addText("Scholarships and fellowships for SMU students, in one place", { placeholder: "body" });
  s.addText([
    { text: "Team 5: Jessica Ogwuru and Raissa Umwali", options: { bold: true, breakLine: true } },
    { text: "ITOM6265 Database Design for Business  |  Fall 2026" },
  ], { x: 0.9, y: 5.6, w: 9, h: 0.8, fontSize: 16, color: C.background1, margin: 0, isTextBox: true, objectName: "Team line" });
  s.addText("Python  +  Streamlit  +  MySQL", { x: 9.2, y: 5.6, w: 3.3, h: 0.4, fontSize: 14, color: C.background1, align: "right", margin: 0, isTextBox: true, objectName: "Stack" });
  s.addNotes(
`[About 20 seconds]
Hi, we're Team 5, Jessica Ogwuru and Raissa Umwali. Our project is Pony Funds, a scholarship and fellowship discovery app for SMU students.
It is built with Python, Streamlit, and a MySQL database. It is a student-built class project, not an official SMU website.`);

  // ================= 2. Problem =================
  s = content("Project overview", "PROJECT OVERVIEW", "Funding information for SMU students is scattered");
  s.addText("Opportunities sit on admissions pages, in department emails, and on many different websites. It is hard to know which ones still apply to you.", {
    x: 0.6, y: 1.75, w: 5.9, h: 1.0, fontSize: 16, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "Problem text" });
  s.addText("Pony Funds puts them in one database and answers three questions:", {
    x: 0.6, y: 2.85, w: 5.9, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "Lead-in" });
  const qs = [
    ["What funding fits me?", "Pick a class year, then a school and program."],
    ["How am I considered?", "Separate application, automatic with admission, or department nomination."],
    ["What do I do next?", "One clear next step and the official source for every listing."],
  ];
  qs.forEach(([q, d], i) => {
    const y = 3.45 + i * 1.12;
    numCircle(s, i + 1, 0.6, y + 0.05, 0.5, i === 0 ? C.accent2 : C.accent1, "Question " + (i + 1) + " number");
    s.addText([
      { text: q, options: { bold: true, color: C.accent1, fontSize: 17, breakLine: true } },
      { text: d, options: { color: C.text1, fontSize: 14 } },
    ], { x: 1.3, y, w: 5.2, h: 0.95, margin: 0, valign: "top", isTextBox: true, objectName: "Question " + (i + 1) });
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 6.95, y: 1.8, w: 5.75, h: 3.853, fill: { color: C.background1 }, line: { color: "D5DAE8", width: 1 },
    shadow: { type: "outer", color: "1F2433", opacity: 0.18, blur: 8, offset: 3, angle: 90 }, objectName: "Screenshot frame" });
  s.addImage({ path: "home_crop.png", x: 6.95, y: 1.8, w: 5.75, h: 3.853, altText: "Pony Funds Home page with the three question cards", objectName: "Home screenshot" });
  s.addText("The Pony Funds Home page", { x: 6.95, y: 5.8, w: 5.75, h: 0.3, fontSize: 11, italic: true, color: C.accent3, margin: 0, isTextBox: true, objectName: "Screenshot caption" });
  s.addNotes(
`[About 45 seconds]
The problem: SMU students rely on scholarships and fellowships, but the information is spread out. Some awards are on admissions pages, some arrive in department emails, and it is hard to tell which ones still apply to you.
Pony Funds puts all of it in one relational database and answers three questions:
1. What funding fits me? You pick your class year, then your school and program. Awards open to all of SMU show alongside the ones for your school, and each award appears once.
2. How am I considered? Every award has exactly one consideration method: a separate application, automatic consideration when you apply for admission, a department nomination, or "not confirmed yet".
3. What do I do next? Each listing has one matching next-step button and a link to its official source.`);

  // ================= 3. Users =================
  s = content("Project overview", "PROJECT OVERVIEW", "Three kinds of users, one simple app");
  const users = [
    [fa.FaUsers, "Anyone visiting", "No account needed", ["Browse and filter awards", "Ask the Scholarship Assistant or Ask the Catalog", "Suggest a missing scholarship"]],
    [fa.FaGraduationCap, "SMU students", "Undergraduate and graduate", ["Create an account", "Save awards to a personal list", "Track status: Saved, Applying, Applied", "Add private notes"]],
    [fa.FaUserShield, "Admins", "Jessica and Raissa", ["Add, edit, and delete listings", "Import listings from a spreadsheet", "Review suggestions", "See the analytics dashboard"]],
  ];
  for (let i = 0; i < users.length; i++) {
    const [Ic, name, sub, items] = users[i];
    const x = 0.6 + i * 4.1;
    card(s, x, 1.8, 3.8, 4.15, name + " card");
    await circleIcon(s, Ic, x + 0.35, 2.1, 0.85, i === 1 ? C.accent2 : C.accent1, name);
    s.addText([
      { text: name, options: { bold: true, fontSize: 20, color: C.accent1, breakLine: true } },
      { text: sub, options: { fontSize: 13, color: C.accent3 } },
    ], { x: x + 0.35, y: 3.1, w: 3.2, h: 0.8, margin: 0, valign: "top", isTextBox: true, objectName: name + " heading" });
    s.addText(items.map((t, j) => ({ text: t, options: { bullet: { indent: 15 }, breakLine: j < items.length - 1 } })), {
      x: x + 0.35, y: 4.0, w: 3.2, h: 2.2, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true, objectName: name + " tasks" });
  }
  s.addText("Built for everyday users, not technical experts: plain language, a white screen with SMU colors, and it works on phones and projectors.", {
    x: 0.6, y: 6.3, w: 12.1, h: 0.35, fontSize: 13, italic: true, color: C.accent3, margin: 0, isTextBox: true, objectName: "Users footnote" });
  s.addNotes(
`[About 30 seconds]
There are three kinds of users.
Anyone can browse and filter the catalog, ask the two AI features, and suggest a scholarship we missed, without an account.
Students make an account to save awards and track each one as Saved, Applying, or Applied, with their own notes.
Two admins, Jessica and Raissa, keep the catalog up to date: they add, edit, and delete listings, import from a spreadsheet, review suggestions, and see the analytics.
Our client is a businessperson, not a programmer, so we kept the screens and wording simple.`);

  // ================= 4. ERD =================
  pres.addSection({ title: "Database design" });
  s = content("Database design", "DATABASE DESIGN", "15 tables, with scholarships at the center");
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.7, w: 8.4, h: 5.015, fill: { color: C.background1 }, line: { color: "D5DAE8", width: 1 }, objectName: "ERD frame" });
  s.addImage({ path: "erd.png", x: 0.6, y: 1.7, w: 8.4, h: 5.015, altText: "Pony Funds entity relationship diagram, version 2, 15 tables", objectName: "ERD image" });
  s.addText("How to read it", { x: 9.35, y: 1.7, w: 3.4, h: 0.35, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "Legend heading" });
  const legend = [
    [RED, "Lookup lists", "schools, programs, class levels, funding types, interests"],
    [BLUE, "Main records", "scholarships, users, saved lists, suggestions"],
    ["5D6E8C", "Link and detail tables", "who each award is open to, plus award criteria"],
  ];
  legend.forEach(([col, h, d], i) => {
    const y = 2.15 + i * 0.72;
    s.addShape(pres.shapes.RECTANGLE, { x: 9.35, y: y + 0.06, w: 0.22, h: 0.22, fill: { color: col }, line: { type: "none" }, objectName: h + " chip" });
    s.addText([{ text: h, options: { bold: true, breakLine: true } }, { text: d, options: { fontSize: 11, color: C.accent3 } }],
      { x: 9.7, y, w: 3.05, h: 0.66, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: h + " label" });
  });
  s.addText("Key relationships in words", { x: 9.35, y: 4.4, w: 3.4, h: 0.35, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "Relationships heading" });
  const rel = ["A school OFFERS many programs (1:N)", "A scholarship HAS many criteria (1:N)", "A student SAVES many scholarships (M:N)", "A scholarship is OPEN TO many class years, schools, and programs (M:N)"];
  s.addText(rel.map((t, j) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: j < rel.length - 1 } })),
    { x: 9.35, y: 4.8, w: 3.4, h: 1.95, fontSize: 13, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true, objectName: "Relationships" });
  s.addNotes(
`[About 40 seconds]
This is our ERD, version 2, with 15 tables. The full-size PDF and the DBML file are in our submission (docs/ERD.pdf and docs/schema.dbml).
Red tables are lookup lists: the 9 SMU schools, 52 programs, class levels, funding types, and interests.
Blue tables are the main records: scholarships, users, each student's saved list, and suggestions from visitors.
Gray tables link a scholarship to who it is open to (class years, schools, programs, interest tags), and award_criteria holds each award's rules.
Key relationships in words:
- A school OFFERS many programs.
- A scholarship HAS many criteria (eligibility, selection, renewal).
- A student SAVES many scholarships, and a scholarship can be saved by many students. saved_scholarships resolves that many-to-many and also stores the status and notes.
- A scholarship is OPEN TO many class years, schools, and programs. No linked school rows means "open to all SMU schools"; no program rows means "any program".
- A scholarship is ADMINISTERED BY at most one school, which is stored separately from the schools that are eligible.`);

  // ================= 5. LLM-assisted design =================
  s = content("Database design", "DATABASE DESIGN", "How AI prompts generated and refined our ERD");
  const steps = [
    ["Our proposal", "Nov 17", "Search and filter, save and track, admin updates, analytics"],
    ["First prompt", "Nov 22", "Claude turned our plain-English request into schema v1: 10 tables"],
    ["Test, then re-prompt", "Nov 25-26", "We tried it as students, found gaps, and asked for changes: schema v2, 15 tables"],
    ["Diagram from the database", "Final", "DBML and ERD PDF generated from the live schema"],
  ];
  steps.forEach(([h, when, d], i) => {
    const x = 0.6 + i * 3.1;
    numCircle(s, i + 1, x, 1.8, 0.55, i === 2 ? C.accent2 : C.accent1, "Step " + (i + 1) + " number");
    if (i < steps.length - 1) s.addShape(pres.shapes.LINE, { x: x + 0.7, y: 2.075, w: 2.25, h: 0, line: { color: "9AA7D6", width: 1.5, endArrowType: "triangle" }, objectName: "Step arrow " + (i + 1) });
    s.addText([
      { text: h, options: { bold: true, fontSize: 16, color: C.accent1, breakLine: true } },
      { text: when, options: { fontSize: 12, color: C.accent2, bold: true, breakLine: true } },
      { text: d, options: { fontSize: 13, color: C.text1 } },
    ], { x, y: 2.5, w: 2.85, h: 1.55, margin: 0, valign: "top", isTextBox: true, objectName: "Step " + (i + 1) + " text" });
  });
  card(s, 0.6, 4.35, 5.9, 2.45, "AI card");
  card(s, 6.8, 4.35, 5.9, 2.45, "Team card");
  await circleIcon(s, fa.FaRobot, 0.85, 4.55, 0.5, C.accent1, "AI");
  await circleIcon(s, fa.FaUsers, 7.05, 4.55, 0.5, C.accent2, "Team");
  s.addText("What the AI did", { x: 1.5, y: 4.6, w: 4.8, h: 0.4, fontSize: 17, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: "AI heading" });
  s.addText("What we decided", { x: 7.7, y: 4.6, w: 4.8, h: 0.4, fontSize: 17, bold: true, color: C.accent2, margin: 0, isTextBox: true, objectName: "Team heading" });
  const ai = ["Drafted tables, keys, and constraints from our request", "Wrote an upgrade script that kept existing listings and saves", "Generated the DBML and ERD from the real schema"];
  const we = ["Add schools and programs; keep the running school apart from eligible schools", "Unknown amounts and deadlines stay blank, never guessed", "Keep eligibility, selection, and renewal rules apart"];
  s.addText(ai.map((t, j) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: j < ai.length - 1 } })),
    { x: 0.85, y: 5.2, w: 5.45, h: 1.5, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true, objectName: "AI list" });
  s.addText(we.map((t, j) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: j < we.length - 1 } })),
    { x: 7.05, y: 5.2, w: 5.45, h: 1.5, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true, objectName: "Team list" });
  s.addNotes(
`[About 40 seconds]
We used Claude, an AI assistant, throughout the design. Every prompt is in PROMPT_LOG.md.
1. We started from our proposal (Nov 17): search and filter, save and track applications, admin updates, and a small analytics dashboard.
2. On Nov 22 our build prompt described the app in plain English: the public filters, student accounts with Saved / Applying / Applied, the admin pages, and a fictional catalog. Claude turned that into schema version 1 with 10 tables.
3. We then tested it as students and found gaps. For example, a single link could not tell an information page from an application page, eligibility was one free-text field, and there were no schools or programs to pick from. Our refinement prompt (Nov 25-26) asked for schools and programs from the database, one consideration method per award, separate info and application links, and eligibility, selection, and renewal kept apart. That became schema version 2 with 15 tables, plus a script that upgrades version 1 without losing data.
4. The DBML file and the ERD PDF were generated from the live schema, so the diagram matches the real database.
What the AI did versus what we decided: the AI drafted the tables and constraints; the business rules came from us. Examples: unknown amounts and deadlines stay blank and show "Not published", the app never shows chances, and a renewal GPA is always shown as what it takes to KEEP an award, never to win it.`);

  // ================= 6. Class concepts + normalization =================
  s = content("Database design", "DATABASE DESIGN", "Class concepts and normalization in our design");
  s.addText("Concepts from class we applied", { x: 0.6, y: 1.75, w: 5.9, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "Concepts heading" });
  const concepts = [
    [fa.FaProjectDiagram, "ER modeling with cardinality", "1:N and M:N relationships, named in words"],
    [fa.FaLink, "Link tables for many-to-many", "Each has a two-column primary key, both foreign keys"],
    [fa.FaKey, "Primary and foreign keys", "Auto-numbered ids for records, short codes for lookups"],
    [fa.FaCheckCircle, "Rules inside the database", "NOT NULL, UNIQUE, CHECK, and fixed value lists (ENUM)"],
  ];
  for (let i = 0; i < concepts.length; i++) {
    const [Ic, h, d] = concepts[i];
    const y = 2.3 + i * 1.08;
    await circleIcon(s, Ic, 0.6, y, 0.6, C.accent1, h);
    s.addText([{ text: h, options: { bold: true, fontSize: 15, color: C.accent1, breakLine: true } }, { text: d, options: { fontSize: 14, color: C.text1 } }],
      { x: 1.4, y: y - 0.04, w: 5.1, h: 0.9, margin: 0, valign: "top", isTextBox: true, objectName: h });
  }
  card(s, 6.9, 1.75, 5.8, 5.0, "Normalization card");
  s.addText("Normalization: each fact in one place", { x: 7.2, y: 1.95, w: 5.3, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "Normalization heading" });
  s.addText("Instead of a list inside one cell...", { x: 7.2, y: 2.5, w: 5.3, h: 0.3, fontSize: 13, color: C.accent3, margin: 0, isTextBox: true, objectName: "Before label" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: C.background1, fill: { color: C.accent1 } } });
  const cellO = { fontSize: 12, color: C.text1, fill: { color: C.background1 } };
  s.addTable([[hdr("scholarship_id"), hdr("levels")], [{ text: "12", options: cellO }, { text: "Junior; Senior", options: { ...cellO, color: C.accent2 } }]],
    { x: 7.2, y: 2.85, w: 5.2, colW: [2.0, 3.2], fontSize: 12, border: { type: "solid", color: "C9CFE0", pt: 0.75 }, rowH: 0.3, margin: 0.05, objectName: "Before table" });
  s.addText("...one row per pair in a link table", { x: 7.2, y: 3.6, w: 5.3, h: 0.3, fontSize: 13, color: C.accent3, margin: 0, isTextBox: true, objectName: "After label" });
  const cellO2 = () => ({ fontSize: 12, color: C.text1, fill: { color: C.background1 } });
  s.addTable([[hdr("scholarship_id"), hdr("level_code")], [{ text: "12", options: cellO2() }, { text: "Junior", options: cellO2() }], [{ text: "12", options: cellO2() }, { text: "Senior", options: cellO2() }]],
    { x: 7.2, y: 3.95, w: 5.2, colW: [2.0, 3.2], fontSize: 12, border: { type: "solid", color: "C9CFE0", pt: 0.75 }, rowH: 0.3, margin: 0.05, objectName: "After table" });
  const norm = ["School, program, and class-year names are stored once and referenced by key", "Version 1's free-text eligibility notes became typed rows in award_criteria"];
  s.addText(norm.map((t, j) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: j < norm.length - 1 } })),
    { x: 7.2, y: 5.15, w: 5.3, h: 1.45, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true, objectName: "Normalization points" });
  s.addNotes(
`[About 35 seconds]
Concepts from class that we applied:
- ER modeling with cardinality: we named each relationship and marked it one-to-many or many-to-many.
- Many-to-many relationships are resolved with link tables. For example scholarship_levels has a primary key made of scholarship_id plus level_code, and both are foreign keys.
- Primary and foreign keys: records like scholarships and users use auto-numbered ids; lookup tables like class_levels and funding_types use short codes as their keys.
- Rules live in the database itself: NOT NULL, UNIQUE, CHECK constraints, and fixed value lists (ENUM) such as the four consideration methods.
Normalization: the goal was each fact in one place. We never store a list inside one cell. A scholarship open to juniors and seniors gets two rows in scholarship_levels. School, program, and class-year names live once in lookup tables, so renaming a school changes one row. And when we refined the design, version 1's free-text eligibility notes became separate rows in award_criteria, each typed as Eligibility, Selection, or Renewal.`);

  // ================= 7. Constraints & indexes =================
  s = content("Database design", "DATABASE DESIGN", "Key rules the database enforces");
  const rules = [
    [fa.FaClone, "No duplicate listings", "UNIQUE (title, provider)", "The same award can't be added twice; the import skips it"],
    [fa.FaBookmark, "Save an award only once", "UNIQUE (user_id, scholarship_id)", "On saved_scholarships, one row per student per award"],
    [fa.FaExternalLinkAlt, "Real listings need a source", "CHECK (is_sample = 1 OR info_url IS NOT NULL)", "Every real award links to its official page"],
    [fa.FaQuestionCircle, "Unknown stays unknown", "award_amount, deadline NULL", "Shown as \"Not published\"; amounts must be 0 or more, GPAs 0 to 4"],
    [fa.FaTrashAlt, "Clean deletes", "ON DELETE CASCADE / SET NULL", "Deleting a listing removes its criteria, links, and saves"],
    [fa.FaBolt, "Fast filters", "INDEX deadline, level, school, program", "Speeds up \"open now\" and the class-year and school filters"],
  ];
  for (let i = 0; i < rules.length; i++) {
    const [Ic, h, code, d] = rules[i];
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.1, y = 1.8 + row * 2.55;
    card(s, x, y, 3.8, 2.3, h + " card");
    await circleIcon(s, Ic, x + 0.3, y + 0.28, 0.55, row === 0 && col === 0 ? C.accent2 : C.accent1, h);
    s.addText(h, { x: x + 1.0, y: y + 0.28, w: 2.6, h: 0.55, fontSize: 16, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true, objectName: h + " title" });
    s.addText(code, { x: x + 0.3, y: y + 1.0, w: 3.3, h: 0.5, fontSize: 11, fontFace: "Courier New", color: C.accent2, bold: true, margin: 0, valign: "top", isTextBox: true, objectName: h + " code" });
    s.addText(d, { x: x + 0.3, y: y + 1.55, w: 3.3, h: 0.65, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: h + " text" });
  }
  s.addNotes(
`[About 30 seconds]
A few key decisions in the schema (sql/schema.sql):
- UNIQUE on title plus provider, so the same award can't be listed twice. The spreadsheet import skips duplicates or updates them in place.
- UNIQUE on user_id plus scholarship_id in saved_scholarships, so a student saves an award once.
- A CHECK constraint: a real listing must have an official information link. Only fictional sample listings may leave it blank.
- Unknown amounts and deadlines are stored as NULL and shown as "Not published". CHECK constraints keep award amounts at 0 or more and GPAs between 0 and 4.
- Foreign keys use ON DELETE CASCADE, so deleting a listing also removes its criteria, its link rows, and any student saves. ON DELETE SET NULL keeps a listing if the admin who created it is removed.
- Indexes on deadline, and on level_code, school_id, and program_id in the link tables, support the "open now" check and the class-year, school, and program filters. award_criteria is indexed by scholarship and criterion type.`);

  // ================= 8. Sample data =================
  s = content("Database design", "DATABASE DESIGN", "Sample data challenges");
  const stats = [["49", "fictional sample listings"], ["9", "SMU schools"], ["52", "programs (starter list)"], ["84", "award criteria rows"]];
  stats.forEach(([n, l], i) => {
    const x = 0.6 + (i % 2) * 2.55, y = 1.8 + Math.floor(i / 2) * 2.15;
    card(s, x, y, 2.35, 1.95, l + " stat card");
    s.addText(n, { x: x + 0.2, y: y + 0.2, w: 1.95, h: 0.95, fontSize: 54, bold: true, color: i === 0 ? C.accent2 : C.accent1, fontFace: "Cambria", margin: 0, valign: "middle", isTextBox: true, objectName: l + " number" });
    s.addText(l, { x: x + 0.2, y: y + 1.2, w: 1.95, h: 0.6, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: l + " label" });
  });
  s.addText("Every class year, freshman to PhD, and all four ways of being considered", { x: 0.6, y: 6.15, w: 4.9, h: 0.6, fontSize: 12, italic: true, color: C.accent3, margin: 0, valign: "top", isTextBox: true, objectName: "Stats caption" });
  const ch = [
    ["No real catalog yet", "Sample listings carry an is_sample flag, show a \"Sample listing\" label, and have links turned off. Real awards load later from a spreadsheet."],
    ["Many facts are not published", "6 sample awards have no amount and 9 have no deadline. They stay NULL and show \"Not published\" instead of a guess."],
    ["Messy spreadsheets", "An unquoted comma in \"$1,200\" crashed the first import. Now every row is checked first, and nothing changes if any row fails."],
    ["Protecting the demo data", "One test run wiped the demo database. Tests now refuse to run unless the database name ends in _test."],
  ];
  ch.forEach(([h, d], i) => {
    const y = 1.8 + i * 1.22;
    numCircle(s, i + 1, 5.85, y + 0.02, 0.45, C.accent1, "Challenge " + (i + 1) + " number");
    s.addText([{ text: h, options: { bold: true, fontSize: 15, color: C.accent1, breakLine: true } }, { text: d, options: { fontSize: 13, color: C.text1 } }],
      { x: 6.5, y: y - 0.03, w: 6.2, h: 1.12, margin: 0, valign: "top", isTextBox: true, objectName: "Challenge " + (i + 1) });
  });
  s.addNotes(
`[About 35 seconds]
Our sample data: 49 fictional listings, the 9 SMU schools, a starter list of 52 programs, and 84 award criteria rows. We spread the listings across every class year from freshman to PhD and all four consideration methods (28 separate application, 10 department nomination, 7 automatic with admission, 4 not confirmed), so every filter has something to show.
Challenges:
1. We do not have the real scholarship catalog yet, so every sample row is flagged is_sample, labeled "Sample listing", and has its links turned off. Real listings come in through the spreadsheet import, which removes the samples.
2. Real awards often don't publish an amount or deadline. We kept some of those cases in the sample data (6 with no amount, 9 with no deadline): they stay NULL and show "Not published".
3. Messy spreadsheets: an unquoted comma in "$1,200" crashed the first import. Now the whole file is checked first and the script lists bad row numbers without changing anything.
4. A test run once wiped our demo database. Tests now refuse to run unless the database name ends in _test.
Also, the 52-program list is a starter list that we still need to check against SMU's current catalog.`);

  // ================= 9. Demo transition =================
  pres.addSection({ title: "Live demo" });
  s = content("Live demo", "LIVE DEMO", "What the live demo will show");
  const demo = [
    [fa.FaSearch, "Find Scholarships", "Student view", "Pick class year, school, and program; see how you're considered"],
    [fa.FaUserShield, "CRUD set 1: Manage Scholarships", "Admin", "Create, read, update, and delete a listing, then show the SQL"],
    [fa.FaBookmark, "CRUD set 2: My Saved Scholarships", "Student", "Save, read, change status and notes, then remove"],
    [fa.FaChartBar, "Analytics dashboard", "Admin", "Open listings by funding type and how students are considered"],
    [fa.FaRobot, "Scholarship Assistant", "AI feature: RAG", "Finds matching awards with SQL, then explains from our guides"],
    [fa.FaComments, "Ask the Catalog", "AI feature: SQL-chat", "A plain-English question becomes one checked, read-only SELECT"],
  ];
  for (let i = 0; i < demo.length; i++) {
    const [Ic, h, tag, d] = demo[i];
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.1, y = 1.8 + row * 2.55;
    card(s, x, y, 3.8, 2.3, h + " card");
    numCircle(s, i + 1, x + 0.3, y + 0.3, 0.45, C.accent2, h + " number");
    await circleIcon(s, Ic, x + 2.95, y + 0.25, 0.55, C.accent1, h);
    s.addText(tag.toUpperCase(), { x: x + 0.3, y: y + 0.9, w: 3.3, h: 0.25, fontSize: 10, bold: true, color: C.accent2, charSpacing: 1, margin: 0, isTextBox: true, objectName: h + " tag" });
    s.addText(h, { x: x + 0.3, y: y + 1.15, w: 3.3, h: 0.4, fontSize: 15, bold: true, color: C.accent1, margin: 0, valign: "top", isTextBox: true, objectName: h + " title" });
    s.addText(d, { x: x + 0.3, y: y + 1.55, w: 3.3, h: 0.7, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: h + " text" });
  }
  s.addNotes(
`[Transition, about 15 seconds, then switch to the Streamlit app for 4-5 minutes]

BEFORE CLASS: start the app (streamlit run streamlit_app.py) or open the deployed link. Have one admin login ready and a student account already created. Make sure an Anthropic API key is in secrets.toml, or the two AI pages will show a "no key" message instead of an answer. Zoom the browser so the back row can read it.

DEMO CLICK PATH
1. Find Scholarships (30s). Home > "Browse scholarships". Class year: Graduate, degree: Master's, school: Cox, program: MSBA, Incoming. Point to "MSBA Incoming Merit Award": automatic with admission, button "View admissions details". Note the MBA, J.D., and PhD awards are hidden, and "Mustang All-Class Service Award" (university-wide) shows once.
2. CRUD set 1, admin (75s). Sign in as an admin > Manage Scholarships.
   Create: add a test listing. Read: find it in the list and in Find Scholarships. Update: change the amount or deadline and show the public page updates. Delete: remove it.
   Then open Demo SQL and show the INSERT, SELECT, UPDATE, and DELETE with %s placeholders. Mention that deleting a listing also removes its criteria, links, and saves (ON DELETE CASCADE).
3. CRUD set 2, student (60s). Sign in as the student. In Find Scholarships press Save on "Junior Scholarship A" (Create). Open My Saved Scholarships (Read). Change status to Applying and add a note (Update). Remove it (Delete). Every query includes the signed-in student's id, so nobody can see another student's list. The SQL for this workflow is also on the Demo SQL page.
4. Analytics (30s). Admin > Analytics. Three counts (open listings, with a deadline, deadline not published), the stacked bar chart of open opportunities by funding type, the class-year filter, and the "How students are considered" table. All counts are calculated in MySQL.
5. Scholarship Assistant, RAG (45s). Choose a class year, school, and program, then a question. SQL finds the matching awards, ChromaDB retrieves passages from our short guides, and Claude explains using only that material. Official sources show beside the answer. Only public text is sent: no names, emails, notes, or saved lists.
6. Ask the Catalog, SQL-chat (45s). Click an example such as "Which awards close in the next 60 days?" Show the plain-English answer, the generated SQL, and the rows. Safety: one SELECT only, public catalog tables only, risky functions blocked, 200-row limit, run in a read-only transaction with a 5-second limit. Optional: ask something about student accounts to show it refuses.`);

  // ================= 10. Closing =================
  s = pres.addSlide({ masterName: "Pony Dark", sectionTitle: "Live demo" });
  s.addText("Thank you", { placeholder: "title" });
  s.addText("Questions?", { placeholder: "body" });
  s.addText([
    { text: "Team 5: Jessica Ogwuru and Raissa Umwali", options: { bold: true, breakLine: true } },
    { text: "Pony Funds is a student-built class project, not an official SMU website." },
  ], { x: 0.9, y: 5.6, w: 11, h: 0.8, fontSize: 16, color: C.background1, margin: 0, isTextBox: true, objectName: "Closing team line" });
  s.addNotes(
`[Q&A, 2 minutes]
Likely questions and short answers:
- Is the data real? Not yet. The 49 listings are fictional samples; real listings load from the spreadsheet template with scripts/import_listings.py.
- Why both RAG and SQL-chat? The Assistant explains eligibility and next steps from our guides; Ask the Catalog answers counting and list questions straight from the database.
- How is SQL-chat kept safe? The query is checked before it runs (one SELECT, public tables only, no risky functions), then run read-only with a time limit and a 200-row cap. An optional read-only database login adds another lock.
- How are passwords stored? Only as bcrypt hashes. Admin accounts can't be created in the app, only with scripts/create_admin.py.`);

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
