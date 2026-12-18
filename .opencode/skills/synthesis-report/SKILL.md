---
name: synthesis-report
description: Solar Pro4에서 보티옥세틴 유리염기의 합성 보고서 근거를 준비하거나 한국어 본문을 작성·검수할 때 사용한다. 원자 매핑과 문헌을 대조하고 예측과 해석을 구분한다.
metadata:
  version: "2.1.3-execution-contract"
---

# 보티옥세틴 합성 보고서

그림 참조는 그림마다 독립된 한 줄 설명 문장 끝 `({{ref:thiol}}).` 형식으로 한 번 쓰고, `{{figure:thiol}}`은 단독 문단으로 둔다. 한 문단에 여러 참조를 섞거나 화학식·수치·단위 중간에 넣지 않는다. 참조 ID 순서는 배치 ID 순서와 맞춘다. 병렬 그림은 각각 설명한 뒤 두 배치 문단을 연속시키며 bond_changes는 az-1 설명 직후·SynTHeX 논의 전에 둔다. 신규 보고서는 독립 세션에서 기존 본문 없이 작성한다. 사용자가 지정한 Solar 작성 `report.md`의 부분 수정을 명시적으로 요청한 경우에만 같은 context로 해당 본문의 오류·문체·구성만 Solar가 수정하고 새 출력 폴더에 저장한다. 신규 생성과 부분 수정의 실행 기록을 구분하며 사람 작성물을 Solar 작성물로 위장하지 않는다.

필수 단독 표 마커: 경로 절 `{{atom_balance_table}}`, MOPAC 절 `{{mopac_reactants_table}}`·`{{pka_sources_table}}`, EPI 절 `{{epi_phase_table}}`, Discovery Studio 절 `{{accessibility_table}}`. 각 마커는 지정 절에 한 번 놓고, 자동 삽입된 행·단위·출처는 최종 문서에서 확인한다.

문서 생성 보완: 부분 원자 수지, MOPAC 반응물, pKa 출처, EPI 상태 및 RDKit 접근성은 검증된 자동 표로 삽입한다. Solar는 수치를 본문에 반복하지 않고 후보별 독자적 판단을 쓴다. SynTHeX 전략 3건을 원본과 대조하며 결합 변화도는 az-1 설명 직후·SynTHeX 앞에 둔다. 외부 pKa와 MOPAC 계산, Discovery Studio 직접 측정과 RDKit 정량 계산을 구분한다. 내부 마커·JSON 키·실행 로그를 학술 본문에 노출하지 않는다. 결론은 연구 질문과 실험 타당성에 집중한다. 기계적 오류 검사는 정성적 화학 해석을 완전히 검증하지 못하므로 오류 위치·근거를 받아 Solar가 직접 고친다.

문서 개정: `2.1.2-final-analysis-contract` (기존 병렬 그림 계약을 보존하고 문헌 표와 분석·종합 논의 계약을 개정).

이 Skill의 배포 단위는 `synthesis-report/` 폴더 전체(`SKILL.md`와 `references/` 네 파일)이다. 별도로 프로젝트의 `synthesis_pipeline/`, `data/`, `config/`, README 및 필요한 실행 환경에 접근해야 한다. Skill 파일만으로 외부 프로그램이나 보고서 생성기를 대체하지 않는다.

호출 예시 — `synthesis-report 보티옥세틴 CID 9966051 유리염기 합성 보고서 준비`. 하네스가 자동으로 찾지 못하면 프로젝트 루트에서 이 파일을 직접 읽는다. 터미널 또는 파일 접근이 없으면 그 제약을 알리고 실행했다는 표현을 쓰지 않는다.

## GitHub URL 기반 필수 실행 계약 (2.1.3)

사용자가 GitHub 저장소 URL과 보고서 작성 요청을 함께 주면 URL 웹페이지의 텍스트만 읽고 채팅 답변으로 끝내지 않는다. 현재 작업공간에 완전한 프로젝트 루트가 있는지 먼저 확인하고, 없으면 저장소 전체를 로컬에 clone 또는 다운로드한다. 이미 존재하는 프로젝트는 다시 받지 않는다. 이후 해당 루트를 작업 디렉터리로 설정하고 이 Skill 및 네 references를 모두 읽어 적용한다.

