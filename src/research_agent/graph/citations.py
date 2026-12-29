import re
from dataclasses import dataclass

VALID = re.compile(r"\[([0-9a-fA-F]{16})\]")
PLACEHOLDER = re.compile(r"\[(?:source_id|citation|reference|source)\]", re.I)


@dataclass
class CitationCheck:
    valid: bool
    cited_ids: list[str]
    errors: list[str]


def check_citations(text: str, sources: list[dict]) -> CitationCheck:
    known = {s["source_id"] for s in sources}
    cited = list(dict.fromkeys(VALID.findall(text)))
    errors = []
    if not cited:
        errors.append("No valid source IDs found")
    unknown = [s for s in cited if s not in known]
    if unknown:
        errors.append("Unknown source IDs: " + ", ".join(unknown))
    if PLACEHOLDER.search(text):
        errors.append("Unresolved citation placeholders")
    return CitationCheck(not errors, cited, errors)


def append_references(text: str, sources: list[dict], cited: list[str]) -> str:
    catalog = {s["source_id"]: s for s in sources}
    lines = ["## References", ""]
    for source_id in cited:
        s = catalog[source_id]
        title = str(s.get("title") or s["url"]).replace("[", "\\[").replace("]", "\\]")
        lines.append(f"- [{title}]({s['url']}) `[{source_id}]`")
    return text.rstrip() + "\n\n" + "\n".join(lines) + "\n"
