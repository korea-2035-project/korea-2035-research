# South Korea renewable electricity 2035: Phase 1 historical data infrastructure

This is the reproducible data pipeline for the UCL MSc essay *"Can South Korea Achieve Its
Target of 30% Renewable Electricity Generation by 2035? A Technological and Economic
Assessment."* Phase 1 builds the **observed 2000–2025 historical baseline** for renewable
**generation share**, capacity and net additions, with full provenance. It contains no forecasting
and no PyPSA modelling; those belong to later phases.

**Current status: `PARTIAL — official data retrieval outstanding`.**
- IRENA could not be reached from the build machine (PxWeb timeout, HTTP 403). Installed capacity
  therefore uses Ember's capacity series as a clearly flagged **interim** substitute until an
  official IRENA export is imported.
- Generation (Ember, 2000–2025) is complete.
- KPX validation tables are retrieved. Their by-energy detail exists only for 2018–2025.

See `results/validation_report.md` for the full status.

## Quick start (Intel macOS, tested on macOS 12.5 x86_64)

```bash
conda create -n korea2035 python=3.11 -y      # or: conda env create -f environment.yml
conda activate korea2035
pip install -e ".[dev]"

python scripts/run_phase1.py                   # full pipeline: download → process → windows → figures → pytest → validate
python scripts/run_phase1.py --notebook        # also execute notebooks/01_historical_baseline.ipynb
```

### Individual stages

```bash
python -m korea2035.cli download [--source ember|irena|kpx] [--refresh]
python -m korea2035.cli process     # processed CSVs + cross-source discrepancies
python -m korea2035.cli windows     # results/window_comparison.csv (+ trend regression)
python -m korea2035.cli figures     # results/figures/*.png|svg
python -m korea2035.cli validate    # integrity checks + results/validation_report.md
pytest
```

### Behaviour of `download`

- Each source reports one status: `downloaded`, `cached`, `manual_download_required` or `failed`.
- Re-runs are offline and idempotent. They use the archived originals.
- `--refresh` re-checks the publishers. It never overwrites an original: a changed file is stored
  under a new SHA-suffixed name and registered.

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Success. Missing non-mandatory sources produce an explicit `PARTIAL` banner. |
| `1` | A mandatory stage failed, e.g. Ember unavailable, an integrity failure, or a bad import. |
| `2` | Usage error |

## Manual imports

### IRENA (required to replace the interim capacity series)

1. Open https://pxweb.irena.org/ → IRENASTAT → *Power Capacity and Generation* → the electricity
   statistics table.
2. Make these selections:
   - Country/area = Republic of Korea
   - Technology = all
   - Data Type = *Electricity Installed Capacity (MW)*
   - Grid connection = All
   - Years = 1999 (if offered) through 2025
3. Save as *Comma-delimited with heading* (CSV) or Excel. Note the table ID and the "last updated"
   date.
4. Run:

   ```bash
   python -m korea2035.cli import-irena ~/Downloads/<export>.csv --table-id "<id>" --version "<last updated>"
   python scripts/run_phase1.py
   ```

The importer checks the country, metric, MW unit and years **before** archiving. IRENA then
automatically becomes the primary capacity source, and the Ember series is kept as a comparison.
If a verified 1999 value is present, 2000 net additions are also computed.

### KPX EPSIS (only if automated retrieval stops working)

KPX pages embed the full annual table in the page. `download` archives the official HTML unchanged
and parses it. If that fails:

1. Open the page.
   - by-energy pages: select the year.
   - 060101: select the start and end years.
2. Click **CSV** or **EXCEL**, then run:

```bash
python -m korea2035.cli import-kpx generation_by_energy <file> --year 2024   # one year per export
python -m korea2035.cli import-kpx capacity_by_energy  <file> --year 2024
python -m korea2035.cli import-kpx generation_by_source <file>               # one row per year
```

| Table | Page |
|---|---|
| 060102 generation by energy | https://epsis.kpx.or.kr/epsisnew/selectEkgeGepGesGrid.do?locale=eng&menuId=060102 |
| 060101 generation by source | https://epsis.kpx.or.kr/epsisnew/selectEkgeGepTotChart.do?locale=eng&menuId=060101 |
| 020702 capacity by energy | https://epsis.kpx.or.kr/epsisnew/selectEkfaFclFesGrid.do?locale=eng&menuId=020702 |

## Evidence chain

You can trace any result back to its official source:

**figure** (`results/figures/`) → **code** (`src/korea2035/figures.py`) → **processed CSV**
(`data/processed/`) → **original file** (`data/raw/...`, SHA-256 in `data/sources.csv`) →
**official URL** (`source_url` / `download_url` in `data/sources.csv`).

`results/output_manifest.json` records, for every stage:
- input and output SHA-256 hashes;
- the producing script;
- the Git revision;
- the run timestamp;
- the validation status.

## Repository layout

| Path | Contents |
|---|---|
| `config/` | `study.yaml` (years, windows, outputs, figures), `sources.yaml` (URLs, schema, HTTP policy), `technology_mapping.yaml` (label → category, renewable inclusion) |
| `src/korea2035/download/` | `ember.py`, `irena.py` (PxWeb discovery + manual import), `kpx.py` (page archive + parser + manual import) |
| `src/korea2035/processing/` | `generation.py`, `capacity.py`, `baseline.py` (baseline + windows + OLS) |
| `src/korea2035/validation/` | `schema.py`, `integrity.py`, `reconciliation.py`, `report.py` |
| `src/korea2035/provenance.py` | Hashing, never-overwrite archive, source register, output manifest |
| `data/raw/` | Publisher originals (git-ignored) and KPX consolidated CSVs (derived; git-ignored) |
| `data/processed/` | Generation, capacity, baseline, discrepancies |
| `data/supplemental_pre2000/` | Pre-2000 observations, descriptive only |
| `results/` | Figures, window comparison, tables, validation report, manifests |
| `research/` | Methodology, data dictionary, model-repository record |
| `references/` | `datasets.bib`, figure source notes |
| `tests/` | pytest suite. Fixtures are **synthetic** (`tests/fixtures/README.md`). |

## Licensing and publication safeguards

**Code:** MIT. **Data:** remain under publisher terms.

| Source | Licence status | Handling |
|---|---|---|
| Ember | CC-BY-4.0 | Raw file (≈16 MB) kept local because of its size |
| KPX | Redistribution rights not verified | Originals and consolidated CSVs are git-ignored and kept locally for audit |
| IRENA | Redistribution rights not verified | Same as KPX |

Before any public release:
- Confirm KPX/IRENA terms.
- Review `cross_source_discrepancies.csv`, which contains KPX values.

The repository is local only. Nothing has been pushed or published, and no DOI exists yet.

## Read the limitations

See `research/data_methodology.md`, §5:
- The 2025 Ember solar value may be provisional.
- Ember and KPX bioenergy differ materially.
- KPX-by-energy tables are utility-only (self-generation excluded).
- OLS trends are descriptive and are not forecasts.

The existing PyPSA repositories are recorded (not modified) in `research/model_repositories.md`.
