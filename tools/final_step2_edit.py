from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8').replace('size=max(size,38)','size=max(size,48)');p.write_text(s,'utf-8')
p=Path('skill/synthesis-report/SKILL.md');s=p.read_text('utf-8').replace('2.1.1-dev-step1','2.1.1-dev-step2');s+='''

## STEP 2 개발 도식 계약

검증된 AiZynthFinder 원본을 이용한 `route_comparison`, 원본 atom map으로 확인한 `bond_changes`, 저장된 ASKCOS·Parrot·수율 상태를 요약한 `conditions_yield` 세 그림을 경로·조건 절에 배치한다. 원본 이미지 14장과 별도로 추적하고 figure manifest 기준으로 전체 수를 검사한다. 원자 map ID는 RDKit 0-based 인덱스나 SDF 1-based 번호와 혼용하지 않는다. 신규 도식의 구조·번호·점수·재고·온도·수율 적용 상태는 문서 생성 전에 원본 context와 대조한다. 그림은 AI 제안 구조와 저장된 예측 요약이며 실험 기전 또는 성공 결과로 서술하지 않는다. 이 개발 상태는 최종 2.1.1 배포본이 아니다.
''';p.write_text(s,'utf-8')
p=Path('skill/synthesis-report/references/report_style.md');s=p.read_text('utf-8');s+='\nSTEP 2 그림 ID `route_comparison`, `bond_changes`, `conditions_yield`를 기존 14장과 함께 배치·참조한다. 중복 본문 해석을 새로 만들지 않는다. 그림 속 매핑 ID와 SDF 원자 번호를 구분한다.\n';p.write_text(s,'utf-8')
