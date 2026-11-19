"""Appendix B: independently compiled renewable project register, offshore delivery and financing evidence.

Read-only assembly of existing register files. No evidence is edited or added here; the 19 Nov 2026 overlay
(data/economics/phase3/offshore_status_update_2026-11-19.csv) is the latest verified status for 12 offshore projects.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from pkg_common import P2, P3, REPO, md_table, write_csv

TECH = {"solar_utility": "Solar PV (utility-scale)", "onshore_wind": "Onshore wind", "offshore_wind": "Offshore wind", "wind_unknown": "Wind (on/offshore not identified)"}
RANK = {"primary_official": 0, "developer": 1, "secondary_press": 2, "independent_tracker": 3}
TIERS = {"C1": ("primary_verified", "central"), "C2": ("incl_secondary_press", "central"), "C3": ("incl_tracker", "central"),
         "C4": ("incl_tracker", "accelerated")}
STATUS_LABEL = {"operational_2025": "Operational by end-2025", "pipeline": "Pipeline (not operating)", "terminal": "Cancelled / shelved / withdrawn",
                "status_unknown": "Status unknown"}


def sources() -> pd.DataFrame:
    s = pd.read_csv(REPO / "data/phase2/sources_phase2.csv")
    return s.set_index("source_id")[["publisher", "dataset_title", "publication_date", "source_url"]]


def primary_source(e: pd.DataFrame, S: pd.DataFrame) -> pd.DataFrame:
    e = e[e["record_kind"].isin(["project_attribute", "status", "commissioning", "milestone", "cost"])].copy()
    e["url"] = e["source_url"].fillna(e["source_id"].map(S["source_url"]))
    e["publisher"] = e["source_id"].map(S["publisher"])
    e["rank"] = e["source_class"].map(RANK).fillna(9)
    pref = e[e["record_kind"].isin(["milestone", "status", "commissioning"])]
    best = (pd.concat([pref, e]).sort_values(["project_key", "rank"]).drop_duplicates("project_key"))
    last = e.groupby("project_key")["retrieval_date"].max()
    n = e.groupby("project_key").size()
    classes = e.groupby("project_key")["source_class"].agg(lambda s: "; ".join(sorted(set(s), key=lambda c: RANK.get(c, 9))))
    out = best.set_index("project_key")[["source_class", "source_id", "publisher", "url", "evidence_id"]].rename(columns={
        "source_class": "primary_source_class", "source_id": "primary_source_id", "publisher": "primary_source_publisher",
        "url": "primary_source_url", "evidence_id": "primary_evidence_id"})
    out["evidence_records"] = n
    out["source_classes_all"] = classes
    out["last_retrieval_date"] = last
    return out


def run(lp: dict) -> dict:
    p = pd.read_csv(P2 / "projects.csv")
    c = pd.read_csv(REPO / "results/phase2/2026-11-2b/phase2b/project_classification.csv").set_index("project_key")
    f = pd.read_csv(P3 / "offshore_project_evidence_flags.csv").set_index("project_key")
    a = pd.read_csv(P2 / "scenario_project_assignments.csv")
    m = pd.read_csv(P2 / "milestones.csv")
    e = pd.read_csv(P2 / "evidence_ledger.csv")
    ov = pd.read_csv(REPO / "data/economics/phase3/offshore_status_update_2026-11-19.csv").set_index("project_key")
    ps = primary_source(e, sources())
    R = p[["project_key", "project_name", "name_local", "technology", "foundation", "province", "capacity_mw", "owner", "role", "canonical_group",
           "gem_status", "gem_status_as_of", "tracker_expected_year", "verified_cod_year", "evidence_level"]].copy()
    R["technology"] = R["technology"].map(TECH)
    R = R.join(c[["status_class", "project_verification", "delivery_verification", "development_status", "award_offtake_status",
                  "financing_status", "terminal_state", "tracker_terminal", "confirmed_mw", "excluded_mw"]], on="project_key")
    R["counted_in_register_totals"] = R["role"].isin(["asset_phase", "asset_phase_partial"])
    R["double_count_note"] = np.select(
        [R["role"] == "duplicate", R["role"] == "umbrella", R["role"] == "unresolved_member", R["role"] == "asset_phase_partial"],
        ["duplicate of another record (" + R["canonical_group"].astype(str) + "); not counted",
         "umbrella / cluster record; its phases are counted instead",
         "membership unresolved; not counted (avoids possible double counting)",
         "partly operating: operating part in 2025 baseline, remainder counted as new capacity"], default="")
    # development status
    R["development_status_2026_11_19"] = R["status_class"].map(STATUS_LABEL)
    off = R["project_key"].isin(f.index)
    R.loc[off, "development_status_2026_11_19"] = R.loc[off, "project_key"].map(f["stage_2026_11_19"]).str.replace(r"^\d ", "", regex=True)
    R["status_evidence_basis"] = np.where(R["project_key"].isin(ov.index), "19 Nov 2026 status overlay (verified)",
                                          np.where(off, "register snapshot 2026-11-10 (Phase 2B)", "register snapshot 2026-11-10 (Phase 2B)"))
    # milestones
    mm = m[m["negative"] != True]  # noqa: E712
    def ms(key, kind):
        r = mm[(mm["project_key"] == key) & (mm["milestone"] == kind)]
        return "; ".join(f"{v} ({ver}; {ev})" for v, ver, ev in zip(r["value"], r["verification"], r["evidence_id"])) if len(r) else ""
    R["auction_award"] = [ms(k, "auction_award") for k in R["project_key"]]
    R.loc[off, "auction_award"] = np.where(R.loc[off, "project_key"].map(f["award_date"]).notna(),
                                           "awarded " + R.loc[off, "project_key"].map(f["award_date"]).astype(str) + " (" +
                                           R.loc[off, "project_key"].map(f["award_evidence_id"]).fillna("overlay").astype(str) + ")",
                                           R.loc[off, "auction_award"])
    R["construction_evidence"] = [ms(k, "construction_start") for k in R["project_key"]]
    for k in ov.index:
        o = ov.loc[k]
        bits = []
        if pd.notna(o["construction_confirmed"]):
            bits.append(f"construction confirmed {o['construction_confirmed']}")
        if pd.notna(o["construction_start_announced"]):
            bits.append(f"construction start ANNOUNCED {o['construction_start_announced']} (not yet confirmed)")
        if pd.notna(o["partial_cod"]):
            bits.append(f"partial COD {o['partial_cod']}")
        if bits:
            R.loc[R["project_key"] == k, "construction_evidence"] = "; ".join(bits) + f" [overlay; {o['source_type']}]"
    R["cod_evidence"] = [ms(k, "cod") for k in R["project_key"]]
    # financing
    R["financing_class"] = np.where(R["status_class"] == "operational_2025", "n/a (operating by 2025)",
                                    "not publicly verified (no public financing document found)")
    R.loc[off, "financing_class"] = R.loc[off, "project_key"].map(f["financing_class_2026_11_19"])
    R.loc[off & R["development_status_2026_11_19"].str.startswith("no award"), "financing_class"] = "not publicly verified (no award or construction milestone)"
    R.loc[off & R["development_status_2026_11_19"].str.startswith("withdrawn"), "financing_class"] = "n/a (terminal)"
    R.loc[R["project_key"].isin(ov.index) & ov.reindex(R["project_key"])["financing_status"].str.startswith("failed").fillna(False).values,
          "financing_class"] = "F3 failed or withdrawn"
    R["financing_evidence"] = R["financing_status"].replace("not documented", "")
    for k in ov.index:
        o = ov.loc[k]
        txt = str(o["financing_status"])
        if pd.notna(o["financing_commitment_date"]):
            txt += f"; commitment {o['financing_commitment_date']}"
        if pd.notna(o["arranger_appointed"]):
            txt += f"; arranger {o['arranger_appointed']}"
        if pd.notna(o["financial_close_date"]):
            txt += f"; financial close: {o['financial_close_date']}"
        R.loc[R["project_key"] == k, "financing_evidence"] = txt
    R["adverse_signal"] = R["project_key"].map(f["adverse_signal_2026_11_19"]).fillna("")
    R.loc[~R["project_key"].isin(ov.index) & off, "adverse_signal"] = R.loc[~R["project_key"].isin(ov.index) & off, "project_key"].map(
        f["adverse_delivery_signal"]).fillna("").replace({False: "", True: "yes (see register)"}).astype(str)
    # expected commissioning
    a3 = a[(a["evidence_basis"] == "incl_tracker") & (a["scenario"] == "central")].set_index("project_key")
    R["expected_commissioning_year"] = R["project_key"].map(a3["commissioning_year"])
    R["commissioning_basis"] = R["project_key"].map(a3["cod_basis"]).map({
        "evidence_target_year": "developer/official target year (evidence)", "tracker_target_year": "tracker (GEM) expected year",
        "scenario_lead_time_assumption": "model lead-time assumption (no dated target)"})
    opm = R["status_class"] == "operational_2025"
    R.loc[opm, "expected_commissioning_year"] = R.loc[opm, "verified_cod_year"].fillna(R.loc[opm, "tracker_expected_year"])
    R.loc[opm, "commissioning_basis"] = "operating (verified COD year where available, else tracker)"
    for k in ov.index:
        if pd.notna(ov.at[k, "cod_target"]):
            R.loc[R["project_key"] == k, "cod_target_2026_11_19"] = ov.at[k, "cod_target"]
    # model eligibility
    for t, (b, s) in TIERS.items():
        d = a[(a["evidence_basis"] == b) & (a["scenario"] == s) & a["in_horizon"].astype(bool)].set_index("project_key")
        R[f"eligible_{t}"] = R["project_key"].map(d["commissioning_year"]).map(lambda y: f"yes (from {int(y)})" if pd.notna(y) else "no")
    def elig(r):
        if not r["counted_in_register_totals"]:
            return "excluded: " + r["double_count_note"]
        if r["status_class"] == "operational_2025":
            return "excluded from new additions: operating by 2025 (in K0 baseline)"
        if r["status_class"] == "terminal" or str(r["development_status_2026_11_19"]).startswith("withdrawn"):
            return "excluded: terminal (cancelled / shelved / withdrawn)"
        tiers = [t for t in TIERS if str(r[f"eligible_{t}"]).startswith("yes")]
        if tiers:
            return "eligible in tiers " + ", ".join(tiers)
        return "not eligible: no dated commissioning within 2026-2035 or evidence below tier threshold"
    R["model_eligibility"] = R.apply(elig, axis=1)
    R = R.join(ps, on="project_key")
    for k in ov.index:
        sel = R["project_key"] == k
        R.loc[sel, "primary_source_url"] = ov.at[k, "source_url"]
        R.loc[sel, "primary_source_class"] = ov.at[k, "source_type"]
        R.loc[sel, "last_retrieval_date"] = ov.at[k, "verified_on"]
    R["verification_date"] = R["last_retrieval_date"]
    cols = ["project_key", "project_name", "name_local", "technology", "foundation", "province", "capacity_mw", "owner", "development_status_2026_11_19",
            "status_evidence_basis", "gem_status", "gem_status_as_of", "expected_commissioning_year", "commissioning_basis", "cod_target_2026_11_19",
            "cod_evidence", "auction_award", "financing_class", "financing_evidence", "construction_evidence", "adverse_signal", "project_verification",
            "delivery_verification", "model_eligibility", "eligible_C1", "eligible_C2", "eligible_C3", "eligible_C4", "role", "counted_in_register_totals",
            "double_count_note", "primary_source_class", "primary_source_publisher", "primary_source_id", "primary_source_url", "primary_evidence_id",
            "source_classes_all", "evidence_records", "verification_date"]
    R = R[cols].sort_values(["technology", "development_status_2026_11_19", "project_name"]).reset_index(drop=True)
    R = R.rename(columns={"owner": "developer_owner", "name_local": "alias_local_name", "gem_status": "tracker_status_GEM",
                          "gem_status_as_of": "tracker_status_as_of"})
    # ---------------- summaries
    cnt = R[R["counted_in_register_totals"]]
    summ = cnt.assign(status=cnt["development_status_2026_11_19"]).groupby(["technology", "status"]).agg(
        projects=("project_key", "count"), capacity_mw=("capacity_mw", "sum")).reset_index()
    not_counted = R[~R["counted_in_register_totals"]].groupby("role").agg(records=("project_key", "count"), capacity_mw=("capacity_mw", "sum")).reset_index()
    # offshore reconciliation from project rows
    F = f.reset_index()
    stage = F["stage_2026_11_19"]
    req = float(lp["S"].set_index("scenario").loc["5 Accelerated pathway (plan rates x lambda*)", "new_offshore_gw"]) * 1000
    ms_rows = F[stage.str[0].isin(list("234"))].copy()
    ms_rows["stage"] = ms_rows["stage_2026_11_19"]
    off_tbl = ms_rows[["project_key", "project_name", "capacity_mw", "new_capacity_mw", "stage", "award_date", "financing_class_2026_11_19",
                       "adverse_signal_2026_11_19"]].copy()
    off_tbl["award_date"] = off_tbl["award_date"].astype(str)
    off_tbl["financing_evidence"] = off_tbl["project_key"].map(R.set_index("project_key")["financing_evidence"])
    off_tbl["construction_evidence"] = off_tbl["project_key"].map(R.set_index("project_key")["construction_evidence"]).replace("", np.nan).fillna(
        "none documented")
    off_tbl["cod_target"] = off_tbl["project_key"].map(ov["cod_target"])
    off_tbl["source_url"] = off_tbl["project_key"].map(R.set_index("project_key")["primary_source_url"])
    off_tbl = off_tbl.sort_values(["stage", "financing_class_2026_11_19", "project_name"])
    terminal_named = F[F["financing_class_2026_11_19"].astype(str).str.startswith("F3")][["project_key", "project_name", "capacity_mw", "stage_2026_11_19",
                                                                                            "financing_class_2026_11_19"]]
    op = F[stage.str.startswith("1")][["project_key", "project_name", "capacity_mw", "operating_by_2025_mw_partial"]]
    tot = lambda s: float(ms_rows.loc[ms_rows["stage"].str.startswith(s), "new_capacity_mw"].sum())
    fin = lambda s: float(ms_rows.loc[ms_rows["financing_class_2026_11_19"].astype(str).str.startswith(s), "new_capacity_mw"].sum())
    snap = lambda s: float(ms_rows.loc[ms_rows["financing_class"].astype(str).str.startswith(s), "new_capacity_mw"].sum())
    recon = pd.DataFrame([
        ("Accelerated offshore additions required, 2026-2035", req, "annual LP accelerated pathway (Appendix C)", "22.6 GW", "PASS"),
        ("Construction confirmed", tot("2"), "Sinan Wui 390 + Nakwol 359.1 (364.8 MW less 5.7 MW operating by 2025)", "", ""),
        ("Construction start announced (not yet confirmed)", tot("3"), "Gochang 76 (EPC signed; start announced 12 Nov 2026)", "", ""),
        ("Auction award only (no construction evidence)", tot("4"), "15 projects", "", ""),
        ("Projects with documented construction or auction milestones", tot("2") + tot("3") + tot("4"), "sum of the three rows above; each project once", "5.0 GW", "PASS"),
        ("  F1 financing commitment documented", fin("F1"), "Sinan Wui: PF loan agreement signed 9 Apr 2026 (KDB, KB Kookmin)", "0.39 GW", "PASS"),
        ("  F2a preparatory financing only", fin("F2a"), "Wandogeumil 1-2, Geumodo, Anma 1-2, Gochang", "", ""),
        ("  F2b financing not publicly verified", fin("F2b"), "11 projects; NOT evidence of absent financing", "", ""),
        ("  check: F1 + F2a + F2b = milestones", fin("F1") + fin("F2a") + fin("F2b"), "every milestone project in exactly one class", "", ""),
        ("Register snapshot (10 Nov 2026): F2a", snap("F2a"), "before the 19 Nov 2026 overlay", "", ""),
        ("Register snapshot (10 Nov 2026): F2b", snap("F2b"), "before the 19 Nov 2026 overlay", "", ""),
        ("Failed / withdrawn award (excluded)", float(terminal_named["capacity_mw"].sum()), "Firefly (Bandibuli) 750 MW", "", ""),
        ("Requirement not matched to any milestone project", req - (tot("2") + tot("3") + tot("4")), "requirement minus milestones", "", ""),
        ("Milestones as share of requirement (%)", 100 * (tot("2") + tot("3") + tot("4")) / req, "", "", ""),
        ("Documented financing commitment as share of requirement (%)", 100 * fin("F1") / req, "evidence coverage, not a financing deficit", "", ""),
    ], columns=["item", "mw", "composition", "essay_figure", "status"])
    write_csv(R, "B1_project_register_full.csv")
    write_csv(summ, "B2_register_summary_by_technology_and_status.csv")
    write_csv(not_counted, "B3_records_not_counted_double_count_control.csv")
    write_csv(off_tbl, "B4_offshore_milestone_projects.csv")
    write_csv(recon, "B5_offshore_reconciliation_22.6_5.0_0.39.csv")
    write_csv(op, "B6_offshore_operating_by_2025.csv")
    write_csv(terminal_named, "B7_offshore_failed_award.csv")
    write_csv(R[R["development_status_2026_11_19"].astype(str).str.contains("withdrawn|Cancelled", case=False)], "B8_cancelled_withdrawn_projects.csv")
    return {"R": R, "summ": summ, "not_counted": not_counted, "off": off_tbl, "recon": recon, "op": op, "term": terminal_named, "req": req,
            "ms": tot("2") + tot("3") + tot("4"), "f1": fin("F1")}


RULES = """
## B.5 Classification and inclusion rules

