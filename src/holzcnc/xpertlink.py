"""Evidence from XpertMILL. No conversion to machine commands or live positions."""
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
import tempfile
from typing import Protocol

from .usb_capture import Transfer, read_capture


class TraceSource(Protocol):
    def events(self) -> tuple[Transfer, ...]: ...


class ProtocolDecoder(Protocol):
    """Implement per verified function. Preserve frame references and unknown data."""
    def decode(self, trace: TraceSource) -> list["Observation"]: ...


@dataclass(frozen=True)
class Observation:
    frames: tuple[int, ...]
    field: str
    value: str
    unit: str | None
    source: str
    evidence: str


@dataclass(frozen=True)
class Recording:
    file: Path
    bus: int
    device: int
    packets: tuple[Transfer, ...]

    start_ms: int = 0
    end_ms: int = 0

    @classmethod
    def load(cls, file, bus, device, start_ms=0, end_ms=0):
        return cls.select(file, read_capture(file), bus, device, start_ms, end_ms)

    @classmethod
    def select(cls, file, packets, bus, device, start_ms=0, end_ms=0):
        selected = tuple(p for p in packets if (p.bus, p.device) == (bus, device))
        if not selected:
            raise ValueError("Keine Pakete für diesen Bus und diese Geräteadresse.")
        if start_ms or end_ms:
            origin = packets[0].ns
            selected = tuple(p for p in selected if start_ms*10**6 <= p.ns-origin
                             and (not end_ms or p.ns-origin < end_ms*10**6))
            if not selected:
                raise ValueError("Keine Pakete im gewählten Zeitfenster.")
        return cls(file, bus, device, selected, start_ms, end_ms)

    def events(self):
        return self.packets

    def summary(self):
        first, last = self.packets[0], self.packets[-1]
        errors = sum(p.event == "E" or p.status not in (0, None) for p in self.packets)
        jumps = sum(b.ns < a.ns for a, b in zip(self.packets, self.packets[1:]))
        return (f"{self.file.name} · Bus {self.bus}, Gerät {self.device} · "
                f"ab {self.start_ms} ms bis {str(self.end_ms)+' ms' if self.end_ms else 'Ende'} · "
                f"{len(self.packets)} Pakete · {(last.ns-first.ns)/1e9:.3f} s · "
                f"{errors} USB-Fehler · {jumps} Zeitsprünge")


class ControllerInfoDecoder:
    """L02f: only matched, adjacent VirtualBox control-IN pairs on one device."""
    _fields = {
        "c0a0140010000800": ("SF-C2 Seriennummer", ""),
        "c0a0100000004000": ("XpertLink Firmware", "XpertLink Firmware "),
        "c0a0100001004000": ("XpertLink Board", "XpertLink Board "),
        "c0a0100002001000": ("Versionsfeld (vermutlich SF-C2)", ""),
        "c0a0100003001000": ("XpertLink Seriennummer", ""),
    }

    def decode(self, trace: TraceSource) -> list[Observation]:
        records = []
        prev = None
        for packet in trace.events():
            req, prev = prev, packet
            if not req or packet.event != "C" or packet.status != 0 or req.event != "S":
                continue
            if (packet.frame != req.frame + 1 or packet.irp != req.irp
                    or packet.bus != req.bus or packet.device != req.device
                    or req.endpoint != 128 or packet.endpoint != 128 or req.kind != 2
                    or packet.kind != 2 or packet.ns < req.ns):
                continue
            key = req.setup.hex()
            if key not in self._fields or len(packet.payload) != int.from_bytes(req.setup[6:], "little"):
                continue
            field, prefix = self._fields[key]
            raw = packet.payload.strip(b"\0 ")
            if not raw or not raw.isascii() or not raw.decode("ascii").isprintable():
                continue
            value = raw.decode("ascii")
            if not value.startswith(prefix) or len(value) == len(prefix):
                continue
            if "Seriennummer" in field and not value.isdecimal():
                continue
            if field == "SF-C2 Seriennummer" and not int(value):
                continue
            records.append(Observation((req.frame, packet.frame), field, value.removeprefix(prefix),
                                       None, "VirtualBox USB", key))
        return records


def controller_info_summary(trace: TraceSource) -> str:
    fields = ControllerInfoDecoder().decode(trace)
    if not fields:
        return ""
    totals = Counter((item.field, item.value) for item in fields)
    lines = ["Erkannte Geräteantworten im Ausschnitt (historisch)"]
    shown = set()
    for item in fields:
        key = item.field, item.value
        if key in shown:
            continue
        shown.add(key)
        lines.append(f"{item.field}   {item.value}   ·   {totals[key]}× ab Frame {item.frames[-1]}")
    return "\n".join(lines)