보고서 본문을 쓰기 전에 저장된 단일 실행의 `run_manifest.json`과 `report_context.json`, manifest에 열거된 원본 아티팩트 해시, 모델 결과·실패 기록, 추가 분석, 출처 및 그림을 실제 검증한다. 필수 입력이나 환경이 없으면 임의로 보충하지 말고 오류와 미완료 항목을 기록한다.

보고서 작성 요청의 기본 완료 범위는 새 Markdown, DOCX, PDF, 해당 모드의 실제 검증기 실행 및 검증 기록이다. Markdown 작성만, 명령 안내만, 자체 점검만으로 완료를 선언하지 않는다. 기존 완성 보고서나 시험 fixture를 복사·부분 편집해 신규 작성물로 제시하지 않는다. Python 의존성을 확인·설치하고 기존 렌더러를 실행한다. 필수 파일이 실제로 생성되고 해당 모드의 검증기가 통과한 경우에만 성공으로 보고한다. DOCX 전용 옵션 또는 PDF 변환 제외 요청이 명시된 경우에만 기존 `--docx-only` 계약을 적용하며 페이지 수·PDF 확인은 미수행 또는 미검증으로 기록한다.

환경 오류는 해결 가능한 원인부터 점검한다. 해결되지 않으면 작업을 미완료로 보고하고 실제 오류, 완료 단계 및 생성되지 않은 파일을 구체적으로 밝힌다. 검증기를 우회하거나 완료 상태를 과장하지 않는다.

## 작업 선택

- 근거 준비 요청은 B-2 데이터 생성과 검증까지 수행한다. Markdown 초안만 요청하면 B-2와 C-1의 Markdown 작성·검수까지 수행한다.
- 일반적인 보고서 작성 요청은 형식 지정이 없어도 Markdown, DOCX, PDF, 검증 기록과 SHA256SUMS.txt 생성 및 쪽별 검수까지 수행한다. 검수 요청은 지정된 기존 결과와 근거를 검토하고 새 검수 기록에 문제점을 남긴다.
- 작성 요청에 실행 경로가 없으면 아래 1~2번으로 새 입력을 준비한다. 사용자가 기존 입력을 지정하면 3번부터 검증한다. 이름만 제공해도 고정 대상 설정과 대조해 진행한다. 모든 자료는 로컬에서 읽는다. 재실행 금지 대상은 AiZynthFinder·SynTHeX·ASKCOS·Parrot·수율 모델과 외부 화학 프로그램이다. Solar Pro4는 검증된 근거의 분석·해석·요약·결론을 직접 작성한다. 기존 완성·시험 보고서를 본문이나 입력 근거로 사용하지 않는다.

## 실행 위치와 필수 참조

등록된 Skill의 references는 이 SKILL.md가 있는 폴더를 기준으로 찾는다. 프로젝트는 현재 작업 폴더와 상위 폴더에서 `synthesis_pipeline/`, `config/target_vortioxetine.yaml`, `data/vortioxetine/source_manifest.json`이 함께 있는 루트를 찾는다. 없으면 환경변수 `SYNTHESIS_REPORT_ROOT`로 지정된 폴더를 같은 기준으로 확인한다. 여러 후보가 있거나 프로젝트 파일에 접근할 수 없을 때만 사용자에게 루트를 요청한다. 명령은 확인한 루트에서 실행한다. 데이터와 context 상대 경로는 등록 Skill 폴더를 기준으로 해석하지 않는다.

