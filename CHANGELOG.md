# Changelog

## 0.1.0 - 2026-12-01

- Check a VGM CSV: declared verified gross mass against tare + cargo + dunnage (method 2).
- `--tolerance`, `--strict`, `--format json`. Method 1 skips the sum and only rejects a VGM below tare.
- Zero runtime dependencies. Tests and example outputs are checked on Python 3.10-3.13.
