from decimal import Decimal
from pathlib import Path
from vgm_check.check import audit

EX = Path(__file__).resolve().parents[1] / "examples"


def codes(findings):
    return {f.code for f in findings}


def test_clean():
    findings, summary = audit(EX / "vgm-clean.csv")
    assert findings == []
    assert summary["rows"] == 2


def test_messy():
    findings, _ = audit(EX / "vgm.csv")
    c = codes(findings)
    assert "vgm-mismatch" in c
    assert "vgm-lt-tare" in c
    assert "missing-cargo" in c
    assert "missing-method" in c


def test_tolerance_swallows_small_delta():
    findings, _ = audit(EX / "vgm.csv", tolerance=Decimal("200"))
    # TCLU delta is 200, so that mismatch is within tolerance; FCIU is not.
    by = {f.container: f.code for f in findings if f.code == "vgm-mismatch"}
    assert "TCLU7654321" not in by
    assert "FCIU1111111" in by


def test_method_one_skips_sum():
    from pathlib import Path
    import tempfile
    text = "container,tare_kg,cargo_kg,vgm,method\nMSCU1,2200,10000,99999,1\n"
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
        fh.write(text)
        path = Path(fh.name)
    findings, _ = audit(path)
    assert findings == []  # method 1: no arithmetic, and 99999 > tare
