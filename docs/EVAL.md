# How vgm-check was checked

The expected answers on the example files are ordinary sums, which the unit tests recompute with `Decimal`.

- `examples/vgm-clean.csv` has two containers whose declared VGM equals tare + cargo + dunnage. CI requires a clean report.
- `examples/vgm.csv` is built so that one container is 200 kg over the computed mass, one has a VGM below tare, one is missing cargo, and one agrees but has no method (a warning). CI diffs the full output.
- `--tolerance 200` is tested to swallow the 200 kg difference and still flag the larger one.
- A method-1 row is tested so that a declared VGM that would fail method-2 arithmetic is accepted, because method 1 is a weighing of the packed container, not a sum of the parts.
- 4 unit tests plus the CLI tests, on Python 3.10-3.13.

This is not a test against a terminal or a weighing certificate, and a clean run is not a SOLAS certificate.
