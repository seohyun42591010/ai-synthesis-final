from pathlib import Path
p=Path('synthesis_pipeline/render_report.py');s=p.read_text('utf-8').replace("    if fig['id'] == 'forward_route':\n        width = 170", "    if fig['id'] == 'forward_route':\n        width = 170\n    if fig['id'] in {'route_comparison','bond_changes','conditions_yield'}:\n        width = 175")
p.write_text(s,'utf-8')
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8').replace("    names = (['malgunbd.ttf'", "    size=max(size,38)\n    names = (['malgunbd.ttf'")
p.write_text(s,'utf-8')
