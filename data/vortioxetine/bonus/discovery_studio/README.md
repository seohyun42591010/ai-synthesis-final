# 보티옥세틴 PM7 구조: Discovery Studio 직접 측정 및 입체구조 분석

## 구조 및 이미지
대상은 보티옥세틴 유리염기(CID 9966051, C18H22N2S, 전하 0)이며 기존 MOPAC PM7 최적화 SDF를 사용했습니다. 이 검토에서 좌표를 수정하거나 MOPAC를 재실행하지 않았습니다. SDF와 Discovery Studio Viewer `.sd` 구조를 확인한 결과, 원자 43개 및 원소 순서가 일치하고 최대 좌표 차이는 0.000 Å였습니다. `.dsv`는 SQLite 형식으로 확인되었으며 저장된 구조/conformation 좌표 레코드는 없었습니다.

이미지 6개는 모두 실제 파일이며 PNG 디코딩이 성공했습니다. Ball and Stick 및 space-filling 이미지는 각 1730×555 px, 네 측정 이미지들은 각 1500×555 px입니다. 측정 이미지에 각각 1.775 Å, 107.46°, −128.94°, 3.102 Å 표시 overlay가 확인됩니다. 원본 이미지 파일을 수정하거나 재생성하지 않았습니다.

## 원자 번호 체계
이 문서는 SDF/Discovery Studio 기준 **1-based 원자 ID**로 통일합니다. RDKit의 0-based index는 ID−1입니다. C5=atom 5, S6=atom 6, C7=atom 7, 방향족 고리에 직접 연결된 피페라진 N13=atom 13, 다른 피페라진 N16=atom 16입니다. S6은 C5와 C7에 단일 결합으로 연결됩니다.

## Discovery Studio 직접 측정과 RDKit 비교
| 항목 | Discovery Studio | RDKit, 기존 SDF 좌표 | 비고 |
|---|---:|---:|---|
| C–S 결합 길이 | 1.775 Å | C5–S6 1.774693 Å; S6–C7 1.773432 Å | DS는 두 결합 중 하나만 측정. overlay에는 원자 ID가 표시되지 않아 특정 C–S 결합의 ID는 분간 불가. |
| C5–S6–C7 각도 | 107.46° | 107.4616° | 표시 정밀도 내 일치 |
| C4–C5–S6–C7 이면각 | −128.94° | −128.9353° | 표시 정밀도 내 일치 |
| S6···N13 거리 | 3.102 Å | 3.102065 Å | 표시 정밀도 내 일치 |

둘 다 같은 MOPAC 최적화 좌표를 분석한 값입니다. 따라서 이 일치는 도구 간 좌표 측정의 교차 확인이지, 독립적인 실험 검증은 아닙니다. DS에서 직접 측정한 C–S 결합 길이는 하나뿐입니다.

## S···N 불일치 감사
SDF 좌표에서 황 atom 6과 질소 atom 13/16 거리는 각각 **S6···N13 3.102065 Å**, **S6···N16 5.548433 Å**입니다. `.sd` 파일도 좌표를 0.000 Å 차이로 보존합니다. 비결합 거리 이미지의 3.102 overlay는 S6···N13과 일치합니다.

기존 `result.json`의 2.91475 Å는 실제 S6···N13 거리가 아닙니다. 이전 계산이 좌표 배열에서 `xyz[4]`를 사용했는데, 이는 0-based index 4 = 1-based atom 5인 **C5**입니다. 따라서 그 거리는 **C5···N13 = 2.91475 Å**입니다. S6의 올바른 0-based index는 5입니다. 차이는 원자 인덱스/라벨 오기이며, 단위나 좌표 차이가 아닙니다. 두 원자쌍 값을 모두 보존하고 올바르게 표기했습니다.

## 기존 외부 정량 분석 보존
기존 RDKit 값은 동일 SDF conformer 계산값이며 다시 계산하지 않았습니다.

- C5–S6 1.774693 Å; S6–C7 1.773432 Å
- C5–S6–C7 107.4616°
- C4–C5–S6–C7 −128.9353°; C5–S6–C7–C8 −139.9856°
- 두 방향족 고리 평면 사이 각도 70.2812° (atom IDs [2,21,19,5,4,3] 및 [8,9,10,11,12,7])
- 분자 부피 288.0 Å³: RDKit ComputeMolVolume, 명시적 H 포함, grid spacing 0.20 Å, box margin 2.0 Å
- SASA 513.294 Å²: RDKit rdFreeSASA CalcSASA, 명시적 H 포함, Bondi 반지름 C 1.70, N 1.55, S 1.80, H 1.20 Å
- Bondi 구 반지름 합 대비 접촉값과 원자쌍은 `result.json`에 기록했습니다. 반지름 겹침은 단순 기하 비교이며 에너지나 반발을 직접 측정한 값이 아닙니다.

## 정성 해석과 한계
Ball and Stick은 결합 연결과 C–S–C 주변 방향을, space-filling/CPK는 원자 공간 점유와 치환기 근접 배치를 보여줍니다. 이 단일 PM7 최적화 생성물 conformer에서는 방향족 고리 평면이 약 70.28°로 비틀려 있고 S6···N13이 가까이 배치됩니다. 분자 부피 및 SASA는 이 conformer에 대한 외부 도구 결과입니다. 이러한 정적 구조와 반지름 겹침만으로 실제 반응의 입체장애, 접근 경로, 전이상태, 활성화에너지, 반응 성공 여부 또는 수율을 확정할 수 없습니다.

## 재현 및 이미지 목록
기존 구조 파일을 Discovery Studio Visualizer 2025에서 열어 저장된 measurement overlay를 검토합니다. 원본 이미지는 다음과 같습니다.

- `vortioxetine_pm7_optimized_ball_and_stick.png`
- `vortioxetine_pm7_optimized_space_filling.png`
- `vortioxetine_pm7_optimized_bond_distance.png`
- `vortioxetine_pm7_optimized_bond_angle.png`
- `vortioxetine_pm7_optimized_dihedral_angle.png`
- `vortioxetine_pm7_optimized_nonbonded_distance.png`

실행 및 파일 검증 기록은 `execution.json`, 구조화된 값은 `result.json`, 해시 목록은 `SHA256SUMS.txt`에 있습니다.
