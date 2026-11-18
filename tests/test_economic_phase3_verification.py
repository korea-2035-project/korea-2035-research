"""Phase Three evidence verification: REC-weight formula (official sources) and the three ~0.75 GW offshore groups (project records)."""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts/economics"))
RAW = REPO / "data/economics/raw/phase3_verification"
VER = REPO / "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/verification"
W = pytest.importorskip("phase3_verify_rec_weight")

EQ_2026 = None


def _eqs_hwpx():
    z = zipfile.ZipFile(RAW / "annex2_MCEE_2026-233_20260918.hwpx")
    x = "".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if re.search(r"Contents/section\d+\.xml", n))
    return [" ".join(e.split()) for e in re.findall(r"<hp:script>(.*?)</hp:script>", x, flags=re.S) if "기본가중치" in e]


# ---------------------------------------------------------------- Task 1
def test_annex2_offshore_equations_present_in_2026_version():
    eqs = _eqs_hwpx()
    assert len(eqs) == 6
    assert any("(기본가중치+1.2)} over {총연계거리}" in e for e in eqs)
    assert any("over {(수심-15)}" in e for e in eqs)


def test_weight_formula_matches_official_equations_by_hand():
    # 30 km / 30 m evaluated directly from the Annex 2 expressions with basic weight 2.5
    d = (5 * 2.5 + 5 * 2.9 + 5 * 3.3 + (30 - 15) * 3.7) / 30
    z = (5 * 2.5 + 5 * 2.9 + (30 - 25) * 3.3) / (30 - 15)
    assert W.offshore_weight(30, 30) == pytest.approx(d + z - 2.5, abs=1e-3)
    assert W.offshore_weight(5, 20) == 2.5                  # basic weight is the minimum for non-coastal offshore
    assert W.offshore_weight(1e7, 1e7) == pytest.approx(4.9, abs=2e-3)   # asymptote 3.7 + 3.7 - 2.5


def test_faq_settlement_example_reproduced():
    f = W.contract_price(150000, 2.5, 0, 80000)
    assert f == 255000
    for smp in (100000, 110000):
        assert W.monthly_settlement(f, smp, 2.5, 10)[2] == pytest.approx(2550000)


def test_2026h1_ceiling_price_at_base_weight():
    assert W.contract_price(171229, 2.5) == pytest.approx(298547.5)


def test_rec_payment_floored_when_smp_exceeds_fixed():
    assert W.monthly_settlement(298547.5, 320000, 2.5, 1)[1] == 0


# ---------------------------------------------------------------- Task 2
def _groups():
    p = VER / "offshore_075gw_projects.csv"
    if not p.exists():
        pytest.skip("run scripts/economics/phase3_verify_075gw.py")
    return pd.read_csv(p)


def test_three_075gw_groups_rebuilt_from_project_records():
    g = _groups()
    tot = g.groupby(g.group.str[:2]).capacity_in_group_mw.sum()
    assert tot["G1"] == pytest.approx(749.1)
    assert tot["G2"] == pytest.approx(752.0)
    assert tot["G3"] == pytest.approx(750.0)
    assert not g.project_key.duplicated().any()             # no project in more than one group


def test_c1_projects_have_dated_construction_evidence():
    g = _groups()
    c1 = g[g.group.str.startswith("G1")]
    assert set(c1.project_name.str[:9]) == {"Sinan Wui", "Yeonggwan"}
    assert c1.construction_evidence.str.contains("construction_start").all()
    assert c1.construction_evidence.str.contains("primary_official").all()


def test_g2_has_no_construction_or_financial_close_evidence():
    g = _groups()
    g2 = g[g.group.str.startswith("G2")]
    assert (g2.construction_evidence == "none documented").all()
    assert not g2.financing_evidence.str.contains("financing_arranged|financing_commitment").any()


def test_nakwol_net_of_2025_operating_unit():
    g = _groups()
    n = g[g.project_name.str.startswith("Yeonggwang Nakwol")].iloc[0]
    assert n.register_capacity_mw - n.capacity_in_group_mw == pytest.approx(5.7)
    R = pd.read_csv(VER.parent / "offshore_reconciliation.csv").set_index("item")
    assert R.loc["verification: construction documented, NET of capacity operating by end-2025", "capacity_gw"] == pytest.approx(0.7491)
    assert R.loc["verification: milestone-supported new pipeline NET of capacity operating by end-2025", "capacity_gw"] == pytest.approx(5.0011)
