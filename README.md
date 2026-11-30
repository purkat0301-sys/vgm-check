> **Need to check that the verified gross mass on a shipping file equals the tare plus the cargo plus the dunnage, before the cut-off? Start here.**
> vgm-check reads a container CSV, adds those weights with `Decimal`, and compares the total with the declared VGM. It is an arithmetic check, not a SOLAS certificate.

<div align="center">

# vgm-check

**Does the declared VGM equal tare + cargo + dunnage?**

[![CI](https://github.com/purkat0301-sys/vgm-check/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/vgm-check/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/messy.svg" alt="vgm-check reporting a declared VGM that does not match the sum, a VGM below tare, missing cargo, and a missing method" width="900">

<sub>Real output on the fictional file in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

SOLAS method 2 is a sum: container tare, plus cargo, plus packing and dunnage. A typo in any of those cells, or a declared VGM copied from an earlier booking, will not jump out of a spreadsheet. vgm-check is a local check on that CSV. It does not weigh anything and it does not sign a declaration.

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/vgm-check

vgm-check vgm.csv
vgm-check vgm.csv --tolerance 50
```

Default columns (with aliases): `container`, `tare` / `tare_kg`, `cargo` / `cargo_kg`, optional `dunnage` (treated as 0 if omitted), `vgm`, optional `method` and `unit`.

## What it checks

| Code | Meaning |
|---|---|
| `vgm-mismatch` | Declared VGM is further from tare + cargo + dunnage than `--tolerance` (method 2, or when the method is missing) |
| `vgm-lt-tare` | Declared VGM is less than the container tare |
| `missing-vgm`, `missing-tare`, `missing-cargo` | A required cell is empty |
| `bad-vgm`, `bad-weight`, `bad-number` | A non-positive VGM, a negative weight, or a cell that is not a number |
| `mixed-units` | The optional unit column uses more than one unit in the same file (no conversion in 0.1.0) |
| `missing-method` | Warning: the method is empty, so the row is treated as method 2 |
| `unknown-method` | Warning: the method is not 1 or 2 |
| `duplicate-container` | Warning: the same container id appears twice |

Method 1 (weighing the packed container) skips the sum and only reports a VGM below tare, because the parts are not the source of the figure.

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` usage or read error.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/vgm-check
- run: vgm-check vgm.csv
```

## Limitations

- There is no unit conversion (kg vs lb) in 0.1.0; weights are compared as written.
- Cargo is taken from a single cell, not summed from a packing list.
- A clean report is not a Verified Gross Mass certificate and is not legal advice.
- Tested on made-up files, not on a live terminal extract.

## Compared with other options

A GitHub search on 2026-12-01 found no dedicated VGM arithmetic CLI. Carrier and terminal portals check a declaration they already hold; vgm-check is a local sum on your CSV, before you send it.

Related: [pack-csv](https://github.com/purkat0301-sys/pack-csv), [incoterm-check](https://github.com/purkat0301-sys/incoterm-check).

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
