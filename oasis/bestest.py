"""ASHRAE Standard 140 (BESTEST) free-float cases 600FF, 900FF, 650FF and 950FF, built the OASIS way.

The standard's check for a free-running building: an 8 x 6 x 2.7 m box in Denver with two 3 x 2 m
south windows, no heating or cooling, 200 W of internal gains and 0.5 air changes an hour. Case
600FF is lightweight (timber frame), 900FF heavyweight (concrete block, concrete floor); 650FF and
950FF add night ventilation (1,703.16 m3/h from 18:00 to 07:00, no fan heat), the check of OASIS's
night-ventilation intervention. The
outputs are the year's highest, lowest and mean zone air temperature, compared with the range of
the six programs in Standard 140-2020 Informative Annex B8 (BSIMAC, CSE, DeST, EnergyPlus, ESP-r,
TRNSYS; data/reference/bestest/RESULTS5-2A.xlsx, Table B8-5).

The model is written with OASIS's own pieces (oasis/build_idf.py add_settings and constructions
outside to inside, build_layout's vertex order, EnergyPlus 26.2 through oasis/simulate.run), so the
check covers the way OASIS writes and runs models, not only EnergyPlus.

Two settings variants:
  oasis  OASIS's own settings as used for the flats: terrain City, solar distribution FullExterior
  spec   the standard's: terrain Country, FullInteriorAndExterior (the beam lands on the floor)

Inputs from NREL's BESTEST-GSR (BSD licence; shared_resources/*.osm, the same values as the
standard's Section 5.2.1): materials, R-25 floor insulation as a no-mass layer, floor exposed to
outdoor air with no sun or wind, glass type 1 (3.048 mm, solar T 0.834 / R 0.075, conductivity 1.0)
with a 12 mm air gap, ground reflectance 0.2. Weather: 725650TYCST.epw (Denver TMY3, Standard 140).
"""
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
from eppy.modeleditor import IDF

import config
from oasis import build_idf as b
from oasis.build_layout import set_vertices, wall_vertices
from oasis.simulate import run

REF = config.ROOT / "data" / "reference" / "bestest"
EPW = REF / "725650TYCST.epw"
OUT = config.OUT / "crosscheck" / "bestest"
L, W, H = 8.0, 6.0, 2.7                   # m: east-west, north-south, height
WINDOWS = [(0.5, 3.5), (4.5, 7.5)]         # m along the south wall, sill 0.2 m, head 2.2 m
SILL, HEAD = 0.2, 2.2

# name: thickness m, conductivity W/m.K, density kg/m3, specific heat J/kg.K (absorptance 0.6, emissivity 0.9)
MATS = {
    "wood_siding": (0.009, 0.14, 530, 900), "fiberglass_1": (0.066, 0.04, 12, 840), "plasterboard_1": (0.012, 0.16, 950, 840),
    "roof_deck": (0.019, 0.14, 530, 900), "fiberglass_2": (0.1118, 0.04, 12, 840), "plasterboard_2": (0.010, 0.16, 950, 840),
    "timber_floor": (0.025, 0.14, 650, 1200),
    "foam": (0.0615, 0.04, 10, 1400), "concrete_block": (0.100, 0.51, 1400, 1000), "concrete_slab": (0.080, 1.13, 1400, 1000),
}
CASES = {   # outside to inside
    "600FF": {"wall": ["wood_siding", "fiberglass_1", "plasterboard_1"], "floor": ["r25_600", "timber_floor"], "r_floor": 25.075},
    "900FF": {"wall": ["wood_siding", "foam", "concrete_block"], "floor": ["r25_900", "concrete_slab"], "r_floor": 25.175},
}
CASES["650FF"] = {**CASES["600FF"], "night_vent": True}
CASES["950FF"] = {**CASES["900FF"], "night_vent": True}
VENT_M3S = 1703.16 / 3600                 # Standard 140 Section 5.2.2.1.1 (case 650): vent fan 18:00-07:00
ROOF = ["roof_deck", "fiberglass_2", "plasterboard_2"]

