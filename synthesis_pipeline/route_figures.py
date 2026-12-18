"""Deterministic route and bond-change illustrations from verified RDKit structures."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D

NAMES = {
 "Cc1ccc(S)c(C)c1": "2,4-디메틸벤젠티올",
 "Nc1ccccc1N1CCNCC1": "2-(피페라진-1-일)아닐린",
 "Cc1ccc(N)c(C)c1": "2,4-디메틸아닐린",
 "Sc1ccccc1N1CCNCC1": "2-(피페라진-1-일)벤젠티올",
 "Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1": "보티옥세틴 유리염기",
 "Cc1ccccc1": "톨루엔", "O": "물", "CCOC(C)=O": "아세트산에틸",
 "O=C(O)C": "아세트산", "O=C([O-])[O-].[K+].[K+]": "탄산칼륨",
 "O=C([O][K])[O][K]": "탄산칼륨",
 "CO": "메탄올", "ClCCl": "디클로로메탄",
}


def _font(size, bold=False):
    size=max(size,48)
    names = (['malgunbd.ttf','arialbd.ttf','DejaVuSans-Bold.ttf'] if bold
             else ['malgun.ttf','arial.ttf','DejaVuSans.ttf'])
    for name in names:
        try: return ImageFont.truetype(name,size)
        except OSError: pass
    return ImageFont.load_default(size=size)


def _molecule(smiles, size=(780,440), atom_labels=None, highlight_bonds=None):
    mol=Chem.MolFromSmiles(smiles)
    if mol is None: raise ValueError(f'invalid route SMILES: {smiles}')
    rdDepictor.Compute2DCoords(mol)
    drawer=rdMolDraw2D.MolDraw2DCairo(*size)
    opts=drawer.drawOptions();opts.padding=.09;opts.bondLineWidth=3;opts.maxFontSize=36
    atoms=[];labels={};
    for idx,label in (atom_labels or {}).items():
        atoms.append(idx);labels[idx]=label
    bonds=[];colors={}
    for pair,color in (highlight_bonds or {}).items():
        bond=mol.GetBondBetweenAtoms(*pair)
        if bond is None: raise ValueError(f'annotated bond absent: {pair}')
        bonds.append(bond.GetIdx());colors[bond.GetIdx()]=color
    drawer.DrawMolecule(mol,highlightAtoms=atoms,highlightBonds=bonds,
                        highlightAtomColors={i:(.96,.76,.24) for i in atoms},
                        highlightBondColors=colors)
    for idx,label in labels.items():
        drawer.DrawString(label, drawer.GetDrawCoords(idx))
    drawer.FinishDrawing();return Image.open(__import__('io').BytesIO(drawer.GetDrawingText())).convert('RGB')


def route_comparison(context, destination):
    routes=context['model_outputs']['aizynthfinder']['routes']
    target=context['target']['smiles']
    W,H=3200,1760; im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
    ink='#17324D';teal='#087E78';red='#B64040';gray='#687582';green='#227A51'
    d.text((100,35),'AI 역합성 경로 비교 · AiZynthFinder',font=_font(58,True),fill=ink)
    product=_molecule(target,(900,440))
    im.paste(product,(2260,65));d.text((2700,500),NAMES[target],anchor='mm',font=_font(45,True),fill=ink)
    d.text((2700,550),'표적 · 유리염기',anchor='mm',font=_font(34),fill=gray)
    # Join target to a shared branch, then fork each retro route to its precursor pair.
    d.line((2700,580,2700,625),fill=teal,width=7)
    d.line((1500,625,2700,625),fill=teal,width=7)
    for row,route in enumerate(routes):
        y=650+row*470;color=green if route['is_solved'] else red
        status='해결 · 재고 연결 기준' if route['is_solved'] else '미해결 · 재고 미연결'
        d.rounded_rectangle((70,y-15,3100,y+430),radius=25,outline=color,width=6)
        d.text((110,y),f"{route['route_id']}  |  {status}",font=_font(49,True),fill=color)
        d.text((110,y+65),f"점수 {route['route_score']:.4f}",font=_font(32),fill=ink)
        prec=route['starting_materials'];xs=[740,1900]
        for j,item in enumerate(prec):
            m=_molecule(item['smiles'],(760,255));im.paste(m,(xs[j]-380,y+100))
            d.text((xs[j],y+365),NAMES[item['smiles']],anchor='mm',font=_font(32,True),fill=ink)
            if j==0:
                d.text((1320,y+230),'+',anchor='mm',font=_font(75,True),fill=teal)
            state='ZINC 재고 연결' if item['in_stock'] else 'ZINC 재고 미연결'
            d.text((xs[j],y+405),state,anchor='mm',font=_font(28),fill=green if item['in_stock'] else red)
        # Direction is explicit and separate from molecule bonds.
        d.line((2700,625,2700,y+5),fill=teal,width=7)
        d.line((2700,y+5,2220,y+5),fill=teal,width=7);d.polygon([(2200,y+5),(2240,y-18),(2240,y+28)],fill=teal)
    d.text((95,1585),'az-1 선택: 두 출발물질 재고 연결. az-2는 두 번째 출발물질 미연결. 점수는 수율이 아님.',font=_font(30,True),fill=ink)
    d.text((95,1640),'해결/미해결 표시는 경로 종결 및 ZINC 재고 연결 상태를 함께 나타냄.',font=_font(26),fill=gray)
    path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True);im.save(path,dpi=(300,300));return im.size


def mapping_table(context):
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


def sdf_product_crosswalk(context, sdf_path):
    """Verify product atom order before relating reaction map IDs to 1-based SDF IDs."""
    product_smiles=context['interpretation']['mapping']['mapped_retro'].split('>>')[0]
    product=Chem.MolFromSmiles(product_smiles)
    sdf=Chem.SDMolSupplier(str(sdf_path),removeHs=False)[0]
    if sdf is None or sdf.GetNumAtoms()<product.GetNumAtoms():
        raise ValueError('product SDF is missing or has too few atoms')
    n=product.GetNumAtoms()
    atoms_equal=all(a.GetSymbol()==sdf.GetAtomWithIdx(a.GetIdx()).GetSymbol() for a in product.GetAtoms())
    def edges(mol):
        return {(min(b.GetBeginAtomIdx(),b.GetEndAtomIdx()),max(b.GetBeginAtomIdx(),b.GetEndAtomIdx()),
                 str(b.GetBondType())) for b in mol.GetBonds()
                if b.GetBeginAtomIdx()<n and b.GetEndAtomIdx()<n}
    if not atoms_equal or edges(product)!=edges(sdf):
        raise ValueError('SDF atom order or heavy-atom graph differs from mapped product')
    return {str(a.GetAtomMapNum()):{'rdkit_index_0_based':a.GetIdx(),
                                    'sdf_atom_1_based':a.GetIdx()+1,
                                    'element':a.GetSymbol()}
            for a in product.GetAtoms() if a.GetAtomMapNum() in (6,7,12,13)}


def bond_changes(context, destination):
    mapping_table(context)
    mapping=context['interpretation']['mapping'];reaction=mapping['mapped_retro']
    product,reactants=reaction.split('>>');
    reactant_parts=reactants.split('.')
    if len(reactant_parts)!=2:raise ValueError('expected two mapped reactants')
    # Atom-map IDs are mapped onto RDKit atom indices only for rendering labels.
    mapped=Chem.MolFromSmiles(reactants)
    bymap={a.GetAtomMapNum():a.GetIdx() for a in mapped.GetAtoms()}
    p=Chem.MolFromSmiles(product);pmap={a.GetAtomMapNum():a.GetIdx() for a in p.GetAtoms()}
    formed=tuple(mapping['added_cs']);removed=tuple(mapping['removed_cn'])
    retained=(12,13)
    if not p.GetBondBetweenAtoms(pmap[7],pmap[6]) or (22 in pmap and p.GetBondBetweenAtoms(pmap[7],pmap[22])) or not p.GetBondBetweenAtoms(pmap[12],pmap[13]):
        raise ValueError('mapped product bond check failed')
    if not mapped.GetBondBetweenAtoms(bymap[7],bymap[22]) or mapped.GetBondBetweenAtoms(bymap[7],bymap[6]) or not mapped.GetBondBetweenAtoms(bymap[12],bymap[13]):
        raise ValueError('mapped reactant bond check failed')
    W,H=3000,2450;im=Image.new('RGB',(W,H),'white');d=ImageDraw.Draw(im)
    ink='#17324D';red='#C83E4D';green='#16835D';gold='#A87500';teal='#087E78'
    d.text((90,45),'az-1 · AI 제안 구조의 결합 변화',font=_font(65,True),fill=ink)
    # Render the atoms at the actual reaction center, labeling only the required mapped IDs.
    center={}
    reactant1=Chem.MolFromSmiles(reactant_parts[0]);r1map={a.GetAtomMapNum():a.GetIdx() for a in reactant1.GetAtoms()}
    reactant2=Chem.MolFromSmiles(reactant_parts[1]);r2map={a.GetAtomMapNum():a.GetIdx() for a in reactant2.GetAtoms()}
    for mapid,color in [(6,gold),(7,red),(12,teal),(13,teal),(22,red)]:center[mapid]=color
    mols=[(reactant1,r1map,'R1 · 2,4-디메틸벤젠티올'),(reactant2,r2map,'R2 · 2-(피페라진-1-일)아닐린'),(p,pmap,'생성물 · 보티옥세틴 유리염기')]
    xcenters=[750,2250,1500]
    for j,(mol,mmap,title) in enumerate(mols):
        coords={mid:idx for mid,idx in mmap.items() if mid in center}
        labels={idx:str(mid) for mid,idx in coords.items()}
        hb={}
        bonds=([(7,22),(12,13)] if j==1 else ([(7,6),(12,13)] if j==2 else []))
        colors={}
        for a,b in bonds:
            bo=mol.GetBondBetweenAtoms(mmap[a],mmap[b]) if a in mmap and b in mmap else None
            if bo:
                hb[bo.GetIdx()]=True
                colors[bo.GetIdx()]=(1,.22,.27) if (a,b)==(7,22) else ((.05,.62,.38) if (a,b)==(7,6) else (.08,.48,.72))
        for atom in mol.GetAtoms(): atom.SetAtomMapNum(0)
        drawer=rdMolDraw2D.MolDraw2DCairo(1300,650);o=drawer.drawOptions();o.padding=.11;o.bondLineWidth=4;o.maxFontSize=48
        drawer.DrawMolecule(mol,highlightAtoms=list(coords.values()),highlightBonds=list(hb),
            highlightAtomColors={idx:(.98,.83,.48) for idx in coords.values()},highlightBondColors=colors)
        # Keep map IDs separate from RDKit's atom symbols; each molecule has its own indices.
        positions={mid:drawer.GetDrawCoords(idx) for mid,idx in coords.items()}
        drawer.FinishDrawing();from io import BytesIO
        tile=Image.open(BytesIO(drawer.GetDrawingText())).convert('RGB')
        offsets=({6:(65,-70)},
                 {7:(-65,-70),22:(55,65),12:(-55,-70),13:(55,-70)},
                 {6:(60,-55),7:(60,-70),12:(-55,-65),13:(-70,55)})[j]
        label_draw=ImageDraw.Draw(tile)
        for mid,pos in positions.items():
            dx,dy=offsets[mid]
            label_draw.text((pos.x+dx,pos.y+dy),str(mid),anchor='mm',font=_font(54,True),
                            fill='#17324D',stroke_width=5,stroke_fill='white')
        top=175 if j<2 else 1130
        im.paste(tile,(xcenters[j]-650,top))
        d.text((xcenters[j],top+700),title,anchor='mm',font=_font(43,True),fill=ink)
    # Arrow indicates the AI-recorded net transformation, without mechanistic intermediates.
    d.text((1500,505),'+',anchor='mm',font=_font(105,True),fill=teal)
    d.line((1500,925,1500,1055),fill=teal,width=12);d.polygon([(1500,1090),(1460,1025),(1540,1025)],fill=teal)
    d.text((90,1940),'결합 변화 (원자 번호는 원본 반응 매핑 ID)',font=_font(40,True),fill=ink)
    legend=[(red,'소실  C7–N22'),(green,'생성  C7–S6'),('#147AB5','유지  C12–N13')]
    for i,(color,label) in enumerate(legend):
        x=120+i*950;d.line((x,2100,x+130,2100),fill=color,width=14);d.text((x+170,2070),label,font=_font(45,True),fill=color)
    d.text((90,2330),'구조는 AiZynthFinder 제안의 원자 매핑 기반 순변환이다. 반응 기전·중간체·실험 성공을 뜻하지 않는다.',font=_font(35),fill='#5B6872')
    path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True);im.save(path,dpi=(300,300));return im.size




def conditions_yield(context,destination):
    """Compact summary of saved condition candidates and yield applicability."""
    cond=context['model_outputs']['conditions'];ask=[x for x in cond if x['source_model']=='askcos'];par=[x for x in cond if x['source_model']=='parrot']
    if len(ask)!=3 or len(par)!=3:raise ValueError('expected six saved candidates')
    if any(x['status']!='not_applicable' or x['reportable_yield_percent'] is not None for x in context['yield_assessments']):
        raise ValueError('yield state inconsistent')
    im=Image.new('RGB',(2800,1050),'white');d=ImageDraw.Draw(im);ink='#17324D';teal='#087E78';gray='#596A78'
    d.text((85,30),'az-1 · 조건 후보 및 수율 적용성',font=_font(55,True),fill=ink)
    for i,(title,rows) in enumerate([('ASKCOS · 반응 온도 제공',ask),('Parrot · 온도/시간 미제공',par)]):
        x=85+i*1370;d.rounded_rectangle((x,105,x+1295,690),radius=25,outline=teal,width=5)
        d.text((x+35,135),title,font=_font(43,True),fill=teal)
        for j,row in enumerate(rows):
            y=220+j*125
            if i==0:
                extra=', '.join(NAMES.get(a['smi_or_name'],a['smi_or_name']) for a in row['raw_agents'] if a['smi_or_name'] not in ('Cc1ccc(S)c(C)c1','Nc1ccccc1N1CCNCC1'))
                line=f"{row['rank']}위  {row['temperature_kelvin']:.2f} K / {row['temperature_celsius']:.2f} °C   score {row['source_score']:.5f}"
                d.text((x+35,y),line,font=_font(33),fill=ink);d.text((x+35,y+48),extra,font=_font(30),fill=gray)
            else:
                slots=row['raw_agents'];line=f"{row['rank']}위  score {row['source_score']:.4f}"
                detail='  '.join(f'{k}: {NAMES.get(slots[k], slots[k]) if slots[k] else "빈 슬롯"}' for k in ('solvent1','solvent2','reagent1'))
                d.text((x+35,y),line,font=_font(33),fill=ink);d.text((x+35,y+48),detail,font=_font(29),fill=gray)
    d.text((85,755),'Yield-BERT / DRFP 적용 불가 · AI 예측 수율 미제시',font=_font(41,True),fill='#B64040')
    d.text((85,825),'문헌 수율 9건은 별도 비교 자료',font=_font(35),fill=ink)
    d.text((85,900),'전체 슬롯·원본 SMILES·amt·score·미제공 단위는 상세 조건표 참조',font=_font(28),fill=gray)
    path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True);im.save(path,dpi=(300,300));return im.size
