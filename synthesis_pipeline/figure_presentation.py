"""Presentation-only figure derivatives and provenance. No chemistry changes."""
from pathlib import Path
import json
from PIL import Image, ImageChops
from .document_input import digest

PAIR_GROUPS = (
    ('thiol', 'aniline'),
    ('ds_bond_distance', 'ds_bond_angle'),
    ('ds_dihedral_angle', 'ds_nonbonded_distance'),
    ('ds_ball_and_stick', 'ds_space_filling'),
    ('ds_rf_thiol_ball_and_stick', 'ds_rf_thiol_cpk'),
    ('ds_rf_aniline_ball_and_stick', 'ds_rf_aniline_cpk'),
)
REQUIRED_ORIGINALS = {'vortioxetine', 'forward_route', *(k for pair in PAIR_GROUPS for k in pair)}


def crop_box(fig, root):
    with Image.open(root / fig['path']) as im:
        w, h = im.size
        if not fig['id'].startswith('ds_'):
            return (0, 0, w, h)
        # Strict nonblack bounds retain even dark molecular pixels and selection marks.
        channels = im.convert('RGB').split()
        box = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2]).getbbox()
        if box is None:
            return (0, 0, w, h)
        l, t, r, b = box
        return max(0,l-12), max(0,t-12), min(w,r+12), min(h,b+12)


def export_derivatives(figures, numbers, root, output):
    folder = output / 'derived_images'
    folder.mkdir()
    entries = []
    for key, fig in figures.items():
        source = root / fig['path']
        box = crop_box(fig, root)
        with Image.open(source) as original:
            derived = original.crop(box)
            path = folder / f'{key}.png'
            derived.save(path)
            # Exact pixel identity to the source rectangle, not just matching dimensions.
            with Image.open(path) as saved:
                if saved.mode != derived.mode or saved.tobytes() != derived.tobytes():
                    raise ValueError('derived image pixel mismatch')
            entries.append(dict(id=key, figure_number=numbers[key], source_path=source.resolve().as_posix(),
                                source_sha256=digest(source), original_size=list(original.size),
                                crop_box_pixels=list(box), derived_path=path.relative_to(output).as_posix(),
                                derived_sha256=digest(path), derived_size=list(derived.size),
                                docx_embedding='original PNG with equivalent OOXML viewport',
                                pixels_preserved=True))
    manifest = dict(schema_version='1.0', original_image_count=sum(e['id'] in REQUIRED_ORIGINALS for e in entries),
                    generated_image_count=sum(e['id'] not in REQUIRED_ORIGINALS for e in entries),
                    total_image_count=len(entries),
                    caption_count=len(numbers), images=entries,
                    pairing_policy=[list(p) for p in PAIR_GROUPS],
                    note='Each panel retains an independent figure number; groups are layout containers.')
    (output/'figure_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf-8')
    return manifest