def signature(p):
    return p.channel, p.status, p.setup, p.payload


def compare(reference: TraceSource, trial: TraceSource):
    """Compare exact USB observations, ignoring timestamps, addresses and IRP IDs."""
    base = Counter(map(signature, reference.events()))
    counts = Counter(map(signature, trial.events()))
    lines = ["A → B    Häufigkeit je identischer USB-Übertragung"]
    differences = 0
    for key in dict.fromkeys((*base, *counts)):
        if counts[key] == base[key]:
            continue
        differences += 1
        if differences <= 100:
            channel, status, setup, data = key
            code = "" if status is None else f" · Status {status:08X}"
            if setup:
                code += f" · Setup {setup.hex()}"
            preview = data[:24].hex(" ") + (" …" if len(data) > 24 else "")
            lines.append(f"{base[key]} → {counts[key]}   {channel}{code}   {len(data)} B   {preview}")
    lines.append(f"{differences} Unterschiede · bis zu 100 angezeigt")
    same = len(reference.events()) == len(trial.events()) and all(
        signature(a) == signature(b) for a, b in zip(reference.events(), trial.events()))
    lines.append("Paketfolge identisch" if same else "Paketfolge verschieden")
    return "\n".join(lines)


def timeline(recording: Recording, baseline: Recording | None = None):
    """Emit one JSON line per frame, correlating USB IRPs only within this window."""
    known = set(map(signature, baseline.events())) if baseline else set()
    pending = {}
    for packet in recording.events():
        key = packet.irp
        match = None
        if packet.status is None:
            pending[key] = packet if key not in pending else None
        else:
            match = pending.pop(key, None)
        yield {
            "frame": packet.frame, "timestamp_ns": packet.ns,
            "elapsed_ns": packet.ns - recording.packets[0].ns,
            "channel": packet.channel, "status": packet.status,
            "request_frame": match.frame if match else None,
            "usb_elapsed_ns": packet.ns - match.ns if match else None,
            "seen_in_A": signature(packet) in known if baseline else None,
            "setup_hex": packet.setup.hex(), "hex": packet.payload.hex(),
        }


def archive(root: Path, function: str, notes: str, files: list[tuple[str, Path]],
            recordings: dict[str, Recording], profile: dict) -> Path:
    if not function.strip():
        raise ValueError("Bitte die untersuchte Funktion eintragen.")
    root.mkdir(exist_ok=True, parents=True)
    now = datetime.now().astimezone()
    case = Path(tempfile.mkdtemp(prefix=now.strftime("%Y%m%d-%H%M%S-"), dir=root))
    manifest = {"schema": 1, "saved": now.isoformat(), "function": function, "notes": notes,
                "profile_reference_only": profile, "files": [], "captures": {}}
    for key, recording in recordings.items():
        manifest["captures"][key] = {"bus": recording.bus, "device": recording.device,
                                     "start_ms": recording.start_ms, "end_ms": recording.end_ms,
                                     "summary": recording.summary()}
    inputs = [(key, rec.file) for key, rec in recordings.items()] + files
    copies = {}
    for index, (role, source) in enumerate(inputs):
        if source not in copies:
            target = case / f"{index:02d}" / source.name
            target.parent.mkdir()
            digest = hashlib.sha256()
            with source.open("rb") as src, target.open("xb") as dst:
                while chunk := src.read(1024 * 1024):
                    digest.update(chunk)
                    dst.write(chunk)
            copies[source] = target, digest.hexdigest()
        target, checksum = copies[source]
        if role in recordings:
            rec = recordings[role]
            if Recording.load(target, rec.bus, rec.device, rec.start_ms, rec.end_ms).events() != rec.events():
                raise ValueError(f"{source.name} wurde geändert. Aufnahme erneut laden.")
            reference = recordings.get("A") if role == "B" else None
            with (case / f"{role}.jsonl").open("x", encoding="utf8") as output:
                for event in timeline(rec, reference):
                    output.write(json.dumps(event, ensure_ascii=False) + "\n")
        manifest["files"].append({"role": role, "file": target.relative_to(case).as_posix(),
                                  "sha256": checksum})
    if "A" in recordings and "B" in recordings:
        (case / "Vergleich.txt").write_text(compare(recordings["A"], recordings["B"]), encoding="utf8")
    (case / "Versuch.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False, default=str),
                                       encoding="utf8")
    return case
