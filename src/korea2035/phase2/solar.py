"""Small-scale solar accounting (approved correction 2).

total solar (IRENA) - named utility solar (>= 20 MW, operational) = unnamed_small_scale_residual.
Official distributed data (KEA self-use 자가용 solar) is reported separately as
official_distributed; residual - official_distributed = unreconciled_remainder (sign kept).
Named projects never enter a cohort. Prospective rates are ASSUMPTIONS derived from observed data.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .sources import registered

COHORT_COLUMNS = ["year", "segment", "basis", "cumulative_mw", "new_mw", "source", "notes"]


def kea_solar(cfg, p2) -> pd.DataFrame:
    """KEA table 1: solar cumulative/new capacity, business-use vs self-use, 2015-2024 (kW -> MW)."""
    path = registered(cfg, p2, f"{p2['sources']['kea_stats_2024']['source_id']}_table1")
    if path is None:
        return pd.DataFrame(columns=["year", "segment", "measure", "mw"])
    out = []
    for sheet, measure in (("1.3 보급용량(발전-누적)", "cumulative"), ("1.4 보급용량(발전-신규)", "new")):
        df = pd.read_excel(path, sheet_name=sheet, header=None)
        hdr = next(i for i in range(len(df)) if any(str(c).strip() == "'24" for c in df.iloc[i].tolist()))
        years = {j: 2000 + int(str(c).strip().strip("'")) for j, c in enumerate(df.iloc[hdr].tolist())
                 if str(c).strip().startswith("'") and str(c).strip()[1:].isdigit()}
        i0 = next(i for i in range(len(df)) if any(str(c).strip() == "태양광" for c in df.iloc[i, :4].tolist()))
        for i, seg in ((i0, "total"), (i0 + 1, "business_use"), (i0 + 2, "self_use")):
            label = " ".join(str(c) for c in df.iloc[i, :4].tolist())
            if seg != "total" and ("사업용" if seg == "business_use" else "자가용") not in label:
                raise ValueError(f"KEA layout changed near row {i}: {label}")
            for j, y in years.items():
                out.append({"year": y, "segment": seg, "measure": measure, "mw": float(df.iat[i, j]) / 1000.0})
    return pd.DataFrame(out)


def cohorts(cfg, p2, projects: pd.DataFrame, irena: pd.DataFrame) -> dict[str, Any]:
    ir = irena[irena["technology"] == "solar_utility"].set_index("year")["irena_mw"].sort_index()
    named = projects[(projects["technology"] == "solar_utility")].copy()
    # named operational capacity by year: tracker start year (operating) or verified COD year
    def op_year(r):
        for col in ("verified_cod_year", "tracker_start_year"):
            v = r.get(col)
            if pd.notna(v):
                return int(v)
        return np.nan
    named["op_year"] = named.apply(op_year, axis=1)
    named = named[named["operational_by_2025_verified"].astype(bool) | named["operational_by_2025_tracker"].astype(bool)]
    rows = []
    kea = kea_solar(cfg, p2)
    for y in ir.index:
        nm = named.loc[named["op_year"] <= y, "capacity_mw"].sum()
        undated = named["op_year"].isna().sum()
        resid = ir[y] - nm
        prev = ir.get(y - 1, np.nan) - named.loc[named["op_year"] <= y - 1, "capacity_mw"].sum()
        rows.append({"year": y, "segment": "all_solar", "basis": "irena_total", "cumulative_mw": ir[y],
                     "new_mw": ir[y] - ir.get(y - 1, np.nan), "source": "IRENA 2026 H1 extract (Phase 1)", "notes": ""})
        rows.append({"year": y, "segment": "named_utility_ge20mw", "basis": "named_projects", "cumulative_mw": nm,
                     "new_mw": nm - named.loc[named["op_year"] <= y - 1, "capacity_mw"].sum(),
                     "source": "Phase 2 project database (operational named projects)",
                     "notes": f"{int(undated)} operational named projects lack an operation year and are excluded from yearly sums" if undated else ""})
        rows.append({"year": y, "segment": "unnamed_small_scale", "basis": "residual", "cumulative_mw": resid,
                     "new_mw": resid - prev, "source": "derived: IRENA total - named", "notes": "NOT distributed solar by definition"})
        k = kea[(kea["year"] == y) & (kea["segment"] == "self_use")]
        if len(k):
            cum = k[k["measure"] == "cumulative"]["mw"].iloc[0]
            new = k[k["measure"] == "new"]["mw"].iloc[0]
            rows.append({"year": y, "segment": "self_use_distributed", "basis": "official_distributed",
                         "cumulative_mw": cum, "new_mw": new, "source": "KEA 2024 statistics table 1 (자가용)", "notes": ""})
            rows.append({"year": y, "segment": "unreconciled_remainder", "basis": "unreconciled",
                         "cumulative_mw": resid - cum, "new_mw": np.nan, "source": "derived: residual - KEA self-use",
                         "notes": "sign kept; see INV-SOLAR-KEA-IRENA-2024 (KEA total exceeds IRENA)"})
        for seg in ("business_use", "total"):
            k = kea[(kea["year"] == y) & (kea["segment"] == seg)]
            if len(k):
                rows.append({"year": y, "segment": f"kea_{seg}", "basis": "official_statistic",
                             "cumulative_mw": k[k["measure"] == "cumulative"]["mw"].iloc[0],
                             "new_mw": k[k["measure"] == "new"]["mw"].iloc[0],
                             "source": "KEA 2024 statistics table 1", "notes": "reference only"})
    df = pd.DataFrame(rows, columns=COHORT_COLUMNS)
    # prospective small-scale additions (ASSUMPTION rates from observed residual additions)
    ss = p2["small_scale_solar"]
    res = df[df["basis"] == "residual"].set_index("year")["new_mw"]
    c0, c1 = ss["window_central"]
    m0, m1 = ss["window_max"]
    rates = {"conservative": float(res.loc[c0:c1].min()), "central": float(res.loc[c0:c1].median()),
             "accelerated": float(res.loc[m0:m1].max())}
    return {"cohorts": df, "rates": rates, "rate_basis": ss["basis"]}
