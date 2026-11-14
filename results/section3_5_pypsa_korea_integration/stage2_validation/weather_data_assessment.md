# Weather data assessment (Gate G2)

## 1. Weather files available locally
| File | Content | Usable? |
|---|---|---|
| PyPSA-KR `data/renewable_profiles/profile_csp.nc` | concentrated solar profile (pypsa-earth default output) | no: no solar PV or wind profiles |
| ERA5 cutout `korea-2018-era5` (required by PyPSA-KR config) | — | **absent** (`build_cutout: false`; not in any bundle) |
| pypsa-earth `bundle_cutouts_asia` | `cutout-2013-era5.nc` (Google Drive) | not downloaded; it is **2013**, so it is not the configured 2018 |

**The published configuration cannot be reproduced with local data.** No 2018 weather exists locally, and the
paper reportedly validated on 2023. No weather year was substituted or relabelled.

## 2. Public hourly datasets assessed
| Source | Access | Assessment |
|---|---|---|
| Copernicus CDS, ERA5 `reanalysis-era5-single-levels` | free account and API key | the standard route; **not essential** here (see §3) |
| Google ARCO-ERA5 (`gcp-public-data-arco-era5`, Zarr v3) | anonymous HTTPS (HTTP 200) | **rejected:** chunked one global field per hour (`chunks [1, 721, 1440]`). A one-year Korean extract of 5–9 variables would download every global chunk (order 100 GB+) |
| **Open-Meteo historical archive, `models=era5`** | no key; free for non-commercial use; CC BY 4.0; source Copernicus ERA5 | **used:** hourly ERA5 point series at ERA5's native 0.25° grid |
| NASA POWER (MERRA-2) | no key | not needed (different reanalysis, coarser) |
| KPG 193 (LDAPS 2022) | download page; licence to check | different year and format; not used |

## 3. Dataset used
- **Year: ERA5 2025**, the same year as the validation statistics. No substitution.
- **Points: 270.**
  - Onshore: 159 grid points at 0.25° inside PyPSA-KR's 56 onshore cluster regions, plus 4 region centroids for
    regions without a grid point.
  - Offshore: 107 grid points at 0.25° inside offshore regions within 40 km of the coast.
- **Variables:** global horizontal, direct and diffuse irradiance (W/m², hourly means), 2 m temperature, and 100 m
  wind speed (m/s).
- **Completeness:** 8,760 hours per point, no gaps (checked in `build_renewables.py`).
- **Download:** 27 requests of 10 points; about 90 MB on disk. The per-file SHA-256 manifest is
  `openmeteo_era5_2025_SHA256SUMS` (hash recorded in `data_inventory.csv`). One HTTP 429 (rate limit) was honoured
  with a pause.
- **Conversion:** atlite's own models applied to the point data:
  - PV: `CSi`, latitude-optimal orientation;
  - wind: `Vestas_V112_3MW` onshore and `NREL_ReferenceTurbine_5MW_offshore`, hub height 100 m.
- **Assumptions (stated, not tuned):**
  - albedo 0.2;
  - top-of-atmosphere irradiance from solar geometry;
  - solar position computed 30 min earlier, ERA5's convention for accumulated fields.
- **Time:** KST (UTC+9). The first 9 KST hours of 2025 (night) are filled from the last 9 UTC hours of 2025.

## 4. Independent checks against KPX 2025 (no calibration)
| Check | Result |
|---|---|
| Solar potential, 2025 capacity (30.35 GW), uncalibrated | 42.8 TWh, CF 16.1%; KPX observed 37.9 TWh. Potential exceeds observed by 13%, before curtailment. In the baseline, dispatched solar is 37.0 TWh (−2.4%) |
| Hourly solar shape (model available vs KPX traded solar, national, 3-hourly) | Pearson r = 0.95 (pre-registered minimum 0.85): **PASS** |
| Wind (onshore + offshore), 2025 capacity | potential 3.4 TWh vs KPX 3.67 TWh. Dispatched wind is under-predicted (−35% in the baseline). ERA5 onshore CF 13.7% vs the annual LP's effective 21.3%. The most likely causes are ERA5 smoothing of complex terrain and generic turbine curves; an unresolved bias |

## 5. Is CDS access essential?
No. Open-Meteo serves ERA5 itself, so the data are equivalent at the native resolution.

**Optional route (CDS setup, not used):**
- **Credentials:** register at <https://cds.climate.copernicus.eu>, accept the ERA5 licence, and put the API key in
  `~/.cdsapirc` (never committed).
- **Dataset:** `reanalysis-era5-single-levels`.
- **Variables:** `100m_u_component_of_wind`, `100m_v_component_of_wind`, `surface_solar_radiation_downwards`,
  `total_sky_direct_solar_radiation_at_surface`, `toa_incident_solar_radiation`, `surface_net_solar_radiation`,
  `2m_temperature`, `forecast_surface_roughness`, `geopotential` (for `atlite.Cutout`).
- **Area:** N 39.5, W 124, S 33, E 132; one year, hourly.
- **Size:** about 33 × 27 grid cells × 8,760 h × 9 variables × 4 B ≈ 0.3 GB uncompressed. That is small enough
  for this disk.
- **Use it for:** further years (weather-year sensitivity), or to build a native atlite cutout instead of point
  conversion.

## 6. Limitations
- One weather year (2025). Weather-year uncertainty is not sampled.
- Point sampling at 0.25° with cluster means. The siting within clusters is not resolved.
- Onshore wind is under-predicted. This is a material bias for any onshore-heavy 2035 portfolio, and is flagged.
