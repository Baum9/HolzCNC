"""Element references, machining and project snapshots."""
import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from .element_geometry import image_data, import_element
from .jobs import Job, assemble, generate
from .organizer import validate, children


def signature(element):
    geometry = 'size' if element['kind'] == 'stock' else 'points'
    value = {key: element[key] for key in ('kind', geometry, 'offset')}
    if element['kind'] == 'image':
        value.update(shape=element['shape'], pixels=element['pixels'])
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def references(job):
    return job.element_ids or ([job.element_id] if job.element_id else [])


def combined_signature(elements):
    return ':'.join(signature(element) for element in elements)


def job_state(job, nodes):
    ids = references(job)
    if not ids:
        return 'legacy'
    by_id = {node['id']: node for node in children(nodes)}
    if any(key not in by_id for key in ids):
        return 'missing'
    return 'ready' if combined_signature([by_id[key] for key in ids]) == job.element_signature else 'stale'


def rebuild_element_job(job, nodes):
    from .tools import from_source
    by_id = {node['id']: node for node in children(nodes)}
    ids = references(job)
    if not ids or any(key not in by_id for key in ids):
        raise ValueError(f'{job.name} · Referenziertes Element fehlt.')
    tool = from_source(job.source)
    if tool is None or job.parameters is None:
        raise ValueError(f'{job.name} · Werkzeug und Einstellungen im Bearbeitungsdialog bestätigen.')
    return element_job([by_id[key] for key in ids], tool, job.parameters, job.name)


def asset_data(element):
    if element['kind'] == 'image':
        return image_data(element)
    return np.asarray(element['points'], dtype=float).reshape(-1, 3, 3)


def element_job(elements, tool, settings, name):
    from .import_dialog import asset_paths

    if not elements or not name.strip():
        raise ValueError('Elemente und Jobnamen angeben.')
    if 'stock_operation' in settings:
        from .organizer import stock_from_element
        from .stock_cam import stock_paths
        if [node['kind'] for node in elements] != ['model', 'stock']:
            raise ValueError('Modellbearbeitung benötigt ein Fertigteil und ein Rohteil.')
        model, blank = elements
        stock = stock_from_element(blank)
        paths = stock_paths(model, stock, tool, settings)
        local = dict(settings, x=0., y=0., z=stock.top, entry=0)
        source = generate(paths, tool, settings['stock_operation'] == 'finish', local)
        return Job(name, 'element', source=source, settings=local, element_id=model['id'],
                   element_ids=[model['id'], blank['id']], element_signature=combined_signature(elements),
                   parameters=dict(settings))
    kinds = {element['kind'] for element in elements}
    if not (kinds <= {'line', 'surface'} or kinds in ({'image'}, {'model'})):
        raise ValueError('Linien und Flächen können zusammen bearbeitet werden. Bilder und 3D-Modelle brauchen jeweils eigene Jobs.')
    if settings.get('draw') and (not kinds <= {'line', 'surface'} or settings['depth'] != 0
                                 or settings['entry'] != 0 or settings['rpm'] != 0):
        raise ValueError('Zeichenjobs brauchen XY-Geometrie, senkrechte Anfahrt und ausgeschaltete Spindel.')
    blocks = []
    top = 0.
    for element in elements:
        local = dict(settings)
        for axis, offset in zip('xyz', element['offset']):
            local[axis] += offset
        kind = element['kind']
        top = max(top, local['z'] + max(p[2] for p in element['points'])
                  if kind in ('line', 'surface') else local['z'])
        if kind in ('image', 'model'):
            # Imported images share their physical width with the workspace footprint.
            machining = dict(settings)
            if kind == 'image':
                machining['width'] = element['points'][1][0] - element['points'][0][0]
            paths, _, _ = asset_paths(asset_data(element), kind == 'model', machining, tool)
        else:
            points = [(x, y, z - settings['depth']) for x, y, z in element['points']]
            paths = [points + points[:1] if kind == 'surface' else points]
        blocks.append(generate(paths, tool, kind == 'model' and not settings.get('model_operation', 0) and settings.get('correct', False), local))
    # Keep one tool header and one end marker. The assembler sets one transfer height.
    lines = blocks[0].splitlines()[:-1]
    for block in blocks[1:]:
        lines.extend(block.splitlines()[4:-1])
    combined = dict(settings, z=top)
    ids = [element['id'] for element in elements]
    return Job(name, 'element', source='\n'.join([*lines, 'M30']), settings=combined,
               element_id=ids[0], element_ids=ids, element_signature=combined_signature(elements),
               parameters=dict(settings))


def line_job(element, tool, depth=1., feed=450., plunge=150.):
    if element['kind'] != 'line' or depth <= 0 or feed <= 0 or plunge <= 0:
        raise ValueError('Linie, positive Tiefe und positive Vorschübe erforderlich.')
    settings = {'x': 0., 'y': 0., 'z': 0., 'depth': depth, 'feed': feed, 'plunge': plunge,
                'rpm': 10000, 'clearance': 5., 'entry': 0, 'length': 1., 'mode': 0}
    return element_job([element], tool, settings, element['name'])


def migrate_jobs(jobs, root, nodes, source_dir=None):
    """Keep cached legacy paths and convert sources that are still available."""
    converted = []
    cache = {}
    missing = []
    for job in jobs:
        if job.kind not in ('image', 'model') or references(job):
            converted.append(job)
            continue
        path = Path(job.path)
        if not path.is_absolute():
            options = [root / path]
            if source_dir is not None:
                options.append(source_dir / path)
            path = next((candidate for candidate in options if candidate.is_file()), options[0])
        offset = tuple(job.settings.get(axis, 0.) for axis in 'xyz')
        key = path.resolve(), job.kind, offset, job.settings.get('width')
        try:
            if key not in cache:
                node = import_element(path, job.kind == 'model', job.settings.get('width'))
                node['offset'] = list(offset)
                cache[key] = node
                nodes.append(node)
            node = cache[key]
            parameters = dict(job.settings, x=0., y=0., z=0.)
            converted.append(replace(job, kind='element', element_id=node['id'],
                                     element_ids=[node['id']], element_signature=signature(node),
                                     parameters=parameters))
        except (OSError, ValueError, ImportError):
            converted.append(job)
            missing.append(job.name)
    return converted, missing


def dump_project(nodes, jobs, setup=None):
    validate(nodes)
    data = {'version': 1, 'elements': nodes, 'jobs': [asdict(job) for job in jobs]}
    if setup is not None:
        data['setup'] = setup
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)


def load_project(text):
    nodes, jobs, _ = load_workspace(text)
    return nodes, jobs


def load_workspace(text):
    data = json.loads(text)
    if not isinstance(data, dict) or data.get('version') != 1 or not isinstance(data.get('jobs'), list):
        raise ValueError('Unbekanntes Projektformat.')
    nodes = data.get('elements')
    validate(nodes)
    jobs = [Job(**job) for job in data['jobs']]
    for job in jobs:
        if job.element_ids is not None and (not isinstance(job.element_ids, list)
                or not all(isinstance(key, str) and key for key in job.element_ids)
                or len(set(job.element_ids)) != len(job.element_ids)):
            raise ValueError('Ungültige Elementreferenzen.')
    if jobs:
        assemble(jobs)
    return nodes, jobs, data.get('setup')
