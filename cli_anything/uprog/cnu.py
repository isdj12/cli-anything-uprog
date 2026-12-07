"""Parser and generator for Bolid UProg .cnu configuration files."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .core import DEFAULT_PATHS, UProgError

ROW_WIDTH = 32


def based_path(path: str | None = None) -> Path:
    """Locate BASED.CNU from explicit path, UPROG_PATH, or default UProg dirs."""
    candidates: list[Path] = []
    if path:
        p = Path(path)
        candidates.append(p / "BASED.CNU" if p.is_dir() else p)

    env_exe = os.environ.get("UPROG_PATH")
    if env_exe:
        candidates.append(Path(env_exe).parent / "BASED.CNU")

    for exe in DEFAULT_PATHS:
        candidates.append(Path(exe).parent / "BASED.CNU")

    for candidate in candidates:
        if candidate.is_file():
            return candidate
        if candidate.parent.is_dir():
            for child in candidate.parent.iterdir():
                if child.name.upper() == candidate.name.upper() and child.is_file():
                    return child

    raise UProgError(
        "BASED.CNU not found. Pass --based or set UPROG_PATH environment variable."
    )


def _read(path: Path) -> str:
    if not path.is_file():
        raise UProgError(f"File not found: {path}")
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _int(text: str | None, default: int = 0) -> int:
    if text is None:
        return default
    try:
        return int(text.strip())
    except ValueError:
        return default


def _section(raw: dict[str, Any]) -> dict[str, Any]:
    fields: dict[str, str] = raw["fields"]
    counted = sum(1 for k in fields if k.startswith("Line") and k[4:].isdigit())
    line_count = _int(fields.get("LineCount"), 0) or counted

    return {
        "section": raw["section"],
        "device_type": _int(fields.get("DeviceType")),
        "device_version": _int(fields.get("DeviceVersion")),
        "address": _int(fields.get("Address"), 1),
        "length": _int(fields.get("LengthConfiguration")),
        "line_count": line_count,
        "fields": fields,
    }


def load(path: str | Path) -> list[dict[str, Any]]:
    """Parse all device sections from a .cnu or BASED.CNU file."""
    text = _read(Path(path))
    devices: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith((";", "#")):
            continue
        if line.startswith("[") and line.endswith("]"):
            if current is not None:
                devices.append(_section(current))
            current = {"section": line[1:-1].strip(), "fields": {}}
            continue
        if current is not None and "=" in line:
            key, _, val = line.partition("=")
            current["fields"][key.strip()] = val.strip()

    if current is not None:
        devices.append(_section(current))
    return devices


def templates(
    based: str | None = None,
    device_type: int | None = None,
) -> list[dict[str, Any]]:
    """List device templates available in BASED.CNU."""
    rows = load(based_path(based))
    if device_type is not None:
        rows = [t for t in rows if t["device_type"] == device_type]
    return [
        {
            "section": t["section"],
            "device_type": t["device_type"],
            "device_version": t["device_version"],
            "address": t["address"],
            "length": t["length"],
            "line_count": t["line_count"],
        }
        for t in rows
    ]


def device(
    device_type: int,
    address: int = 1,
    version: int | None = None,
    length: int = 145,
    based: str | None = None,
) -> dict[str, Any]:
    """Build a device configuration dict from BASED.CNU template or defaults."""
    if not 1 <= address <= 127:
        raise UProgError(f"RS-485 address must be in 1..127 (got {address}).")

    tpl_fields: dict[str, str] | None = None
    try:
        for tpl in load(based_path(based)):
            if tpl["device_type"] == device_type:
                if version is None or tpl["device_version"] == version:
                    tpl_fields = dict(tpl["fields"])
                    break
                if tpl_fields is None:
                    tpl_fields = dict(tpl["fields"])
    except UProgError:
        if based:
            raise

    if tpl_fields is not None:
        tpl_fields["DeviceType"] = str(device_type)
        if version is not None:
            tpl_fields["DeviceVersion"] = str(version)
        tpl_fields["Address"] = str(address)
        return _section({"section": str(address), "fields": tpl_fields})

    ver = version if version is not None else 100
    total = max(length, 1)
    fields: dict[str, str] = {
        "DeviceType": str(device_type),
        "DeviceVersion": str(ver),
        "Address": str(address),
        "NewConfiguration": "1",
        "LengthConfiguration": str(total),
    }
    rows: list[list[int]] = []
    remaining = total
    while remaining > 0:
        chunk = min(ROW_WIDTH, remaining)
        rows.append([0] * chunk)
        remaining -= chunk

    for idx, row in enumerate(rows, start=1):
        fields[f"Line{idx}"] = "  ".join(str(b) for b in row) + "  "
    fields["LineCount"] = str(len(rows))
    return _section({"section": str(address), "fields": fields})


def dump(devices: list[dict[str, Any]]) -> str:
    """Serialize device sections into UProg .cnu INI format."""
    blocks: list[str] = [""]
    for idx, dev in enumerate(devices, start=1):
        section = str(dev.get("section") or idx)
        blocks.append(f"[{section}]")
        for key, val in dev["fields"].items():
            blocks.append(f"{key}={val}")
        blocks.append("")
    return "\r\n".join(blocks)


def save(path: str | Path, devices: list[dict[str, Any]]) -> Path:
    """Write device sections to a .cnu file using Windows CRLF line endings."""
    out = Path(path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(dump(devices).encode("cp1251", errors="replace"))
    return out


def create(
    output: str | Path,
    device_type: int,
    address: int = 1,
    version: int | None = None,
    based: str | None = None,
    append: bool = False,
) -> dict[str, Any]:
    """Create or append a device section in a .cnu file."""
    target = Path(output).expanduser()
    existing = load(target) if (append and target.is_file()) else []

    dev = device(
        device_type=device_type,
        address=address,
        version=version,
        based=based,
    )
    dev["section"] = str(len(existing) + 1)
    existing.append(dev)
    saved = save(target, existing)
    return {
        "path": str(saved),
        "devices": len(existing),
        "added": {
            "section": dev["section"],
            "device_type": dev["device_type"],
            "device_version": dev["device_version"],
            "address": dev["address"],
            "length": dev["length"],
            "line_count": dev["line_count"],
        },
    }
