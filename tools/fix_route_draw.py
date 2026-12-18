from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8')
s=s.replace('    drawer.DrawMolecule(mol,highlightAtoms=atoms,highlightAtomColors={i:(.96,.76,.24) for i in atoms},\n                        highlightBonds=bonds,highlightBondColors=colors,atomLabels=labels)', '''    drawer.DrawMolecule(mol,highlightAtoms=atoms,highlightBonds=bonds,
                        highlightAtomColors={i:(.96,.76,.24) for i in atoms},
                        highlightBondColors=colors)
    for idx,label in labels.items():
        drawer.DrawString(label, *drawer.GetDrawCoords(idx))''')
s=s.replace('        drawer.DrawMolecule(mol,highlightAtoms=list(coords.values()),\n            highlightAtomColors={idx:(.98,.83,.48) for idx in coords.values()},\n            highlightBonds=list(hb),highlightBondColors=colors,atomLabels=labels)', '''        drawer.DrawMolecule(mol,highlightAtoms=list(coords.values()),highlightBonds=list(hb),
            highlightAtomColors={idx:(.98,.83,.48) for idx in coords.values()},highlightBondColors=colors)
        for idx,label in labels.items():drawer.DrawString(label,*drawer.GetDrawCoords(idx))''')
p.write_text(s,'utf-8')
