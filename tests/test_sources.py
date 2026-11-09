import hashlib

import pandas as pd
import pytest
import requests

from korea2035 import provenance as pv
from korea2035.download import CACHED, DOWNLOADED, MANUAL, DownloadResult, irena, kpx
from conftest import FIX


def test_sha256_file(tmp_path):
    p = tmp_path / "x.bin"
    p.write_bytes(b"synthetic")
    assert pv.sha256_file(p) == hashlib.sha256(b"synthetic").hexdigest()


def test_archive_never_overwrites(tmp_path):
    p1, s1 = pv.archive_bytes(tmp_path, "f.csv", b"a,b\n1,2\n", {"url": "u"})
    p2, s2 = pv.archive_bytes(tmp_path, "f.csv", b"a,b\n1,2\n", {"url": "u"})
    p3, s3 = pv.archive_bytes(tmp_path, "f.csv", b"a,b\n1,3\n", {"url": "u"})
    assert (s1, s2, s3) == (DOWNLOADED, CACHED, DOWNLOADED)
    assert p1 == p2 and p3 != p1 and p1.read_bytes() == b"a,b\n1,2\n"
    meta = pv.read_meta(p1)
    assert meta["sha256"] == pv.sha256_file(p1) and meta["original_filename"] == "f.csv"
    assert "retrieved_at_utc" in meta


def test_register_metadata_never_invented(tmp_path):
    reg = tmp_path / "sources.csv"
    pv.register_source(reg, {"source_id": "s", "local_path": "a.csv", "sha256": "abc"})
    row = pv.read_sources(reg)[0]
    assert list(row) == pv.SOURCES_COLUMNS
    assert row["publication_date"] == "" and row["dataset_version"] == ""
    assert "not supplied by publisher" in row["notes"]
    with pytest.raises(ValueError):
        pv.register_source(reg, {"source_id": "s", "local_path": "b", "sha256": "x", "bogus": 1})


def test_kpx_required_filenames(project):
    tables = project["sources"]["kpx"]["tables"]
    assert {k: t["output"].rsplit("/", 1)[-1] for k, t in tables.items()} == kpx.REQUIRED_FILENAMES
    assert set(kpx.REQUIRED_FILENAMES.values()) == {
        "kpx_generation_by_energy_2000_2025.csv",
        "kpx_generation_by_source_2000_2025.csv",
        "kpx_capacity_by_energy_2000_2025.csv"}
    assert all(t["output"].startswith("data/raw/kpx/") for t in tables.values())


def test_kpx_parser_synthetic_page(project):
    page = (FIX / "kpx_page_SYNTHETIC.html").read_text(encoding="utf-8")
    df = kpx.to_frame(project, "generation_by_energy", page, "f.html", "sha")
    assert set(df["year"]) == {2019, 2020}
    tot = df[(df["year"] == 2019) & (df["column_field"] == "c17")].set_index("label_normalised")["value"]
    assert tot["총계"] == 1115.0 and tot["풍력"] == 7.0          # thousands separator handled
    assert "총      계" in set(df["original_label_ko"])          # original label preserved
    assert "풍력Wind" in set(df["original_label_ko"])
    hdr = df.drop_duplicates("column_field").set_index("column_field")["column_header"]
    assert hdr["c2"] == "Hydro > Pumped-Storage" and hdr["c13"] == "Nuclear"
    ps = df[(df["year"] == 2020) & (df["column_field"] == "c1")]
    assert ps["value"].isna().all()                               # blank -> NA, not 0
    assert (df[df["label_normalised"] == "양수"]["kpx_category"] == "other_nonrenewable").all()
    assert set(df["unit"]) == {"GWh"}


def test_kpx_unit_change_detected(project):
    page = (FIX / "kpx_page_SYNTHETIC.html").read_text(encoding="utf-8").replace("GWh", "MWh")
    with pytest.raises(kpx.KPXParseError):
        kpx.to_frame(project, "generation_by_energy", page, "f", "s")


def test_kpx_no_rows_means_no_csv(project):
    class S:
        def request(self, *a, **k):
            r = requests.Response(); r.status_code = 200; r._content = b"<html>maintenance</html>"; r.encoding = "utf-8"
            return r
    res = kpx.download_table(project, "generation_by_energy", refresh=True, session=S())
    assert res.status == MANUAL
    assert not (project["root"] / project["sources"]["kpx"]["tables"]["generation_by_energy"]["output"]).exists()


def test_kpx_manual_import_requires_year(project, tmp_path):
    f = tmp_path / "export.csv"
    f.write_text("Classification,Total\n태양에너지,5\n", encoding="utf-8")
    with pytest.raises(kpx.KPXParseError):
        kpx.import_export(project, "generation_by_energy", f)
    r = kpx.import_export(project, "generation_by_energy", f, year=2021)
    assert r.status == DOWNLOADED
    out = pd.read_csv(project["root"] / project["sources"]["kpx"]["tables"]["generation_by_energy"]["output"])
    assert out.loc[0, "kpx_category"] == "solar" and out.loc[0, "retrieval_method"] == "manual_export_button"
    with pytest.raises(kpx.KPXParseError):                        # same year never silently replaced
        kpx.import_export(project, "generation_by_energy", f, year=2021)


def test_irena_unreachable_gives_manual_status(project):
    class S:
        def request(self, *a, **k):
            raise requests.ConnectTimeout("synthetic timeout")
    project["sources"]["http"].update({"retries": 1, "backoff_seconds": 0})
    r = irena.download(project, session=S())
    assert r.status == MANUAL and "instructions" in r.details


def test_irena_export_verification(project, tmp_path):
    parsed = irena.parse_export(project, FIX / "irena_export_SYNTHETIC.csv")
    assert set(parsed["year"]) == {1999, 2000, 2001}
    assert "Synthetica" not in parsed.to_string()                   # other country filtered
    assert (parsed["metric"].str.contains("Capacity")).all()        # generation metric excluded
    bad = tmp_path / "bad.csv"
    bad.write_text('"Country/area","Technology","Data Type","2000"\n"France","Solar photovoltaic","Electricity Installed Capacity (MW)","1"\n')
    with pytest.raises(irena.IRENAImportError):
        irena.parse_export(project, bad)
    nounit = tmp_path / "nounit.csv"
    nounit.write_text('"Country/area","Technology","Data Type","2000"\n"Republic of Korea","Solar photovoltaic","Electricity Installed Capacity","1"\n')
    with pytest.raises(irena.IRENAImportError):
        irena.parse_export(project, nounit)


def test_download_result_status_validation():
    with pytest.raises(ValueError):
        DownloadResult("x", "done")
