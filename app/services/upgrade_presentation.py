"""Lossless presentation models for concise upgrade cards and legacy AI text."""
import re

from app.services.ai_report_format import clean_line, split_sections


def plain(text):
    text = re.sub(r"!?\[([^\]]+)\]\(([^)]*)\)", r"\1 (\2)", str(text))
    return text.replace("**", "").replace("__", "").replace("`", "").strip()


def labelled(text, fallback="Detail"):
    text = plain(clean_line(text))
    prefix, separator, body = text.partition(":")
    is_label = separator and len(prefix) <= 65 and not any(char in prefix for char in '<>"')
    return (prefix.strip(), body.strip()) if is_label else (fallback, text)


def advice_model(text):
    sections = split_sections(text)
    facts = [labelled(line, "Summary") for line in sections["summary"].splitlines() if line.strip()]
    priority = next((value for title, value in facts if title.lower() == "upgrade priority"), None)
    rest = [(title, value) for title, value in facts if title.lower() != "upgrade priority"]
    if priority is None and rest:
        _title, priority = rest.pop(0)
    options = []
    field_names = {"why", "also needed", "verify", "before buying", "check next"}
    for item in sections["recommendations"]:
        title, body = labelled(item, "Next step")
        # Some providers wrap labelled fields onto separate lines. They still
        # belong to their preceding numbered option, rather than a new option.
        if title.lower() in field_names and options:
            options[-1]["fields"].append((title, body))
            continue
        pieces = re.split(r"\s*\*\*(Why|Also needed|Verify|Before buying|Check next):\*\*\s*", item, flags=re.IGNORECASE)
        title, body = labelled(pieces[0], "Next step")
        fields = [(pieces[index], plain(pieces[index + 1])) for index in range(1, len(pieces) - 1, 2)]
        options.append({"title": title, "body": body, "fields": fields})
    return {"priority": priority or "No upgrade conclusion returned.", "facts": rest,
            "options": options, "checks": [labelled(item, "Check") for item in sections["issues"]],
            "full_text": plain(text)}


def short_lead(text):
    """Keep the first complete sentence; never silently discard the remainder."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text, maxsplit=1)
    return parts[0], parts[1] if len(parts) == 2 else ""