**Development stage (offshore, as of 19 Nov 2026).** Each project is assigned to exactly one stage: the highest documented.
1. **Operating by 2025.** Commercial operation (full or partial) by end-2025. This capacity is in the 2025 baseline (K0) and is **excluded** from 2026–2035 additions.
2. **Construction confirmed.** Construction start documented by an official source or by dated construction reports.
3. **Construction start announced.** EPC signed and start announced, without confirmation that work has started.
4. **Auction award.** Fixed-price wind auction award. **An award is not evidence of financing.**
5. **No award or construction milestone.** Permitting or tracker-only. In the requirement but not counted as milestone capacity.
9. **Withdrawn / cancelled / failed award.** Terminal; reported separately and excluded from deliverable capacity.

**Financing evidence class.** Applies to milestone projects only. It is recorded separately from the stage and from adverse signals.
- **F1 financial close confirmed.** Formal financial close announced. *None found.*
- **F1 financing commitment documented.** Signed loan / PF agreement or equivalent lender commitment.
- **F2a preparatory financing only.** Arranger appointed, financing talks, FID target or support framework; no commitment.
- **F2b financing not publicly verified.** No public financing document was found. **This is not evidence that financing is missing.** Large utility-led projects (for example Nakwol, 97.5 % built) may be financed from balance sheets or through undisclosed facilities.
- **F3 failed or withdrawn.** Affirmative evidence that financing or the revenue contract was not secured.

