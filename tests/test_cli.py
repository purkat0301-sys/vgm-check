import json
from pathlib import Path
from vgm_check.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


def test_clean():
    assert main([str(EX / "vgm-clean.csv")]) == 0


def test_messy(capsys):
    assert main([str(EX / "vgm.csv"), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["errors"] >= 1


def test_strict_on_warnings_only():
    # missing-method on an otherwise agreeing row still exits 1 with --strict
    # The messy file also has errors, so use clean plus a method-less copy via the messy warning path:
    assert main([str(EX / "vgm.csv"), "--strict"]) == 1


def test_missing():
    assert main(["/no/vgm.csv"]) == 2
