import json, csv, hashlib, re
from pathlib import Path
R=Path(__file__).resolve().parent
P=R.parents[4]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x): (R/name).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
data=json.loads((R/'electronic_results.json').read_bytes())
for row in data: row['source']=row['species']+'/final.out'
save('electronic_results.json',data)
with (R/'electronic_comparison.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
refs={'retrieved':'2026-12-17','target':{'name':'2,4-dimethylbenzenethiol','smiles':'Cc1ccc(S)c(C)c1','cas':'13616-82-5','pubchem_cid':83617,'experimental_pka':None,'status':'No verified experimental pKa located in the sources searched','secondary_prediction':{'value':7.02,'uncertainty_as_displayed':0.48,'unit':'dimensionless','type':'Predicted; method and solvent unspecified; not used for quantitative equilibrium','url':'https://www.chemicalbook.com/CASEN_13616-82-5.htm','location':'Chemical Properties [pka], lines 74-75; SMILES lines 88-89'}},'references':[{'name':'Thiophenol (analog only)','smiles':'Sc1ccccc1','pka':6.6,'unit':'dimensionless','type':'compiled reference value, not a new measurement; original method not checked','temperature_c':25,'solvent':'aqueous reference context; source does not give individual measurement conditions','url':'https://owl.umass.edu/departments/OrganicChemistry/appendix/pKaTable.html','location':'Thiophenol row; heading 25 C; footnote Serjeant and Dempsey IUPAC 1979'},{'name':'Bicarbonate ion','smiles':'O=C(O)[O-]','pka':10.33,'unit':'dimensionless','type':'compiled aqueous reference value','temperature_c':25,'ionic_strength':0,'solvent':'water','url':'https://terpconnect.umd.edu/~alba/ence433/S-99/exam1/exam1.html','location':'Selected Acidity Constants (Aqueous Solution, 25 C, I=0), Bicarbonate ion row'}],'mopac_manual':[{'url':'https://openmopac.net/Manual/pKa_table.html','finding':'pKa keyword predicts ionizable hydrogen attached to oxygen using hydrogen charge and O-H length; S-H outside scope'},{'url':'https://openmopac.net/Manual/eps.html','finding':'EPS selects solvent dielectric and enables COSMO'},{'url':'https://openmopac.net/Manual/charges.html','finding':'CHARGES identifies ionized sites then stops; separate from partial-charge analysis'}]}
save('pka_references.json',refs)
original=json.loads((R/'input.json').read_bytes())['original_hashes']
assert all(sha(P/p)==h for p,h in original.items())
ask=P/'data/vortioxetine/conditions/askcos_serving/output.json'
conditions=json.loads(ask.read_bytes())
assert all(any(a['smi_or_name']=='O=C([O][K])[O][K]' and 'role' not in a for a in conditions[i]['agents']) for i in [1,2])
for row in data:
 raw=(R/row['source']).read_text()
 assert 'GEOMETRY MAY NOT BE COMPLETELY OPTIMIZED' not in raw
 assert 'NO. OF FILLED LEVELS    =         24' in raw
 charges=re.findall(r'^\s*\d+\s+[CHS]\s+(-?\d+\.\d+)\s+',raw.split('NET ATOMIC CHARGES AND DIPOLE CONTRIBUTIONS')[-1].split('DIPOLE           X')[0],re.M)
 assert abs(sum(map(float,charges))-row['total_formal_charge_e'])<1e-4
result={'schema_version':1,'route_id':'az-1','step_id':'az-1-s1','mopac_pka':{'status':'not_applicable','value':None,'reason':'Only O-H hydrogens covered by documented empirical feature; no S-H pKa calculated'},'method':{'software':'MOPAC 23.2.5','hamiltonian':'PM7','solvent_model':'COSMO','dielectric_constant':78.4,'optimizer':'EF LET DDMIN=0.0','gradient_threshold':0.5,'initial_geometry':'RDKit ETKDGv3 seed 9966051, MMFF94','conformers_per_species':1},'electronic_properties':data,'atom_correspondence':'S6/C5 in both SDFs; S-H hydrogen is neutral atom 15; remaining atom map in input.json; these are not retrosynthesis mapping numbers','base_assessment':{'askcos_source':str(ask.relative_to(P)),'askcos_sha256':sha(ask),'potassium_carbonate_present_ranks':[2,3],'role_in_model':None,'role_interpretation':'carbonate base is chemical interpretation, not an ASKCOS-assigned role','equilibrium':'ArSH + CO3(2-) <=> ArS(-) + HCO3(-)','conclusion_ko':'수용액의 티오페놀 유사체 참고 pKa와 탄산수소 이온의 pKa 차이는 탄산염의 티올 탈양성자화 관여 가능성을 지지한다. 정확한 대상의 검증된 실험 pKa를 확보하지 못했으므로 정량 평형상수는 제시하지 않는다. 아릴아민 활성화와 전체 C-S 결합 형성의 타당성은 별개로 남는다.'},'interpretation_ko':'음이온에서 황의 순원자전하가 더 음으로 나타나며 HOMO 에너지가 높아진다. 이는 동일 PM7/COSMO 설정에서 전자 분포와 궤도 특성이 달라짐을 나타낸다. 부분전하는 관측량이나 형식전하 자체가 아니며, 생성 엔탈피의 차이만으로 탈양성자화 자유에너지 또는 pKa를 얻을 수 없다.','limitations':['single conformer; no frequency verification or global-minimum search','COSMO dielectric only; no explicit water, potassium ion pairing, ionic strength or actual mixed solvents','not a reaction energy, transition-state, kinetic, safety, yield or experimental-success verification','target experimental pKa unavailable; secondary prediction has unspecified solvent/model'],'validation':{'charge_check_neutral':0,'charge_check_thiolate_sulfur':-1,'total_electrons_each':74,'occupied_valence_orbitals_each':24,'partial_charge_sums_match':True,'original_mopac_epi_files_preserved':True,'rerun_reproducibility_tested':False},'evidence_hashes':{str(p.relative_to(R)):sha(p) for p in R.rglob('*') if p.is_file() and p.suffix in ['.out','.mop','.sdf','.xyz']}}
save('result.json',result)
execution=json.loads((R/'execution.json').read_bytes()); execution['date']='2026-12-17'; execution['optimization_attempts']=[{'file':'neutral/optimization.out','status':'incomplete trust radius; gradient 0.62960'},{'file':'neutral/bfgs.out','status':'incomplete; gradient 3.10221'},{'file':'neutral/final.out','status':'converged; gradient 0.35235'},{'file':'thiolate/final.out','status':'converged; gradient 0.40654'}]; save('execution.json',execution)
hashes={str(p.relative_to(R)):sha(p) for p in R.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
(R/'SHA256SUMS.txt').write_text(''.join(f'{h}  {p}\n' for p,h in sorted(hashes.items())),encoding='utf-8')
assert all(sha(R/p)==h for p,h in hashes.items())
print('Verified',len(hashes),'files; original files preserved:',len(original))
