"""Download open datasets: WRI Global Power Plant Database v1.3 (CC BY 4.0) and geoBoundaries KOR ADM1 (CC BY 4.0)."""
from __future__ import annotations

import json
import sys
import zipfile

from fetch_common import RAW, guard_disk, now, record, session, sha256

SOURCES = [
    ("wri_gppd_v1_3", "https://wri-dataportal-prod.s3.amazonaws.com/manual/global_power_plant_database_v_1_3.zip",
     "WRI Global Power Plant Database v1.3 (plant locations and capacities; vintage ~2019-2021)", "World Resources Institute",
     "v1.3", "CC BY 4.0", "gppd/global_power_plant_database_v_1_3.zip"),
]


def main() -> int:
    guard_disk(5.0, 0.1)
    s = session()
    for did, url, desc, pub, ver, lic, rel in SOURCES:
        out = RAW / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        r = s.get(url, timeout=300)
        r.raise_for_status()
        out.write_bytes(r.content)
        with zipfile.ZipFile(out) as z:
            bad = z.testzip()
            z.extractall(out.parent)
        record({"dataset_id": did, "description": desc, "publisher": pub, "url": url, "local_path": str(out), "bytes": out.stat().st_size,
                "sha256": sha256(out), "access_date_utc": now(), "version": ver, "licence": lic,
                "integrity_check": f"HTTP {r.status_code}; zip CRC test: {'OK' if bad is None else 'FAILED ' + bad}", "notes": ""})
        print(did, "ok", out.stat().st_size)
    # geoBoundaries ADM1 for KOR: resolve the gbOpen API metadata, then the GeoJSON
    meta = s.get("https://www.geoboundaries.org/api/current/gbOpen/KOR/ADM1/", timeout=60).json()
    url = meta.get("gjDownloadURL")
    r = s.get(url, timeout=300)
    r.raise_for_status()
    out = RAW / "geoboundaries/geoBoundaries-KOR-ADM1.geojson"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(r.content)
    n = len(json.loads(r.content)["features"])
    record({"dataset_id": "geoboundaries_kor_adm1", "description": "geoBoundaries South Korea ADM1 (provinces/metropolitan cities)",
            "publisher": "geoBoundaries (William & Mary GeoLab)", "url": url, "local_path": str(out), "bytes": out.stat().st_size,
            "sha256": sha256(out), "access_date_utc": now(), "version": f"{meta.get('boundaryYearRepresented', '')} build {meta.get('buildDate', '')}",
            "licence": meta.get("boundaryLicense", "see metadata"), "integrity_check": f"HTTP {r.status_code}; {n} features parsed",
            "notes": f"source: {meta.get('boundarySource', '')}"})
    print("geoboundaries ok", n, meta.get("boundaryLicense"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