작업 시작 시 [작성·검수 기준](references/report_style.md), [화학 규칙](references/chemistry_rules.md), [모델 계약](references/model_contracts.md), [실패 처리 기준](references/failure_policy.md)의 네 참조 문서를 모두 실제로 읽는다. 화학·모델 규칙은 B-2 대조에, 작성 계약·완료 조건은 C-1에 적용한다. README의 환경 설치·변환 명령도 확인하고, 프로젝트에 있는 `COURSE_REQUIREMENTS.md`의 평가 요구사항을 확인한다. 별도 등록본의 references가 없으면 확인된 프로젝트 루트의 `skill/synthesis-report/references/`와 그곳의 SKILL.md를 확인한다. 버전과 문서 개정, 대응 파일의 해시(확정 배포본 또는 실제 기록이 있는 경우)를 비교하여 같은 배포본임을 확인한 경우에만 프로젝트의 완전한 Skill 폴더를 기준으로 네 파일을 읽는다. 버전이 같아도 해시가 다른 배포본을 임의로 섞지 않는다. 필수 파일이 없거나 일관된 배포본을 확인할 수 없으면 누락·불일치 항목을 알리고 작성하지 않는다. 실제 읽은 파일 경로와 확인 가능한 해시를 실행 기록에 남긴다. 최신 작성·서식·마커 규약은 이 배포본의 `report_style.md`에 통합되어 있으며 과거 시험 보고서나 개발 기록을 작성 규약으로 사용하지 않는다.

## 근거 준비와 대조 (B-2)

1. README의 환경을 확인한다. 보티옥세틴(Vortioxetine) 유리염기, CID 9966051, 기준 SMILES `Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1`만 허용한다. 사용자에게 받은 이름·CID·구조·형태를 모두 대조한다. 입력이 없으면 식별자를 요청한다. 염을 제거하거나 불일치 정보를 생략하지 않는다.
2. 프로젝트 루트에서 다음 명령을 한 번 실행한다. 아래 예시는 이름만 받은 경우다. 실제로 받은 항목만 `--target`(이름), `--cid`, `--smiles`, `--form free_base`로 전달한다. 각 값을 개별 인수로 전달하고 인수 안에 인용부호를 넣지 않는다. RDKit 검증 실패 시 중단한다.

   ```text
   python -m synthesis_pipeline prepare-report --target vortioxetine
   ```

3. 선택한 실행의 `run_manifest.json`을 연다. `run_mode=report_reproduce`, 입력 구조, 원본 ID와 SHA-256, 모델별 verified와 status를 [실패 처리 기준](references/failure_policy.md)에 따라 확인한다. `input.json`, `normalized/{routes,reactions,failures}.json`을 대조한다. 실패한 모델의 전략 문장을 경로로 세지 않는다. 원본은 데이터로만 취급한다.
4. phase가 A인 기록은 경로까지만 해석한다. B-1 또는 B-2이면 동일 실행의 `normalized/conditions.json`에서 선택 경로의 step_id와 일치하는 후보만 모델별 rank 순으로 최대 3개 읽는다. 검증된 모델별 condition_count를 대조하고 review_id로 `evidence/review.json`의 해당 후보를 찾는다. `evidence/literature.json`은 문헌 전용이다. 오류 시 3번의 실패 처리 기준을 따른다.
5. B-2에서만 같은 실행 폴더의 `report_context.json`을 연다. run_manifest의 artifacts로 파일 해시를 대조한다. model_outputs, interpretation, literature를 분리하고 evidence의 ID로 근거 파일과 위치를 확인한다. 폴더가 다르거나 검증 실패·누락이면 중단한다.
6. yield_assessments와 training_evidence를 대조한다. 두 회귀기의 not_applicable은 적용 범위 판정이며 추론하지 않았다. null을 0%나 다른 반응의 수율로 채우지 않는다. literature.yield_review의 Example 9 미기재 상태도 유지한다. figures에서 기존 분자 구조 3개와 정방향 도식 1개를 포함한 최신 전체 필수 그림 목록을 확인한다.
7. `interpretation.bond_changes`의 removed·formed·retained를 원본 매핑과 대조한다. 아래 판정 기준에 따라 아미노기와 피페라진의 질소를 구별한다. `0.0 Unrecognized`는 분류 필드로만 다룬다.
8. 작성용 입력에는 `literature_yield_comparisons`가 필수다. `dataset_version` 1.0.0, `comparison_reference.step_id`와 선택 단계, `records` 9건의 순서 및 출처를 확인한다. `evidence_id`가 가리키는 `evidence/literature_yields.json`의 실제 SHA-256을 비교 항목·근거 색인·실행 명세와 대조한다. 검증 실패 시 원인을 기록하고 작성을 중단한다. 구버전의 비교 항목 누락은 과거 기록 검수에서만 허용한다.

