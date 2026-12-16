"""VirtualBox and USBPcap files only. No USB device access."""
from dataclasses import dataclass
from pathlib import Path
from struct import Struct, unpack_from

USB = Struct("<HQIHBHHBBI")
MAX_SIZE = 64 * 1024 * 1024
SECTION = b"\x0a\x0d\x0d\x0a"


@dataclass(frozen=True, slots=True)
class Transfer:
    frame: int
    ns: int
    irp: int
    status: int | None
    function: int | None
    bus: int
    device: int
    endpoint: int
    kind: int
    stage: int | None
    payload: bytes
    event: str = ""
    requested: int | None = None
    setup: bytes = b""

    @property
    def channel(self):
        name = {0: "ISO", 1: "Interrupt", 2: "Control", 3: "Bulk"}.get(self.kind, str(self.kind))
        stage = "" if self.stage is None else f" S{self.stage}"
        phase = "Anfrage" if self.status is None else "Abschluss"
        if self.event:
            return f"VBox {name} EP {self.endpoint:02X} · {self.event} · Länge {self.requested}"
        return f"{name} EP {self.endpoint:02X}{stage} · {phase} · URB {self.function:04X}"


def _pcap(data):
    formats = {b"\xd4\xc3\xb2\xa1": ("<", 1000), b"\xa1\xb2\xc3\xd4": (">", 1000),
               b"\x4d\x3c\xb2\xa1": ("<", 1), b"\xa1\xb2\x3c\x4d": (">", 1)}
    if len(data) < 24 or data[:4] not in formats:
        raise ValueError("Keine unterstützte PCAP-Datei.")
    order, scale = formats[data[:4]]
    if unpack_from(order+"I", data, 20)[0] & 0xffff != 249:
        raise ValueError("USBPcap-Aufzeichnung erforderlich (Linktyp 249).")
    pos = 24
    while pos < len(data):
        if len(data) - pos < 16:
            raise ValueError("PCAP-Paketkopf unvollständig.")
        sec, frac, size, original = unpack_from(order+"IIII", data, pos)
        pos += 16
        if size != original or pos + size > len(data) or frac * scale >= 10**9:
            raise ValueError("PCAP-Paket gekürzt oder Zeitstempel ungültig.")
        yield sec * 10**9 + frac * scale, 249, order, data[pos:pos+size]
        pos += size


def _clock(options, order):
    rate, offset = 10**6, 0
    pos = 0
    while pos < len(options):
        if pos + 4 > len(options):
            raise ValueError("Ungültige Schnittstellenoption.")
        key, size = unpack_from(order+"HH", options, pos)
        pos += 4
        if key == 0:
            break
        if pos + size > len(options):
            raise ValueError("Gekürzte Schnittstellenoption.")
        if key == 9:
            if size != 1:
                raise ValueError("Ungültige Zeitauflösung.")
            value = options[pos]
            rate = (2 if value & 128 else 10) ** (value & 127)
        elif key == 14:
            if size != 8:
                raise ValueError("Ungültiger Zeitversatz.")
            offset = unpack_from(order+"q", options, pos)[0]
        pos += (size + 3) & ~3
    return rate, offset


def _pcapng(data):
    order = clock = None
    pos = 0
    while pos < len(data):
        if pos + 12 > len(data):
            raise ValueError("PCAPNG-Block unvollständig.")
        if data[pos:pos+4] == SECTION:
            if order:
                raise ValueError("Bitte nur einen PCAPNG-Abschnitt laden.")
            order = {b"\x4d\x3c\x2b\x1a": "<", b"\x1a\x2b\x3c\x4d": ">"}.get(data[pos+8:pos+12])
            if not order:
                raise ValueError("Ungültige PCAPNG-Bytefolge.")
        kind, size = unpack_from(order+"II", data, pos)
        end = pos + size
        if size < 12 or size % 4 or end > len(data) or unpack_from(order+"I", data, end-4)[0] != size:
            raise ValueError("Ungültige PCAPNG-Blocklänge.")
        body = data[pos+8:end-4]
        pos = end
        if kind == 1:
            if clock or len(body) < 8 or unpack_from(order+"H", body)[0] not in (220, 249):
                raise ValueError("Eine einzelne VirtualBox- oder USBPcap-Schnittstelle auswählen.")
            link = unpack_from(order+"H", body)[0]
            clock = _clock(body[8:], order)
        elif kind == 6:
            if not clock or len(body) < 20:
                raise ValueError("PCAPNG-Schnittstelle oder Paketkopf fehlt.")
            iface, high, low, count, original = unpack_from(order+"IIIII", body)
            if iface or count > original or (link == 249 and count != original) or count > len(body)-20:
                raise ValueError("Falsche Schnittstelle oder gekürztes Paket.")
            rate, offset = clock
            yield ((high << 32) + low) * 10**9 // rate + offset * 10**9, link, order, body[20:20+count]
        elif kind in (2, 3):
            raise ValueError("Nur Enhanced Packet Blocks werden unterstützt.")


def _virtualbox(frame, ns, order, packet):
    # VirtualBox uses usbmon's 64-byte header. An IN submission may request
    # bytes with no attached data. Only the captured data length is binding.
    if len(packet) < 64:
        raise ValueError(f"Frame {frame} ohne vollständigen usbmon-Kopf.")
    irp, event, kind, ep, dev, bus, setup_flag = unpack_from(order+"QcBBBHb", packet)
    status, length, count = unpack_from(order+"iII", packet, 28)
    if count != len(packet)-64 or event not in (b"S", b"C", b"E"):
        raise ValueError(f"Ungültige usbmon-Daten in Frame {frame}.")
    setup = packet[40:48] if kind == 2 and setup_flag == 0 else b""
    return Transfer(frame, ns, irp, None if event == b"S" else status, None,
                    bus, dev, ep, kind, None, packet[64:], event.decode(), length, setup)


def read_capture(path: Path) -> list[Transfer]:
    with path.open("rb") as stream:
        data = stream.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise ValueError("Aufnahme auf maximal 64 MiB begrenzen.")
    packets = _pcapng(data) if data.startswith(SECTION) else _pcap(data)
    result = []
    for frame, (ns, link, order, packet) in enumerate(packets, 1):
        if frame > 200_000:
            raise ValueError("Aufnahme auf 200.000 Pakete begrenzen.")
        if link == 220:
            result.append(_virtualbox(frame, ns, order, packet))
            continue
        if len(packet) < USB.size:
            raise ValueError(f"Paket {frame} ohne USBPcap-Kopf.")
        length, irp, status, function, info, bus, dev, ep, kind, count = USB.unpack_from(packet)
        if length < USB.size + (kind == 2) or length + count != len(packet):
            raise ValueError(f"Paket {frame} hat unvollständige USB-Daten.")
        result.append(Transfer(frame, ns, irp, status if info & 1 else None,
                               function, bus, dev, ep, kind, packet[USB.size] if kind == 2 else None,
                               packet[length:]))
    if not result:
        raise ValueError("Keine USB-Pakete enthalten.")
    return result
