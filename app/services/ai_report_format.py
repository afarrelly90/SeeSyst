"""Parse provider/legacy reports and render a small, safe Markdown subset.

No provider-supplied HTML, links, images, styles or external resources are used.
The same formatting works in Qt and exported reports, without extra packages.
"""
import re
from html import escape


HEADER = re.compile(
    r"^(?:#{1,6}\s*)?(\*\*|__)?"
    r"(EXECUTIVE SUMMARY|HEALTH SUMMARY|SUMMARY|OVERVIEW|ISSUES|RECOMMENDATIONS)"
    r"(\*\*|__)?\s*(?::\s*|$)(.*)$",
    re.IGNORECASE,
)
LIST_PREFIX = re.compile(r"^(?:(?:[-*\u2022]|\d+[.)])\s+)+")
PLACEHOLDERS = {"no summary returned", "summary not available", "summary unavailable",
                "no summary", "n/a", "na", "none"}


def clean_line(line):
    line = LIST_PREFIX.sub("", line.strip()).strip()
    # Keep matched bold labels; strip orphan markers from older provider output.
    if line.count("**") % 2:
        line = line.removeprefix("**").removesuffix("**")
    return line


def split_sections(text):
    sections = {"summary": "", "issues": [], "recommendations": []}
    summary, preface = [], []
    current = None
    new_paragraph = True
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            new_paragraph = True
            continue
        header = HEADER.match(line)
        if header:
            opening, name, closing, line = header.groups()
            if opening and not closing:
                line = line.removeprefix(opening)
            current = name.lower() if name.upper() in ("ISSUES", "RECOMMENDATIONS") else "summary"
            line = line.strip()
            new_paragraph = True
            if not line:
                continue
        bullet = bool(LIST_PREFIX.match(line))
        line = clean_line(line)
        if not line:
            continue
        if current == "summary":
            if line.lower().strip(" .:-*") in PLACEHOLDERS:
                continue
            if summary and not (bullet or new_paragraph or line.startswith(("**", "__"))):
                summary[-1] += " " + line
            else:
                summary.append(line)
        elif current in ("issues", "recommendations"):
            items = sections[current]
            if items and not (bullet or new_paragraph or line.startswith(("**", "__"))):
                items[-1] += " " + line
            else:
                items.append(line)
        else:
            preface.append(line)
        new_paragraph = False
    sections["summary"] = "\n\n".join(summary if summary else preface)
    return sections


def inline(text):
    # Escape first. Only these tags, generated here, may enter a QTextDocument.
    text = escape(clean_line(text))
    text = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"<b>\2</b>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text.replace("**", "").replace("__", "")


def render_section(content, kind="summary"):
    if kind == "summary":
        paragraphs = [line.strip() for line in content.splitlines() if line.strip()]
        if len(paragraphs) == 1:
            # Existing cached reports may be one large paragraph. Reflow them
            # without changing or discarding their observations.
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", paragraphs[0])
            paragraphs = [" ".join(sentences[index:index + 2]) for index in range(0, len(sentences), 2)]
        body = "".join(f'<p style="margin:0 0 10px 0;">{inline(line)}</p>' for line in paragraphs)
    else:
        tag = "ol" if kind == "recommendations" else "ul"
        items = "".join(f'<li style="margin-bottom:12px;">{inline(item)}</li>' for item in content)
        body = f'<{tag} style="margin-top:0; margin-left:18px;">{items}</{tag}>'
    return '<div style="font-size:11pt; line-height:135%;">' + body + '</div>'


def report_html(text):
    sections = split_sections(text)
    parts = []
    if text.startswith("AI report:"):
        parts.append("<p>" + inline(text.splitlines()[0]) + "</p>")
    for name, title in (("summary", "Summary"), ("issues", "Findings"), ("recommendations", "Next steps")):
        value = sections[name]
        if value:
            parts.append(f"<h3>{title}</h3>" + render_section(value, name))
    return "".join(parts)
