from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D
import json,hashlib
p=Path('results/20261217T114554Z_75a20a83be73')
c=json.loads((p/'report_context.json').read_text('utf-8'))
for f in c['figures']: print(f['id'],f['path'],f['size'])
for r in c['model_outputs']['aizynthfinder']['routes']:
 print(r['route_id'],r['route_score'],r['is_solved'],[(x['smiles'],x['in_stock']) for x in r['starting_materials']])
print(c['model_outputs'].keys())
print(c['yield_assessments'])
