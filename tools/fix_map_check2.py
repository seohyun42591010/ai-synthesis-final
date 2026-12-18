from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8').replace("or p.GetBondBetweenAtoms(pmap[7],pmap[22]) or", "or (22 in pmap and p.GetBondBetweenAtoms(pmap[7],pmap[22])) or");p.write_text(s,'utf-8')
