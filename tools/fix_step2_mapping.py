from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8')
s=s.replace("bonds=([(7,22)] if j==0 else ([(12,13)] if j==1 else [(7,6),(12,13)]))", "bonds=([(7,22),(12,13)] if j==1 else ([(7,6),(12,13)] if j==2 else []))")
s=s.replace("bo=mol.GetBondBetweenAtoms(mmap[a],mmap[b])", "bo=mol.GetBondBetweenAtoms(mmap[a],mmap[b]) if a in mmap and b in mmap else None")
s=s.replace("labels={idx:str(mid) for mid,idx in coords.items()}", "labels={idx:str(mid) for mid,idx in coords.items()}")
p.write_text(s,'utf-8')
