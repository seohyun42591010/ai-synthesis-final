# 보티옥세틴 문헌 수율 데이터 사전

2026-12-16에 1차 특허 5건의 실시예와 Romanelli 등의 종설 §2.1 및 Scheme 3을 대조했다. [literature_yields.json](literature_yields.json)이 오프라인 입력 원본이다. `schema_version`은 1, `dataset_version`은 1.0.0이다.

`literature_yields.json` SHA-256 `16bb8d91ad7661f4e091b2c51b47380ad21f08d82adabcf64e0e066cd024f376`

PowerShell에서 바이트 해시를 확인할 수 있다.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath data/vortioxetine/literature_yields.json
```

## 채택한 1차 문헌 기록

| 출처와 위치 | 수율 | 적용 범위와 분리 또는 회수 생성물 |
|---|---:|---|
| [EP2981520B1 Example 1](https://patents.google.com/patent/EP2981520B1/en#:~:text=Example%201%3A%20Preparation%20of) | 98% | 1-플루오로-2-니트로벤젠과 2,4-디메틸벤젠티올의 SNAr 1단계에서 니트로 설페인 III 분리 |
| [EP2981520B1 Example 3](https://patents.google.com/patent/EP2981520B1/en#:~:text=Example%203%3A%20Preparation%20of) | 99% | III의 니트로기 환원 1단계에서 중성 아미노 중간체 IV 회수 |
| [EP2981520B1 Example 5](https://patents.google.com/patent/EP2981520B1/en#:~:text=Example%205%3A%20Preparation%20of) 전반 | 53% | IV와 비스(2-클로로에틸)아민 염산염으로 피페라진 고리를 형성해 보티옥세틴 염산염 분리 |
| EP2981520B1 Example 5 후반 | 91% | 분리한 염산염 일부를 염기 처리하여 보티옥세틴 유리염기 V 회수 |
| [WO2007144005A1 Example 19](https://patents.google.com/patent/WO2007144005A1/en#:~:text=Example%2019) | 66% | 브로모 아릴 설페인과 N-Boc-피페라진의 Buchwald–Hartwig C–N 결합 형성부터 탈보호·푸마르산염 분리까지의 합산 수율 |
| [WO2015155153A1 Reference Example 2](https://patents.google.com/patent/WO2015155153A1/en#:~:text=Reference%20Example%202) | 95% | 아이오도 아릴 설페인과 피페라진의 Buchwald–Hartwig C–N 결합 형성 1단계에서 용매 제거 후 유리염기 오일 회수 |
| [WO2015079018A1 Example 2](https://patents.google.com/patent/WO2015079018A1/en#:~:text=Example%202%3A%20Preparation%20of) | 70% | 브로모페닐피페라진의 브로민–리튬 교환 및 다이설페인과의 C–S 결합 형성부터 브로민화수소산염 분리까지의 합산 수율 |
| [WO2014191548A1 Example 9](https://patents.google.com/patent/WO2014191548A1/en#:~:text=Example%209%3A%20Preparation%20of) | 71% | 플루오로 아릴 설폭사이드에 피페라진을 도입하는 SNAr 1단계에서 설폭사이드 VIIIa 분리 |
| [WO2014191548A1 Example 14](https://patents.google.com/patent/WO2014191548A1/en#:~:text=Example%2014%3A%20Preparation%20of) | 64% | VIIIa의 설폭사이드 환원과 분리 조작을 거쳐 보티옥세틴 유리염기 IX 회수 |

[종설](https://pmc.ncbi.nlm.nih.gov/articles/PMC10780301/)의 45%는 71%와 64%의 곱을 반올림한 값과 일치한다. 1차 특허에 직접 기재된 합산 수율로 확인되지 않아 정식 레코드에는 두 실시예의 개별 수율을 넣었다. WO2015155153A1의 CuI/2-페닐페놀 실시예 7은 수율 수치가 없고, 95%는 별도의 Pd 실시예에 속한다.

## 데이터 읽기

- `sources`는 서지와 원문, `records`는 실시예별 직접 보고값, `review_checks`는 종설 수치와 1차 출처 대조 기록이다. `verified_on`은 자료를 확인한 날짜다. `source_observation`은 확인한 사실을 요약하고 `az_1.reason`은 구조 비교 판단을 설명한다.
- `single_step`은 표시한 단일 합성 단계와 해당 분리, `multistep_overall`은 실시예에 명시된 시작 물질부터 분리 생성물까지의 합산 수율, `salt_conversion`은 별도로 수행한 염 형태 전환이다. `yield_basis`는 분리 생성물과 용매 제거 후 회수한 오일을 구별한다. 수율은 출처에 적힌 백분율이며 단계 수율의 곱이나 순도값으로 보충하지 않는다.
- az-1-s1은 2,4-디메틸벤젠티올과 2-(피페라진-1-일)아닐린에서 방향족 C–N이 소실되고 C–S가 형성되는 순변환이다. 이번 수율 레코드 9건 가운데 이 단계와 일치하는 사례는 없다. 반응물 조합, 결합 변화 또는 생성물 형태가 다르다. 기존 [EP2894154A1 Example 9 기록](example9.json)은 순변환이 대응하는 별도의 문헌 경로이며 수율은 미기재다.
- 다음 통합 단계에서는 로컬 JSON의 버전과 해시를 확인하고 각 `source_id`를 원문 URL 및 실시예 위치에 연결한다. 보고서 입력에서 이 자료의 용도는 대체 경로의 문헌 수율 비교이며, AI 수율은 기존 `yield_assessments`를 통해 읽는다.