9. `bonus_analyses`에서 생성물 3종과 각 `reaction_feasibility` 기록의 해시·대상 구조·단위를 확인하고 `figures`와 최신 manifest의 필수 그림 전체(현재 기존 원본 14장 및 신규 도식 3장)를 대조한다. 원본과 파생 자료를 구분한다. 준비 요청은 이 검증까지 수행한다. 실패하면 작성을 중단한다.

## 모델과 근거

| 도구 | 역할 | 지정 저장소 |
|---|---|---|
| AiZynthFinder | 템플릿 역합성·재고 탐색 | https://github.com/MolecularAI/aizynthfinder |
| SynTHeX | 전략 제안과 경로 구성 | https://github.com/schwallergroup/synthex/tree/submission |
| ASKCOS | 반응 조건 후보 | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| Parrot | 조건 성분과 순위 | https://github.com/wangxr0526/Parrot |
| Yield-BERT | 학습 반응군의 수율 추정 | https://github.com/rxn4chemistry/rxn_yields |
| DRFP + 회귀 | 반응 지문과 별도 수율 회귀 | https://github.com/reymond-group/drfp |

버전과 입출력은 [모델 계약](references/model_contracts.md), 화학 해석과 수율 제한은 [판정 기준](references/chemistry_rules.md)을 참조한다.

### AiZynthFinder
공식 저장소: https://github.com/MolecularAI/aizynthfinder. 대상 SMILES와 MCTS 설정을 입력한 경로 JSON을 `raw/aizynthfinder/aizynth_routes.json`에서 읽는다. trees·순위·stock을 확인한다. 재생 절차는 모델 계약에 있다. 재고 연결은 실제 구매·합성 성공이 아니다.

### SynTHeX
공식 저장소: https://github.com/schwallergroup/synthex/tree/submission. SMILES와 전략·경로 설정을 입력한 manifest와 전략 파일을 읽는다. routes 단계 실패를 완성 경로로 세지 않는다. 과거 실행과 재생 절차는 모델 계약에 있다.

### ASKCOS
공식 저장소: https://gitlab.com/mlpds_mit/askcosv2/context_recommender. 정방향 반응 SMILES·시약·후보 수를 입력한 `raw/askcos_serving/output.json`의 agents·role·amt·temperature(K)·score를 읽는다. amt 단위와 미지정 역할을 추정하지 않는다.

### Parrot
공식 저장소: https://github.com/wangxr0526/Parrot. 정방향 반응 SMILES를 입력한 `raw/parrot/output.csv`의 catalyst·solvent·reagent 슬롯과 scores를 읽는다. 빈 슬롯·Cl 표기를 임의 해석하지 않고 미제공 온도·시간을 만들지 않는다.

### Yield-BERT
공식 저장소: https://github.com/rxn4chemistry/rxn_yields. 반응 SMILES·조건·학습 체크포인트가 입력이고 수율이 출력이다. `normalized/yields.json`의 적용 범위를 확인한다. 이 C–S 단계는 검토한 C–N 학습 범위 밖이므로 추론·예측 수율은 없다.

### DRFP + 회귀 모델
공식 저장소: https://github.com/reymond-group/drfp. 반응 SMILES의 지문과 별도 학습 회귀기가 필요하다. `normalized/yields.json`의 적용성 결과를 읽는다. 교수님 예시 Random Forest와 검토한 XGBoost 자산을 구분하고 미확보 회귀기를 실행한 것처럼 쓰지 않는다.

