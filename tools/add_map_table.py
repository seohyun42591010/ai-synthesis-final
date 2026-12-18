from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8')
pos=s.index('\ndef bond_changes(')
s=s[:pos]+'''\ndef mapping_table(context):
    """Map IDs to per-molecule RDKit indices, with verified bonds and atom roles."""
    mapped=context['interpretation']['mapping']['mapped_retro']
    product, precursors=mapped.split('>>'); parts=precursors.split('.')
    result={}; mols={'R1':Chem.MolFromSmiles(parts[0]),'R2':Chem.MolFromSmiles(parts[1]),
                     'product':Chem.MolFromSmiles(product)}
    for name,mol in mols.items():
        atoms={a.GetAtomMapNum():a for a in mol.GetAtoms()}
        result[name]={str(mid):{'rdkit_index_0_based':atoms[mid].GetIdx(),
                                'element':atoms[mid].GetSymbol(),
                                'neighbors_map_ids':[n.GetAtomMapNum() for n in atoms[mid].GetNeighbors()]}
                      for mid in (6,7,12,13,22) if mid in atoms}
    def has(name,a,b):
        m=mols[name];atoms={x.GetAtomMapNum():x.GetIdx() for x in m.GetAtoms()}
        return a in atoms and b in atoms and bool(m.GetBondBetweenAtoms(atoms[a],atoms[b]))
    if not (has('R2',7,22) and not has('product',7,22) and
            not has('R1',7,7) and not has('R2',7,6) and has('product',7,6) and
            has('R2',12,13) and has('product',12,13)):
        raise ValueError('mapped bond changes do not match source')
    n22=mols['R2'].GetAtomWithIdx(result['R2']['22']['rdkit_index_0_based'])
    n13=mols['R2'].GetAtomWithIdx(result['R2']['13']['rdkit_index_0_based'])
    if (n22.GetSymbol()!='N' or len(n22.GetNeighbors())!=1 or
        n13.GetSymbol()!='N' or not n13.IsInRing() or
        not any(n.GetIsAromatic() for n in n13.GetNeighbors())):
        raise ValueError('N22/N13 chemical roles do not match mapped structure')
    return result

'''+s[pos:]
s=s.replace("    mapping=context['interpretation']['mapping'];reaction=mapping['mapped_retro']", "    mapping_table(context)\n    mapping=context['interpretation']['mapping'];reaction=mapping['mapped_retro']")
p.write_text(s,'utf-8')
