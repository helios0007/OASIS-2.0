"""Social block of the heat exposure index (40 % of an OASIS 1.0-style index), for the flats of
a block. Factors, weights and the way they are scored follow the research report
(docs/research/reports/Chennai grid demand and social data.md, "Recommended social block"):

    factor                         weight  scored 0-1 between fixed anchors (1 = most vulnerable)
    elderly 60+ share              0.13    0 % -> 0, 25 % -> 1   (OASIS 1.0's cap)
    children under 5 share         0.07    0 % -> 0, 12 % -> 1   (chosen anchor)
    chronic illness share          0.08    0 % -> 0, 40 % -> 1   (adults with high blood pressure or sugar; chosen)
    livelihood precarity share     0.08    0 % -> 0, 80 % -> 1   (informal / outdoor work, income lost after resettlement)
    isolation and mobility         0.04    half: elderly living alone 0 % -> 0, 20 % -> 1;
                                           half: the flat's storey with no lift, ground 0 -> top 1 (from the model)

Fixed anchors (not min-max over the data), so one flat's score does not move when others are
added. The weights are a thesis proposal from OASIS 1.0's order and CEEW 2025's expert weights,
not a published set: report them as such and test equal weights and +-50 % changes.

Values live in data/social/<block>.json with a status for each ("Measured", "Reported",
"Survey", "Pending"). A factor without a value is left out and the others scaled up, as the
physical index does (oasis/exposure.py); the result says which were used.
"""
import json

import config

FACTORS = {
    "elderly_60_share": {"label": "Elderly (60+)", "weight": 0.13, "anchors": (0.0, 0.25)},
    "under5_share": {"label": "Children under 5", "weight": 0.07, "anchors": (0.0, 0.12)},
    "chronic_share": {"label": "Chronic illness", "weight": 0.08, "anchors": (0.0, 0.40)},
    "precarity_share": {"label": "Insecure work", "weight": 0.08, "anchors": (0.0, 0.80)},
    "isolation": {"label": "Living alone, stairs", "weight": 0.04, "anchors": None},
}
ALONE_ANCHORS = (0.0, 0.20)
SOCIAL_WEIGHT = sum(f["weight"] for f in FACTORS.values())      # 0.40
FOLDER = config.ROOT / "data" / "social"
MIN_WEIGHT_SHARE = 0.5          # chosen


def scaled(value, anchors):
    lo, hi = anchors
    return min(max((value - lo) / (hi - lo), 0.0), 1.0)


def load(block):
    path = FOLDER / f"{block}.json"
    return json.loads(path.read_text()) if path.exists() else {"values": {}, "sources": {}}


def flat_score(data, storey, storeys):
    """Social score of one flat, 0-1 (1 = most vulnerable), and the share of the 0.40 weight it rests on."""
    v = data.get("values", {})
    parts = {}
    for key, f in FACTORS.items():
        if key == "isolation":
            stairs = (storey - 1) / max(storeys - 1, 1)       # no lift in the block: higher is harder to leave
            alone = v.get("elderly_alone_share")
            parts[key] = stairs if alone is None else 0.5 * stairs + 0.5 * scaled(alone, ALONE_ANCHORS)
        elif v.get(key) is not None:
            parts[key] = scaled(v[key], f["anchors"])
    used = sum(FACTORS[k]["weight"] for k in parts)
    # Scaled up only when at least half the weight has data; otherwise one factor would stand for all five
    score = sum(FACTORS[k]["weight"] * s for k, s in parts.items()) / used if used >= MIN_WEIGHT_SHARE * SOCIAL_WEIGHT else None
    return {"score": None if score is None else round(score, 3), "factors": {k: round(s, 3) for k, s in parts.items()},
            "weight_used": round(used, 2), "weight_total": SOCIAL_WEIGHT}


def block_scores(block, flats):
    """flats: [{"unit", "storey", "storeys"}] -> scores per flat and which data were used."""
    data = load(block)
    out = [{"unit": f["unit"], "storey": f["storey"], **flat_score(data, f["storey"], f["storeys"])} for f in flats]
    status = {k: (data.get("sources", {}).get(k) or {"status": "Pending"}) for k in list(FACTORS) + ["elderly_alone_share"]}
    status["isolation"] = {"status": "Model", "note": "storey from the block model (no lift); living alone pending"}
    return {"flats": out, "factors": {k: {kk: vv for kk, vv in f.items()} for k, f in FACTORS.items()},
            "status": status, "values": data.get("values", {})}
