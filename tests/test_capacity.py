import numpy as np
import pandas as pd
import pytest

from korea2035.processing import capacity, generation
from korea2035.validation.integrity import mw_to_gw, gwh_to_twh, safe_pct


def _series(vals, years=None):
    years = years or list(range(2000, 2000 + len(vals)))
    return pd.DataFrame({"year": years, "source_id": "s", "original_technology": "T",
                         "installed_capacity_mw": vals})


def test_unit_conversions():
    assert mw_to_gw(1500.0) == 1.5
    assert gwh_to_twh(2500.0) == 2.5


def test_net_additions_and_growth():
    df = capacity.add_changes(_series([100.0, 150.0, 120.0]), ["source_id", "original_technology"])
    assert np.isnan(df["annual_net_additions_mw"].iloc[0])           # no prior year -> NA
    assert df["annual_net_additions_mw"].iloc[1] == 50.0
    assert df["annual_net_additions_gw"].iloc[1] == pytest.approx(0.05)
    assert df["annual_growth_pct"].iloc[1] == pytest.approx(50.0)
    assert df["annual_net_additions_mw"].iloc[2] == -30.0             # negative kept, not zeroed
    assert df["review_flag"].iloc[2] == "negative_net_change_review"


def test_zero_denominator_and_gap():
    df = capacity.add_changes(_series([0.0, 10.0, np.nan, 30.0]), ["source_id", "original_technology"])
    assert df["annual_net_additions_mw"].iloc[1] == 10.0
    assert np.isnan(df["annual_growth_pct"].iloc[1])                 # P(t-1)=0 -> growth undefined
    assert df["review_flag"].iloc[1] == "growth_undefined_zero_base"
    assert np.isnan(df["annual_net_additions_mw"].iloc[3])           # prior year missing -> NA
    assert safe_pct(5, 0) != safe_pct(5, 0)                          # NaN
    assert np.isnan(safe_pct(5, None))


def test_non_consecutive_years_not_differenced():
    df = capacity.add_changes(_series([10.0, 20.0], [2000, 2002]), ["source_id", "original_technology"])
    assert df["annual_net_additions_mw"].isna().all()


def test_ember_interim_capacity_and_missing_prior_year(ember_project):
    gen = generation.run(ember_project)
    cap = capacity.run(ember_project, gen)
    assert cap["interim"] and cap["primary_source_id"] == "ember_yearly_electricity"
    b = cap["baseline"].set_index("year")
    assert np.isnan(b.loc[2000, "solar_net_additions_gw"])           # 1999 capacity missing
    assert b.loc[2001, "solar_net_additions_gw"] == pytest.approx(2.0)
    assert b.loc[2001, "wind_net_additions_gw"] == pytest.approx(-0.5)
    assert b.loc[2000, "total_renewable_capacity_gw"] == pytest.approx(7.0)  # 1+2+4+0; nuclear excluded


def test_irena_import_overrides_interim(ember_project):
    from conftest import FIX
    from korea2035.download import irena
    irena.import_export(ember_project, FIX / "irena_export_SYNTHETIC.csv", table_id="SYNTH")
    gen = generation.run(ember_project)
    cap = capacity.run(ember_project, gen)
    assert not cap["interim"] and cap["primary_source_id"].startswith("irena")
    b = cap["baseline"].set_index("year")
    assert b.loc[2000, "solar_capacity_gw"] == pytest.approx(0.15)
    assert b.loc[2000, "solar_net_additions_gw"] == pytest.approx(0.05)   # verified 1999 used
    assert np.isnan(b.loc[2001, "solar_capacity_gw"])                     # '..' -> NA
    assert b.loc[2000, "total_renewable_capacity_gw"] == pytest.approx(0.19)  # pumped storage excluded
    assert b.loc[2000, "wind_net_additions_gw"] == pytest.approx(-0.01)


def test_partial_components_give_na_total(ember_project):
    from conftest import FIX
    from korea2035.download import irena
    irena.import_export(ember_project, FIX / "irena_export_SYNTHETIC.csv", table_id="SYNTH")
    cap = capacity.run(ember_project, generation.run(ember_project))
    b = cap["baseline"].set_index("year")
    assert np.isnan(b.loc[2001, "total_renewable_capacity_gw"])  # solar missing -> no partial total
    assert b.loc[2001, "wind_capacity_gw"] == pytest.approx(0.06)
