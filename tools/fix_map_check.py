from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8').replace("if mapped.GetBondBetweenAtoms(bymap[7],bymap[22]) or not mapped.GetBondBetweenAtoms(bymap[12],bymap[13]):", "if not mapped.GetBondBetweenAtoms(bymap[7],bymap[22]) or mapped.GetBondBetweenAtoms(bymap[7],bymap[6]) or not mapped.GetBondBetweenAtoms(bymap[12],bymap[13]):")
s=s.replace("    if not p.GetBondBetweenAtoms(pmap[7],pmap[6]) or not p.GetBondBetweenAtoms(pmap[12],pmap[13]):", "    if not p.GetBondBetweenAtoms(pmap[7],pmap[6]) or p.GetBondBetweenAtoms(pmap[7],pmap[22]) or not p.GetBondBetweenAtoms(pmap[12],pmap[13]):")
p.write_text(s,'utf-8')