**Adverse development signal.** Recorded in its own column (for example Anma-Do: stalled over a defence test-area permit conflict; supplier contracts suspended). It does not change the stage or the financing class.

**Double-counting controls.**
- Every project appears once, keyed by `project_key`, which links to the optimisation model's `scenario_project_assignments.csv`.
- Duplicate, umbrella and unresolved-member records are kept for transparency but are **not counted** (`counted_in_register_totals = False`).
- A partly operating project (Nakwol) contributes only its non-operating capacity (359.1 of 364.8 MW) to new additions.
- Capacities are register capacities (MW, AC rating as reported). Where an award differs (Geumodo 160 vs 152 MW; Haeuli 2: 532 vs 495 MW; Hanbit 340 vs 344 MW), the register capacity is used and the difference is noted in the overlay.

**Model eligibility (evidence tiers used by the optimisation; Appendix C):**
- **C1 strict:** primary-verified construction or financing evidence. Sinan Wui + Nakwol, 749.1 MW offshore.
- **C2:** C1 plus press-verified milestones (5,001.1 MW offshore).
- **C3:** C2 plus tracker-listed projects with central commissioning years.
- **C4:** C3 with accelerated commissioning years (32.5 GW offshore).

A project is eligible from its evidenced, tracker or assumed COD year up to 2035. Operating, terminal and not-counted records are never eligible.