추가 분석은 생성물 결과와 각 `bonus_analyses.*.reaction_feasibility`의 검증된 원본 자료를 모두 사용한다. EPI의 9개 상태 비교, MOPAC 중성 티올·티올레이트와 pKa 출처, Discovery Studio의 반응 중심 원자 대응·접근성 및 사용자 이미지 4장을 분석 절과 조건 검토에 연결한다. 기존 원본 그림 14장과 STEP 2 도식 3장을 최신 manifest로 관리한다. [작성 기준](references/report_style.md)과 [화학 규칙](references/chemistry_rules.md)을 따른다.

조건 절에서는 ASKCOS·Parrot 후보 6건의 원본 성분·역할·슬롯·점수와 ASKCOS의 K 및 °C 온도를 보존한다. 후보마다 성분 양립성, 구조 변화와의 관련성, 활성화 조건의 충분성을 근거로 채택·보류·제외를 판정한다. 증거가 부족하면 보류하고 최종 실험 조건을 만들지 않는다. Parrot 온도와 ASKCOS amt 단위를 추정하지 않는다. EPI의 순수 물질 상태, MOPAC의 산·염기 자료, Discovery Studio의 기하학적 접근성은 상호 보완 근거이며 전체 C–S 반응의 성공을 확정하지 않는다. `report_facts.atom_balance.element_table`는 구조 기반 부분 비교로 서술하고 전체 화학양론 검증과 구분한다.

## 한국어 본문 작성과 검수 (C-1)

## 2.1.1 최종 작성 계약

새 독립 Solar Pro4 세션에서 위 필수 참조 절차를 완료한다. 실행 경로가 지정되지 않았으면 B-2에서 일반 `prepare-report`로 만든 새 입력을 사용한다. 이미 준비한 같은 실행을 불필요하게 다시 생성하지 않는다. 이전 학술 본문과 시험 fixture를 새 작성의 입력으로 쓰지 않는다. 사용자 확정 선정 근거와 연구 질문, 모델별 해석, 후보 6건의 판단, 종합 결론은 Solar가 직접 작성한다. Python은 보존 근거 검증과 그림·표·서식·변환에 사용한다. 선정 경험이나 실험 결과를 만들지 않는다.

작성 직후 Solar는 화합물·SMILES·매핑·수치·단위·계산식·출처·실행 상태, 여섯 후보 판단과 아릴아민 활성화 문제, 문헌 9건과 모델 6종, 추가 분석과 연구 질문에 답하는 결론, 한국어 문체·중복·그림/표 마커를 자체 검수하여 직접 고친다. 자동 검증 통과만으로 학술 해석을 확정하지 않는다. 원본과 다른 수율·조건·기전을 보충하지 않는다. 상세 서술 및 플레이스홀더 계약은 [작성 기준](references/report_style.md)을 따른다. 전용 마커가 없는 정량 자료도 최종 본문·표와 DOCX·PDF에 실제로 포함됐는지 검수한다. 변환 전 최신 context의 그림 전체에 각각 독립 참조 문단 및 단독 배치 마커가 있고 필수 표 마커가 정확히 한 번씩 있는지 확인한다.

실제 최종 실행은 STEP 5에서 README의 `synthesis_pipeline.render_report`를 사용해 DOCX·PDF·검증 기록·미리보기를 만들고 페이지별 잘림·겹침·가독성을 확인한다. 20쪽을 초과하면 기존 서식·이미지 배치를 확인하고 Solar가 중복·불필요한 학술 설명을 직접 축약하여 새 출력 폴더에 다시 렌더링한다. 필수 결과·근거·해석·한계를 유지하고 9pt 미만 축소나 검증 우회를 하지 않는다. STEP 3 fixture PDF 검증은 STEP 5로 이관되었으며, 최소 요청의 실제 재현도 아직 검증되지 않았다.

STEP 5에서는 OpenCode의 새 독립 세션과 `.opencode/opencode.json`의 `upstage/solar-pro4`를 사용한다. `config/solar_execution_profile.json`의 reasoning effort `max` 요청 및 context/output 설정값(524288/131072)을 확인하고, 실제 요청 적용 여부와 서버 한도는 별도 검증 상태로 기록한다. 실행 시 확인 가능한 모델·추론 설정·토큰 사용량, Skill 버전, 입력·산출물 해시를 별도 기록에 남기며 인증정보는 기록하지 않는다. 보고서 본문에는 간결한 재현 방법만 쓴다.

