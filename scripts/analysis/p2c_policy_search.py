"""Part 2C: does PMAY treat climate as a design criterion? Full-text search of the documents.

Documents (data/reference/policy/, downloaded 30 Nov 2026 from the official sites, see DOCS):
every page's text is searched for the climate / thermal terms below. Output:
    outputs/analysis/tables/2C_hits.csv     every hit: document, page, term, the sentence around it
    outputs/analysis/tables/2C_counts.csv   hits per document and term
The reading of each hit (mandatory or advisory, what it is about) is done by hand in the report;
this script only finds them.

    python scripts/analysis/p2c_policy_search.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts
import re

import pandas as pd
import pypdf

import config

POLICY = config.ROOT / "data" / "reference" / "policy"
TAB = config.OUT / "analysis" / "tables"
DOCS = {
    "PMAY-U_HFA_guidelines_2016-03.pdf": ("PMAY-U scheme guidelines (HFA), March 2016 consolidated edition of the 2015 guidelines",
                                          "https://pmay-urban.gov.in/uploads/guidelines/18HFA_guidelines_March2016-English.pdf"),
    "PMAY-U_operational_guidelines.pdf": ("PMAY-U operational guidelines (revised edition on pmay-urban.gov.in)",
                                          "https://pmay-urban.gov.in/uploads/guidelines/Operational-Guidelines-of-PMAY-U.pdf"),
    "PMAY-U2_operational_guidelines_2024.pdf": ("PMAY-U 2.0 operational guidelines, 2024",
                                                "https://pmay-urban.gov.in/uploads/guidelines/Operational-Guidelines-of-PMAY-U-2.pdf"),
    "PMAY-U_AHP_SOP.pdf": ("PMAY-U Affordable Housing in Partnership (AHP) SOP",
                           "https://pmay-urban.gov.in/uploads/guidelines/AHP-SOP.pdf"),
    "LHP_Chennai_booklet_2021-02-15.pdf": ("Light House Project Chennai booklet, MoHUA, 15 Feb 2021",
                                           "UNVERIFIED official URL (copy from ilide.info, in Downloads/TN HOUSING)"),
    "BEE_Eco-Niwas_Samhita_2018_Part1.pdf": ("Eco-Niwas Samhita 2018 Part I: building envelope, BEE (the code itself, for reference)",
                                             "https://beeindia.gov.in (file already in data/reference/)"),
}
# term -> regex (case-insensitive unless noted); word boundaries keep "heat" out of "theatre"
TERMS = {
    "climate": r"\bclimat\w*", "thermal": r"\bthermal\w*", "comfort": r"\bcomfort\w*",
    "heat": r"\bheat\w*", "ventilation": r"\bventilat\w*", "orientation": r"\borient\w*",
    "shading": r"\bshad(e|ing|es|ed)\b|\bsunshade|\bchajja", "insulation": r"\binsulat\w*",
    "ENS / Eco-Niwas": r"\bENS\b|eco[\s-]?niwas", "U-value": r"\bU[\s-]?value", "RETV": r"\bRETV\b",
    "energy efficien": r"energy[\s-]efficien\w*", "green building": r"\bgreen building\w*|\bGRIHA\b|\bIGBC\b",
    "NBC": r"\bNBC\b|National Building Code",
}
CASE_SENSITIVE = {"ENS / Eco-Niwas", "RETV", "NBC"}


def sentence(text, start, end, width=220):
    a, b = max(0, start - width), min(len(text), end + width)
    s = re.sub(r"\s+", " ", text[a:b]).strip()
    return ("..." if a else "") + s + ("..." if b < len(text) else "")


def main():
    TAB.mkdir(parents=True, exist_ok=True)
    rows = []
    for file, (title, url) in DOCS.items():
        reader = pypdf.PdfReader(POLICY / file)
        for i, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            for term, rx in TERMS.items():
                flags = 0 if term in CASE_SENSITIVE else re.I
                for m in re.finditer(rx, text, flags):
                    rows.append({"document": title, "file": file, "url": url, "pdf_page": i, "term": term,
                                 "match": m.group(0), "context": sentence(text, m.start(), m.end())})
    hits = pd.DataFrame(rows)
    hits.to_csv(TAB / "2C_hits.csv", index=False)
    counts = hits.pivot_table(index="file", columns="term", values="match", aggfunc="count", fill_value=0)
    counts = counts.reindex(index=list(DOCS), columns=list(TERMS), fill_value=0)
    counts.to_csv(TAB / "2C_counts.csv")
    pd.set_option("display.width", 250)
    print(counts.T.to_string())


if __name__ == "__main__":
    main()
