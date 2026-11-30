"""Part 2A: dated timeline of PMAY-Urban, its technology track, Tamil Nadu delivery and the codes.

Every row carries its source URL; a date or URL that could not be checked against an official
page is marked UNVERIFIED. Sources found 30 Nov 2026 (web search + the PDFs in
data/reference/policy/ + docs/research/notes/Tamil Nadu housing pipeline/pmay_urban.md).

Outputs: outputs/analysis/tables/2A_timeline.csv, figures/2A_01_timeline.png

    python scripts/analysis/p2a_timeline.py
"""
import sys  # noqa: E402
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # project root: config, oasis, scripts

import matplotlib.pyplot as plt
import pandas as pd

from oasis import climate_plots as cp
from scripts.analysis.p1a_longterm import THEME, FIG, TAB, save, source_line

# (date, track, event, detail, source, status)
EVENTS = [
    ("1970-01-01", "Tamil Nadu", "Tamil Nadu Slum Clearance Board (TNSCB) set up", "Under the TN Slum Areas (Improvement and Clearance) Act 1971 from 1971",
     "https://tnuhdb.tn.gov.in/About-Us", "official"),
    ("2015-06-25", "PMAY-U", "PMAY-Urban (Housing for All) launched", "MoHUPA. Mission 2015-2022. Components: ISSR (in-situ slum redevelopment), CLSS (credit-linked subsidy), "
     "AHP (affordable housing in partnership), BLC (beneficiary-led construction). EWS house up to 30 m2 carpet (para 2.2); about 2 crore houses",
     "https://archive.pib.gov.in/4YearsOfNDA/schemesSlide/Pradhan%20Mantri%20Awas%20Yojana.htm ; guidelines: "
     "https://pmay-urban.gov.in/uploads/guidelines/18HFA_guidelines_March2016-English.pdf", "official"),
    ("2016-03-01", "PMAY-U", "Consolidated PMAY-U scheme guidelines (March 2016)", "Minimum house size to conform to NBC (para 2.3); Technology Sub-Mission (para 9)",
     "https://pmay-urban.gov.in/uploads/guidelines/18HFA_guidelines_March2016-English.pdf", "official"),
    ("2017-03-15", "Codes", "National Building Code 2016 (SP 7:2016) released by BIS", "Third revision; released on World Consumer Rights Day 2017",
     "https://www.bis.gov.in/wp-content/uploads/2018/11/Item-6-PROMOTIONAL-ACTIVITIES-1.pdf", "official"),
    ("2018-12-14", "Codes", "Eco-Niwas Samhita 2018, Part I (building envelope) launched", "Ministry of Power / BEE, National Energy Conservation Day. "
     "Voluntary residential envelope code (RETV, roof U-value, openable area) for five climate zones",
     "https://www.iea.org/policies/7979-eco-niwas-samhita (PIB release UNVERIFIED)", "secondary"),
    ("2019-01-14", "Technology", "Global Housing Technology Challenge (GHTC-India) launched", "MoHUA; to find proven, fast, sustainable building technologies",
     "https://www.pmay-urban.gov.in/uploads/newsletters/24.%2015-01-2019.pdf", "official"),
    ("2019-02-04", "Codes", "TN Combined Development and Building Rules 2019 notified", "G.O.(Ms) No. 18, MAWS Dept., 4 Feb 2019; amended many times since",
     "https://www.tnurbantree.tn.gov.in/combined-development-and-building-rules-2019/", "official"),
    ("2019-03-01", "Codes", "India Cooling Action Plan (ICAP)", "MoEFCC; 20-year plan; mentions thermal comfort and links with Housing for All (day UNVERIFIED)",
     "https://www.iea.org/policies/7455-india-cooling-action-plan-icap", "secondary"),
    ("2021-01-01", "Technology", "Foundation of six Light House Projects, incl. Chennai", "Chennai: 1,152 flats, G+5, precast concrete (3S) with AAC walls, Perumbakkam",
     "https://pib.gov.in/PressReleasePage.aspx?PRID=1685349", "official"),
    ("2021-09-01", "Tamil Nadu", "TNSCB renamed Tamil Nadu Urban Habitat Development Board (TNUHDB)", "G.O.(Ms) No. 103, Housing and Urban Development Dept., 1 Sep 2021",
     "https://financedept.tn.gov.in/en/my-documents/2020/07/26_tnuhdb_e_pn_2023_24.pdf", "official"),
    ("2022-05-26", "Technology", "Chennai Light House Project inaugurated", "1,152 flats, 26.78 m2 carpet each (booklet), Rs 116.27 crore",
     "https://pib.gov.in/PressReleasePage.aspx?PRID=1828574", "official"),
    ("2024-08-09", "PMAY-U", "PMAY-U 2.0 approved by the Union Cabinet", "1 crore more urban houses in 5 years; verticals BLC, AHP, ARH (rental), ISS (interest subsidy)",
     "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2024/aug/doc202481362701.pdf", "official"),
    ("2024-09-01", "PMAY-U", "PMAY-U 2.0 scheme guidelines", "Houses 30-45 m2 carpet (para 1.4); conform to NBC (5.1.3); AHP 'should' be climate responsive (5.2.7)",
     "https://pmay-urban.gov.in/uploads/guidelines/Operational-Guidelines-of-PMAY-U-2.pdf", "official"),
    ("2024-12-01", "Codes", "Eco-Niwas Samhita 2024 (ENS 2024)", "Revised residential code after the EC Act amendment of Dec 2022 (month UNVERIFIED; BEE file not reachable 30 Nov 2026)",
     "https://beeindia.gov.in (UNVERIFIED)", "UNVERIFIED"),
    ("2026-03-23", "Tamil Nadu", "Chennai PMAY-U status (Rajya Sabha)", "Greater Chennai Corporation: 1,00,519 sanctioned, 94,292 grounded, 78,556 completed; "
     "TN: 6,85,031 sanctioned, 6,20,420 completed", "https://pmay-urban.gov.in/PHQ/RSUQ-3425.pdf", "official"),
    ("2026-04-30", "Codes", "NBC 2016 listed as withdrawn; SP 7:2026 named alongside", "Gazette notice (reading of the notice UNVERIFIED)",
     "https://egazette.gov.in/WriteReadData/2026/272177.pdf", "UNVERIFIED"),
]
TRACKS = {"PMAY-U": 4, "Technology": 3, "Tamil Nadu": 2, "Codes": 1}
OFFSET = {"Chennai PMAY-U status (Rajya Sabha)": 12, "NBC 2016 listed as withdrawn; SP 7:2026 named alongside": -30}
SHORT = {  # chart labels; the full wording is in the table
    "PMAY-Urban (Housing for All) launched": "PMAY-U launched",
    "Consolidated PMAY-U scheme guidelines (March 2016)": "Scheme guidelines",
    "National Building Code 2016 (SP 7:2016) released by BIS": "NBC 2016 released",
    "Eco-Niwas Samhita 2018, Part I (building envelope) launched": "ENS 2018 (voluntary)",
    "Global Housing Technology Challenge (GHTC-India) launched": "GHTC-India",
    "TN Combined Development and Building Rules 2019 notified": "TNCDBR 2019",
    "India Cooling Action Plan (ICAP)": "ICAP",
    "Foundation of six Light House Projects, incl. Chennai": "LHPs founded",
    "TNSCB renamed Tamil Nadu Urban Habitat Development Board (TNUHDB)": "TNSCB renamed TNUHDB",
    "Chennai Light House Project inaugurated": "Chennai LHP opened",
    "PMAY-U 2.0 approved by the Union Cabinet": "PMAY-U 2.0 approved",
    "PMAY-U 2.0 scheme guidelines": "2.0 guidelines",
    "Eco-Niwas Samhita 2024 (ENS 2024)": "ENS 2024",
    "Chennai PMAY-U status (Rajya Sabha)": "Chennai: 78,556 of 1,00,519 built",
    "NBC 2016 listed as withdrawn; SP 7:2026 named alongside": "NBC 2016 withdrawn?",
}


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    cp.set_theme(THEME)
    t = pd.DataFrame(EVENTS, columns=["date", "track", "event", "detail", "source", "status"])
    t["date"] = pd.to_datetime(t["date"])
    t.to_csv(TAB / "2A_timeline.csv", index=False, date_format="%Y-%m-%d")

    s = t[t["date"].dt.year >= 2015]
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    colours = {"PMAY-U": cp.S(2), "Technology": cp.S(1), "Tamil Nadu": cp.S(3), "Codes": cp.S(7)}
    offsets = {}
    for _, r in s.iterrows():
        y = TRACKS[r["track"]]
        k = offsets.get(r["track"], 0)
        offsets[r["track"]] = k + 1
        ax.plot(r["date"], y, "o", color=colours[r["track"]], ms=7, zorder=3)
        ax.annotate(f"{r['date']:%b %Y}\n{SHORT.get(r['event'], r['event'])}", (r["date"], y),
                    xytext=(0, OFFSET.get(r["event"], (12, -30, 34)[k % 3])), textcoords="offset points", ha="center", fontsize=6,
                    color=cp.T["ink"])
    for track, y in TRACKS.items():
        ax.axhline(y, color=cp.T["grid"], lw=0.8, zorder=1)
    ax.set_yticks(list(TRACKS.values()), list(TRACKS.keys()))
    ax.set_ylim(0.4, 4.7)
    ax.set_xlim(pd.Timestamp("2014-06-01"), pd.Timestamp("2026-12-31"))
    ax.grid(False)
    cp.title(ax, "PMAY-Urban, its technology track, Tamil Nadu delivery and the building codes, 2015-2026")
    source_line(fig, "Official sources per event in tables/2A_timeline.csv (PIB, pmay-urban.gov.in, BIS, TN Government); "
                     "ENS 2018 and ICAP dates from secondary sources; ENS 2024 month and the NBC 2016 withdrawal UNVERIFIED.")
    save(fig, "2A_01_timeline")
    print(t[["date", "track", "event", "status"]].to_string(index=False))


if __name__ == "__main__":
    main()