AI 합성 예측을 중심으로 작성하고 MOPAC, EPI Suite, Discovery Studio는 각각 연구 방법을 나타내는 절 제목으로 다룬다. 최종 문서에는 작성·검수 기준의 Markdown 계약을 적용한다. Solar Pro4가 해석과 본문을 직접 작성한 뒤 `synthesis_pipeline.render_report`로 서식과 변환을 처리한다.

1. [작성·검수 기준](references/report_style.md)을 읽는다. 같은 실행에서 모델 출력, RDKit 구조 비교, 문헌 사실, 해석을 구분하고 수치와 구조마다 내부 근거 ID를 연결한다. 정식 참고문헌은 별도로 정리한다.
2. **작성 요청이 있을 때만 Solar Pro4가 요약·분석·결론을 직접 쓴다.** Python은 자료 처리·계산·검증·그림을 담당한다. 이전 본문이나 예시를 복사하지 않는다. 지정된 새 파일 또는 `report/<run_id>/report.md`에 저장하고 작성 이력을 따로 남긴다.
3. 먼저 AI 경로 선택·실패, 조건 후보와 타당성, 두 수율 모델의 적용 범위를 설명한다. 이어서 ‘대체 합성 경로의 문헌 수율 비교’ 소절에 검증된 9건을 원본 순서로 `{{literature_comparison_table}}` 한 표에 제시한다. 특허·실시예, 반응 유형, 주요 출발물질, 생성물·염 형태, 수율·범위·산정 기준, az-1과의 차이를 보존한다. `source_id`로 `sources`의 제목·원문 URL을 확인하고, 본문에서는 9행을 반복하지 않고 합성 전략 차이와 학술적 의미를 종합한다. `{{literature_table}}`은 사용하지 않는다.
4. 미확인 수율·조건·실험 성공을 추정하지 않는다. 본문·표·그림에서 결합 세 쌍과 원자 역할을 확인하고 그림은 설명하는 문단에 연결한다. 검수 기록에 run_id, 문헌 데이터 버전·SHA-256·evidence_id와 인용한 레코드 id·source_id·locator를 남긴다.
5. 일반 보고서 요청은 README의 절차로 DOCX·PDF를 생성한다. 첫 페이지에는 제목과 연구 개요 및 본문만 배치한다. 제출자·학교·학번·성명·목차를 Markdown에 쓰지 않는다. config/report_submitter.json은 보존하되 사용하지 않는다. 별도 표지·목차 페이지와 전체 연구 수행 과정 흐름도는 만들지 않는다. 최신 manifest의 원본 이미지 14장과 신규 도식 3장, 번호·해시·PDF 쪽별 검수를 완료 조건으로 적용한다. 전체 20쪽을 초과하면 근거를 유지하며 중복 서술을 줄여 새 폴더에 변환한다. 환경 부족이나 미검수 항목은 보고한다.


### 학술 해석과 종합 판단 계약 (2.1.2)

대상 선정에서는 보티옥세틴의 의약품 의미, 두 방향족 고리·티오에테르·피페라진, C–S/C–N 전략 비교 가능성과 특허 비교 가치를 간결하게 연결한다. 선정 당시 근거와 연구 후 확인한 결과를 구분하고 식별자·구조를 반복하지 않는다. AiZynthFinder 두 경로의 점수·재고·선택 근거·원자 매핑과 결합 변화를 보존한다. SynTHeX 원본 전략 세 건 각각의 구체적 제안, 대상 구조 및 필요한 결합 형성과의 관계, 화학적 타당성 또는 불일치, routes 실패와 매핑 ID 오류의 영향을 설명한다. 전략 생성과 완성 경로 생성은 구분한다. 내부 점수나 실행 성공을 실험 성공·예측 정확도로 바꾸지 않으며, 학습 지표는 검증 근거가 있을 때만 대상 반응과 구분해 제시한다.

