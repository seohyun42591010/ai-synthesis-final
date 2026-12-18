from pathlib import Path
import json,hashlib,shutil
from PIL import Image
from synthesis_pipeline.route_figures import route_comparison,bond_changes,conditions_yield,mapping_table,sdf_product_crosswalk
src=Path('results/20261217T114554Z_75a20a83be73');dst=Path('report/step2_visuals/context_run')
shutil.copytree(src,dst,dirs_exist_ok=True)
c=json.loads((dst/'report_context.json').read_text('utf-8'));m=mapping_table(c)
m['SDF_product_crosswalk']=sdf_product_crosswalk(c,dst/'evidence/bonus/discovery_studio/vortioxetine_pm7_optimized.sdf')
(dst/'atom_mapping_table.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n','utf-8')
for key,make,title in [
 ('route_comparison',route_comparison,'AiZynthFinder 역합성 경로 비교'),
 ('bond_changes',bond_changes,'az-1 정방향 구조와 결합 변화'),
 ('conditions_yield',conditions_yield,'az-1 조건 예측과 수율 적용성')]:
 path=dst/'figures'/f'{key}.png';size=make(c,path);hash=hashlib.sha256(path.read_bytes()).hexdigest();eid='fig-'+key
 source_ids=({'route_comparison':['az-stats','az-1','az-2'],
              'bond_changes':['mapping','az-step'],
              'conditions_yield':[*(item['review_id'] for item in c['model_outputs']['conditions']),
                                  'input-scope','literature-yields']})[key]
 if any(source_id not in c['evidence'] for source_id in source_ids):
  raise ValueError(f'missing figure source evidence: {key}')
 c['figures'].append(dict(id=key,path=path.relative_to(dst).as_posix(),size=list(size),title=title,
                          description='검증된 보관 자료로 생성한 RDKit 구조 및 데이터 도식',evidence_id=eid,
                          source_evidence_ids=source_ids,generation_method='RDKit 2D + Pillow',sha256=hash))
 c['evidence'][eid]=dict(path=path.relative_to(dst).as_posix(),sha256=hash,locator='',kind='RDKit')
manifest=json.loads((dst/'run_manifest.json').read_text('utf-8'))
for f in c['figures'][-3:]:manifest['artifacts'][f['path']]=f['sha256']
(dst/'report_context.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n','utf-8')
manifest['artifacts']['report_context.json']=hashlib.sha256((dst/'report_context.json').read_bytes()).hexdigest()
(dst/'run_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf-8')
body=Path('report/step1_regression/report.md').read_text('utf-8')
body=body.replace('## AI 역합성 경로 분석','## AI 역합성 경로 분석\n\n{{ref:route_comparison}}\n\n{{figure:route_comparison}}',1)
body=body.replace('## 반응 조건 예측 및 비교','{{ref:bond_changes}}\n\n{{figure:bond_changes}}\n\n## 반응 조건 예측 및 비교\n\n{{ref:conditions_yield}}\n\n{{figure:conditions_yield}}',1)
Path('report/step2_visuals/regression.md').write_text(body,'utf-8')
print(len(c['figures']),manifest['artifacts']['report_context.json'])
