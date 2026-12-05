"""Parser and generator for Bolid UProg .cnu configuration files."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .core import DEFAULT_PATHS, UProgError

ROW_WIDTH = 32


def find_based(path: str | None = None) -> Path:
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
        # Case-insensitive check on non-Windows filesystems
        if candidate.parent.is_dir():
            for child in candidate.parent.iterdir():
                if child.name.upper() == candidate.name.upper() and child.is_file():
                    return child

    raise UProgError(
        "BASED.CNU not found. Pass --based or set UPROG_PATH environment variable."
    )


def _read_text(path: Path) -> str:
    if not path.is_file():
        raise UProgError(f"File not found: {path}")
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def parse_file(path: str | Path) -> list[dict[str, Any]]:
    """Parse all device sections from a .cnu or BASED.CNU file."""
    text = _read_text(Path(path))
    devices: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith((";", "#")):
            continue
        if line.startswith("[") and line.endswith("]"):
            if current is not None:
                devices.append(_finalize_section(current))
            current = {"section": line[1:-1].strip(), "fields": {}}
            continue
        if current is not None and "=" in line:
            key, _, val = line.partition("=")
            current["fields"][key.strip()] = val.strip()

    if current is not None:
        devices.append(_finalize_section(current))
    return devices


def _parse_int(text: str | None, default: int = 0) -> int:
    if text is None:
        return default
    try:
        return int(text.strip())
    except ValueError:
        return default


def _finalize_section(raw: dict[str, Any]) -> dict[str, Any]:
    fields: dict[str, str] = raw["fields"]
    line_count = _parse_int(fields.get("LineCount"), 0)
    lines: list[str] = []
    for idx in range(1, line_count + 1):
        key = f"Line{idx}"
        if key in fields:
            lines.append(fields[key])

    return {
        "section": raw["section"],
        "device_type": _parse_int(fields.get("DeviceType")),
        "device_version": _parse_int(fields.get("DeviceVersion")),
        "address": _parse_int(fields.get("Address"), 1),
        "length": _parse_int(fields.get("LengthConfiguration")),
        "line_count": line_count or len(lines),
        "fields": fields,
    }


def list_templates(
    based_path: str | None = None,
    device_type: int | None = None,
) -> list[dict[str, Any]]:
    """List device templates available in BASED.CNU."""
    resolved = find_based(based_path)
    templates = parse_file(resolved)
    if device_type is not None:
        templates = [t for t in templates if t["device_type"] == device_type]
    return [
        {
            "section": t["section"],
            "device_type": t["device_type"],
            "device_version": t["device_version"],
            "address": t["address"],
            "length": t["length"],
            "line_count": t["line_count"],
        }
        for t in templates
    ]


def build_device(
    device_type: int,
    address: int = 1,
    version: int | None = None,
    length: int = 145,
    based_path: str | None = None,
) -> dict[str, Any]:
    """Build a device configuration dict from BASED.CNU template or defaults."""
    if not 1 <= address <= 127:
        raise UProgError(f"RS-485 address must be in 1..127 (got {address}).")

    template_fields: dict[str, str] | None = None
    try:
        resolved = find_based(based_path)
        for tpl in parse_file(resolved):
            if tpl["device_type"] == device_type:
                if version is None or tpl["device_version"] == version:
                    template_fields = dict(tpl["fields"])
                    break
                if template_fields is None:
                    template_fields = dict(tpl["fields"])
    except UProgError:
        if based_path:
            raise

    if template_fields is not None:
        template_fields["DeviceType"] = str(device_type)
        if version is not None:
            template_fields["DeviceVersion"] = str(version)
        template_fields["Address"] = str(address)
        return _finalize_section({"section": str(address), "fields": template_fields})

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
    return _finalize_section({"section": str(address), "fields": fields})


def format_cnu(devices: list[dict[str, Any]]) -> str:
    """Serialize device sections into UProg .cnu INI format."""
    blocks: list[str] = [""]
    for idx, dev in enumerate(devices, start=1):
        section = str(dev.get("section") or idx)
        blocks.append(f"[{section}]")
        for key, val in dev["fields"].items():
            blocks.append(f"{key}={val}")
        blocks.append("")
    return "\r\n".join(blocks)


def write_file(path: str | Path, devices: list[dict[str, Any]]) -> Path:
    """Write device sections to a .cnu file using Windows CRLF line endings."""
    out = Path(path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    content = format_cnu(devices)
    out.write_bytes(content.encode("cp1251", errors="replace"))
    return out


def create_board(
    output: str | Path,
    device_type: int,
    address: int = 1,
    version: int | None = None,
    based_path: str | None = None,
    append: bool = False,
) -> dict[str, Any]:
    """Create or append a device section in a .cnu file."""
    target = Path(output).expanduser()
    existing: list[dict[str, Any]] = []
    if append and target.is_file():
        existing = parse_file(target)

    dev = build_device(
        device_type=device_type,
        address=address,
        version=version,
        based_path=based_path,
    )
    dev["section"] = str(len(existing) + 1)
    existing.append(dev)
    saved = write_file(target, existing)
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

