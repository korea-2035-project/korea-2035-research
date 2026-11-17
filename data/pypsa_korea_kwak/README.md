# Kwak PyPSA-Korea input files

## Provenance
| Item | Value |
|---|---|
| Origin | PyPSA-Korea input data associated with Kwak et al.; shared by the research supervisor by Outlook attachment. The files are described as only accessible within Korea |
| Date received | 2026-11-17 (file modification dates: costs 2026-09-08, power plants 2026-10-27, demand 2026-10-08) |
| Copies | Placed here unchanged from `~/Downloads/Kor database` (identical to `Kor database 2` and `Kor database.zip`) |
| Permitted use and redistribution | **To be confirmed with the supervisor.** Until confirmed, the CSVs are kept local and git-ignored, as for the KPX/EPSIS originals. Only this README and `SHA256SUMS` are committed |

## Files and SHA-256
| File | Bytes | SHA-256 |
|---|---:|---|
| `custom_powerplants.csv` | 25,178 | `12e0df44fa474d2de1361b28c43b0ec040a32ff2eb6faa333910aac86a6febd4` |
| `demand_profiles_KR_2023.csv` | 48,271,167 | `8472211bd3934906b5730f5bb8369a6839ac384ee744878f881386dac09623f1` |
| `costs(as KPX official DB).csv` | 8,667 | `0b57804d47a6620111705fcc738eb37b35b7066c00bdc89494acce59fa0164a3` |

## Contents

### `custom_powerplants.csv`
pypsa-earth / powerplantmatching format. There are 161 rows:
- 160 units;
- one `CCGT_CCS` row and one `CCGT_scrubber` row of 0 MW.

| Column | Meaning |
|---|---|
| `Name`, `Fueltype`, `Technology`, `Set` | plant name; fuel (CCGT, Hard Coal, Nuclear, Hydro, Oil, Bioenergy, Waste, Other); technology (CCGT, Run-Of-River, Pumped Storage); PP/Store |
| `Capacity` | MW (gross) |
| `Efficiency`, `Duration`, `Volume_Mm3`, `DamHeight_m`, `StorageCapacity_MWh` | mostly empty or 0 |
| `DateIn`, `DateRetrofit`, `DateOut` | decimal years |
| `lat`, `lon` | WGS84 |
| `EIC`, `projectID` | identifiers from GBPT, GPD, GGPT, GEO and KPX |
| `bus` | bus ID in Kwak's network. It is **not** the PyPSA-KR 5c20b27 base-network numbering (see the audit) |

- **Coverage:** South Korea, thermal, nuclear and hydro only. There are no solar or wind units.

### `demand_profiles_KR_2023.csv`
- **Format:** hourly load in MW, 8,760 rows × 462 bus columns. The columns are Kwak-network bus IDs, with no
  coordinates.
- **Timestamps:** 2018-01-01 00:00 to 2018-12-31 23:00, despite "2023" in the file name.
- **Annual total:** 553.1 TWh.

### `costs(as KPX official DB).csv`
- **Format:** pypsa-earth `costs.csv` format, with columns `technology, year, parameter, value, unit`. It has 206 rows
  and every row is labelled year 2035.
- **Currency:** mostly EUR, with some USD. The price year is not stated.
- **Origin of values:**
  - 157 rows are identical to the default pypsa-earth v0.3.0 `data/costs.csv` (DEA and others, 2030);
  - 37 rows are modified;
  - 12 rows are added.
- **Caveat:** despite the file name, most values are generic, non-Korean defaults.

## Audit
See `results/section3_5_pypsa_korea_integration/stage3_kwak_inputs/`, produced by
`pypsa_korea/scripts/audit_kwak_inputs.py`. The original files are never edited.
