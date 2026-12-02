"""Text search of the housing-policy documents for heat / thermal-comfort wording.

    .venv\\Scripts\\python.exe data/reference/policy/search_terms.py

Reads text/*.txt (pypdf text of each PDF in this folder, one "=== page n ===" marker per page) and writes
search_results.md: per term, per document, the number of hits and each hit's page and line.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = {
    "PMAY-U_HFA_guidelines_2015": "PMAY-U Scheme Guidelines, 2015",
    "PMAY-U_HFA_guidelines_2016-03": "PMAY-U Scheme Guidelines, March 2016",
    "PMAY-U_operational_guidelines": "PMAY-U Scheme Guidelines, January 2021",
    "PMAY-U2_operational_guidelines_2024": "PMAY-U 2.0 Scheme Guidelines, September 2024",
    "PMAY-U_AHP_SOP": "PMAY-U 2.0 AHP SOP",
    "LHP_Chennai_booklet_2021-02-15": "LHP Chennai booklet, Feb 2021",
}
TERMS = {
    "thermal comfort": r"thermal(ly)?\s+comfort",
    "thermal (any)": r"\bthermal",
    "heat": r"\bheat\b|heat[- ]?wave|\bheat\s+stress",
    "climate responsive / climate smart": r"climate[- ](responsive|smart|resilient)",
    "passive design": r"\bpassive\b",
    "ventilation / air": r"ventilat|cross[- ]?vent|sunlight and air|light and air",
    "insulation": r"insulat",
    "roof": r"\broof",
    "shading": r"shad(e|ing)\b|sunshade|chajja|overhang",
    "energy efficiency": r"energy[- ]efficien|ECBC|Eco[- ]?Niwas|ENS\b",
    "green building": r"green\s+building|GRIHA|IGBC",
    "National Building Code": r"National\s+Building\s+Code|\bNBC\b",
    "carpet area": r"carpet\s+area",
}


def pages(text):
    """Yield (page number, line) for every line."""
    page = 0
    for line in text.splitlines():
        m = re.match(r"=== page (\d+) ===", line)
        if m:
            page = int(m.group(1))
            continue
        yield page, " ".join(line.split())


def main():
    out = ["# Text search: heat and thermal comfort in PMAY-U / LHP documents", "",
           "Counts are line hits in the pypdf text (pages = PDF page numbers, not printed numbers).", ""]
    table = ["| term | " + " | ".join(DOCS.values()) + " |", "|---" * (len(DOCS) + 1) + "|"]
    detail = []
    texts = {k: list(pages((HERE / "text" / f"{k}.txt").read_text(encoding="utf-8"))) for k in DOCS}
    for term, pat in TERMS.items():
        rx = re.compile(pat, re.I)
        counts = []
        detail.append(f"## {term}\n")
        for k, name in DOCS.items():
            hits = [(p, l) for p, l in texts[k] if rx.search(l)]
            counts.append(str(len(hits)))
            if hits:
                detail.append(f"**{name}** ({len(hits)})\n")
                detail += [f"- p{p}: {l[:220]}" for p, l in hits[:40]]
                detail.append("")
        table.append(f"| {term} | " + " | ".join(counts) + " |")
    (HERE / "search_results.md").write_text("\n".join(out + table + [""] + detail), encoding="utf-8")
    print("\n".join(table))


if __name__ == "__main__":
    main()
