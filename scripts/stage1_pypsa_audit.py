#!/usr/bin/env python
"""Section 3.5 Stage One: static audit of the local PyPSA-KR and pypsa-earth v0.3.0 repositories.

READ-ONLY on both repositories: it reads files and runs `git rev-parse` / `git status`. It does not install,
download or execute any model. It writes machine-readable inventories to
results/section3_5_pypsa_korea_integration/stage1_audit/.

Usage: python scripts/stage1_pypsa_audit.py [--dryrun-json PATH] [--phase before|after]
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "results/section3_5_pypsa_korea_integration/stage1_audit"
LOCAL = yaml.safe_load((REPO / "config/local.yaml").read_text()) if (REPO / "config/local.yaml").exists() else {}
KR = Path(LOCAL.get("model_repositories", {}).get("PyPSA-KR", Path.home() / "Documents/PyPSA-KR"))
PE = Path(LOCAL.get("model_repositories", {}).get("pypsa-earth", Path.home() / "Documents/pypsa-earth-v0.3.0"))
CFG = KR / "configs/config.default.yaml"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(repo: Path, *args) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


def norm(text: str) -> list[str]:
    return [re.sub(r"\s+", "", l) for l in text.replace("\r\n", "\n").split("\n") if l.strip()]


def repo_state(phase: str) -> pd.DataFrame:
    rows = []
    for name, r in (("PyPSA-KR", KR), ("pypsa-earth", PE)):
        st = git(r, "status", "--porcelain")
        rows.append({"phase": phase, "repository": name, "path_key": f"config/local.yaml:model_repositories:{name}",
                     "head": git(r, "rev-parse", "HEAD"), "describe": git(r, "describe", "--tags", "--always"),
                     "origin": git(r, "remote", "get-url", "origin"), "head_date": git(r, "log", "-1", "--format=%ad", "--date=iso"),
                     "status_porcelain": st.replace("\n", " | ") or "clean", "n_status_entries": len([l for l in st.splitlines() if l])})
    return pd.DataFrame(rows)


def repository_inventory() -> pd.DataFrame:
    rows = []
    for p in sorted(x for x in KR.rglob("*") if x.is_file() and ".git" not in x.parts):
        rel = p.relative_to(KR)
        counterpart = None
        if rel.parts[0] == "script":
            counterpart = PE / "scripts" / rel.name
        elif rel.as_posix() == "configs/config.default.yaml":
            counterpart = PE / "config.default.yaml"
        elif rel.parts[0] == "configs":
            counterpart = PE / "configs" / rel.name
        comp, nd = "no counterpart in pypsa-earth v0.3.0", None
        if counterpart is not None and counterpart.exists():
            a, b = p.read_text(errors="replace"), counterpart.read_text(errors="replace")
            if p.read_bytes() == counterpart.read_bytes():
                comp, nd = "identical", 0
            else:
                d = [l for l in difflib.unified_diff(norm(b), norm(a), lineterm="", n=0) if l[:1] in "+-" and not l.startswith(("+++", "---"))]
                nd = len(d)
                comp = "whitespace / line-ending only" if nd == 0 else "substantive difference"
        elif counterpart is not None:
            comp = "counterpart path missing in pypsa-earth v0.3.0"
        rows.append({"path": rel.as_posix(), "bytes": p.stat().st_size, "sha256": sha(p),
                     "crlf": b"\r\n" in p.read_bytes()[:20000] if p.suffix in (".py", ".yaml", ".csv") else None,
                     "pypsa_earth_counterpart": counterpart.relative_to(PE).as_posix() if counterpart is not None else "",
                     "comparison": comp, "nonwhitespace_diff_lines": nd})
    return pd.DataFrame(rows)


def config_extract() -> pd.DataFrame:
    c = yaml.safe_load(CFG.read_text())
    lines = CFG.read_text().splitlines()

    def ln(key):
        for i, l in enumerate(lines, 1):
            if re.match(rf"^\s*{re.escape(key)}\s*:", l):
                return i
        return None
    items = [("countries", c["countries"]), ("scenario.clusters", c["scenario"]["clusters"]), ("scenario.opts", c["scenario"]["opts"]),
             ("scenario.ll", c["scenario"]["ll"]), ("snapshots.start", c["snapshots"]["start"]), ("snapshots.end", c["snapshots"]["end"]),
             ("load_options.ssp", c["load_options"]["ssp"]), ("load_options.weather_year", c["load_options"]["weather_year"]),
             ("load_options.prediction_year", c["load_options"]["prediction_year"]), ("load_options.scale", c["load_options"]["scale"]),
             ("electricity.co2limit", c["electricity"]["co2limit"]), ("electricity.co2base", c["electricity"]["co2base"]),
             ("electricity.agg_p_nom_limits", c["electricity"]["agg_p_nom_limits"]),
             ("electricity.extendable_carriers.Generator", c["electricity"]["extendable_carriers"]["Generator"]),
             ("electricity.extendable_carriers.StorageUnit", c["electricity"]["extendable_carriers"]["StorageUnit"]),
             ("electricity.max_hours", c["electricity"]["max_hours"]), ("electricity.operational_reserve", c["electricity"]["operational_reserve"]),
             ("electricity.conventional_carriers", c["electricity"]["conventional_carriers"]),
             ("electricity.renewable_carriers", c["electricity"]["renewable_carriers"]),
             ("electricity.estimate_renewable_capacities", c["electricity"]["estimate_renewable_capacities"]),
             ("electricity.custom_powerplants", c["electricity"]["custom_powerplants"]),
             ("lines.s_max_pu", c["lines"]["s_max_pu"]), ("lines.length_factor", c["lines"]["length_factor"]),
             ("atlite.cutouts", list(c["atlite"]["cutouts"].keys())), ("renewable.solar.cutout", c["renewable"]["solar"]["cutout"]),
             ("costs.year", c["costs"]["year"]), ("solving.options.formulation", c["solving"]["options"]["formulation"]),
             ("solving.options.load_shedding", c["solving"]["options"]["load_shedding"]),
             ("solving.options.skip_iterations", c["solving"]["options"]["skip_iterations"]),
             ("solving.solver.name", c["solving"]["solver"]["name"]), ("enable.retrieve_databundle", c["enable"]["retrieve_databundle"]),
             ("enable.build_cutout", c["enable"]["build_cutout"]), ("enable.retrieve_cost_data", c["enable"]["retrieve_cost_data"])]
    return pd.DataFrame([{"key": k, "value": json.dumps(v, default=str), "file": "configs/config.default.yaml", "line": ln(k.split(".")[-1])}
                         for k, v in items])


def network_summary() -> pd.DataFrame:
    rows = []
    b = pd.read_csv(KR / "data/base_network/all_buses_build_network.csv")
    l = pd.read_csv(KR / "data/base_network/all_lines_build_network.csv")
    t = pd.read_csv(KR / "data/base_network/all_transformers_build_network.csv")
    cv = pd.read_csv(KR / "data/base_network/all_converters_build_network.csv")
    rows.append({"item": "base network buses", "group": "all", "count": len(b), "value": None, "unit": ""})
    for v, n in b.groupby("voltage").size().items():
        rows.append({"item": "base network buses", "group": f"{int(v) // 1000} kV", "count": int(n), "value": None, "unit": ""})
    for v, g in l.groupby("voltage"):
        rows.append({"item": "base network lines", "group": f"{int(v) // 1000} kV", "count": len(g), "value": round(g["length"].sum() / 1000, 1), "unit": "km (route)"})
    rows.append({"item": "lines under construction", "group": "all", "count": int(l["under_construction"].astype(str).eq("True").sum()), "value": None, "unit": ""})
    rows.append({"item": "transformers", "group": "all", "count": len(t), "value": None, "unit": ""})
    rows.append({"item": "converters (HVDC)", "group": "all", "count": len(cv), "value": None, "unit": ""})
    for f in sorted((KR / "data/bus_regions").glob("busmap_elec_s*.csv")):
        d = pd.read_csv(f)
        m = re.search(r"_(\d+)\.csv$", f.name)
        rows.append({"item": "busmap (clustered)" if m else "busmap (simplified)", "group": f.name, "count": len(d),
                     "value": int(d.iloc[:, -1].nunique()), "unit": "distinct target buses"})
    g = pd.read_csv(KR / "data/osm/clean/all_clean_generators.csv")
    for s, x in g.groupby("tags.generator:source"):
        rows.append({"item": "OSM generators (repository snapshot)", "group": s, "count": len(x), "value": round(x["power_output_MW"].sum(), 1), "unit": "MW"})
    return pd.DataFrame(rows)


def dependency_inventory(dryrun: Path | None) -> pd.DataFrame:
    env = yaml.safe_load((PE / "envs/environment.yaml").read_text())
    resolved = {}
    if dryrun and dryrun.exists():
        try:
            j = json.loads(dryrun.read_text())
            for a in j.get("actions", {}).get("LINK", []):
                resolved[a["name"]] = a.get("version", "")
        except Exception:
            pass
    rows = []
    for dep in env["dependencies"]:
        if isinstance(dep, dict):
            for p in dep.get("pip", []):
                rows.append({"package": p, "source": "pip (environment.yaml)", "pin": p})
            continue
        name = re.split(r"[<>=!#\s]", dep)[0]
        rows.append({"package": name, "source": "conda (environment.yaml)", "pin": dep.split("#")[0].strip()})
    imp = {"pypsa": "pypsa", "atlite": "atlite", "snakemake-minimal": "snakemake", "powerplantmatching": "powerplantmatching",
           "earth-osm": "earth_osm", "geopandas": "geopandas", "xarray": "xarray", "pyomo": "pyomo", "scipy": "scipy", "pandas": "pandas",
           "numpy": "numpy", "rasterio": "rasterio", "netcdf4": "netCDF4", "cartopy": "cartopy", "shapely": "shapely", "networkx": "networkx"}
    out = pd.DataFrame(rows)
    out["installed_in_korea2035_env"] = out["package"].map(lambda n: (importlib.util.find_spec(imp[n]) is not None) if n in imp else None)
    out["dryrun_resolved_version"] = out["package"].map(lambda n: resolved.get(n, resolved.get(n.replace("-minimal", ""), "")))
    extra = [{"package": "gurobi (solver licence)", "source": "PyPSA-KR config solving.solver.name", "pin": "gurobi",
              "installed_in_korea2035_env": importlib.util.find_spec("gurobipy") is not None, "dryrun_resolved_version": resolved.get("gurobi", "")},
             {"package": "highspy (open solver alternative)", "source": "not in environment.yaml", "pin": "",
              "installed_in_korea2035_env": importlib.util.find_spec("highspy") is not None, "dryrun_resolved_version": ""}]
    return pd.concat([out, pd.DataFrame(extra)], ignore_index=True)


def project_locations() -> pd.DataFrame:
    sys.path.insert(0, str(REPO / "src"))
    from korea2035.integrated import data as D
    P = D.load(REPO).projects
    led = pd.read_csv(REPO / "data/processed/phase2/2026-11-2b/evidence_ledger.csv", dtype=str, usecols=["project_key", "field", "source_id"])
    lat = set(led[led["field"] == "latitude"]["project_key"])
    lon = set(led[led["field"] == "longitude"]["project_key"])
    prov = pd.read_csv(REPO / "data/processed/phase2/2026-11-2b/projects.csv", usecols=["project_key", "province"]).set_index("project_key")["province"]
    rows = []
    for (tier, tech), g in P.groupby(["tier", "tech"]):
        has_xy = g["project_key"].isin(lat & lon)
        has_prov = g["project_key"].map(prov).notna()
        rows.append({"tier": tier, "tech": tech, "projects": len(g), "eligible_mw": g["mw"].sum(),
                     "projects_with_gem_coordinates": int(has_xy.sum()), "mw_with_gem_coordinates": float(g.loc[has_xy, "mw"].sum()),
                     "projects_with_province": int(has_prov.sum()), "mw_with_province": float(g.loc[has_prov, "mw"].sum())})
    return pd.DataFrame(rows)


def proposed_inputs() -> pd.DataFrame:
    """Candidate 2035 national capacities from the validated annual LP (Section 3.3). Proposals only; nothing is run."""
    s = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/scenario_comparison.csv").set_index("model_id")
    th = pd.read_csv(REPO / "results/section3_3_capacity_feasibility/threshold_capacity_additions.csv").set_index("model_id")
    k0 = {"solar": 30.346364, "onshore": 2.20463, "offshore": 0.246}
    carrier = {"solar": "solar", "onshore": "onwind", "offshore": "offwind-ac / offwind-dc (split by distance-to-shore rule, Stage Two)"}
    rows = []
    for mid, label, role in (("B-e4 plan-implied", "plan rates, unscaled (173.4 TWh)", "reference: plan delivered"),
                             ("C-C4 plan rates", "expanded pipeline, plan limits (179.5 TWh)", "reference: maximum evidence-constrained build")):
        for t in ("solar", "onshore", "offshore"):
            rows.append({"candidate_scenario": f"{mid} | {label}", "role": role, "annual_model_tech": t, "pypsa_carrier": carrier[t],
                         "capacity_2035_gw": s.at[mid, f"{t}_stock_2035_gw"], "of_which_named_projects_gw": s.at[mid, f"{t}_named_gw"],
                         "of_which_unnamed_gw": s.at[mid, f"{t}_added_2026_2035_gw"] - s.at[mid, f"{t}_named_gw"],
                         "annual_model_re_2035_twh": s.at[mid, "re_2035_twh"], "source": "results/section3_3_capacity_feasibility/scenario_comparison.csv",
                         "status": "validated annual-LP output (min-GW)"})
    for mid, label in (("B-e4 plan-implied", "plan rates x m* (meets 207.45 TWh)"), ("C-C4 plan rates", "expanded pipeline x m* (meets 207.45 TWh)")):
        for t in ("solar", "onshore", "offshore"):
            rows.append({"candidate_scenario": f"{mid} | {label}", "role": "PROPOSED accelerated case for Stage Two", "annual_model_tech": t,
                         "pypsa_carrier": carrier[t], "capacity_2035_gw": k0[t] + th.at[mid, f"{t}_added_gw"],
                         "of_which_named_projects_gw": None, "of_which_unnamed_gw": None,
                         "annual_model_re_2035_twh": th.at[mid, "re_2035_twh"], "source": "results/section3_3_capacity_feasibility/threshold_capacity_additions.csv",
                         "status": f"re-solve of the unchanged LP at committed m* = {th.at[mid, 'required_multiplier']:.4f}; labelled in Section 3.3 as not previously committed; unidentified offshore {th.at[mid, 'unidentified_offshore_gw']:.2f} GW"})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dryrun-json")
    ap.add_argument("--phase", default="before")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    st = repo_state(a.phase)
    sp = OUT / "repo_state.csv"
    prev = pd.read_csv(sp) if sp.exists() else pd.DataFrame()
    prev = prev[prev["phase"] != a.phase] if len(prev) else prev
    pd.concat([prev, st], ignore_index=True).to_csv(sp, index=False, lineterminator="\n")
    if a.phase == "after":
        print(pd.read_csv(sp)[["phase", "repository", "head", "status_porcelain"]].to_string())
        return 0
    repository_inventory().to_csv(OUT / "repository_inventory.csv", index=False, lineterminator="\n")
    config_extract().to_csv(OUT / "config_extract.csv", index=False, lineterminator="\n")
    network_summary().to_csv(OUT / "network_summary.csv", index=False, lineterminator="\n")
    dependency_inventory(Path(a.dryrun_json) if a.dryrun_json else None).to_csv(OUT / "dependency_inventory.csv", index=False, lineterminator="\n")
    project_locations().to_csv(OUT / "project_location_coverage.csv", index=False, lineterminator="\n")
    proposed_inputs().to_csv(OUT / "proposed_model_inputs.csv", index=False, lineterminator="\n")
    print("inventories written to", OUT.relative_to(REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main())
