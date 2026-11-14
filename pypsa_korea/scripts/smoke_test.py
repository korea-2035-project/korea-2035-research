"""G1 smoke test: PyPSA + linopy + HiGHS on a problem with a hand-computed optimum.

Radial network A - B - C, 48 hourly snapshots.
  cheap generator at A: 100 MW, 10 /MWh;  expensive generator at C: 50 MW (case 1) or 15 MW (case 2), 50 /MWh
  load at C: 80 MW in hours 0-23, 40 MW in hours 24-47
  line A-B: 1000 MW; line B-C: 60 MW (binding)
  storage at C: 10 MW, 2 h (20 MWh), round-trip efficiency 1, cyclic
  load shedding at C: 1000 /MWh

Case 1 (expensive 50 MW): high hours: 60 MW imported + 20 MW expensive; low hours: 40 MW imported; storage charges
20 MWh of imports in low hours and displaces 20 MWh of expensive generation in high hours.
  cost = 14400 (1440 MWh cheap, high hours) + 9800 (980 MWh cheap, low hours incl. 20 MWh charging)
       + 23000 (460 MWh expensive) = 47,200; shedding 0.
Case 2 (expensive 15 MW): high-hour deficit 5 MW x 24 h = 120 MWh, storage covers 20 MWh, so 100 MWh is shed.
  cost = 14400 + 9800 + 18000 (360 MWh expensive) + 100000 (100 MWh shed) = 142,200.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import pypsa


def build(exp_mw: float) -> pypsa.Network:
    n = pypsa.Network()
    n.set_snapshots(pd.RangeIndex(48))
    for b in ("A", "B", "C"):
        n.add("Bus", b, v_nom=380.0, carrier="AC")
    n.add("Line", "AB", bus0="A", bus1="B", x=0.1, r=0.0, s_nom=1000.0)
    n.add("Line", "BC", bus0="B", bus1="C", x=0.1, r=0.0, s_nom=60.0)
    n.add("Carrier", ["cheap", "exp", "shed", "storage", "AC"])
    n.add("Generator", "cheap", bus="A", p_nom=100.0, marginal_cost=10.0, carrier="cheap")
    n.add("Generator", "exp", bus="C", p_nom=exp_mw, marginal_cost=50.0, carrier="exp")
    n.add("Generator", "shed", bus="C", p_nom=1e4, marginal_cost=1000.0, carrier="shed")
    n.add("StorageUnit", "battery", bus="C", p_nom=10.0, max_hours=2.0, efficiency_store=1.0, efficiency_dispatch=1.0,
          cyclic_state_of_charge=True, carrier="storage")
    load = np.r_[np.full(24, 80.0), np.full(24, 40.0)]
    n.add("Load", "load", bus="C", p_set=pd.Series(load, index=n.snapshots))
    return n


def check(n: pypsa.Network, expected_cost: float, expected_shed: float) -> dict:
    status, cond = n.optimize(solver_name="highs")
    gen = n.generators_t.p.sum(axis=1) + n.storage_units_t.p.sum(axis=1)
    bal = float((gen - n.loads_t.p_set.sum(axis=1)).abs().max())
    flow_bc = float(n.lines_t.p0["BC"].abs().max())
    res = {"status": status, "condition": cond, "objective": float(n.objective), "expected": expected_cost,
           "shed_mwh": float(n.generators_t.p["shed"].sum()), "expected_shed": expected_shed, "max_balance_error_mw": bal,
           "max_flow_BC_mw": flow_bc, "soc_min": float(n.storage_units_t.state_of_charge["battery"].min()),
           "soc_max": float(n.storage_units_t.state_of_charge["battery"].max())}
    res["pass"] = (status == "ok" and abs(res["objective"] - expected_cost) < 1e-3 * expected_cost and abs(res["shed_mwh"] - expected_shed) < 1e-3
                   and bal < 1e-6 and flow_bc <= 60.0 + 1e-6 and res["soc_min"] >= -1e-6 and res["soc_max"] <= 20.0 + 1e-6)
    return res


def main() -> int:
    r1 = check(build(50.0), 47200.0, 0.0)
    r2 = check(build(15.0), 142200.0, 100.0)
    for name, r in (("case 1 (no shedding)", r1), ("case 2 (shedding)", r2)):
        print(name, {k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    return 0 if (r1["pass"] and r2["pass"]) else 1


if __name__ == "__main__":
    sys.exit(main())
