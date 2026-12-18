from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8')
s=s.replace("        d.line((2070,y+300,1160,y+300),fill=teal,width=10)", "        d.line((1110,y+395,1280,y+395),fill=teal,width=10)")
s=s.replace("d.polygon([(1130,y+300),(1190,y+264),(1190,y+336)]", "d.polygon([(1080,y+395),(1140,y+359),(1140,y+431)]")
s=s.replace("        d.line((2070,y+300,2320,y+300),fill=teal,width=10)", "        d.line((2360,y+395,2530,y+395),fill=teal,width=10)")
s=s.replace("d.polygon([(2350,y+300),(2290,y+264),(2290,y+336)]", "d.polygon([(2330,y+395),(2390,y+359),(2390,y+431)]")
s=s.replace("        drawer=rdMolDraw2D.MolDraw2DCairo(1050,650);o=drawer.drawOptions();o.padding=.11;o.bondLineWidth=4;o.maxFontSize=48", "        for atom in mol.GetAtoms(): atom.SetAtomMapNum(0)\n        drawer=rdMolDraw2D.MolDraw2DCairo(1050,650);o=drawer.drawOptions();o.padding=.11;o.bondLineWidth=4;o.maxFontSize=48")
s=s.replace("        for idx,label in labels.items():drawer.DrawString(label,drawer.GetDrawCoords(idx))", "        # Atom-map labels are placed beside selected atoms after RDKit draws the clean skeleton.\n        for idx,label in labels.items():\n            pos=drawer.GetDrawCoords(idx);drawer.DrawString(label, type(pos)(pos.x+24,pos.y-24),rawCoords=True)")
p.write_text(s,'utf-8')