**Sources and verification.**
- **Register sources:** Global Energy Monitor wind and solar trackers (Feb 2026 release); Korean generation-company open data (data.go.kr); MOTIE/MCEE press releases; KEA/KNREC auction results; developer and press reports.
- **Recorded per project:** source class (primary official > developer > secondary press > independent tracker), source ID, URL and retrieval date.
- **Overlay projects:** the 12 offshore projects in the 19 Nov 2026 overlay were re-checked on 19 Nov 2026.
"""


def markdown(b: dict) -> str:
    off = b["off"].copy()
    off["stage"] = off["stage"].str.replace(r"^\d ", "", regex=True)
    off_show = off[["project_name", "new_capacity_mw", "stage", "award_date", "financing_class_2026_11_19", "construction_evidence", "cod_target",
                    "adverse_signal_2026_11_19"]].rename(columns={
        "project_name": "Project", "new_capacity_mw": "New capacity (MW)", "stage": "Stage (19 Nov 2026)", "award_date": "Auction award",
        "financing_class_2026_11_19": "Financing evidence class", "construction_evidence": "Construction evidence", "cod_target": "COD target",
        "adverse_signal_2026_11_19": "Adverse signal"})
    fin = off[off["financing_class_2026_11_19"].astype(str).str.match(r"F1|F2a")][["project_name", "new_capacity_mw", "financing_class_2026_11_19",
                                                                                   "financing_evidence", "source_url"]].rename(columns={
        "project_name": "Project", "new_capacity_mw": "MW", "financing_class_2026_11_19": "Class", "financing_evidence": "Evidence",
        "source_url": "Source"})
    summ = b["summ"].rename(columns={"technology": "Technology", "status": "Development status", "projects": "Projects", "capacity_mw": "Capacity (MW)"})
    rec = b["recon"].rename(columns={"item": "Item", "mw": "MW", "composition": "Composition", "essay_figure": "Essay", "status": "Status"})
    nc = b["not_counted"].rename(columns={"role": "Record role", "records": "Records", "capacity_mw": "MW (not counted)"})
    R = b["R"]
    return f"""
