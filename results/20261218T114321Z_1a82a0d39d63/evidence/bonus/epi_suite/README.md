# EPI Suite 물성 예측 — 보티옥세틴 유리염기

## 실행 재현

EPA 공식 EPI Suite 웹 베타(https://episuite.dev/)에서 위 SMILES를 입력하고 **Use raw SMILES (no experimental data)** 항목을 선택해 Submit. 2026-12-17 실행 결과는 aw_output.txt의 EPI Suite Excel CSV 내보내기 원문입니다. 입력 경로상 실험 데이터는 조회되지 않았습니다.

## 예측 결과

- MPBPWIN: 녹는점 174.6409 °C, 끓는점 425.9258 °C. 세부 알고리즘 설명과 모델 하위 버전은 내보내기 결과에 표시되지 않았으므로 EPI Suite 웹 버전 1.1.0과 모델명까지만 특정했습니다.
- MPBPWIN: 25 °C 증기압 5.4315×10⁻⁸ mmHg (= 7.2414×10⁻⁶ Pa). 고체가 액체라고 가정한 과냉각 액체 증기압은 1.9327×10⁻⁶ mmHg (= 2.5767×10⁻⁴ Pa).
- KOWWIN: log Kow 4.9363.
- 물 용해도: WSKOWWIN 7.7725 mg/L, WATERNT 68.0479 mg/L. 방법 간 차이가 커 하나의 대표값으로 합치지 않았습니다. WATERNT 요약 타일은 7.77로 중복 표시됐지만 결과표와 CSV에는 68.0479가 있어, 모델별 CSV 값을 사용하고 화면 표시 불일치를 기록했습니다.
- Henry 상수: 25 °C에서 Bond method 8.0338×10⁻¹¹ atm·m³/mol 선택. Group method는 불완전하여 선택되지 않았고, VP/WSOL 후보도 CSV에 병기되어 있습니다.

모두 모델 예측이며 실험값이 아닙니다. EPI Suite는 유기물의 screening 수준 추정 도구이므로 결과는 적용성 판단이 필요합니다. 온도 조건은 출력에 적힌 증기압/Henry 항목에만 적용됩니다. MP/BP는 합성 최적 온도를 의미하지 않습니다.

## 재현성

같은 SMILES로 두 번째 계산을 실제 제출하고 CSV를 별도 저장했습니다. 두 CSV의 SMILES, 분자량/식, log Kow, 녹는점, 끓는점, 25 °C 증기압 및 두 용해도 값이 완전히 일치했습니다. 원본 실행은 raw_output.txt, 반복 실행은 repeat_output.csv입니다. JSON/CSV를 로컬에서 다시 읽어 보고서 입력자료를 확보할 수 있습니다.

## 소프트웨어 및 인용

US EPA, Estimation Programs Interface Suite, Web version 1.1.0 (2026). EPA는 EPI Suite를 screening tool로 설명하며 적절한 측정값이 있으면 예측값 대신 측정값 사용을 권고합니다.