MOPAC에서는 생성 엔탈피의 모델·구조 범위, 쌍극자와 전하 분포, HOMO·LUMO 및 간격, 단일 최적화·수렴의 한계를 해석한다. 중성 티올과 티올레이트의 형식전하, 황 부분전하와 변화량, 경계 궤도, S–H 소실·C–S 길이를 원본값과 파생값으로 구분한다. 전자 제공·친핵성은 제한적 정성 판단으로 쓴다. 대상 티올의 외부 예측 pKa 7.02 ± 0.48, 티오페놀 참고값, 탄산수소 이온 참고 pKa 10.33은 각각 출처·자료 유형을 확인하여 탄산칼륨과 ASKCOS 후보 2·3의 탈양성자화 가능성에 연결한다. 혼합용매 평형, 속도, 자유에너지, 활성화 장벽을 계산된 것처럼 쓰지 않는다.

EPI Suite에서는 생성물과 두 반응물의 MP·BP·증기압·log Kow·두 물 용해도 모델 및 세 온도에서의 상태 9건을 출처와 함께 해석한다. 순수 물질 상태와 혼합물의 용해·현탁·석출, 기질 비등과 용매 휘발, 수계 조건의 접촉과 상 분배, 모델 간 용해도 차이를 구분한다. 고체 예측만으로 반응 불가능·석출·분리 성공을 단정하지 않는다. Discovery Studio에서는 두 C–S 길이, C–S–C 각, 이면각·고리 평면각, S6···N13 거리와 Bondi 합, 부피·SASA를 단일 구조의 지표로 해석한다. 직접 측정과 RDKit 계산 및 매핑 ID·SDF 번호·RDKit 인덱스를 구분한다. 두 반응 중심의 SASA·노출 비율·4 Å 주변 원자 수와 Ball and Stick·CPK 배치를 연결하되 서로 다른 원소의 SASA를 정량 반응성 비교로 바꾸지 않는다. 기존 정정 원자 인덱스를 보존하고 같은 좌표의 일치를 독립 실험 검증으로 부르지 않는다.

기존 결론 절에서 MOPAC의 전자적 특성·티올레이트 가능성, EPI의 상태·용해·상 분배, Discovery Studio/RDKit의 반응 중심 접근성을 하나의 조건 판단에 결합한다. ASKCOS 후보 2·3은 탄산칼륨의 역할, 티올레이트 전자 특성, 수계 접촉 불확실성, 두 중심의 접근성, 별도로 남는 아릴아민 활성화 문제를 순서 있게 검토한다. 다른 후보는 해당 근거만 적용한다. 모델 추천 성분과 문헌 조건을 비교하여 설명된 부분과 미해결 문제, 추가 검증 필요성을 구분한다. 동일한 종합 논의를 독립 절로 다시 만들지 않고 반응 성공·수율·기전을 창작하지 않는다.

본문은 자동 표의 전 수치, 문헌 9행, MOPAC 값, S···N 비교, 직접 측정과 RDKit 비교, 참고문헌 목록을 반복하지 않는다. 출처는 전체 검증된 목록을 한 번만 출력한다. 내부 키·경로·원시 로그 대신 필요한 버전·입력 규약·실패 원인을 한국어로 설명한다. 참고문헌 포함 20쪽 이하를 필수로 하고 18~19쪽을 목표로 하되 해석과 근거를 축소하지 않는다. 중복 서술을 줄여 확보한 지면을 세 추가 분석과 결론에 배분한다. 서식·17장 그림·6쌍 병렬 배치·원본 보존 계약은 유지한다.

## STEP 1 서식 계약 (2.1.1)

A4, 좌우 17.5 mm·상하 16 mm, 제목 19pt 굵게, 대제목 13pt·중제목 11pt·소제목 10pt 굵게, 본문 9pt와 1.15배 줄 간격, 문단 뒤 3pt를 사용한다. 표·캡션·참고문헌은 8.5~9pt, 표 줄 간격은 1.0배다. 글자나 여백을 자동 축소하지 않는다. 페이지 하단에는 페이지 번호를 둔다.