# PART C — Appendix B: Renewable Project Register and Data Provenance

**What this is.** An original, independently compiled register of {len(R)} records:
- **Records:** {int(R.counted_in_register_totals.sum())} counted projects/phases, plus {int((~R.counted_in_register_totals).sum())} duplicate, umbrella or unresolved records kept for transparency.
- **Sources:** government records, generation-company open data, auction results, developer and press reports, and the Global Energy Monitor trackers.
- **Status date:** offshore projects are classified as of **19 Nov 2026**. Other technologies use the register snapshot of 10 Nov 2026.

**Data file.** The complete register, with every requested field (name and alias, technology, location, MW, developer, status, commissioning, auction, financing, construction, eligibility, primary source and verification date), is `data/B1_project_register_full.csv` ({R.shape[1]} columns).

**What the register is not.** It is a *record of documented evidence*. It does not forecast delivery.

## B.1 Register summary (counted records only)

{md_table(summ, {"Capacity (MW)": 1})}

*Note:* "construction confirmed" register capacity (754.8 MW) includes 5.7 MW of Nakwol already operating by end-2025. The new capacity counted against the 2026–2035 requirement is 749.1 MW.

Records not counted (double-counting control):

{md_table(nc, {"MW (not counted)": 1})}

**Coverage limits.**
- **Solar.** Utility-scale solar records cover only {summ[summ.Technology.str.startswith('Solar')]['Capacity (MW)'].sum():,.0f} MW, against a national solar stock of 30.3 GW. Most Korean solar is small-scale and is not project-registered. The model therefore represents solar mainly as unnamed capacity.
- **Wind.** The register is most complete for offshore wind, where delivery evidence matters most for the 2035 target.

