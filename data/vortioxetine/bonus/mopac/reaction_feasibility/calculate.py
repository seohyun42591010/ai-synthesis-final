"""Isolated PM7/COSMO comparison; no pKa calculation."""
import json, os, subprocess, re, hashlib, csv
from pathlib import Path
import numpy as np
from rdkit import Chem, rdBase
from rdkit.Chem import AllChem, rdMolDescriptors
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parents[4]
BIN=Path(r'C:\Program Files\MOPAC\bin\mopac.exe')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    original={str(p.relative_to(PROJECT)):sha(p) for base in ['mopac','epi_suite'] for p in (PROJECT/'data/vortioxetine/bonus'/base).rglob('*') if p.is_file() and ROOT not in p.parents}
    reaction=json.loads((PROJECT/'data/vortioxetine/conditions/reaction.json').read_bytes())
    assert reaction['forward'].split('>>')[0].split('.')[0]=='Cc1ccc(S)c(C)c1'
    mol=Chem.AddHs(Chem.MolFromSmiles('Cc1ccc(S)c(C)c1'))
    s=next(a.GetIdx() for a in mol.GetAtoms() if a.GetSymbol()=='S')
    h=next(a.GetIdx() for a in mol.GetAtomWithIdx(s).GetNeighbors() if a.GetSymbol()=='H')
    c=next(a.GetIdx() for a in mol.GetAtomWithIdx(s).GetNeighbors() if a.GetSymbol()=='C')
    rw=Chem.RWMol(mol); rw.RemoveAtom(h); rw.GetAtomWithIdx(s).SetFormalCharge(-1); rw.GetAtomWithIdx(s).SetNoImplicit(True)
    anion=rw.GetMol(); Chem.SanitizeMol(anion)
    assert anion.GetNumAtoms()==mol.GetNumAtoms()-1 and Chem.GetFormalCharge(anion)==-1
    inputs={'route_id':'az-1','step_id':'az-1-s1','atom_numbering':'1-based SDF/MOPAC order, distinct from reaction atom maps','sulfur_atom':s+1,'carbon_atom':c+1,'removed_hydrogen_neutral_atom':h+1,'anion_to_neutral_atom_map':{str(i+1):i+1 if i<h else i+2 for i in range(anion.GetNumAtoms())},'seed':9966051,'environment':'PM7 COSMO EPS=78.4; approximate water dielectric; no explicit solvent/ions','original_hashes':original}
    save(ROOT/'input.json',inputs)
    results=[]; runs=[]
    for name,m,charge in [('neutral',mol,0),('thiolate',anion,-1)]:
        folder=ROOT/name; folder.mkdir(exist_ok=True)
        params=AllChem.ETKDGv3(); params.randomSeed=9966051; params.numThreads=1
        assert AllChem.EmbedMolecule(m,params)==0
        mmff=AllChem.MMFFOptimizeMolecule(m,mmffVariant='MMFF94',maxIters=1000); assert mmff==0
        Chem.MolToMolFile(m,str(folder/'initial.sdf'))
        Chem.MolToXYZFile(m,str(folder/'initial.xyz'))
        coords=m.GetConformer().GetPositions(); syms=[a.GetSymbol() for a in m.GetAtoms()]
        rows=['%s %.10f 1 %.10f 1 %.10f 1'%(sym,*xyz) for sym,xyz in zip(syms,coords)]
        env={**os.environ,'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
        for stem,kw in [('charge_check',f'PM7 XYZ CHARGE={charge} SINGLET CHARGES'),('final',f'PM7 XYZ CHARGE={charge} SINGLET GNORM=0.5 LET DDMIN=0.0 AUX EPS=78.4')]:
            (folder/(stem+'.mop')).write_text('\n'.join([kw,name,'ETKDGv3 MMFF94 single conformer',*rows,'','']),encoding='ascii')
            run=subprocess.run([str(BIN),stem+'.mop'],cwd=folder,env=env,capture_output=True)
            (folder/(stem+'_console.txt')).write_bytes(run.stdout+run.stderr)
            runs.append({'species':name,'job':stem,'keywords':kw,'exit_code':run.returncode})
        raw=(folder/'final.out').read_text(errors='replace')
        assert 'JOB ENDED NORMALLY' in raw and 'SCF FIELD WAS ACHIEVED' in raw and 'GEOMETRY OPTIMISED' in raw
        def nums(p): return [float(x) for x in re.search(p,raw).groups()]
        heat=nums(r'FINAL HEAT OF FORMATION\s*=\s*([-\d.]+) KCAL/MOL')[0]
        homo,lumo=nums(r'HOMO LUMO ENERGIES \(EV\)\s*=\s*([-\d.]+)\s+([-\d.]+)')
        gradient=nums(r'GRADIENT NORM\s*=\s*([-\d.]+)')[0]; assert gradient<0.5
        lines=raw.rsplit('CARTESIAN COORDINATES',1)[1].strip().splitlines()[:len(syms)]
        xyz=[]
        for i,line in enumerate(lines):
            v=line.split(); assert v[:2]==[str(i+1),syms[i]]; xyz.append(list(map(float,v[2:])))
        xyz=np.array(xyz)
        outmol=Chem.Mol(m)
        for i,pos in enumerate(xyz): outmol.GetConformer().SetAtomPosition(i,pos)
        Chem.MolToMolFile(outmol,str(folder/'optimized.sdf')); Chem.MolToXYZFile(outmol,str(folder/'optimized.xyz'))
        charge_rows=raw.rsplit('NET ATOMIC CHARGES AND DIPOLE CONTRIBUTIONS',1)[1]
        partial=float(re.search(r'^\s*'+str(s+1)+r'\s+S\s+([-\d.]+)',charge_rows,re.M)[1])
        results.append({'species':name,'smiles':Chem.MolToSmiles(Chem.RemoveHs(m)),'formula':rdMolDescriptors.CalcMolFormula(m),'total_formal_charge_e':charge,'electron_count':sum(a.GetAtomicNum() for a in m.GetAtoms())-charge,'multiplicity':1,'sulfur_atom_1based':s+1,'sulfur_partial_charge_e':partial,'partial_charge_method':'MOPAC NET ATOMIC CHARGES (NDDO population analysis; not electrostatic-potential fitted)','s_h_angstrom':float(np.linalg.norm(xyz[s]-xyz[h])) if name=='neutral' else None,'c_s_angstrom':float(np.linalg.norm(xyz[s]-xyz[c])),'homo_ev':homo,'lumo_ev':lumo,'gap_ev_derived':round(lumo-homo,6),'heat_of_formation_kcal_mol':heat,'gradient_norm_kcal_mol_angstrom':gradient,'optimization_converged':True,'scf_converged':True,'source':name+'/optimization.out'})
    save(ROOT/'electronic_results.json',results)
    save(ROOT/'execution.json',{'version':subprocess.check_output([str(BIN),'--version'],text=True).strip(),'executable_sha256':sha(BIN),'rdkit':rdBase.rdkitVersion,'runs':runs,'solvent':'COSMO EPS=78.4','repeat_run':False,'frequency_analysis':False})
    with (ROOT/'electronic_comparison.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
    assert all(sha(PROJECT/p)==v for p,v in original.items())
    print(json.dumps(results,indent=2))
if __name__=='__main__': main()
