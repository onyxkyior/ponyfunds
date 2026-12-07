"""Saved deadlines as a calendar file (.ics) that Outlook, Google Calendar and Apple Calendar can open."""
from datetime import datetime, timedelta, timezone


def _escape(text):
    return (str(text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def _fold(line):
    """Calendar files keep lines to 75 characters; longer ones continue on the next line after a space."""
    out = []
    while len(line) > 75:
        out.append(line[:75])
        line = " " + line[75:]
    out.append(line)
    return "\r\n".join(out)


def saved_deadlines_ics(rows, now=None):
    """One all-day event per saved award that has a deadline, with a reminder 3 days before."""
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Pony Funds//Saved deadlines//EN",
             "CALSCALE:GREGORIAN", "X-WR-CALNAME:Pony Funds deadlines"]
    count = 0
    for r in rows:
        d = r.get("deadline")
        if not d:
            continue
        count += 1
        link = r.get("application_url") or r.get("info_url") or ""
        desc = (f"Status: {r.get('status', 'Saved')}. How you're considered: {r.get('consideration_method', '')}."
                + (f" Note: {r['notes']}." if r.get("notes") else "") + (f" Official page: {link}" if link else "")
                + " From Pony Funds, a student-built class project. Confirm details on the official source.")
        lines += ["BEGIN:VEVENT",
                  f"UID:ponyfunds-{r.get('saved_id', count)}-{r.get('scholarship_id', 0)}@ponyfunds.local",
                  f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}",
                  f"SUMMARY:{_escape('Deadline: ' + r.get('title', 'Scholarship'))}",
                  f"DESCRIPTION:{_escape(desc)}",
                  "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P3D",
                  f"DESCRIPTION:{_escape('3 days left: ' + r.get('title', 'Scholarship'))}", "END:VALARM",
                  "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n", count
