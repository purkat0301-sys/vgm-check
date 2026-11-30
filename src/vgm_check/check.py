"""SOLAS Method 2 VGM arithmetic: declared VGM vs tare + cargo + dunnage."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

ALIASES = {
    "container": ("container", "container_no", "container_id", "cntr", "unit_no", "box"),
    "tare": ("tare", "tare_kg", "tare_weight", "container_tare"),
    "cargo": ("cargo", "cargo_kg", "cargo_weight", "payload", "goods_weight", "net_cargo"),
    "dunnage": ("dunnage", "dunnage_kg", "packing", "packing_kg", "lashing", "other_weight"),
    "vgm": ("vgm", "declared_vgm", "verified_gross", "verified_gross_mass", "vgm_kg"),
    "method": ("method", "vgm_method", "solas_method"),
    "unit": ("unit", "uom", "weight_unit"),
}


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    container: str
    message: str

    def line(self) -> str:
        who = self.container or "list"
        return f"{who}: {self.level}: {self.code}: {self.message}"


def _dec(s: str | None) -> Decimal | None:
    if s is None:
        return None
    t = str(s).strip().replace(" ", "").replace(",", "")
    if t == "":
        return None
    try:
        return Decimal(t)
    except InvalidOperation:
        raise ValueError(f"not a number: {s!r}") from None


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        key = explicit.lower().replace(" ", "_")
        return lower.get(key) if explicit not in headers else explicit
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def parse_method(raw: str | None) -> str:
    """Return '1', '2', or '' if missing/unrecognised."""
    if raw is None:
        return ""
    t = re.sub(r"[\s\-_]", "", str(raw)).lower()
    if t in {"", "na", "n/a"}:
        return ""
    if t in {"1", "method1", "m1", "weighing"}:
        return "1"
    if t in {"2", "method2", "m2", "calculation", "calc"}:
        return "2"
    return "unknown"


def audit(path: Path, *, tolerance: Decimal = Decimal("0")) -> tuple[list[Finding], dict]:
    if tolerance < 0:
        raise ValueError("tolerance must be zero or positive")
    with _open(path) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"{path}: no header row")
        headers = list(reader.fieldnames)
        c_id = _col(headers, ALIASES["container"], None)
        c_tare = _col(headers, ALIASES["tare"], None)
        c_cargo = _col(headers, ALIASES["cargo"], None)
        c_dun = _col(headers, ALIASES["dunnage"], None)
        c_vgm = _col(headers, ALIASES["vgm"], None)
        c_meth = _col(headers, ALIASES["method"], None)
        c_unit = _col(headers, ALIASES["unit"], None)
        if c_id is None or c_vgm is None:
            raise ValueError(f"{path}: need container and vgm columns")
        findings: list[Finding] = []
        units: set[str] = set()
        seen: set[str] = set()
        rows = 0
        for i, rec in enumerate(reader, start=1):
            cid = (rec.get(c_id) or "").strip()
            if cid == "":
                continue
            rows += 1
            if cid in seen:
                findings.append(Finding("warning", "duplicate-container", cid, f"row {i}: container id already seen"))
            seen.add(cid)
            try:
                tare = _dec(rec.get(c_tare) if c_tare else None)
                cargo = _dec(rec.get(c_cargo) if c_cargo else None)
                dunnage = _dec(rec.get(c_dun) if c_dun else None)
                vgm = _dec(rec.get(c_vgm))
            except ValueError as e:
                findings.append(Finding("error", "bad-number", cid, f"row {i}: {e}"))
                continue
            method = parse_method(rec.get(c_meth) if c_meth else None)
            unit = ((rec.get(c_unit) or "").strip().lower() if c_unit else "")
            if unit:
                units.add(unit)
            if vgm is None:
                findings.append(Finding("error", "missing-vgm", cid, f"row {i}: declared VGM is empty"))
                continue
            if vgm <= 0:
                findings.append(Finding("error", "bad-vgm", cid, f"row {i}: declared VGM must be positive"))
            if tare is not None and tare < 0:
                findings.append(Finding("error", "bad-weight", cid, f"row {i}: tare is negative"))
            if cargo is not None and cargo < 0:
                findings.append(Finding("error", "bad-weight", cid, f"row {i}: cargo is negative"))
            if dunnage is not None and dunnage < 0:
                findings.append(Finding("error", "bad-weight", cid, f"row {i}: dunnage is negative"))
            if tare is not None and vgm < tare:
                findings.append(
                    Finding("error", "vgm-lt-tare", cid, f"row {i}: declared VGM {vgm} is less than tare {tare}")
                )
            if method == "unknown":
                findings.append(
                    Finding("warning", "unknown-method", cid, f"row {i}: method {rec.get(c_meth)!r} is not 1 or 2")
                )
            if method == "1":
                continue
            # Method 2, missing, or unrecognised: do the arithmetic when the parts are present.
            if method == "":
                findings.append(Finding("warning", "missing-method", cid, f"row {i}: VGM method is empty; treated as method 2"))
            if tare is None:
                findings.append(Finding("error", "missing-tare", cid, f"row {i}: tare is empty (needed for method 2)"))
                continue
            if cargo is None:
                findings.append(Finding("error", "missing-cargo", cid, f"row {i}: cargo is empty (needed for method 2)"))
                continue
            dun = dunnage if dunnage is not None else Decimal("0")
            computed = tare + cargo + dun
            delta = abs(vgm - computed)
            if delta > tolerance:
                findings.append(
                    Finding(
                        "error",
                        "vgm-mismatch",
                        cid,
                        f"row {i}: declared VGM {vgm} != tare {tare} + cargo {cargo} + dunnage {dun} (computed {computed}, delta {delta})",
                    )
                )
        if len(units) > 1:
            findings.append(
                Finding("error", "mixed-units", "list", f"weight units are mixed: {', '.join(sorted(units))}")
            )
        summary = {
            "rows": rows,
            "containers": len(seen),
            "errors": sum(1 for f in findings if f.level == "error"),
            "warnings": sum(1 for f in findings if f.level == "warning"),
        }
        return findings, summary
