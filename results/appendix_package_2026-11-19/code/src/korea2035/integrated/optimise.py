"""Annual renewable capacity-expansion LP, 2026-2035 (scipy HiGHS).

Variables: x[t,y] unnamed additions (GW); z[p,y] optional commissioning of eligible named project p (GW); s shortfall.
2035 generation: G = H + sum_t 8.76*CF_t*(K0_t - Ret_t + sum_y w_y*(x[t,y] + sum_{p in t} z[p,y])),
w_y = 1 for y<=2034 and a (availability) for 2035. Envelopes cap named + unnamed additions together.
Objective (lexicographic): min s; then independently (i) min GW or (ii) min indicative CAPEX with s <= s* + eps.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from .data import HOURS, TECHS, THETA, YEARS

EPS = 1e-6


@dataclass
class Config:
    name: str
    model: str                               # A / B / C
    e_2035: float
    cf: dict                                 # tech -> CF
    h: float                                 # non-VRE renewables TWh
    k0: dict
    envelope: dict | None = None             # group -> caps per year (GW/yr)
    groups: dict | None = None               # group -> techs
    m: float = 1.0                           # envelope multiplier
    projects: pd.DataFrame | None = None     # eligible named projects (tech, mw, window_start, window_end)
    delay: int = 0                           # named-project commissioning delay (years)
    allow_unnamed: dict = field(default_factory=lambda: {"solar": 2026, "onshore": 2026, "offshore": 2030})
    potential: dict | None = None            # tech -> TWh/yr upper bound on 2035 generation
    retire: dict | None = None
    a: float = 0.5
    capex: dict | None = None                # USD/kW


class LP:
    def __init__(self, c: Config):
        self.c = c
        self.idx = {}
        n = 0
        for t in TECHS:
            for y in YEARS:
                self.idx[("x", t, y)] = n
                n += 1
        self.proj = c.projects.reset_index(drop=True) if c.projects is not None and len(c.projects) else pd.DataFrame(
            columns=["project_key", "tech", "mw", "window_start", "window_end"])
        for i, p in self.proj.iterrows():
            for y in YEARS:
                self.idx[("z", i, y)] = n
                n += 1
        self.idx[("s",)] = n
        self.n = n + 1

    def w(self, y: int) -> float:
        return 1.0 if y < 2035 else self.c.a

    def gen_coeffs(self) -> tuple[np.ndarray, float]:
        c = self.c
        g = np.zeros(self.n)
        const = c.h
        for t in TECHS:
            ret = sum((c.retire or {}).get(t, [0.0] * 10)[i] * (1.0 if y < 2035 else c.a) for i, y in enumerate(YEARS))
            const += HOURS * c.cf[t] * (c.k0[t] - ret)
            for y in YEARS:
                g[self.idx[("x", t, y)]] = HOURS * c.cf[t] * self.w(y)
        for i, p in self.proj.iterrows():
            for y in YEARS:
                yr = y + c.delay
                g[self.idx[("z", i, y)]] = HOURS * c.cf[p["tech"]] * (self.w(yr) if yr <= 2035 else 0.0)
        return g, const

    def build(self):
        c = self.c
        A, b, names = [], [], []
        g, const = self.gen_coeffs()
        row = -g.copy()
        row[self.idx[("s",)]] = -1.0
        A.append(row)
        b.append(-(THETA * c.e_2035 - const))
        names.append("target_30pct")
        if c.envelope:
            for grp, caps in c.envelope.items():
                for k, y in enumerate(YEARS):
                    r = np.zeros(self.n)
                    for t in c.groups[grp]:
                        r[self.idx[("x", t, y)]] = 1.0
                        for i, p in self.proj.iterrows():
                            if p["tech"] == t:
                                r[self.idx[("z", i, y)]] = 1.0
                    A.append(r)
                    b.append(c.m * caps[k])
                    names.append(f"envelope:{grp}:{y}")
        for i, p in self.proj.iterrows():
            r = np.zeros(self.n)
            for y in YEARS:
                r[self.idx[("z", i, y)]] = 1.0
            A.append(r)
            b.append(p["mw"] / 1000.0)
            names.append(f"project_mw:{p['project_key']}")
        if c.potential:
            for t, u in c.potential.items():
                r = np.zeros(self.n)
                for y in YEARS:
                    r[self.idx[("x", t, y)]] = HOURS * c.cf[t] * self.w(y)
                for i, p in self.proj.iterrows():
                    if p["tech"] == t:
                        for y in YEARS:
                            r[self.idx[("z", i, y)]] = HOURS * c.cf[t] * self.w(y)
                A.append(r)
                b.append(u - HOURS * c.cf[t] * c.k0[t])
                names.append(f"potential:{t}")
        bounds = [(0, None)] * self.n
        for t in TECHS:
            first = c.allow_unnamed.get(t)
            for y in YEARS:
                if first is None or y < first:
                    bounds[self.idx[("x", t, y)]] = (0, 0)
        for i, p in self.proj.iterrows():
            for y in YEARS:
                if not (p["window_start"] <= y <= p["window_end"]):
                    bounds[self.idx[("z", i, y)]] = (0, 0)
        return np.array(A), np.array(b), bounds, names, g, const

    def solve(self) -> dict:
        A, b, bounds, names, g, const = self.build()
        obj = np.zeros(self.n)
        obj[self.idx[("s",)]] = 1.0
        r1 = linprog(obj, A_ub=A, b_ub=b, bounds=bounds, method="highs")
        out = {"stage1_status": r1.status, "stage1_message": r1.message}
        if r1.status != 0:
            return out
        s_star = float(r1.x[self.idx[("s",)]])
        out["s_star"] = s_star
        res = {}
        cap_ = np.zeros(self.n)
        for (kind, *k), j in self.idx.items():
            if kind == "x":
                cap_[j] = (self.c.capex or {}).get(k[0], 0.0)
            elif kind == "z":
                cap_[j] = (self.c.capex or {}).get(self.proj.loc[k[0], "tech"], 0.0)
        for label, cost in (("min_gw", np.array([0.0 if k[0] == "s" else 1.0 for k in self.idx])), ("min_capex", cap_)):
            if label == "min_capex" and not self.c.capex:
                continue
            A2 = np.vstack([A, np.eye(self.n)[self.idx[("s",)]]])
            b2 = np.append(b, s_star + EPS)
            r2 = linprog(cost, A_ub=A2, b_ub=b2, bounds=bounds, method="highs")
            res[label] = (r2, A, b, names)
        out["solutions"] = res
        out["g"], out["const"] = g, const
        return out

    def summarise(self, sol, label: str) -> dict:
        r2, A, b, names = sol["solutions"][label]
        x = r2.x
        c = self.c
        slack = b - A @ x
        binding = sorted({n.split(":")[0] + (":" + n.split(":")[1] if n.startswith(("envelope", "potential")) else "")
                          for n, sl in zip(names, slack) if abs(sl) < 1e-7 and n != "target_30pct"})
        R = float(sol["g"] @ x + sol["const"])
        s = max(0.0, THETA * c.e_2035 - R)
        s = 0.0 if s < 1e-4 else s
        out = {"config": c.name, "model": c.model, "objective": label, "solver_status": r2.status, "e_2035_twh": c.e_2035,
               "re_required_twh": THETA * c.e_2035, "re_achieved_twh": R, "re_share_pct": 100 * R / c.e_2035,
               "shortfall_twh": s, "shortfall_pp": 100 * s / c.e_2035, "target_achieved": bool(s == 0.0),
               "binding_constraints": ";".join(binding), "envelope_multiplier": c.m, "named_delay_years": c.delay}
        weak_twh = 0.0
        for t in TECHS:
            xs = sum(x[self.idx[("x", t, y)]] for y in YEARS)
            zs = sum(x[self.idx[("z", i, y)]] for i, p in self.proj.iterrows() if p["tech"] == t for y in YEARS)
            out[f"{t}_unnamed_gw"] = xs
            out[f"{t}_named_gw"] = zs
            out[f"{t}_added_gw"] = xs + zs
            out[f"{t}_gw_per_yr"] = (xs + zs) / 10
        for i, p in self.proj.iterrows():
            if p.get("weak_delivery_evidence", False):
                weak_twh += sum(x[self.idx[("z", i, y)]] * sol["g"][self.idx[("z", i, y)]] for y in YEARS)
        out["named_generation_twh"] = float(sum(x[self.idx[("z", i, y)]] * sol["g"][self.idx[("z", i, y)]]
                                                for i in self.proj.index for y in YEARS))
        out["weak_evidence_generation_twh"] = float(weak_twh)
        out["base_generation_twh"] = float(sol["const"])
        out["unnamed_generation_twh"] = float(sum(x[self.idx[("x", t, y)]] * sol["g"][self.idx[("x", t, y)]] for t in TECHS for y in YEARS))
        out["weak_evidence_share_of_re_pct"] = 100 * weak_twh / R if R else np.nan
        if c.capex:
            out["indicative_capex_bn_usd2024"] = float(sum(
                x[j] * (c.capex[k[0]] if k[0] in c.capex else c.capex[self.proj.loc[k[0], "tech"]]) for (kind, *k), j in self.idx.items()
                if kind in ("x", "z"))) / 1000  # GW x USD/kW = 1e6 USD; /1000 -> bn USD
        return out

    def ledger(self, sol, label: str) -> pd.DataFrame:
        r2 = sol["solutions"][label][0]
        x = r2.x
        c = self.c
        rows = []
        for t in TECHS:
            stock = c.k0[t]
            ret = (c.retire or {}).get(t, [0.0] * 10)
            for k, y in enumerate(YEARS):
                named = sum(x[self.idx[("z", i, y)]] for i, p in self.proj.iterrows() if p["tech"] == t)
                un = x[self.idx[("x", t, y)]]
                opening = stock
                stock = stock + named + un - ret[k]
                rows.append({"config": c.name, "objective": label, "tech": t, "year": y, "existing_end2025_gw": c.k0[t] if k == 0 else np.nan,
                             "opening_stock_gw": opening, "named_pipeline_commissioned_gw": named, "unnamed_additions_gw": un,
                             "retirements_gw": ret[k], "closing_stock_gw": stock,
                             "avg_2035_gw": (opening + c.a * (named + un - ret[k])) if y == 2035 else np.nan})
        return pd.DataFrame(rows)

    def project_use(self, sol, label: str) -> pd.DataFrame:
        x = sol["solutions"][label][0].x
        rows = []
        for i, p in self.proj.iterrows():
            com = {y: x[self.idx[("z", i, y)]] for y in YEARS}
            tot = sum(com.values())
            rows.append({"config": self.c.name, "objective": label, "project_key": p["project_key"], "project_name": p.get("project_name", ""),
                         "tech": p["tech"], "eligible_mw": p["mw"], "window_start": p["window_start"], "commissioned_mw": 1000 * tot,
                         "uncommissioned_eligible_mw": p["mw"] - 1000 * tot,
                         "commissioning_years": ";".join(f"{y}:{1000 * v:.0f}" for y, v in com.items() if v > 1e-9),
                         "delivery_verification": p.get("delivery_verification", ""), "cod_basis": p.get("cod_basis", ""),
                         "weak_delivery_evidence": p.get("weak_delivery_evidence", "")})
        return pd.DataFrame(rows)


def run(c: Config, objectives=("min_gw", "min_capex")) -> tuple[list[dict], LP, dict]:
    lp = LP(c)
    sol = lp.solve()
    if sol.get("stage1_status") != 0:
        return [{"config": c.name, "model": c.model, "solver_status": sol.get("stage1_status"), "message": sol.get("stage1_message")}], lp, sol
    return [lp.summarise(sol, o) for o in objectives if o in sol["solutions"]], lp, sol


def max_generation(c: Config) -> float:
    """Maximum achievable 2035 RE under the configuration (solve with a non-binding target)."""
    big = Config(**{**c.__dict__, "e_2035": 1e6})
    lp = LP(big)
    sol = lp.solve()
    return THETA * 1e6 - sol["s_star"]


def required_multiplier(c: Config, hi: float = 20.0, tol: float = 0.005) -> float:
    """Smallest uniform envelope multiplier m with s* = 0 (s* is non-increasing in m: caps scale up)."""
    def s_at(m):
        return LP(Config(**{**c.__dict__, "m": m})).solve()["s_star"]
    if s_at(hi) > EPS:
        return float("inf")
    lo = 0.0
    if s_at(lo) <= EPS:
        return 0.0
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if s_at(mid) <= EPS:
            hi = mid
        else:
            lo = mid
    return hi


def robust(base: Config, scenarios: list[dict]) -> dict:
    """Shared-decision robust pathway: one x/z schedule for all scenarios; minimise worst-case shortfall,
    then minimise GW at that worst case. scenarios: dicts overriding e_2035, cf, delay."""
    lps = [LP(Config(**{**base.__dict__, **{k: v for k, v in s.items() if k != "label"}})) for s in scenarios]
    n0 = lps[0].n - 1               # shared decision variables (x, z); per-scenario s_k appended; u last
    K = len(scenarios)
    N = n0 + K + 1
    A, b = [], []
    for k, lp in enumerate(lps):
        g, const = lp.gen_coeffs()
        row = np.zeros(N)
        row[:n0] = -g[:n0]
        row[n0 + k] = -1.0
        A.append(row)
        b.append(-(THETA * lp.c.e_2035 - const))
        r = np.zeros(N)
        r[n0 + k] = 1.0
        r[N - 1] = -1.0
        A.append(r)
        b.append(0.0)
    A1, b1, bounds1, names1, _, _ = lps[0].build()
    for r_, bb, nm in zip(A1, b1, names1):
        if nm == "target_30pct":
            continue
        row = np.zeros(N)
        row[:n0] = r_[:n0]
        A.append(row)
        b.append(bb)
    bounds = list(bounds1[:n0]) + [(0, None)] * (K + 1)
    A, b = np.array(A), np.array(b)
    obj = np.zeros(N)
    obj[N - 1] = 1.0
    r1 = linprog(obj, A_ub=A, b_ub=b, bounds=bounds, method="highs")
    u = float(r1.x[N - 1])
    cost = np.zeros(N)
    cost[:n0] = 1.0
    A2 = np.vstack([A, np.eye(N)[N - 1]])
    r2 = linprog(cost, A_ub=A2, b_ub=np.append(b, u + EPS), bounds=bounds, method="highs")
    x = r2.x
    per = []
    for k, lp in enumerate(lps):
        g, const = lp.gen_coeffs()
        R = float(g[:n0] @ x[:n0] + const)
        s = max(0.0, THETA * lp.c.e_2035 - R)
        s = 0.0 if s < 1e-4 else s
        per.append({"scenario": scenarios[k].get("label", k), "e_2035_twh": lp.c.e_2035, "re_achieved_twh": R,
                    "re_share_pct": 100 * R / lp.c.e_2035, "shortfall_twh": s, "shortfall_pp": 100 * s / lp.c.e_2035,
                    "target_achieved": s == 0.0})
    shared_gw = float(x[:n0].sum())
    return {"status": (r1.status, r2.status), "worst_case_shortfall_twh": u, "robust_gw": shared_gw, "per_scenario": per,
            "x": x[:n0], "n_shared_vars": n0, "lp0": lps[0], "shared_vector_check": all(lp.n - 1 == n0 for lp in lps)}
