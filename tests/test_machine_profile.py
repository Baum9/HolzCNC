from pathlib import Path
import tomllib

from holzcnc.gcode import parse
from holzcnc.report import machine_info, program_report

path = Path(__file__).resolve().parents[1]/"profiles/step_four_540_16.toml"
profile = tomllib.loads(path.read_text(encoding="utf8"))


def test_vm_profile_is_documentary():
    assert profile["controller"] == {"driver":"simulator","hardware_verified":False}
    assert "limits" not in profile
    assert not profile["usb_test"]["sf_c2_connected"]
    info = machine_info(profile)
    for value in ("510 / 308 / 70","133.333","0.500","0.750","03EB:0921","Kress6990E"):
        assert value in info


def test_span_is_independent_of_coordinate_sign():
    text = program_report(parse("G0 X-250 Z-65\nX260 Z6"),profile)
    assert "Hinweis X" not in text
    assert "Hinweis Z · Bahnspanne um 1.000 mm" in text
    assert text.count("Grenzen unbekannt")==3
