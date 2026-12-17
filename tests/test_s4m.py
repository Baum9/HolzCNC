from pathlib import Path
import re
import struct

import pytest

from holzcnc.gcode import parse
from holzcnc.s4m import export_s4m


ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "profiles" / "s4m"


def test_reproduce_recorded_ramp():
    template = (TEMPLATES / "G20_Z.s4m").read_bytes()
    source = (ROOT / "XpertMILL-Import" / "ZPROBE.NC").read_text(encoding="ascii")
    # Absolute XYZ displayed by the template, rounded to the nearest 0.001 mm.
    origin = tuple(round(v / factor, 3) for v, factor in zip(
        (16455, 12037, 1909), (133.377792, 133.333328, 133.333328)))
    assert export_s4m(parse(source), TEMPLATES, absolute_origin=origin) == template


@pytest.mark.parametrize("source, template_name, points", [
    ("G0 X10 Y10\nG1 X55 F300", "G20_Z.s4m", [(10, 10, 0), (55, 10, 0)]),
    ("G1 X5 F300\nG1 Y2\nG1 X0 Y0", "G19_RECHT.s4m",
     [(0, 0, 0), (5, 0, 0), (5, 2, 0), (0, 0, 0)]),
])
def test_decode_contour_and_relocated_headers(source, template_name, points):
    template = (TEMPLATES / template_name).read_bytes()
    data = export_s4m(parse(source), TEMPLATES, absolute_origin=(123.456, 87.654, 14.321))
    assert struct.unpack_from("<3i", data, data.index(b"NPGH") + 8) == (16466, 11687, 1909)
    # Read backwards from the layer record, independently of the writer.
    end = data.index(b"EBGH")
    assert struct.unpack_from("<I3f", data, end - 20) == (1, *points[0])
    count = len(points) + 1
    first = end - 20 - 16 * count
    assert struct.unpack_from("<I", data, first - 4) == (count,)
    assert list(struct.iter_unpack("<3f4x", data[first:end - 20])) == [*points, points[-1]]
    delta = len(data) - len(template)
    assert delta != 0
    for header in re.finditer(rb"[A-Z]{2}GH", template[template.index(b"EBGH"):]):
        offset = end + header.start()
        old_end, = struct.unpack_from("<I", template, offset - delta + 4)
        assert data[offset:offset + 4] == header.group()
        assert struct.unpack_from("<I", data, offset + 4) == (old_end + delta,)


@pytest.mark.parametrize("extra", ["M0", "G4 P1"])
def test_reject_unrepresentable_motion(extra):
    with pytest.raises(ValueError):
        export_s4m(parse("G1 X1 F300\n" + extra), TEMPLATES, absolute_origin=(0, 0, 0))
