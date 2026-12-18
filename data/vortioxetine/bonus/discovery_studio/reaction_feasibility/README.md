# 반응 중심의 기하학적 접근성

COURSE_REQUIREMENTS.md에 따라 분리된 중성 반응물 두 종을 RDKit ETKDGv3(seed 9966051) 및 MMFF94(maxIters=1000)로 생성·수렴시켰다. 동일 방법의 단일 conformer 비교다. 사용자가 Discovery Studio Visualizer 2025에서 저장한 이미지 네 장을 확인했다. 이번 검토에서 Discovery Studio를 재실행하거나 정량 계산을 다시 수행하지 않았다.

thiol.sdf의 반응 중심은 S6(RDKit index 5, 반응 map 6)이며 C5와 H15에 결합한다. aniline.sdf의 반응 중심은 C2(index 1, 반응 map 7)이며 고리 밖 NH2 N1 및 고리 C3/C7과 결합한다. 피페라진 연결 고리 C7은 반응 map 12, 연결 질소 N8은 map 13에 대응한다. NH2 N1은 map 22이다. 따라서 map C7–N22 소실 및 C7–S6 생성은 SDF C2–N1 소실/thiol S6과의 결합 생성에 대응한다. map C12–N13 유지 결합은 aniline SDF C7–N8이다.

Bondi 관례 반지름(H 1.20, C 1.70, N 1.55, S 1.80 Å), 구형 probe 1.4 Å 및 Fibonacci 방향 2048개로 중심 원자 SASA를 수치 근사했다. 중심만 제외하고 명시적 수소를 포함한 모든 원자를 가림에 포함했다. 방향별 광선은 5 Å부터 중심 반지름+probe까지 25개 지점에서 충돌을 검사했다. 전체 중심 주변 거리 목록과 원자 연결 표는 result.json에 있다.

황 중심 SASA는 50.3283 Å²(노출 39.11%), 방향족 탄소 중심은 4.5404 Å²(3.76%)였다. 4 Å 이내 중심 제외 원자는 각각 8/18개이다. 원소와 결합 수가 다른 두 중심의 이 지표는 단순 기하학적 비교이며 반응성 순위가 아니다. NH2가 아직 붙은 탄소의 낮은 노출은 출발 구조의 점유를 반영하며 실제 활성화·치환 경로를 입증하지 않는다. 메틸과 피페라진을 포함한 주변 원자 거리는 nearest_atoms 및 atom_table을 함께 읽어 해석한다.

생성물의 C–S 결합 및 두 방향족 고리 배치는 반응 후 단일 PM7 구조 정보이고, 여기 MMFF94 반응물과 직접 에너지 비교할 수 없다. MOPAC의 탈양성자화 전자특성, EPI Suite의 순수 물질 상태와 보완적으로 해석하되 실제 복합체·용매·전이상태·속도·장벽·수율의 증거로 해석하지 않는다. SN2 반대 방향 규칙은 적용하지 않았다.

## 사용자 Discovery Studio 작업

아래 폴더에서 File → Open으로 thiol.sdf 및 aniline.sdf를 각각 연다:
`C:\Users\DS\organic\ai-synthesis-final\data\vortioxetine\bonus\discovery_studio\reaction_feasibility\`

Select Tool로 thiol S6 또는 aniline C2를 선택하고 원소와 위 연결 관계를 확인한다. 프로그램 자체 Atom ID가 다르면 SDF 순서 대신 연결 관계를 우선 대조한다. 원자 라벨 또는 주석으로 반응 중심을 표시한다. Display의 Ball and Stick 표시에서 방향족 고리를 비스듬히 보이게 회전하여 황 주변 메틸기, C2 주변 NH2와 피페라진이 보이도록 한다. Save Image/Export Image로 PNG를 저장한다. 이어 CPK/Space Filling 표시로 전환하고 같은 방향을 유지해 저장한다. 좌표 최적화 명령은 실행하지 않는다.

- `thiol_ball_and_stick.png` — 938×555 px, S6 및 결합 골격 확인
- `thiol_cpk.png` — 938×555 px, 황 원소의 공간 점유 확인
- `aniline_ball_and_stick.png` — 1500×555 px, C2 연결 환경 확인
- `aniline_cpk.png` — 1500×555 px, C2 주변 공간 점유 확인

이미지는 모두 열리고 PNG 디코딩에 성공했다. Ball and Stick 이미지에서는 티올의 황과 아닐린 골격을, CPK 이미지에서는 각 중심 주위 공간 점유를 확인할 수 있다. 티올 황의 노란색/금색은 원소 표시색과 일치하므로 선택 강조로 단정하지 않는다. 아닐린의 노란색은 NH₂가 붙은 방향족 탄소의 선택 강조로 보이며, 위치와 주변 결합은 SDF의 C2 연결(N1, C3, C7)과 일치한다. 이미지에 원자 번호/ID가 표시되지 않아 화면 자체만으로 번호를 확정할 수는 없다. SDF 연결과 시각적 위치에 따른 대응이며, 해시와 검토 기록은 result.json 및 execution.json에 포함했다.

정량값은 기존 결과를 그대로 보존했다. 황 S6: SASA 50.3283 Å², 노출 39.11%, 중심 제외 4 Å 이내 원자 8개. 아닐린 C2: SASA 4.5404 Å², 노출 3.76%, 중심 제외 4 Å 이내 원자 18개. SASA는 Bondi 반지름과 1.4 Å probe, 2048개 Fibonacci 점 기반의 Shrake–Rupley 방식 근사다. 4 Å 원자 수는 중심 원자를 제외하고 명시적 H를 포함한다. 원소와 결합 환경이 서로 다른 중심이므로 노출 비율을 반응성 순위로 해석하지 않는다.

분석 재현 명령: `..\synthex\.venv\Scripts\python.exe -B data/vortioxetine/bonus/discovery_studio/reaction_feasibility/analyze.py` (출력 덮어쓰기를 피하려면 복사본에서 실행). 기존 원본 파일의 해시는 execution.json에 보존했다.
