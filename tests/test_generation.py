import pandas as pd
import pytest

from korea2035.download import ember
from korea2035.processing import generation
from conftest import FIX


def test_schema_detection_wide_and_legacy(project):
    exp = project["sources"]["ember"]["expected_columns"]
    wide = list(pd.read_csv(FIX / "ember_wide_SYNTHETIC.csv", nrows=0).columns)
    legacy = list(pd.read_csv(FIX / "ember_long_legacy_SYNTHETIC.csv", nrows=0).columns)
    assert ember.detect_schema(wide, exp) == ember.WIDE
    assert ember.detect_schema(legacy, exp) == ember.LONG_LEGACY
    with pytest.raises(ember.EmberSchemaError):
        ember.detect_schema(["Area", "Year", "Value"], exp)


def test_legacy_conversion(project):
    df = pd.read_csv(FIX / "ember_long_legacy_SYNTHETIC.csv")
    w = generation.legacy_to_wide(df, "KOR")
    solar = w[w["Electricity source"] == "Solar"].iloc[0]
    assert solar["Generation (TWh)"] == 2.0 and solar["Share of generation (%)"] == 2.0
    assert solar["Capacity (GW)"] == 1.0


def test_country_and_year_filtering(ember_project):
    res = generation.build_generation(ember_project)
    assert set(res["long"]["country_iso3"]) == {"KOR"}
    assert res["long"]["year"].between(2000, 2025).all()
    assert set(res["pre2000"]["year"]) == {1999}
    assert 999.0 not in res["long"]["generation_twh"].values  # other country excluded


def test_renewable_share_no_double_counting_no_nuclear(ember_project):
    res = generation.build_generation(ember_project)
    tot = generation.national_totals(ember_project, res["all_years"]).set_index("year")
    # 2000: solar 2 + wind 2 + hydro 8 + bio 0 = 12 (aggregate 'Renewables' NOT added again)
    assert tot.loc[2000, "renewable_generation_twh"] == pytest.approx(12.0)
    assert tot.loc[2000, "renewable_share_pct"] == pytest.approx(12.0)
    assert tot.loc[2001, "renewable_share_pct"] == pytest.approx(10.0)
    assert "Nuclear" not in tot.loc[2000, "renewable_components_used"]
    assert bool(tot.loc[2000, "renewables_reconcile"]) and bool(tot.loc[2000, "components_reconcile"])
    nuc = res["long"][res["long"]["electricity_source"] == "nuclear"]
    assert not nuc["is_renewable"].any()


def test_original_labels_preserved(ember_project):
    res = generation.build_generation(ember_project)
    assert {"Solar", "Total generation", "Renewables"} <= set(res["long"]["original_source_name"])
    agg = res["long"][res["long"]["original_source_name"] == "Renewables"]
    assert (agg["record_type"] == "aggregate").all() and not agg["is_renewable"].any()


def test_classification_rules(project):
    assert generation.classify_ember(project, "Nuclear") == ("component", "nuclear", False)
    assert generation.classify_ember(project, "Wind")[1] == "wind_unspecified"
    assert generation.classify_ember(project, "Total Generation")[0] == "aggregate"
    assert generation.classify_ember(project, "Demand")[0] == "non_generation"
    assert generation.classify_ember(project, "Mystery fuel") == ("component", "unclassified", False)


def test_missing_years_stay_na(ember_project):
    from korea2035.processing import baseline, capacity
    gen = generation.run(ember_project)
    cap = capacity.run(ember_project, gen)
    base = baseline.build_baseline(ember_project, gen, cap)
    assert len(base) == 26 and list(base["year"]) == list(range(2000, 2026))
    assert base.loc[base["year"] == 2010, "renewable_share_pct"].isna().all()  # never interpolated
    assert base["other_renewables_generation_twh"].isna().all()               # absent row -> NA, not 0
    # Δpp for 2000 uses 1999 from same series: 12 - 10 = 2
    assert base.loc[0, "renewable_share_change_pp"] == pytest.approx(2.0)
