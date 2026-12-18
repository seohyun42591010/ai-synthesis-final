from pathlib import Path
import json
from synthesis_pipeline.route_figures import route_comparison,bond_changes,conditions_yield,NAMES
root=Path('results/20261217T114554Z_75a20a83be73')
c=json.loads((root/'report_context.json').read_text('utf-8'))
out=Path('report/step2_visuals');out.mkdir(exist_ok=True)
print(route_comparison(c,out/'route_comparison.png'))
print(bond_changes(c,out/'bond_changes.png'))
print(conditions_yield(c,out/'conditions_yield.png'))
print(NAMES)
