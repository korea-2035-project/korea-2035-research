"""Validate a solved 2025 baseline against observed Korean statistics, using the PRE-REGISTERED tolerances in
results/.../stage2_validation/historical_baseline_configuration.yaml.

Two kinds of check are kept apart:
  input_reconciliation  quantities supplied to the model (capacity, demand) -- a data-handling check, NOT evidence of accuracy
  independent_validation dispatch outcomes vs observations not used to set the model (2025 generation by fuel, hourly
                         solar shape, unserved energy, numerical feasibility checks)
Benchmarks (NET, sent-out, to match grid demand):
  nuclear, coal: EPSIS 2025 plant-level net generation for listed plants; coal plants absent from the list are added at
                 KPX gross x (1 - listed-plant aux rate);  LNG/oil: KPX gross x (1 - aux), aux = 2.5 % (assumption, stated);
  solar, wind: KPX gross (aux negligible);  hydro + PHS: KPX gross.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from fetch_common import RAW, WORK  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage2_validation"
CFG = yaml.safe_load((OUT / "historical_baseline_configuration.yaml").read_text())
TOL = CFG["tolerances"]
AUX_LNG = 0.025


def kpx_gross(year=2025) -> pd.Series:
    e = pd.read_csv(REPO / "data/raw/kpx/kpx_generation_by_energy_2000_2025.csv")
    return e[(e.year == year) & (e.column_header == "Total")].set_index("label_en")["value"] / 1000.0


def benchmarks() -> dict:
    g = kpx_gross()
    p = pd.read_csv(RAW / "epsis/epsis_060105_gen_by_plant_2025.csv")
    nuc = p[p.fuel_ko == "원자력"]
    coal = p[p.fuel_ko.isin(["유연탄", "무연탄"])]
    aux_coal = coal.aux_use_mwh.sum() / coal.gross_generation_mwh.sum()
    coal_listed_net = coal.net_generation_mwh.sum() / 1e6
    coal_total_gross = g["Bituminous coal"] + g["Anthracite coal"]
    coal_net = coal_listed_net + (coal_total_gross - coal.gross_generation_mwh.sum() / 1e6) * (1 - aux_coal)
    return {"nuclear": nuc.net_generation_mwh.sum() / 1e6, "coal": coal_net, "lng": g["LNG"] * (1 - AUX_LNG), "oil": g["Oil"] * (1 - AUX_LNG),
            "solar": g["Solar Power"], "wind": g["Wind Power"], "hydro_phs": g["Hydro Power"] + g["Pumped-Storage"],
            "aux_rates": {"nuclear": float(nuc.aux_use_mwh.sum() / nuc.gross_generation_mwh.sum()), "coal": float(aux_coal), "lng_oil_assumed": AUX_LNG},
            "gross": g}


def kpx_solar_hourly() -> pd.Series:
    k = pd.read_csv(RAW / "kpx/datagokr_15065269.csv", encoding="cp949")
    k.columns = ["date", "hour", "region", "fuel", "mwh"]
    s = k[k.fuel == "태양광"].groupby(["date", "hour"])["mwh"].sum().reset_index()
    s["t"] = pd.to_datetime(s["date"]) + pd.to_timedelta(s["hour"] - 1, unit="h")
    return s.set_index("t")["mwh"].sort_index()


def validate(nc: Path) -> tuple[pd.DataFrame, dict]:
    n = pypsa.Network(nc)
    w = n.snapshot_weightings.generators
    gen = n.generators_t.p.mul(w, axis=0).sum() / 1e6
    car = n.generators.carrier
    by = gen.groupby(car).sum()
    avail = (n.generators_t.p_max_pu.reindex(columns=n.generators.index).fillna(n.generators.p_max_pu) * n.generators.p_nom).mul(w, axis=0).sum() / 1e6
    curt = (avail - gen).groupby(car).sum()
    phs = (n.storage_units_t.p.clip(lower=0).mul(w, axis=0).sum().sum() / 1e6) if not n.storage_units.empty else 0.0
    load = n.loads_t.p_set.mul(w, axis=0).sum().sum() / 1e6
    B = benchmarks()
    rows = []

    def add(kind, metric, model, obs, tol, unit="TWh", rel=True, note=""):
        err = (model - obs) / obs if (rel and obs) else (model - obs)
        ok = None if tol is None else (abs(err) <= tol)
        rows.append({"check_type": kind, "metric": metric, "model": round(float(model), 4), "observed_or_reference": round(float(obs), 4) if obs is not None else None,
                     "error": round(float(err), 4) if obs is not None else None, "error_type": "relative" if rel else "absolute", "tolerance": tol,
                     "result": "n/a" if ok is None else ("PASS" if ok else "FAIL"), "unit": unit, "note": note})
    # ---- input reconciliation (not accuracy)
    capmod = n.generators.groupby("carrier").p_nom.sum() / 1000
    kpx_cap = {"nuclear": 26.05, "coal": 39.5087, "lng": 46.6151, "oil": 0.5625, "hydro": 1.6, "solar": 30.346364, "onwind": 2.20463, "offwind": 0.246}
    for c, v in kpx_cap.items():
        add("input_reconciliation", f"installed capacity {c}", capmod.get(c, 0.0), v, TOL["input_reconciliation"]["installed_capacity_by_technology_rel"], "GW",
            note="supplied to model; data-handling check only")
    add("input_reconciliation", "pumped storage power", n.storage_units.p_nom.sum() / 1000, 4.70, TOL["input_reconciliation"]["installed_capacity_by_technology_rel"], "GW")
    add("input_reconciliation", "annual demand", load, 565.05, TOL["input_reconciliation"]["annual_demand_rel"], note="supplied to model (KPX hourly demand)")
    # ---- independent validation
    T = TOL["independent_validation"]
    add("independent_validation", "net generation nuclear", by.get("nuclear", 0), B["nuclear"], T["nuclear_net_generation_rel"], note="EPSIS 2025 plant-level net")
    add("independent_validation", "net generation coal", by.get("coal", 0), B["coal"], T["coal_net_generation_rel"], note="EPSIS listed net + unlisted at listed aux rate")
    add("independent_validation", "net generation LNG", by.get("lng", 0), B["lng"], T["lng_net_generation_rel"], note=f"KPX gross x (1-{AUX_LNG}) (aux assumed)")
    add("independent_validation", "generation oil", by.get("oil", 0), B["oil"], None, note="small; reported only")
    add("independent_validation", "generation solar (dispatched)", by.get("solar", 0), B["solar"], T["solar_generation_rel"], note="KPX gross; ERA5 uncalibrated")
    add("independent_validation", "generation wind (on+offshore, dispatched)", by.get("onwind", 0) + by.get("offwind", 0), B["wind"], T["wind_generation_rel"])
    re_mod = by.get("solar", 0) + by.get("onwind", 0) + by.get("offwind", 0) + by.get("hydro", 0)
    re_obs = B["solar"] + B["wind"] + B["gross"]["Hydro Power"]
    add("independent_validation", "renewable generation (solar+wind+hydro; excl. bio/marine held as input)", re_mod, re_obs, T["renewable_total_rel"])
    add("independent_validation", "hydro + pumped-storage generation", by.get("hydro", 0) + phs, B["hydro_phs"], T["hydro_plus_phs_generation_rel"])
    hours = 8760.0
    for c, obs_twh, cap in (("nuclear", B["nuclear"], 26.05), ("coal", B["coal"], 39.5087), ("lng", B["lng"], 46.6151), ("solar", B["solar"], 30.346364)):
        add("independent_validation", f"capacity factor {c} (net)", 100 * by.get(c, 0) * 1e6 / (cap * 1000 * hours), 100 * obs_twh * 1e6 / (cap * 1000 * hours),
            T["capacity_factor_abs_pp"], "%", rel=False)
    shed = by.get("shed", 0.0)
    add("independent_validation", "unserved energy share of demand", shed / load, 0.0, T["unserved_energy_share_max"], "fraction", rel=False)
    # hourly solar shape: model AVAILABLE solar (national) vs KPX traded solar (national), same resolution
    ks = kpx_solar_hourly()
    hrs = int(round(w.iloc[0]))
    ks_r = ks.resample(f"{hrs}h").mean().reindex(n.snapshots)
    sol_av = (n.generators_t.p_max_pu[[g for g in n.generators.index if car[g] == "solar"]] * n.generators.loc[car == "solar", "p_nom"]).sum(axis=1)
    sol_dp = n.generators_t.p[[g for g in n.generators.index if car[g] == "solar"]].sum(axis=1)
    r_av = float(np.corrcoef(sol_av.values, ks_r.values)[0, 1])
    r_dp = float(np.corrcoef(sol_dp.values, ks_r.values)[0, 1])
    nrmse = float(np.sqrt(((sol_av / sol_av.mean() - ks_r / ks_r.mean()) ** 2).mean()))
    add("independent_validation", "hourly solar shape: Pearson r (model available vs KPX traded)", r_av, T["hourly_solar_shape_corr_min"], None, "r", rel=False,
        note=f"PASS if r >= {T['hourly_solar_shape_corr_min']}; dispatched r = {r_dp:.3f}; mean-normalised RMSE = {nrmse:.3f}")
    rows[-1]["result"] = "PASS" if r_av >= T["hourly_solar_shape_corr_min"] else "FAIL"
    # numerical feasibility: nodal balance and line limits
    inj = pd.DataFrame(0.0, index=n.snapshots, columns=n.buses.index)
    for comp, attr in (("generators", "p"), ("storage_units", "p")):
        df = getattr(n, f"{comp}_t")[attr]
        if not df.empty:
            inj = inj.add(df.T.groupby(getattr(n, comp).bus).sum().T, fill_value=0)
    inj = inj.sub(n.loads_t.p.T.groupby(n.loads.bus).sum().T, fill_value=0)
    flows = inj * 0
    for c in ("lines", "links"):
        p0 = getattr(n, f"{c}_t")["p0"]
        if not p0.empty:
            st = getattr(n, c)
            flows = flows.sub(p0.T.groupby(st.bus0).sum().T, fill_value=0).add((-getattr(n, f"{c}_t")["p1"]).T.groupby(st.bus1).sum().T, fill_value=0)
    imb = float((inj + flows).abs().max().max())
    add("independent_validation", "max nodal energy-balance residual", imb, 0.0, T["hourly_demand_balance_abs_mw_max"], "MW", rel=False)
    if n.lines.empty:
        add("independent_validation", "max line-limit violation (|flow| - s_max_pu*s_nom)", 0.0, None, None, "MW", rel=False, note="no lines (single-node diagnostic)")
    else:
        viol = float((n.lines_t.p0.abs() - n.lines.s_nom * n.lines.s_max_pu).max().max())
        add("independent_validation", "max line-limit violation (|flow| - s_max_pu*s_nom)", max(viol, 0.0), 0.0, T["line_limit_violation_mw_max"], "MW", rel=False,
            note=f"max line loading {float((n.lines_t.p0.abs() / (n.lines.s_nom * n.lines.s_max_pu)).max().max()):.3f} of limit")
    if not n.storage_units.empty:
        soc = n.storage_units_t.state_of_charge
        e_max = n.storage_units.p_nom * n.storage_units.max_hours
        add("independent_validation", "storage SOC within bounds (max excess)", float((soc - e_max).max().max()), 0.0, 1.0, "MWh", rel=False)
    R = pd.DataFrame(rows)
    extra = {"generation_by_carrier_twh": by.round(4).to_dict(), "curtailment_twh": curt.round(4).to_dict(), "phs_discharge_twh": phs, "load_twh": load,
             "benchmarks": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in B.items() if k != "gross"}, "congested_line_hours_share":
             float((n.lines_t.p0.abs() >= 0.999 * n.lines.s_nom * n.lines.s_max_pu).mean().mean())}
    return R, extra


def main() -> int:
    tag = sys.argv[1] if len(sys.argv) > 1 else "baseline_2025_56_circuits_div3_3h"
    R, extra = validate(WORK / f"networks/{tag}.nc")
    R.insert(0, "run", tag)
    R.to_csv(WORK / f"results/{tag}_validation.csv", index=False)
    pd.Series({k: str(v) for k, v in extra.items()}).to_csv(WORK / f"results/{tag}_extra.csv", header=["value"])
    print(R[["check_type", "metric", "model", "observed_or_reference", "error", "tolerance", "result"]].to_string(index=False))
    print({k: v for k, v in extra.items() if k != "benchmarks"})
    print(extra["benchmarks"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
