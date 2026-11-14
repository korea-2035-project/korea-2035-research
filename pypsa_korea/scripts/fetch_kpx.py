"""Download KPX public file datasets from data.go.kr (no login; the portal's check-limit is honoured; stops on CAPTCHA).

Datasets: 15065266 hourly national demand; 15065269 hourly solar/wind by region; 15065387 hourly generation.
"""
from __future__ import annotations

import json
import re
import sys

from fetch_common import RAW, guard_disk, now, record, session, sha256

DATASETS = {"15065266": "KPX hourly national electricity demand (MWh)",
            "15065269": "KPX hourly solar and wind generation by region (MWh)",
            "15065387": "KPX hourly generation (MWh)"}


def fetch(pk: str, s) -> dict:
    page = s.get(f"https://www.data.go.kr/data/{pk}/fileData.do", timeout=60).text
    title = re.search(r"<title>([^|<]+)", page).group(1).strip()
    m = re.search(r"fn_fileDataDown\('(\d+)',\s*'([^']+)',\s*'([^']*)',\s*'(\d+)',\s*'(\d+)'\)", page)
    if not m:
        return {"pk": pk, "status": "failed: download descriptor not found"}
    r = s.post("https://www.data.go.kr/tcs/dss/selectFileDataDownload.do", timeout=60,
               data={"publicDataDetailPk": m.group(2), "publicDataPk": pk, "atchFileId": m.group(3),
                     "fileDetailSn": m.group(4), "publicDataTyCode": "PR0051"})
    j = json.loads(r.text)
    if not j.get("status"):
        return {"pk": pk, "status": f"failed: portal refused ({j.get('error')})"}
    lim = s.post("https://www.data.go.kr/cmm/cmm/check-limit.json", timeout=60,
                 data={"atchFileId": j["atchFileId"], "fileDetailSn": j["fileDetailSn"]}).json()
    if lim.get("needCaptcha"):
        return {"pk": pk, "status": "STOPPED: portal requested CAPTCHA (manual download required)"}
    name = j["dataSetFileDetailInfo"]["dataNm"]
    f = s.get("https://www.data.go.kr/cmm/cmm/fileDownload.do", timeout=300,
              params={"atchFileId": j["atchFileId"], "fileDetailSn": j["fileDetailSn"], "dataNm": name})
    ext = "xlsx" if f.content[:2] == b"PK" else "csv"
    out = RAW / "kpx" / f"datagokr_{pk}.{ext}"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(f.content)
    enc = "binary"
    if ext == "csv":
        for e in ("utf-8-sig", "cp949"):
            try:
                txt = f.content.decode(e)
                enc = e
                break
            except UnicodeDecodeError:
                txt = None
        ok = txt is not None and len(txt.splitlines()) > 10
    else:
        ok = True
    record({"dataset_id": f"kpx_datagokr_{pk}", "description": DATASETS.get(pk, title), "publisher": "Korea Power Exchange (KPX) via data.go.kr",
            "url": f"https://www.data.go.kr/data/{pk}/fileData.do", "local_path": str(out), "bytes": out.stat().st_size,
            "sha256": sha256(out), "access_date_utc": now(), "version": f"{title} ({name})",
            "licence": "data.go.kr public file data; usage per portal terms (check landing page)",
            "integrity_check": f"HTTP {f.status_code}; decoded as {enc}; >10 lines: {ok}", "notes": ""})
    return {"pk": pk, "status": "downloaded", "path": str(out), "title": title, "encoding": enc}


def main() -> int:
    guard_disk(5.0, 0.2)
    s = session()
    for pk in (sys.argv[1:] or list(DATASETS)):
        print(fetch(pk, s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
