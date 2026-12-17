from pathlib import Path

import pytest

from holzcnc.element_geometry import import_element
from holzcnc.gcode import parse
from holzcnc.organizer import stock_element, translate
from holzcnc.project import dump_project, element_job, job_state, load_project, rebuild_element_job
from holzcnc.stock_cam import stock_around, stock_paths
from holzcnc.tools import DEFAULTS


def setup_model():
    path = Path(__file__).resolve().parents[1] / 'examples' / 'PYRAMIDE.obj'
    model = import_element(path, True)
    model['offset'] = [7., 8., 9.]
    blank = stock_around(model, [2., 3., 1.])
    return model, blank


def parameters(op):
    return dict(stock_operation=op, clearance=5., step_z=3., step_xy=2., spacing=2.,
                feed=450., plunge=150., rpm=10000., strategy=2)


def test_pyramid_stock_and_layer_order():
    model, stock = setup_model()
    assert (stock.x, stock.y, stock.top) == (5, 5, 25)
    assert (stock.width, stock.height, stock.thickness) == (84, 56, 17)
    paths = stock_paths(model, stock, DEFAULTS[0], parameters('rough'))
    levels = []
    for path in paths:
        z = path[0][2]
        assert all(p[2] == z for p in path)
        if not levels or levels[-1] != z:
            levels.append(z)
    assert levels == [-3, -6, -9, -12, -15, -16]
    # The centre of the model must remain inside a protected island at every level.
    from shapely.geometry import LineString, Point
    centre = Point(47, 33)
    assert all(LineString([p[:2] for p in path]).distance(centre) >= DEFAULTS[0].radius
               for path in paths)


@pytest.mark.parametrize('operation', ['rough', 'outline', 'finish'])
def test_model_jobs_follow_the_group_and_reference_stock_size(operation):
    model, stock = setup_model()
    blank = stock_element(stock)
    group = dict(id='pair', name='Modell mit Rohteil', kind='group',
                 offset=[0., 0., 0.], children=[model, blank])
    tool = DEFAULTS[1 if operation == 'finish' else 0]
    job = element_job([model, blank], tool, parameters(operation), operation)
    nodes, jobs = load_project(dump_project([group], [job]))
    assert job_state(jobs[0], nodes) == 'ready'
    first = next(m.end for m in parse(job.source) if not m.rapid)
    translate(nodes[0], 10., 4., -2.)
    assert job_state(jobs[0], nodes) == 'stale'
    rebuilt = rebuild_element_job(jobs[0], nodes)
    after = next(m.end for m in parse(rebuilt.source) if not m.rapid)
    assert after == pytest.approx((first[0] + 10., first[1] + 4., first[2] - 2.))
    nodes[0]['children'][1]['size'][0] += 1
    assert job_state(rebuilt, nodes) == 'stale'


def test_reject_outside_model_and_excessive_stepover():
    model, stock = setup_model()
    with pytest.raises(ValueError, match='XY-Zustellung'):
        stock_paths(model, stock, DEFAULTS[0], dict(parameters('rough'), step_xy=7.))
    model['offset'][2] += 3
    with pytest.raises(ValueError, match='außerhalb'):
        stock_paths(model, stock, DEFAULTS[0], parameters('rough'))
