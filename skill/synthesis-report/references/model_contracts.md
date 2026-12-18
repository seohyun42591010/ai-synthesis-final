# 모델별 입력과 증거

저장소는 SKILL.md와 config/models.example.yaml을 대조한다. B-2는 두 경로 도구와 두 조건 모델의 보존 결과 및 학습 범위 검토를 읽는다. 과거 추론 환경과 현재 검증 Python 버전을 구분한다.

- **AiZynthFinder** — target.smi와 MCTS YAML, USPTO 확장 모델·템플릿·필터와 ZINC stock. data[0].trees에서 반응이 있는 경로를 추출하고 말단 in_stock과 stock_info를 대조한다. 원본 순위, 점수와 해시를 보존한다. 반응 노드를 후위 순회하여 정방향 단계로 기록한다. 해결된 재고 확인 경로 중 단계가 가장 적고 원래 순위가 높은 것을 고른다. 모델 간 점수 비교 금지.
- **SynTHeX** — SMILES와 Solar 프로필에서 전략, RouteJSON 순서로 진행한다. 이 보관본은 manifest의 오류·단계·코드 버전·해시, 입력 검증 JSON, 종료 코드, 전략 파일과 오류 발췌를 대조한다. 최초 따옴표 오류 기록과 구별한다. 생성기에 Solar를 사용한 사실만으로 본문 작성 여부를 판단할 수 없다.
- **ASKCOS** — 로컬 v2 FP(2048비트, 반경 3)의 동일 정방향 입력과 n_conditions=3을 확인한다. raw/askcos는 최초 로딩 기록, raw/askcos_serving은 호환 로더의 실행과 출력이다. raw_agents의 REACTANT를 추가 추천 성분과 구분한다. 누락된 역할은 null로 둔다. amt의 단위와 용도를 추정하지 않는다. 섭씨는 K에서 273.15를 뺀 값이다.
- **Parrot** — 같은 단계의 CSV에서 순위·성분 슬롯·점수를 읽는다. 온도가 없으면 null로 유지한다. 두 모델의 점수는 내부 순위 지표로만 쓴다.
- **Yield-BERT** — 수업의 Buchwald–Hartwig 체크포인트와 입력 성분, 토큰화, 역변환 근거가 필요하다.
- **DRFP** — 2048비트 지문 인코더다. 별도 회귀 모델과 데이터, 분할, 시드, 평가 성능 및 입력 규약이 있어야 수율을 검토한다.

Parrot 원본은 raw/parrot/output.csv다. 첫 행의 반응이 뒤의 빈 반응 칸에도 적용된다. [EOS]는 종료 토큰이다. raw_agents에 남기고 화학 성분 목록에서 제외한다. Cl은 슬롯만 인용하고 농도·제형을 단정하지 않는다. 두 도구의 점수를 직접 비교하거나 수율·성공 확률로 해석하지 않는다.

## B-2 근거 색인

- scope-yieldbert와 scope-drfp_regression은 실습 환경에서 점검한 데이터·코드·체크포인트의 해시와 메타데이터다. Yield-BERT의 eval_file은 해당 체크포인트 평가 파일의 지표다. AZ CSV 집계는 전체 파일의 구조 진단이다. 두 자료 모두 보티옥세틴 예측 성능을 입증하지 않는다.
- input-scope의 conditions_present=false는 수율 모델에 제출할 확정 조건을 구성하지 않았다는 의미다. 조건 모델 후보는 별도 보존한다. 검토 대상 reaction_smiles_input을 추론 실행 증거로 인용하지 않는다.
- 그림은 report_context.json 기준 상대 경로로 읽는다. 반응물 순서, 생성물 구조와 예측 표시를 유지한다. evidence의 locator는 JSON Pointer 또는 CSV 행이다. 문헌 근거는 patent, patent-procedure로 구분한다.