첫 페이지에는 제목과 연구 개요 및 본문만 둔다. 별도 표지, 목차, 제출자·학교·학번·성명 등 표지 메타데이터를 작성하지 않는다. H2~H4는 번호 없이 작성하고 Python 변환기가 1., 1.1., 1.1.1. 번호를 부여한다. 그림 번호는 변환기만 생성한다. 독립 그림 참조 문단은 그림과 이어 배치한다. 기존 자동 크롭(검은색 빈 여백 제거, 원본 및 측정 표시 보존), 관련 6쌍의 병렬 배치, 복잡한 합성 도식의 전체 폭 배치, 원본/파생 해시 기록은 `report_style.md`와 기존 렌더러를 따른다.

조건표는 {{condition_table}}로 삽입한다. R1/R2 원본 SMILES·명칭·REACTANT 역할을 한 번 정의하고 ASKCOS와 Parrot을 별도 표로 출력한다. 수치 반올림으로 원본 amt·score를 잃지 않는다. 추가 성분의 명칭/SMILES/role 대응과 Parrot 공통 슬롯을 주석으로 보존한다. O는 물이다. 미지정 역할·amt 단위·Cl·미제공 온도/시간을 추정하지 않는다.

하네스 비교 및 Pi·Feynman 설치·실행·분석은 범위에서 제외한다. MOPAC·EPI Suite·Discovery Studio는 유지한다. 선정 이유는 사용자 확정 근거를 따르고 완성 문장은 Solar가 작성한다. 실제 최종 보고서 생성·검증은 STEP 5에서 수행한다. 기존 보고서는 원인 분석과 회귀 검사에만 사용한다.


## 합성 경로 도식 계약 (STEP 2 구현 유지)

## 병렬 그림 필수 계약 (2.1.1-step5-final-fix3-parallel-contract)

다음 여섯 쌍은 선택 사항이나 권장 사항이 아니라 필수 완료 조건이다. 좌우 순서도 고정한다: `thiol`–`aniline`, `ds_ball_and_stick`–`ds_space_filling`, `ds_bond_distance`–`ds_bond_angle`, `ds_dihedral_angle`–`ds_nonbonded_distance`, `ds_rf_thiol_ball_and_stick`–`ds_rf_thiol_cpk`, `ds_rf_aniline_ball_and_stick`–`ds_rf_aniline_cpk`. 필수 그림 17장 중 12장은 이 여섯 쌍으로 병렬 배치하고 나머지 5장은 독립 배치한다.

각 그림의 독립 참조 설명 문장을 먼저 작성한 뒤, 두 배치 마커를 중간 본문·제목·표 없이 연속된 단독 문단으로 둔다. 설명 문장 규칙과 참조 ID·배치 ID 순서 일치 규칙은 유지한다. 변환 전 검증기는 여섯 쌍의 누락·역순·비연속을 그림 ID, 오류 행, 수정 필요 사항과 함께 반환하고 자동 수정하지 않는다. 위반 시 DOCX 변환을 중단한다.

검증된 AiZynthFinder 원본을 이용한 `route_comparison`, 원본 atom map으로 확인한 `bond_changes`, 저장된 ASKCOS·Parrot·수율 상태를 요약한 `conditions_yield` 세 그림을 경로·조건 절에 배치한다. 원본 이미지 14장과 별도로 추적하고 figure manifest 기준으로 전체 수를 검사한다. 원자 map ID는 RDKit 0-based 인덱스나 SDF 1-based 번호와 혼용하지 않는다. 신규 도식의 구조·번호·점수·재고·온도·수율 적용 상태는 문서 생성 전에 원본 context와 대조한다. 그림은 AI 제안 구조와 저장된 예측 요약이며 실험 기전 또는 성공 결과로 서술하지 않는다. 2.1.1 확정본에서도 실제 STEP 5 재현성과 최종 PDF 시각 검수는 별도 확인한다.