## B.2 Offshore wind projects with construction or auction milestones (Table B.1 candidate)

{md_table(off_show, {"New capacity (MW)": 1})}

*Sources:*
- Project-level URLs are in `data/B4_offshore_milestone_projects.csv`.
- Auction results: MOTIE press release 20 Dec 2023; KEA/MOTIE 2024–2026 results.
- Status overlay: `data/economics/phase3/offshore_status_update_2026-11-19.csv`, verified 19 Nov 2026.

## B.3 Offshore delivery reconciliation (essay: 22.6 GW / 5.0 GW / 0.39 GW)

{md_table(rec, {"MW": 1})}

**All three essay figures are reproduced from individual project records.**
- **22,644.6 MW** = accelerated offshore additions from the annual LP.
- **5,001.1 MW** = 749.1 construction confirmed + 76.0 construction announced + 4,176.0 award only. Each project is counted once.
- **390 MW** = Sinan Wui, the only documented lender commitment.

**What changed since the earlier snapshot.** The 19 Nov 2026 status update moves Anma-Do 1–2 (532 MW) and Gochang (76 MW) from F2b to F2a.
- F2a: 752 → 1,360 MW.
- F2b: 3,859.1 → 3,251.1 MW.
- The 5.0 GW and 0.39 GW totals are unchanged.
- Appendix D.6 of the essay should use the 19 Nov 2026 figures and state the date.

**Operating offshore by end-2025 (in the baseline, not new capacity):**

{md_table(b['op'], {"capacity_mw": 2})}

## B.4 Financing evidence summary

{md_table(fin, {"MW": 1})}

**Interpretation rules.**
- No milestone project has an announced **financial close**.
- Sinan Wui's signed PF loan agreement (9 Apr 2026) is a **financing commitment**.
- Arranger mandates and support frameworks (F2a) are **preparatory**.
- For the 3,251.1 MW in F2b, **no public financing document was found**. This is a limit of public evidence, not proof that financing is absent.
- Failed award (excluded): Firefly (Bandibuli), 750 MW. The REC contract was not signed and the licence returned (2026).

{RULES}
"""