# Standard 140-2020 Table B8-5, the six programs: (lowest, highest) of each output
REFERENCE = {
    "600FF": {"max": (62.37, 68.36), "min": (-13.84, -9.90), "mean": (24.26, 26.10)},
    "900FF": {"max": (43.25, 46.00), "min": (0.60, 2.16), "mean": (24.46, 25.69)},
    # 650FF / 950FF: the lowest and highest of BSIMAC, CSE, DeST, EnergyPlus, ESP-r, TRNSYS (same workbook, Tables 2)
    "650FF": {"max": (61.13, 66.85), "min": (-17.76, -16.70), "mean": (17.60, 18.93)},
    "950FF": {"max": (36.13, 37.10), "min": (-13.36, -12.50), "mean": (14.35, 15.00)},
}


def build(case, mode, out_path):
    idf = IDF(StringIO("Version,26.2;"))
    b.add_settings(idf, {"name": f"BESTEST {case}", "orientation_deg": 0.0,
                         "run_start": (1, 1), "run_end": (12, 31), "score_from": None})
    bld = idf.idfobjects["BUILDING"][0]
    if mode == "spec":
        bld.Terrain, bld.Solar_Distribution = "Country", "FullInteriorAndExterior"
    bld.Minimum_Number_of_Warmup_Days = 6
    idf.newidfobject("SITE:GROUNDREFLECTANCE", **{f"{m}_Ground_Reflectance": 0.2 for m in
                     ("January", "February", "March", "April", "May", "June", "July", "August",
                      "September", "October", "November", "December")})
    for name, (t, k, rho, c) in MATS.items():
        idf.newidfobject("MATERIAL", Name=name, Roughness="Rough", Thickness=t, Conductivity=k, Density=rho,
                         Specific_Heat=c, Thermal_Absorptance=0.9, Solar_Absorptance=0.6, Visible_Absorptance=0.6)
    spec = CASES[case]
    idf.newidfobject("MATERIAL:NOMASS", Name=spec["floor"][0], Roughness="Rough", Thermal_Resistance=spec["r_floor"],
                     Thermal_Absorptance=0.9, Solar_Absorptance=0.6, Visible_Absorptance=0.6)
    idf.newidfobject("WINDOWMATERIAL:GLAZING", Name="glass_1", Optical_Data_Type="SpectralAverage", Thickness=0.003048,
                     Solar_Transmittance_at_Normal_Incidence=0.834, Front_Side_Solar_Reflectance_at_Normal_Incidence=0.075,
                     Back_Side_Solar_Reflectance_at_Normal_Incidence=0.075, Visible_Transmittance_at_Normal_Incidence=0.91325,
                     Front_Side_Visible_Reflectance_at_Normal_Incidence=0.082, Back_Side_Visible_Reflectance_at_Normal_Incidence=0.082,
                     Infrared_Transmittance_at_Normal_Incidence=0.0, Front_Side_Infrared_Hemispherical_Emissivity=0.84,
                     Back_Side_Infrared_Hemispherical_Emissivity=0.84, Conductivity=1.0)
    idf.newidfobject("WINDOWMATERIAL:GAS", Name="air_12", Gas_Type="Air", Thickness=0.012)
    b.add_construction(idf, "wall", spec["wall"])
    b.add_construction(idf, "roof", ROOF)
    b.add_construction(idf, "floor", spec["floor"])
    b.add_construction(idf, "window", ["glass_1", "air_12", "glass_1"])

    idf.newidfobject("ZONE", Name="ZONE")
    def surface(name, kind, cons, verts, outside="Outdoors", sun="SunExposed", wind="WindExposed"):
        s = idf.newidfobject("BUILDINGSURFACE:DETAILED", Name=name, Surface_Type=kind, Construction_Name=cons,
                             Zone_Name="ZONE", Outside_Boundary_Condition=outside, Sun_Exposure=sun,
                             Wind_Exposure=wind, Number_of_Vertices=4)
        set_vertices(s, verts)
    surface("south", "Wall", "wall", wall_vertices("south", 0.0, 0.0, L, 0.0, H))
    surface("north", "Wall", "wall", wall_vertices("north", W, 0.0, L, 0.0, H))
    surface("west", "Wall", "wall", wall_vertices("west", 0.0, 0.0, W, 0.0, H))
    surface("east", "Wall", "wall", wall_vertices("east", L, 0.0, W, 0.0, H))
    surface("roof", "Roof", "roof", [(0, 0, H), (L, 0, H), (L, W, H), (0, W, H)])
    surface("floor", "Floor", "floor", [(0, W, 0), (L, W, 0), (L, 0, 0), (0, 0, 0)], sun="NoSun", wind="NoWind")
    for i, (a0, a1) in enumerate(WINDOWS):
        f = idf.newidfobject("FENESTRATIONSURFACE:DETAILED", Name=f"window_{i}", Surface_Type="Window",
                             Construction_Name="window", Building_Surface_Name="south", Number_of_Vertices=4)
        set_vertices(f, wall_vertices("south", 0.0, a0, a1, SILL, HEAD))

    idf.newidfobject("SCHEDULE:CONSTANT", Name="always_on", Schedule_Type_Limits_Name="any_number", Hourly_Value=1.0)
    idf.newidfobject("ZONEINFILTRATION:DESIGNFLOWRATE", Name="infiltration", Zone_or_ZoneList_or_Space_or_SpaceList_Name="ZONE",
                     Schedule_Name="always_on", Design_Flow_Rate_Calculation_Method="AirChanges/Hour", Air_Changes_per_Hour=0.5,
                     Constant_Term_Coefficient=1.0, Temperature_Term_Coefficient=0.0, Velocity_Term_Coefficient=0.0,
                     Velocity_Squared_Term_Coefficient=0.0)
    idf.newidfobject("OTHEREQUIPMENT", Name="gains", Zone_or_ZoneList_or_Space_or_SpaceList_Name="ZONE", Schedule_Name="always_on",
                     Design_Level_Calculation_Method="EquipmentLevel", Design_Level=200.0, Fraction_Latent=0.0,
                     Fraction_Radiant=0.6, Fraction_Lost=0.0)
    if spec.get("night_vent"):
        idf.newidfobject("SCHEDULE:COMPACT", Name="night_vent", Schedule_Type_Limits_Name="any_number",
                         Field_1="Through: 12/31", Field_2="For: AllDays", Field_3="Until: 07:00", Field_4=1,
                         Field_5="Until: 18:00", Field_6=0, Field_7="Until: 24:00", Field_8=1)
        idf.newidfobject("ZONEVENTILATION:DESIGNFLOWRATE", Name="night_vent", Zone_or_ZoneList_or_Space_or_SpaceList_Name="ZONE",
                         Schedule_Name="night_vent", Design_Flow_Rate_Calculation_Method="Flow/Zone", Design_Flow_Rate=VENT_M3S,
                         Ventilation_Type="Natural", Constant_Term_Coefficient=1.0, Temperature_Term_Coefficient=0.0,
                         Velocity_Term_Coefficient=0.0, Velocity_Squared_Term_Coefficient=0.0,
                         Minimum_Indoor_Temperature=-100, Maximum_Indoor_Temperature=100, Delta_Temperature=-100,
                         Minimum_Outdoor_Temperature=-100, Maximum_Outdoor_Temperature=100, Maximum_Wind_Speed=40)
    idf.newidfobject("OUTPUT:VARIABLE", Key_Value="ZONE", Variable_Name="Zone Mean Air Temperature", Reporting_Frequency="Hourly")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    idf.saveas(str(out_path))
    return out_path


def check():
    """Both cases, both settings: highest, lowest, mean zone air temperature vs the reference range."""
    rows = []
    jobs = [(c, m) for c in CASES for m in ("oasis", "spec")]
    idfs = [build(c, m, OUT / f"{c}_{m}.idf") for c, m in jobs]          # written one by one (eppy)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        csvs = list(pool.map(lambda j: run(j[1], OUT / j[0], EPW), zip([f"{c}_{m}" for c, m in jobs], idfs)))
    for (case, mode), csv in zip(jobs, csvs):
        df = pd.read_csv(csv)
        df.columns = [c.strip() for c in df.columns]
        t = df[[c for c in df.columns if "Zone Mean Air Temperature" in c][0]].to_numpy()[-8760:]
        for out, v in (("max", t.max()), ("min", t.min()), ("mean", t.mean())):
            lo, hi = REFERENCE[case][out]
            rows.append({"case": case, "settings": mode, "output": out, "oasis_c": round(float(v), 2),
                         "ref_low_c": lo, "ref_high_c": hi, "inside": bool(lo <= v <= hi),
                         "outside_by_c": round(float(max(lo - v, v - hi, 0.0)), 2)})
    return rows
