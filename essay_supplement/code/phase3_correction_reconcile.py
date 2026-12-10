#!/usr/bin/env python
"""Correction 2026-11: reconcile the corrected Phase Three model against (1) the archived pre-correction outputs,
(2) the independent audit (audit/economic_feasibility_2026-11, currency path B), (3) Phase One investment outputs and
(4) the Phase Two pipeline; run regression checks; write deliverables A-C to phase3_revenue_lcoe_delivery/correction_2026-11/.

    conda activate korea2035
    python scripts/economics/phase3_run_all.py && python scripts/economics/phase3_correction_reconcile.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts/economics"))
import phase3_lcoe as A  # noqa: E402

P3 = A.OUT
ARCH = P3 / "archive/pre_correction_d8b816b"
AUD = REPO / "audit/economic_feasibility_2026-11/outputs"
OUT = P3 / "correction_2026-11"
P1 = REPO / "results/section3_5_economic_feasibility/phase1_investment"
TECH = {"Solar PV": "solar", "Onshore wind": "onshore", "Offshore wind": "offshore"}
CASE = {"Solar PV": "SOL-AWARD-W1.0", "Onshore wind": "ONS-CEIL-UB", "Offshore wind": "OFF-CEIL-UB"}
SETS = ("IRENA", "LBNL-Korea", "Korean-median")
RATES = {"5% real": 0.05, "8% real": 0.08, "11% real": 0.11}
BASE_REF = "d8b816b"
ALLOWED = ("results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/", "data/economics/phase3/",
           "scripts/economics/phase3_", "tests/test_economic_phase3_currency_correction.py")
ESSAY_INTEGRATION = "results/section3_5_economic_feasibility/phase3_revenue_lcoe_delivery/essay_integration/"


def core(df):
    return df[(df.cf_case == "central") & (df.life_case == "asset life 30 yr")]


def currency_trace() -> pd.DataFrame:
    I = A.inputs()
    c = A.lbnl_conversion(I)
    rows = [("LBNL exchange rate", c["lbnl_fx_krw_per_usd"], "KRW per USD (2019-23 avg)", "Moon et al. (2025) sec. 3.4.10", "input (unmodified)"),
            ("LBNL price year", c["price_year"], "year", "Moon et al. (2025) sec. 3.4.3", "input (unmodified)"),
            ("Korea CPI 2023 (2015=100)", c["kr_cpi_price_year"], "index", "data/economics/raw/oecd_cpi_kor_annual.csv", "observation"),
            ("Korea CPI 2025 (2015=100)", c["kr_cpi_2025"], "index", "data/economics/raw/oecd_cpi_kor_annual.csv", "observation"),
            ("Korea CPI factor 2023->2025", c["kr_cpi_factor"], "ratio", "CPI2025 / CPI2023", "derived"),
            ("2025 KRW per LBNL 2023 USD", c["krw2025_per_lbnl_usd"], "KRW", "1,218.36 x CPI factor", "derived"),
            ("OECD 2025 average exchange rate", c["fx_2025"], "KRW per USD", "data/economics/raw/oecd_table4_kor_exchange_rates.csv (Phase One)", "input (unmodified)"),
            ("Conversion factor applied (2025 USD per LBNL 2023 USD)", c["factor_usd2025_per_lbnl_usd"], "ratio", "2025 KRW / 2025 FX", "derived; applied once"),
            ("Superseded factor (US CPI-U 2023->2025)", A.usd2023_to_2025(), "ratio", "FRED CPIAUCNS", "NOT applied (pre-correction method)")]
    T = pd.DataFrame(rows, columns=["step", "value", "unit", "source_or_formula", "status"])
    for p, unit in (("capex_LBNL_Korea_OCC", "USD/kW"), ("fom_LBNL_Korea", "USD/kW-yr")):
        for t in ("solar", "onshore", "offshore"):
            v = A.val(I, p, t)
            T.loc[len(T)] = (f"{p} {t}: source value (2023 USD)", v, unit, "Moon et al. (2025)", "input (unmodified)")
            T.loc[len(T)] = (f"{p} {t}: 2023 KRW", v * c["lbnl_fx_krw_per_usd"], unit.replace("USD", "KRW"), "x 1,218.36", "derived")
            T.loc[len(T)] = (f"{p} {t}: 2025 KRW", v * c["krw2025_per_lbnl_usd"], unit.replace("USD", "KRW"), "x Korea CPI factor", "derived")
            T.loc[len(T)] = (f"{p} {t}: 2025 USD (corrected)", v * c["factor_usd2025_per_lbnl_usd"], unit, "/ 2025 FX", "derived; used in model")
            T.loc[len(T)] = (f"{p} {t}: 2025 USD (pre-correction)", v * A.usd2023_to_2025(), unit, "x US CPI (superseded)", "archived value")
    return T


def reconciliation() -> pd.DataFrame:
    rows = []
    def add(metric, unit, orig, audit, corr, affected_by):
        d = corr - orig if np.isfinite(orig) else np.nan
        da = corr - audit if np.isfinite(audit) else np.nan
        status = ("matches audit" if np.isfinite(da) and abs(da) < 1e-6 else "DIFFERS FROM AUDIT" if np.isfinite(da) else "no audit benchmark")
        rows.append(dict(metric=metric, unit=unit, original=orig, audit_benchmark=audit, corrected_model=corr, difference_vs_original=d,
                         difference_vs_audit=da, changed=bool(np.isfinite(d) and abs(d) > 1e-9), affected_by=affected_by, status=status))
    lo, lc = core(pd.read_csv(ARCH / "lcoe_results.csv")), core(pd.read_csv(P3 / "lcoe_results.csv"))
    la = pd.read_csv(AUD / "a1_lcoe.csv").query("currency_path == 'B'")
    co, cc = pd.read_csv(ARCH / "revenue_coverage.csv"), pd.read_csv(P3 / "revenue_coverage.csv")
    ca = pd.read_csv(AUD / "a1_revenue_coverage.csv").query("currency_path == 'B'")
    bo, bc = pd.read_csv(ARCH / "breakeven_rate.csv"), pd.read_csv(P3 / "breakeven_rate.csv")
    for tech, t in TECH.items():
        for cs in SETS:
            if cs == "Korean-median" and t != "offshore":
                continue
            why = "LBNL OCC and FOM (currency correction)" if cs == "LBNL-Korea" else "LBNL FOM only (currency correction); CAPEX unchanged"
            for rl, r in RATES.items():
                g = lambda d: float(d[(d.technology == tech) & (d.cost_set_short == cs) & (d.rate_label == rl)].lcoe_usd_per_mwh_2025.iloc[0])
                a = float(la[(la.technology == t) & (la.cost_set == cs) & (la.rate.round(4) == r)].lcoe_usd_mwh.iloc[0])
                add(f"LCOE {tech} [{cs}] {rl}", "USD/MWh", g(lo), a, g(lc), why)
                h = lambda d: d[(d.technology == tech) & (d.cost_set_short == cs) & (d.revenue_case == CASE[tech]) & (d.rate_label == rl)].iloc[0]
                aa = ca[(ca.technology == t) & (ca.cost_set == cs) & (ca.rate.round(4) == r)].iloc[0]
                add(f"Coverage {tech} [{cs}] {rl}", "ratio", h(co).revenue_coverage_ratio, aa.coverage, h(cc).revenue_coverage_ratio, why)
                if cs == "IRENA":
                    add(f"Levelised real revenue {tech} {rl}", "KRW/MWh", h(co).levelised_real_revenue_krw_per_mwh_2025, aa.levelised_revenue_krw,
                        h(cc).levelised_real_revenue_krw_per_mwh_2025, "none (revenue side unchanged)")
            b = lambda d: float(d[(d.technology == tech) & (d.cost_set_short == cs) & (d.revenue_case == CASE[tech])
                                  & d.post_contract_merchant.str.startswith("central")].breakeven_real_rate.iloc[0])
            ab = float(ca[(ca.technology == t) & (ca.cost_set == cs)].breakeven_real_rate.iloc[0])
            add(f"Break-even real rate (stylised real pre-tax unlevered project IRR) {tech} [{cs}]", "fraction", b(bo), ab, b(bc), why)
    # investment (Phase One; must be unchanged and independent of LBNL)
    inv = pd.read_csv(P1 / "incremental_investment.csv")
    gi = lambda cs, col: float(inv[(inv.cost_scenario == cs) & (inv.technology == "Total")][col].iloc[0])
    for lab, cs, col, ref in (("Investment, govt-plan pathway (IRENA)", "IRENA2025_central", "gov_plan_capex_usd_bn", 88.3),
                              ("Investment, accelerated pathway (IRENA)", "IRENA2025_central", "accelerated_capex_usd_bn", 115.0),
                              ("Additional investment (IRENA)", "IRENA2025_central", "additional_capex_usd_bn", 26.7),
                              ("Additional investment (Korean offshore cost)", "IRENA2025_with_Korean_offshore_median_2025USD", "additional_capex_usd_bn", 35.2)):
        v = gi(cs, col)
        add(lab, "USD bn", v, ref, v, "none (Phase One; no LBNL input)")
    # offshore register
    s = pd.read_csv(P3 / "offshore_financing_status_2026-11-19.csv").set_index("category").capacity_mw
    o = pd.read_csv(ARCH / "offshore_financing_split.csv")
    om = o[o.set.str.startswith("milestone")]
    og = lambda k: 1000 * float(om[om.financing_class.str.startswith(k)].capacity_gw.iloc[0])
    milestones = s["2 construction confirmed"] + s["3 construction start announced (not yet confirmed)"] + s["4 auction award"]
    add("Offshore requirement 2026-2035", "MW", 22644.631153, 22644.6, s["accelerated offshore additions 2026-2035"], "none")
    add("Construction or award milestones (net)", "MW", 5001.1, 5001.1, milestones, "none (stage split refined)")
    add("Construction confirmed (net)", "MW", 749.1, 749.1, s["2 construction confirmed"], "none")
    add("Financing commitment documented (F1)", "MW", og("F1"), 390.0, s["F1 financing commitment documented"], "date updated (9 Apr 2026); total unchanged")
    add("Preparatory financing only (F2a)", "MW", og("F2a"), 1360.0, s["F2a preparatory financing only"], "status update 2026-11-19: Anma (arrangers named) + Gochang (support framework)")
    add("Financing not publicly verified (F2b)", "MW", og("F2b"), 3251.1, s["F2b financing not publicly verified"], "status update 2026-11-19")
    R = pd.DataFrame(rows)
    R.loc[R.metric.str.startswith(("Investment", "Additional")), "status"] = np.where(
        (R.loc[R.metric.str.startswith(("Investment", "Additional")), "corrected_model"].round(1) == R.loc[R.metric.str.startswith(("Investment", "Additional")), "audit_benchmark"]),
        "unchanged; matches reported figure", "MISMATCH")
    reg = R.metric.str.contains("MW|requirement|milestones|Financing|financing", regex=True) & R.unit.eq("MW")
    R.loc[reg, "status"] = np.where((R.loc[reg, "corrected_model"] - R.loc[reg, "audit_benchmark"]).abs() < 0.05, "matches audit", "DIFFERS FROM AUDIT")
    return R


def corrected_results() -> pd.DataFrame:
    L, C = core(pd.read_csv(P3 / "lcoe_results.csv")), pd.read_csv(P3 / "revenue_coverage.csv")
    B, PB = pd.read_csv(P3 / "breakeven_rate.csv"), pd.read_csv(P3 / "payback_periods.csv")
    S = pd.read_csv(P3 / "revenue_coverage_sensitivity.csv")
    rc = pd.read_csv(P3 / "contract_revenue_cases.csv").set_index("case_id")
    rows = []
    for tech in TECH:
        for cs in SETS:
            l = L[(L.technology == tech) & (L.cost_set_short == cs)]
            if l.empty:
                continue
            case = CASE[tech]
            c = C[(C.technology == tech) & (C.cost_set_short == cs) & (C.revenue_case == case)]
            pb = PB[(PB.technology == tech) & (PB.cost_set_short == cs) & (PB.revenue_case == case)].iloc[0]
            row = {"technology": tech, "cost_basis": l.cost_set.iloc[0], "capex_usd_per_kw_2025": l.capex_usd_per_kw_2025.iloc[0],
                   "fom_usd_per_kw_yr_2025": l.fom_usd_per_kw_yr_2025.iloc[0], "revenue_case": case, "revenue_evidence": rc.loc[case, "evidence_class"],
                   "contract_price_nominal_krw_per_mwh": rc.loc[case, "contract_price_nominal_krw_per_mwh"]}
            for rl in RATES:
                row[f"lcoe_usd_mwh_{rl[:-5]}"] = float(l[l.rate_label == rl].lcoe_usd_per_mwh_2025.iloc[0])
            for rl in RATES:
                x = c[c.rate_label == rl].iloc[0]
                row[f"levelised_revenue_usd_mwh_{rl[:-5]}"] = x.levelised_real_revenue_krw_per_mwh_2025 / A.FX_2025
                row[f"coverage_{rl[:-5]}"] = x.revenue_coverage_ratio
            row["breakeven_real_rate_project_irr"] = float(B[(B.technology == tech) & (B.cost_set_short == cs) & (B.revenue_case == case)
                                                            & B.post_contract_merchant.str.startswith("central")].breakeven_real_rate.iloc[0])
            row["project_irr_solved_from_cashflow"] = pb.project_irr_real_pretax_unlevered
            row["simple_payback_years_after_cod"] = pb.simple_payback_years_after_cod
            for r in (5, 8, 11):
                row[f"discounted_payback_years_{r}pct"] = pb[f"discounted_payback_years_{r}pct_real"]
            for sl in sorted(S.sensitivity.unique()):
                v = S[(S.sensitivity == sl) & (S.technology == tech) & (S.cost_set_short == cs) & (S.revenue_case == case) & (S.rate_label == "8% real")]
                if len(v):
                    row[f"sens_8pct: {sl}"] = float(v.revenue_coverage_ratio.iloc[0])
            for alt in ("OFF-CEIL-UB-W3.0", "OFF-CEIL-85", "SOL-AWARD-W0.8", "ONS-CEIL-85"):
                v = C[(C.technology == tech) & (C.cost_set_short == cs) & (C.revenue_case == alt) & (C.rate_label == "8% real")]
                if len(v):
                    row[f"sens_8pct: revenue case {alt}"] = float(v.revenue_coverage_ratio.iloc[0])
            rows.append(row)
    return pd.DataFrame(rows)


def source_register() -> pd.DataFrame:
    I = A.inputs()
    url = {"IRENA": "https://www.irena.org/Publications (RPGC 2025 executive summary; local PDF data/economics/raw/)",
           "Moon": "https://doi.org/10.1016/j.esr.2025.101897", "Korea Energy Agency": "https://www.knrec.or.kr (notice URLs in data/economics/sources_phase3.csv)"}
    rows = []
    for r in I.itertuples():
        src = str(r.source)
        u = next((v for k, v in url.items() if k in src), "" if src in ("as above", "nan") else "see source")
        if src == "as above":
            src, u = "as row above", "as row above"
        tr = {"capex_LBNL_Korea_OCC": "x 1,218.36 -> 2023 KRW; x Korea CPI 2025/2023 -> 2025 KRW; / 1,422.44 -> 2025 USD (correction 2026-11)",
              "fom_LBNL_Korea": "as LBNL OCC (applied to every cost set)", "capex_IRENA2025": "none (2025 USD)",
              "capex_Korean_offshore_median": "Phase One: nominal KRW -> 2025 KRW (Korea CPI) -> 2025 USD (unchanged)"}.get(r.parameter, "none")
        rows.append(dict(parameter=r.parameter, technology=r.technology, value=r.value, unit=r.unit, price_year=r.price_year, primary_source=src,
                         source_url=u, page_or_table=r.page_or_table, transformation=tr, verification_status=r.status))
    Bm = pd.read_csv(REPO / "data/economics/phase3/revenue_benchmarks.csv")
    for r in Bm.itertuples():
        rows.append(dict(parameter=r.benchmark_id, technology=r.technology, value=r.value, unit=r.unit, price_year=r.price_year, primary_source=r.source,
                         source_url=r.local_file, page_or_table=r.page_or_table, transformation="contract price = 86,350 + (bid + preference - 86,350) x weight where applicable",
                         verification_status=r.evidence_status))
    fx = pd.read_csv(P3 / "fx_cpi_used.csv")
    for r in fx.itertuples():
        rows.append(dict(parameter=r.item, technology="all", value=r.value, unit="", price_year="", primary_source=r.source, source_url=r.local_file,
                         page_or_table="", transformation=r.note, verification_status="official statistics / derived"))
    return pd.DataFrame(rows)


def regression() -> pd.DataFrame:
    changed = subprocess.run(["git", "diff", "--name-only", BASE_REF], cwd=REPO, capture_output=True, text=True).stdout.split()
    new = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=REPO, capture_output=True, text=True).stdout.split()
    new = [p for p in new if not p.startswith("data/economics/raw/")]       # pre-existing untracked source PDFs
    rows = [dict(path=p, change="modified" if p in changed else "added", allowed=p.startswith(ALLOWED) and not p.startswith(ESSAY_INTEGRATION))
            for p in sorted(set(changed) | set(new))]
    D = pd.DataFrame(rows)
    defin = (REPO / "results/phase3_final_validation/definitive_scenario_comparison.csv").read_text()
    lam = (REPO / "results/section3_5_economic_feasibility/phase1_investment/model_runs_record.csv").read_text()
    unchanged = lambda p: subprocess.run(["git", "diff", "--quiet", BASE_REF, "--", p], cwd=REPO).returncode == 0
    checks = pd.DataFrame([
        dict(path="CHECK: files outside the allowed correction scope changed", change=str(int((~D.allowed).sum())), allowed=bool(D.allowed.all())),
        dict(path="CHECK: essay_integration/ and audit/ untouched", change="", allowed=not any(p.startswith((ESSAY_INTEGRATION, "audit/")) for p in D.path)),
        dict(path="CHECK: 207.45 TWh target present and file unchanged (results/phase3_final_validation/definitive_scenario_comparison.csv)", change="",
             allowed=("207.45" in defin and unchanged("results/phase3_final_validation"))),
        dict(path="CHECK: lambda* 1.3019 (30.19%) present and Phase One run record unchanged", change="",
             allowed=("1.3019" in lam and unchanged("results/section3_5_economic_feasibility/phase1_investment"))),
        dict(path="CHECK: Phase Two, Phase Five, Section 3.3/3.4 outputs, Phase 2 register/ledger and raw sources unchanged vs " + BASE_REF, change="",
             allowed=all(unchanged(p) for p in ("results/section3_5_economic_feasibility/phase2_financing_delivery", "results/phase5_integrated_uncertainty",
                                                 "results/section3_3_capacity_feasibility", "results/section3_4_model_documentation", "results/phase2",
                                                 "data/processed/phase2", "data/phase2", "data/economics/raw", "audit"))),
    ])
    return pd.concat([D, checks], ignore_index=True)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    currency_trace().to_csv(OUT / "currency_conversion_trace.csv", index=False)
    R = reconciliation()
    R.to_csv(OUT / "reconciliation.csv", index=False)
    corrected_results().to_csv(OUT / "corrected_economic_results.csv", index=False)
    S = pd.read_csv(P3 / "offshore_financing_status_2026-11-19.csv")
    S.to_csv(OUT / "offshore_financing_summary_2026-11-19.csv", index=False)
    source_register().to_csv(OUT / "source_assumptions_register.csv", index=False)
    G = regression()
    G.to_csv(OUT / "regression_checks.csv", index=False)
    pd.set_option("display.width", 250)
    print(R[["metric", "original", "audit_benchmark", "corrected_model", "difference_vs_audit", "status"]].to_string(index=False))
    print(G.to_string(index=False))
    bad = R.status.str.contains("DIFFERS|MISMATCH").sum() + int(not G.allowed.all())
    print(f"\nreconciliation issues: {bad}")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
