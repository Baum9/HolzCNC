from pathlib import Path
from holzcnc.gcode import parse
from holzcnc.xpert_export import import_nc, import_summary


def test_transfer_keeps_modal_moves_tool_and_stops():
    source = "; Fr\u00e4sjob\nG21 G90 G17\nT2 M6\nS10000 M3\nG1 X12 F300\nM0\nG91\nG1 Y5\nG4 P0.2\nM5\nM30"
    data = import_nc(source)
    assert data.startswith(b"G21 G90 G17\r\nT2 M6\r\n") and b";" not in data
    moves = parse(data.decode("ascii"))
    assert moves[-1].end == (12, 5, 0)
    assert any(move.stop for move in moves)
    assert "T2" in import_summary(moves)


def test_xp_import_reference():
    path = Path(__file__).resolve().parents[1] / "XpertMILL-Import" / "PRUEFUNG.NC"
    moves = parse(import_nc(path.read_text(encoding="ascii")).decode("ascii"))
    feed = [move for move in moves if not move.rapid]
    assert [move.end for move in feed] == [
        (2, 3, -.5), (12, 3, -.5), (12, 8, -.5), (2, 8, -.5), (2, 3, -.5)]
    assert moves[-1].end == (2, 3, 5)
