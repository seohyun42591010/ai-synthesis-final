# 보티옥세틴 유리염기 PM7 계산

2026-12-17 Windows에 설치되어 있던 MOPAC 23.2.5에서 보티옥세틴 유리염기(CID 9966051) 한 분자를 계산했다. 좌표를 최적화한 모델은 진공의 전하 0, 단일항 상태다. [MOPAC 사용 안내](https://openmopac.net/guides/basics/) · [PM7 키워드](https://openmopac.net/Manual/pm7.html) · [AUX 출력 형식](https://openmopac.net/Manual/auxiliary.html)

입력 SMILES `Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1`는 프로젝트 대상 설정 및 보고서 입력과 일치한다. RDKit 2023.09.6으로 명시적 수소 22개를 포함한 43개 원자(C₁₈H₂₂N₂S)를 만들고 ETKDGv3 시드 9966051로 구조 하나를 생성했다. MMFF94 사전 최적화가 수렴한 좌표를 사용했다. SDF 재파싱 시 SMILES가 일치했고 최적화 좌표에서도 원소 순서와 원자 연결을 대조했다.

## 출력값

| 항목 | 값 | 원본 |
|---|---:|---|
| 생성 엔탈피 | 39.07056 kcal/mol (163.47122 kJ/mol) | OUT의 FINAL HEAT OF FORMATION |
| 쌍극자 모멘트 | 2.22723 D | ARC의 DIPOLE, AUX의 DIPOLE |
| HOMO | −8.026 eV | OUT의 HOMO LUMO ENERGIES |
| LUMO | −0.162 eV | OUT의 HOMO LUMO ENERGIES |
| 최종 기울기 노름 | 0.43047 kcal/(mol·Å) | OUT의 GRADIENT NORM |

입력 키워드는 `PM7 XYZ CHARGE=0 SINGLET GNORM=0.5 AUX`다. BFGS 수렴 메시지, SCF 수렴 메시지 및 정상 종료를 확인했다. 기울기 노름은 지정한 0.5 kcal/(mol·Å) 아래였다. 같은 입력을 별도 폴더에서 다시 계산해 위 물성 및 최종 43개 원자 좌표가 출력 정밀도에서 일치함을 확인했다. 최종 XYZ는 OUT의 마지막 좌표 블록에서 추출했고 ARC와 대조했다.

## 파일과 재실행

- [초기 SDF](primary/initial.sdf)와 [초기 XYZ](primary/initial.xyz)는 같은 RDKit 구조의 두 형식이다.
- [실제 입력](primary/vortioxetine.mop), [OUT](primary/vortioxetine.out), [AUX](primary/vortioxetine.aux), [ARC](primary/vortioxetine.arc), [콘솔 로그](primary/console.txt)를 보존했다. `repeat/`에는 동일 입력의 반복 원본을 보관했다.
- [환경과 명령](primary/execution.json), [최적화 XYZ](optimized.xyz), [결과 JSON](result.json), [SHA-256 목록](SHA256SUMS.txt)으로 검증할 수 있다.

프로젝트 루트에서 PowerShell로 실행한다. 기존 계산을 보존하려면 출력 폴더에 새 이름을 지정한다. `mopac`이 PATH에 없으면 `--mopac`에 설치한 실행 파일 경로를 전달한다. 설치 파일은 [공식 다운로드](https://openmopac.net/download/)와 [공식 저장소](https://github.com/openmopac/mopac)에 있다.

```powershell
$mopacDir = 'data/vortioxetine/bonus/mopac'
& ..\synthex\.venv\Scripts\python.exe -B "$mopacDir/run_mopac.py" "$mopacDir/reproduction" --reuse-input "$mopacDir/primary/vortioxetine.mop"
```

초기 구조부터 재현하려면 같은 스크립트에서 `--reuse-input`을 생략한다. 보존된 두 실행으로 요약을 다시 만들려면 `summarize.py`를 실행한다. 다른 MOPAC 빌드나 플랫폼에서는 출력 끝자리 또는 수렴 경로가 달라질 수 있다.

## 해석 범위

최적화 좌표는 이 시작 구조에서 도달한 한 가지 기하구조이고, 쌍극자와 궤도 에너지는 그 구조에 대한 PM7 계산값이다. 용매 효과, 다른 입체배치, 진동수 및 전역 최저 구조는 평가 범위 밖이다. 생성 엔탈피는 단일 분자의 계산량이다. 반응물·생성물·부산물의 일관된 반응 수지와 전이상태가 필요한 반응 에너지 또는 활성화에너지 계산에는 이 값만 사용할 수 없다. az-1의 합성 성공 여부와 수율도 이 계산의 평가 범위 밖이다.
