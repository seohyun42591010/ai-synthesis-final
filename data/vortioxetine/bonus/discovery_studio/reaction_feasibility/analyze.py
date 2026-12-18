import json,hashlib,csv
from pathlib import Path
import numpy as np
from rdkit import Chem,rdBase
from rdkit.Chem import AllChem
R=Path(__file__).resolve().parent; P=R.parents[4]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,x):(R/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
original={str(p.relative_to(P)):sha(p) for base in ['discovery_studio','mopac','epi_suite'] for p in (P/'data/vortioxetine/bonus'/base).rglob('*') if p.is_file() and R not in p.parents}
reaction=json.loads((P/'data/vortioxetine/conditions/reaction.json').read_bytes())
smiles=reaction['forward'].split('>>')[0].split('.')
results=[]
for name,smi,target,mapid in [('thiol',smiles[0],5,6),('aniline',smiles[1],1,7)]:
 m=Chem.AddHs(Chem.MolFromSmiles(smi)); a=m.GetAtomWithIdx(target)
 assert (a.GetSymbol()=='S' if name=='thiol' else a.GetSymbol()=='C' and a.GetIsAromatic() and any(n.GetSymbol()=='N' and n.GetTotalNumHs(includeNeighbors=True)==2 for n in a.GetNeighbors()))
 params=AllChem.ETKDGv3();params.randomSeed=9966051;params.numThreads=1
 assert AllChem.EmbedMolecule(m,params)==0
 assert AllChem.MMFFOptimizeMolecule(m,maxIters=1000,mmffVariant='MMFF94')==0
 Chem.MolToMolFile(m,str(R/(name+'.sdf')))
 xyz=m.GetConformer().GetPositions(); center=xyz[target]; radii=np.array([{'H':1.2,'C':1.7,'N':1.55,'S':1.8}[at.GetSymbol()] for at in m.GetAtoms()])
 # Uniform deterministic Fibonacci sphere; probe-center surface on center atom.
 n=2048;i=np.arange(n);z=1-2*(i+.5)/n;phi=i*np.pi*(3-np.sqrt(5));dirs=np.column_stack((np.sqrt(1-z*z)*np.cos(phi),np.sqrt(1-z*z)*np.sin(phi),z))
 others=[j for j in range(m.GetNumAtoms()) if j!=target]
 points=center+dirs*(radii[target]+1.4)
 blocked=(np.linalg.norm(points[:,None,:]-xyz[others],axis=2)<(radii[others]+1.4)).any(axis=1)
 exposed=float((~blocked).mean()); sasa=float(exposed*4*np.pi*(radii[target]+1.4)**2)
 near=sorted([{'atom_1based':j+1,'element':m.GetAtomWithIdx(j).GetSymbol(),'distance_angstrom':float(np.linalg.norm(center-xyz[j])),'directly_bonded':m.GetBondBetweenAtoms(target,j) is not None} for j in others],key=lambda x:x['distance_angstrom'])
 # Radial access ray sampled from 5 A to solvent-contact distance; geometric, no reaction path assertion.
 rayblocked=np.zeros(n,dtype=bool)
 for d in np.linspace(5,radii[target]+1.4,25):
  q=center+dirs*d; rayblocked|=(np.linalg.norm(q[:,None,:]-xyz[others],axis=2)<radii[others]+1.4).any(axis=1)
 results.append({'species':name,'smiles':smi,'sdf':name+'.sdf','reaction_map':mapid,'sdf_atom_1based':target+1,'rdkit_index_0based':target,'neighbors_1based':[x.GetIdx()+1 for x in a.GetNeighbors()],'center_sasa_angstrom2':sasa,'exposed_fraction':exposed,'radial_unblocked_fraction':float((~rayblocked).mean()),'atoms_within_4_angstrom':sum(x['distance_angstrom']<4 for x in near),'nearest_atoms':near,'atom_table':[{'sdf_1based':at.GetIdx()+1,'element':at.GetSymbol(),'neighbors_1based':[x.GetIdx()+1 for x in at.GetNeighbors()]} for at in m.GetAtoms()]})
save('result.json',{'route_id':'az-1','step_id':'az-1-s1','status':'external_geometry_analysis_complete_images_pending','method':{'embedding':'ETKDGv3','seed':9966051,'optimization':'MMFF94 converged maxIters=1000','conformers_each':1,'radii_angstrom':{'H':1.2,'C':1.7,'N':1.55,'S':1.8},'radii_source':'Bondi convention','sasa_method':'Shrake-Rupley style Fibonacci sampling, 2048 points on center atom, probe 1.4 A; all other explicit atoms included','radial_method':'same 2048 directions; 25 distances from 5 A to center radius + 1.4 A; exclude center only; obstruction if probe center inside another atom radius + 1.4 A'},'materials':results,'discovery_studio':{'direct_visualization_completed':False,'images_status':'pending_user_capture','expected_images':[x+'_'+y+'.png' for x in ['thiol','aniline'] for y in ['ball_and_stick','cpk']]},'limitations':['single conformer; no statistical conformer sampling','probe is spherical water-size geometric proxy, not the actual attacking reactant','no reaction complex, solvent, activated intermediate or transition state; no mechanism, rate, barrier or yield conclusion','carbon center bonded to NH2: exposure does not establish displacement feasibility']})
save('execution.json',{'rdkit':rdBase.rdkitVersion,'external_tool':'RDKit and numpy only','discovery_studio_executed':False,'original_hashes':original,'originals_preserved':all(sha(P/p)==v for p,v in original.items())})
with (R/'accessibility_comparison.csv').open('w',newline='',encoding='utf-8') as f:
 keys=['species','sdf_atom_1based','reaction_map','center_sasa_angstrom2','exposed_fraction','radial_unblocked_fraction','atoms_within_4_angstrom'];w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:r[k] for k in keys} for r in results)
print(json.dumps([{k:v for k,v in r.items() if k not in ['atom_table','nearest_atoms']} for r in results],indent=2))
