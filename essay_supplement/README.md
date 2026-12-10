# Essay supplement (`data/`, `code/` and `figures/`)

This folder holds the files that the essay's appendices cite, exactly as they were supplied with the essay.

When an appendix mentions `data/…` or `code/…`, look in `essay_supplement/data/…` or `essay_supplement/code/…`.

| Folder | Contents |
|---|---|
| `data/` | The appendix datasets. Files are named by appendix: `A1`–`A8` (Appendix A), `B1`–`B8` (Appendices B and E), `C1`–`C7` (Appendix C), `D1`–`D11` (Appendix D), `F1` (numerical consistency audit) and `G1` (missing evidence). `Appendix_tables_publication_ready.md` shows the tables in readable form. |
| `code/` | Copies of the model and economics code used for the essay. Their SHA-256 hashes are in `data/C3_code_manifest.csv`. The working versions are in `src/korea2035/` and `scripts/`. |
| `figures/` | Figures 1 and 2 as printed in the essay. |

For which file supports which figure or table, see Section 2 of the [main README](../README.md).
