# Kwak PyPSA-Korea input files

Original input data for PyPSA-Korea (PyPSA-KR, https://github.com/RogerKwak/PyPSA-KR, MIT-licensed code), provided by
Dr Kyuil Kwak. The files are kept **byte-for-byte unchanged**. Any processed versions are written elsewhere
(`results/section3_5_pypsa_korea_integration/stage3_kwak_inputs/`), and nothing in this folder is ever edited.

## Provenance and permission
| Item | Record |
|---|---|
| Provider | Dr Kyuil Kwak (author of PyPSA-KR / PyPSA-Korea) |
| How received | Outlook e-mail attachment, forwarded to the researcher. Copies are in `~/Downloads/Kor database`, and identical copies are in `Kor database 2` and `Kor database.zip` |
| Date received | 2026-11-17 |
| File dates (as received) | costs 2026-09-08; power plants 2026-10-27; demand 2026-10-08 |
| Redistribution permission | Dr Kwak explicitly confirmed redistribution rights for all three files, as reported by the researcher and recorded here on 2026-11-17 |
| Evidence of permission | The researcher's correspondence with Dr Kwak, which is not stored in this repository. **To complete:** the date of Dr Kwak's message, and an archived copy or reference in the researcher's records |
| Scope of permission | Dr Kwak's permission covers his own compilation and any modifications. It **does not override** third-party terms on the underlying data (see below) |

## Attribution and third-party sources
When reusing these files, cite Dr Kyuil Kwak / PyPSA-KR together with the underlying sources.

| File | Underlying sources (from the file contents) | Licence status |
|---|---|---|
| `custom_powerplants.csv` | Unit `projectID`s reference: KPX (117 units), WRI Global Power Plant Database "GPD" (101), Global Energy Monitor trackers (GGPT 51, GCPT 21, GHPT 13, GNPT 7, GBPT 4), Global Energy Observatory "GEO" (51), and custom/supplement entries (3) | GPPD: CC BY 4.0. GEM trackers: CC BY 4.0. GEO and KPX: **redistribution terms not verified** |
| `demand_profiles_KR_2023.csv` | Not stated in the file. Probably derived from KPX hourly demand (unconfirmed) | **Not verified.** Ask Dr Kwak for the source and year |
| `costs(as KPX official DB).csv` | 157 of 206 rows are identical to pypsa-earth v0.3.0 `data/costs.csv` (DEA technology data and others; pypsa-earth `data/*` is CC BY 4.0). 37 rows are modified and 12 added, from a source not stated (the file name says "KPX official DB") | Default rows: CC BY 4.0, with attribution to the PyPSA-Earth/PyPSA-Eur authors. Modified rows: **source not verified** |

## Files and SHA-256
Verified identical to the originals in `~/Downloads/Kor database` on 2026-11-17 (`shasum -a 256 -c SHA256SUMS`).

| File | Bytes | SHA-256 |
|---|---:|---|
| `custom_powerplants.csv` | 25,178 | `12e0df44fa474d2de1361b28c43b0ec040a32ff2eb6faa333910aac86a6febd4` |
| `demand_profiles_KR_2023.csv` | 48,271,167 | `8472211bd3934906b5730f5bb8369a6839ac384ee744878f881386dac09623f1` |
| `costs(as KPX official DB).csv` | 8,667 | `0b57804d47a6620111705fcc738eb37b35b7066c00bdc89494acce59fa0164a3` |

## Descriptions

### `custom_powerplants.csv`
pypsa-earth / powerplantmatching format, with 161 rows:
- 160 units;
- one `CCGT_CCS` row and one `CCGT_scrubber` row of 0 MW.

| Column | Meaning |
|---|---|
| `Name`, `Fueltype`, `Technology`, `Set` | plant name; fuel (CCGT, Hard Coal, Nuclear, Hydro, Oil, Bioenergy, Waste, Other); technology (CCGT, Run-Of-River, Pumped Storage); PP/Store |
| `Capacity` | MW (gross) |
| `Efficiency`, `Duration`, `Volume_Mm3`, `DamHeight_m`, `StorageCapacity_MWh` | mostly empty or 0 |
| `DateIn`, `DateRetrofit`, `DateOut` | decimal years |
| `lat`, `lon` | WGS84 |
| `EIC`, `projectID` | source identifiers |
| `bus` | bus ID in Kwak's network |

- **Coverage:** South Korea; thermal, nuclear and hydro only. There is no solar or wind.

### `demand_profiles_KR_2023.csv`
- **Format:** hourly load in MW, 8,760 rows × 462 columns. Each column is a bus ID in Kwak's network, with no
  coordinates.
- **Timestamps:** 2018-01-01 00:00 to 2018-12-31 23:00.
- **Annual total:** 553.1 TWh; peak 92.1 GW.

### `costs(as KPX official DB).csv`
- **Format:** pypsa-earth `costs.csv` format (`technology, year, parameter, value, unit`). It has 206 rows, all
  labelled year 2035.
- **Currency:** mostly EUR, with some USD. The price year is not stated.

## Known data-quality and compatibility limitations
These come from the audit in `results/section3_5_pypsa_korea_integration/stage3_kwak_inputs/input_audit.csv`.

1. **Power plants: the data reconcile.** There are 160 units, 122.0 GW in total. Units in service in 2025 match KPX
   2025 capacity:

   | Technology | Difference from KPX 2025 |
   |---|---|
   | nuclear | 0.0% |
   | coal | +1.9% |
   | LNG | −6.1% |
   | oil | −9.5% |
   | hydro | −1.2% |
   | pumped storage | 0.0% |

   The siting differs from the Stage Two siting used here: about 24% of coal and 21% of LNG capacity sits in
   different clusters.
2. **Demand: the year is unresolved.** The file name says 2023, but the timestamps are 2018. The weekday and public
   holiday pattern fits the 2020 calendar best (`demand_calendar_test.csv`). The annual total, 553.1 TWh, does not
   match the KPX sales total for any of those years (2018: 526.2; 2020: 509.3; 2023: 546.0).
3. **Bus IDs do not follow PyPSA-KR 5c20b27 numbering.** The median distance from a plant to the bus with the same ID
   is 178 km, against 2.6 km to the nearest bus. As a result:
   - the spatial split of demand cannot be mapped to the 56-cluster network without Kwak's bus table;
   - plants can be mapped, using their coordinates.
4. **Costs: not an independent KPX dataset.** Most entries are generic pypsa-earth technology assumptions. For
   example, offshore wind is 1,734 EUR/kW, against the project's Korean offshore median of 4,550 USD/kW. The file
   must not be described as verified Korea-specific KPX costs. It is not used for any headline result.
5. **Kwak's original baseline cannot be reproduced** from these files alone. That would need his network/bus table,
   configuration and workflow.
