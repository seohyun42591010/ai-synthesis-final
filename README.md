# OpenCode AI ???? ?? ??

???? GitHub ??? URL? ?? ?? ???? ??? ??? ???? ?? ???? ?? ??? ?????.

1. GitHub ????? ??? ????? ???? ???? ????. ??? ??? OpenCode? ??? ?? ??? ??????? `git clone`???.
2. ?? ????? ??? ???? ???? ??? ?????. `.opencode/skills/synthesis-report/`?? `synthesis-report` Skill? ????, Skill? `references/` ?? ? ?? ?? ????. ? README? `COURSE_REQUIREMENTS.md`? ?????.
3. ??? Python ???? ?????: `python -m pip install -r requirements-report.txt`. ??? ?? ??? ????? ?? AI??? ??? ?? ???? ????.
4. `results/`? ?? ?? ???? `run_manifest.json`? `report_context.json`? ?????. manifest? ??? ??? ?? ?? ??, ?? ??, ?? ?? ? 17? ??? ?????. ??? ????? ??? ??? ???? ??? ?? ?? ??? ?????.
5. ??? ??? ?? Skill? ?? Solar Pro4? ? ?? ??? ?? ?????. `report/`? ?? ?? ???? ?? ???? ??????? ? ???? ??? ???? ????. ?? ???? ?? ????? ?????.
6. ? Markdown? ?? ???? ??? ? DOCX? ??? `validation.json`, ?? ????????? ?? ? `SHA256SUMS.txt`? ?????. ???? DOCX? ???? `--docx-only`? ???? PDF ??? ??? ????????? ?????. ?? ?? ???? Word ?? LibreOffice? DOCX? PDF? ???? ??? ??? PDF? ?????.

?? ?????? ? ??? ????, Solar ??? ??? ????? ?? ??? ?????. ?? ????? ?????? ?? ?? ??? ????.

---

# 교수님용 재현 안내

이 프로젝트는 보티옥세틴 유리염기(CID 9966051)의 AI 합성 경로·조건과 MOPAC, EPI Suite, Discovery Studio 근거를 검토합니다. 확정 제출본은 Solar Pro4 max가 작성한 `report/20261218T114321Z_1a82a0d39d63/`입니다. ChatGPT 교정본은 제출본이 아닙니다.

## 폴더와 환경

- `skill/synthesis-report/`: 활성 Skill `2.1.2-final-analysis-contract`와 참조 문서 4개. 동일 파일의 개정 스냅샷은 `skill/snapshots/2.1.2-final-analysis-contract/`에 있습니다.
- `synthesis_pipeline/`, `tools/`, `config/`, `.opencode/`: 검증·문서 생성 코드와 대상·Solar 설정.
- `data/vortioxetine/`: 저장된 모델 결과·실패 기록, MOPAC·EPI Suite·Discovery Studio 근거, RDKit 구조 이미지와 문헌 수율·출처.
- `results/20261218T114321Z_1a82a0d39d63/`: 확정 실행의 `run_manifest.json`, `report_context.json`, 근거와 그림 전체.
- `report/20261218T114321Z_1a82a0d39d63/`: Solar 원본 Markdown, DOCX, 검증 기록과 해시 목록.

Python 3.12에서 `python -m pip install -r requirements-report.txt`를 사용합니다. 패키지 버전은 두 requirements 파일에 고정되어 있습니다. 기본 PDF 변환에는 Windows MS Word 또는 LibreOffice Writer와 한글 글꼴이 추가로 필요합니다. 저장된 근거를 사용한 보고서 재현에는 외부 모델 체크포인트나 화학 프로그램 재실행이 필요하지 않습니다. 전체 AI 모델 재실행은 별도 절차입니다.

## 저장된 근거로 재현

프로젝트 루트에서 활성 `SKILL.md`와 네 참조 문서를 읽고 위 `results/` 실행의 context와 manifest를 사용합니다. 새 근거 폴더가 필요할 때 확인된 명령은 `python -m synthesis_pipeline prepare-report --target vortioxetine`이며 새 `results/<run_id>/`를 만듭니다. 확정 실행을 재사용할 때는 필요하지 않습니다.

OpenCode에서 저장소 루트를 작업 디렉터리로 연 뒤 `/skill` 명령을 실행하고 목록에서 `synthesis-report`를 선택합니다. 등록용 사본은 `.opencode/skills/synthesis-report/`에 있으며 원본 `skill/synthesis-report/`의 전체 파일과 바이트 단위로 일치합니다. 이어서 새 독립 대화에서 아래 최소 요청을 입력합니다.

OpenCode의 프로젝트 `.opencode/opencode.json`은 `upstage/solar-pro4`, context 524288, output 131072, `options.reasoningEffort=max`를 요청합니다. 사용자별 Solar API 인증은 OpenCode에 별도로 설정하며 저장소에 넣지 않습니다. 서버에서 실제 적용된 설정은 실행 응답으로 확인합니다. 새 독립 세션에서 Skill을 지정하고 최소 요청을 입력합니다.

> 보티옥세틴 유리염기의 AI 기반 유기합성 분석 보고서를 작성해 줘.

Solar가 만든 새 `report.md`를 검수한 후 아래 CLI로 **새 출력 폴더**에 생성합니다. `<run_id>`, `<new_report_dir>`, `<new_output_dir>`를 실제 경로로 바꿉니다. 첫 명령은 DOCX 전용이고, 두 번째는 일반 DOCX·PDF 생성입니다.

```powershell
python -m synthesis_pipeline.render_report --context results/<run_id>/report_context.json --markdown <new_report_dir>/report.md --output <new_output_dir> --backend word --docx-only
python -m synthesis_pipeline.render_report --context results/<run_id>/report_context.json --markdown <new_report_dir>/report.md --output <new_output_dir> --backend word --previews
```

DOCX 전용 검증은 18개 마커, 그림 17장, 병렬 6쌍과 DOCX 내용·이미지 보존을 검사하고 `validation.json`·`SHA256SUMS.txt`를 남깁니다. 현재 제출 DOCX의 SHA-256은 `871533af8fc81561454428717a8e2095986aa888b9c001e1b822e3f958966c43`으로 지정값과 일치합니다. 다만 기존 `SHA256SUMS.txt`의 DOCX 항목은 `043879cfedefac4ea62b40e075faeb5945722e6f10333481401cbbeb6fcd4d6a`로 달라 전체 목록 검증은 통과하지 않습니다. 제출본의 `validation.json`은 `docx_only_pass`이며 PDF·쪽수·20쪽 제한 및 독립 컴퓨터에서의 새 재현은 아직 검증되지 않았습니다.

과제 요구사항은 [COURSE_REQUIREMENTS.md](COURSE_REQUIREMENTS.md)에 정리되어 있습니다. 그 문서에서 별도 제출 폴더 이름의 강제 규정은 확인되지 않았습니다. 폴더 구조를 바꿔야 할 경우 코드가 사용하는 `data/`, `config/`, `skill/`, `results/`의 프로젝트 루트 상대 위치를 함께 유지해야 실행 경로가 보존됩니다.

---

# 보티옥세틴 합성 보고서 Skill · 구현 묶음 B-2

보티옥세틴 유리염기(CID 9966051)의 보존된 예측 근거를 검증한다. Solar Pro4의 시작 지침은 [SKILL.md](skill/synthesis-report/SKILL.md)에 있다. 현재 `prepare-report`는 입력·원본 검증, 정규화, 수율 적용성 판정, RDKit 그림과 report_context.json 생성을 수행한다. 인터넷, API 키, 모델 런타임, 체크포인트 없이 보관본만으로 작동한다.

## 실행

프로젝트 루트에서 Python 3.11 환경을 사용한다. 현재 검증한 환경은 기존 SynTHeX의 Python 3.11.9다. [requirements.txt](requirements.txt)는 검증에 쓰인 패키지 버전 목록이다. 기존 실습 환경은 변경하지 않는다.

```powershell
..\synthex\.venv\Scripts\python.exe -X utf8 -m synthesis_pipeline prepare-report --target vortioxetine
```

해당 환경의 Python이 PATH에 있다면 다음 명령을 사용한다.

```text
python -m synthesis_pipeline prepare-report --target vortioxetine
python -m unittest discover -s tests -v
```

이름 대신 `--cid 9966051` 또는 `--smiles 'Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1'`을 사용할 수 있다(PowerShell). 여러 정보를 제공하면 모두 일치해야 한다. `--form`은 free_base만 허용한다. 프로그램에서 호출할 때는 SMILES 원문을 따옴표 문자 없이 한 인수로 넘긴다. RDKit은 원자 매핑 번호를 제거하고 분자 전체를 정규화한다. 염, 혼합물, 다른 구조는 중단한다. 이름·CID만 주면 [고정 설정](config/target_vortioxetine.yaml)의 구조를 사용한다.

## 결과 읽기

표준 출력 첫 줄의 `results/<run_id>/run_manifest.json`을 연다. 매 실행은 독립 디렉터리를 만든다.

| 위치 | 내용 |
|---|---|
| input.json | 전달한 식별자·SMILES, 구조 출처, 정규화한 SMILES와 RDKit 버전 |
| raw/ | 검사를 통과한 보관 파일의 바이트 단위 사본. SynTHeX errors.txt는 발췌본 |
| normalized/routes.json | 반응이 있는 경로, 원래 순위·재고·해결 판정·정방향 단계 |
| normalized/reactions.json | 단계별 반응식과 원본 파일 및 JSON Pointer |
| normalized/failures.json | 실패·미해결·부분 결과의 상태와 근거 |
| run_manifest.json | 입력과 파일 해시, 여섯 모델의 상태, 버전·설정, 선택 경로, 추론·작성 여부 |

종료 코드 0은 B-2의 근거 준비 완료를 뜻한다. 과거 SynTHeX 실패도 보존된다. 1이면 해결 경로 없음, 2이면 입력 또는 자료 검증 오류다. 입력 검증이 실패하면 실행 폴더를 만들지 않는다. 개별 원본이 없거나 손상되면 다른 모델을 계속 검사한다. `verified`는 기록의 검증 결과다. 성공 여부는 `status`로 판단한다. [오류 처리 기준](skill/synthesis-report/references/failure_policy.md)을 참고한다.

## 보관본과 재현성

[data/vortioxetine/source_manifest.json](data/vortioxetine/source_manifest.json)의 source는 기존 실습 작업공간 기준 상대 경로다. files의 키는 새 프로젝트의 `data/vortioxetine/raw/<model_id>/` 아래 이름이다. 원본 SHA-256과 비교하며 Git의 줄바꿈 변환을 차단한다. local_only에는 개인 경로가 있는 SynTHeX 전체 로그·요약·실행 스크립트의 해시와 출처만 남겼다. errors.txt는 명령행을 뺀 오류 행의 별도 해시를 쓴다. 해당 원문 파일까지 배포본에서 확인했다고 간주하지 않는다.

- AiZynthFinder의 입력·설정 해시는 target.smi와 테스트 YAML 바이트 기준이다. 원래 실행 ID가 없어 결과 해시 앞 16자로 보관 ID를 만들었다. checkpoint_sha256은 asset-manifest의 기록이다.
- SynTHeX는 수정 실행의 run_id를 유지한다. 입력·설정 해시는 원래 구현의 키 정렬 JSON 규칙을 따르며 전략 파일은 바이트 해시를 대조한다. 모델의 설정과 보고서 작성 주체를 구분한다.
- 최상위 input_hash는 이번 input.json의 바이트 해시다. 시각·실행 ID가 바뀌어도 동일 환경과 입력에서 정규화 파일 해시가 일치하는지 확인한다. 해시는 보관 이후의 변화를 검출한다. 원자료의 진위나 화학적 타당성을 독립적으로 입증하지 않는다.

## 선택적 로컬 연결 점검

[환경변수 예시](.env.example)와 [모델 설정](config/models.example.yaml)을 참고한다. .env 파일은 자동으로 읽지 않는다. PowerShell 세션에 다음 네 변수를 설정하면 위 테스트 중 경로 연결 검사도 수행된다. 경로는 프로젝트 루트 기준이며 다른 PC에서는 실제 설치 위치에 맞춘다.

```powershell
$env:AIZYNTH_ROOT = '../aizynthfinder'
$env:AIZYNTH_PYTHON = Join-Path $env:USERPROFILE 'miniconda3/envs/aizynth-course/python.exe'
$env:SYNTHEX_ROOT = '../synthex'
$env:SYNTHEX_CLI = '../synthex/.venv/Scripts/synthex.exe'
```

`synthesis_pipeline.adapters.describe_connection`은 파일과 설정을 확인해 cwd, argv, shell=False만 반환한다. AiZynthFinder의 데이터 경로는 원래 저장소를 기준으로 해석한다. SynTHeX는 Solar Pro4와 자동 경로 보완 비활성화를 확인한다. 기본 명령은 추론을 실행하지 않는다. 인증 정보·개인 설정·체크포인트를 저장소에 넣지 않는다.

## B-2 보고서용 자료

기본 명령은 [문헌 수율 v1.0.0](data/vortioxetine/literature_yields.json)을 필수 입력으로 읽는다. [검증 코드](synthesis_pipeline/literature_yields.py)가 버전·스키마·SHA-256을 검사하며, 누락이나 불일치가 있으면 실행 폴더를 만들기 전에 종료 코드 2로 원인을 출력한다. 배포 시 JSON과 검증 코드, 바이트 보존 규칙이 있는 `.gitattributes`를 함께 포함한다.

새 실행의 `report_context.json`에서 `literature_yield_comparisons.records`는 대체 경로의 문헌 수율 9건이다. `source_id`로 같은 블록의 `sources`를 조회한다. `evidence/literature_yields.json`은 검증된 원본 사본이다. AI 수율은 `yield_assessments`, EP2894154A1 Example 9는 `literature.yield_review`를 사용한다. Solar Pro4에는 프로젝트의 SKILL.md와 새 실행의 report_context.json 경로를 전달하고 같은 폴더의 근거를 읽게 한다.

새 B-2 실행의 `bonus_analyses`는 MOPAC PM7, EPA EPI Suite, Discovery Studio의 생성물 및 반응 타당성 분석을 담는다. `prepare-report`는 원본의 해시·대상 구조·결과 형식을 검사해 `evidence/bonus/`에 보관한다. `figures`에는 RDKit 4장과 Discovery Studio 원본 10장의 상대 경로가 들어간다.

## Skill 2.1.0 제출용 Word·PDF 변환

### Solar/OpenCode 실행 프로필

프로젝트 루트의 `opencode.json`은 전역 인증을 복사하지 않고 `factchat/solar-pro4`를 기본 모델로 선택하며, context 524288, output 131072, `options.reasoningEffort=max`를 요청한다. `config/solar_execution_profile.json`은 관찰된 OpenCode 버전과 검증 범위를 기록한다. 설정에 값이 있어도 게이트웨이가 실제 API 요청에 `reasoning_effort`를 전달했음을 의미하지 않으므로, 인증된 별도 호출의 응답 메타데이터에서 확인해야 한다. 현재 카탈로그에서 Solar Mini 4.5는 확인되지 않았고 `solar-mini4`만 등록되어 있다.

일반 보고서 작성 요청의 최소 문장: “보티옥세틴 유리염기의 AI 기반 유기합성 분석 보고서를 작성해 줘.” 확정 Skill은 제목 다음 연구 개요와 본문을 배치한다. 제출자 설정은 사용하지 않고 목차를 생성하지 않는다. 생성물 분석 3종과 반응물 타당성 분석 3종, 검증된 원본 이미지 14장을 자동 연결한다. 별도 표지·목차 페이지는 없다. 최종 본문은 Solar Pro4가 직접 쓴다.

현재 개발본은 아래 명령을 사용하며 과거 2.1.0 해시와 혼용하지 않는다. 작성 시점 Skill 해시는 validation.json에 기록한다. 20쪽 상한은 표지 없이 첫 페이지부터 참고문헌까지 적용한다. MS Word 또는 LibreOffice와 한글 글꼴이 필요하며 모든 PDF 쪽의 육안 검수는 별도로 기록한다.

Skill 2.1.0의 최소 요청은 “보티옥세틴 유리염기의 AI 기반 유기합성 분석 보고서를 작성해 줘.”다. 기본 동작은 새 입력 준비, Solar의 Markdown 작성, Word·PDF 변환, 페이지별 검수와 별도 해시 기록까지다. “근거만 준비해 줘”와 “Markdown 초안만 작성해 줘”는 해당 단계에서 종료한다.

GitHub에서 프로젝트를 내려받은 뒤 프로젝트 코드·연구 데이터·설정과 함께 `skill/synthesis-report/` 폴더 전체(SKILL.md 및 references 네 파일)를 Skill로 등록한다. Skill은 프로젝트의 `synthesis_pipeline/`, `data/`, `config/`에도 접근해야 한다. 새 대화에서는 등록 Skill 이름을 호출하거나 `skill/synthesis-report/SKILL.md의 지침에 따라 ...`처럼 SKILL.md 경로를 명시해 직접 호출할 수 있다. 하네스 작업 디렉터리는 다운로드한 프로젝트 루트로 둔다. 다른 위치에서 시작할 때는 `SYNTHESIS_REPORT_ROOT`에 그 루트를 지정한다. 등록 references가 없으면 SKILL.md 지침에 따라 프로젝트의 `skill/synthesis-report/references/`에서 같은 버전 파일을 확인한다.

기준 스냅샷은 `skill/snapshots/2.1.0/`, `2.1.1/`에 보존한다. 수정 이력은 기존 스냅샷을 덮어쓰지 않고 별도 개정 스냅샷으로 기록한다. 현재 2.1.1 문서 개정은 `skill/snapshots/2.1.1-docfix-1/`에 둔다. `hashes.json`은 SKILL.md와 references의 원본 바이트 해시다. 스냅샷 본문과 `SHA256SUMS.txt`도 함께 배포한다. 일반 작성에서 테스트 보고서나 시험 폴더의 스냅샷을 입력으로 사용하지 않는다.

프로젝트 루트에서 아래 명령을 사용한다. Word가 설치·활성화된 Windows는 `--backend word`를 사용한다. Word 대안은 LibreOffice Writer 설치 후 `soffice`를 PATH에 추가하고 `--backend libreoffice`를 지정하는 방식이다. 운영체제에 설치한 한글 글꼴을 지정한다. Windows 기본값은 `Malgun Gothic`이며, 예를 들어 다른 환경에서는 `--font "Noto Sans CJK KR"`를 사용할 수 있다.

```powershell
python -m pip install -r requirements-report.txt
python -m synthesis_pipeline prepare-report --target vortioxetine
python -m synthesis_pipeline.render_report --context results/<run_id>/report_context.json --markdown report/<run_id>/report.md --output report/<run_id>/submission --backend word --previews
```

사용자가 DOCX만 명시적으로 요청한 경우 `--docx-only`를 추가한다. 이 경우 PDF 변환·검사·미리보기와 실제 페이지 수 검증은 수행하지 않으며 validation.json에 미수행·미검증으로 기록한다. 기본 명령은 기존처럼 DOCX와 PDF를 모두 생성한다.

```powershell
python -m synthesis_pipeline.render_report --context results/<run_id>/report_context.json --markdown report/<run_id>/report.md --output report/<run_id>/submission --backend word --docx-only
```

현재 범위에서는 Upstage Solar Pro4 작성 환경을 유지하고 하네스 비교는 수행하지 않는다. Solar Pro4 모델 설정과 동일한 작성 요청을 기록하고, 하네스별로 새 Markdown 파일에 본문을 작성하게 한다. Markdown 계약은 [작성·검수 기준](skill/synthesis-report/references/report_style.md)을 참고한다. 같은 변환기·글꼴의 결과를 비교하며 상태, 출처, 수치, 그림 및 한계의 일치 여부를 검토한다. 문장 일치도나 Word/PDF 바이트 일치만으로 작성 재현성을 판단하지 않는다.

출력은 DOCX, PDF, 검증 JSON, 별도 SHA-256 목록이다. `--previews`는 검수용 쪽 이미지도 생성한다. 자동 검사 후 페이지를 직접 확인하고 해당 결과는 별도 검수 기록에 남긴다. 20쪽 초과 시 종료 코드 2를 반환한다. 근거와 수치를 유지하고 반복을 줄인 새 Markdown으로 새 출력 폴더에 변환한다. 변환 실패 시 중간 파일을 제출하지 않는다.

CLI는 기존 Python 함수 prepare에 build_context=True를 전달한다. 기존 B-1 호출부와 테스트에서는 기본값 False로 경로·조건만 재검증할 수 있다. 새 실행의 run_manifest.json이 B-2인지 먼저 확인한다. 같은 폴더의 report_context.json, normalized/yields.json, figures/ 및 evidence/가 한 묶음이다. 이전 폴더의 파일로 누락을 보완하지 않는다. 검증에 실패하면 보고서 작성을 중단한다.

수율 관련 자료는 [학습 범위 점검](data/vortioxetine/yield_scope.json), [특허 기재 사항](data/vortioxetine/example9.json)과 assessment_manifest.json으로 보존했다. 수율 모델을 호출하지 않는다. 최종 문서 제작은 지원하지 않는다. 보관 근거의 재점검에만 별도 환경이 필요하다. 선택 명령 `..\drfp\.venv\Scripts\python.exe -B tools\inspect_yield_assets.py`는 openpyxl과 RDKit으로 현재 설치 및 학습 자료 집계를 출력한다. 점검 자료 중 training과 문헌 검토는 별도 코드·원문 검토 기록이다. 그림 글꼴은 Arial, DejaVu Sans, Pillow 기본 순으로 선택하며 환경에 따라 이미지 해시가 달라질 수 있다.

## B-1 보존 조건 재사용

동일한 prepare-report 명령이 [조건 해시 목록](data/vortioxetine/condition_manifest.json)을 기준으로 [수집 폴더](data/vortioxetine/conditions)를 검사한다. 보관된 atom-mapped 역합성식을 RDKit으로 다시 읽고 경로의 정방향 구조 및 결합 변화를 확인한다. `normalized/conditions.json`의 raw_file은 프로젝트 기준이며 raw_locator는 원본 JSON Pointer 또는 헤더를 포함한 CSV 행이다. 같은 실행의 evidence/review.json과 evidence/literature.json에 정성 검토와 문헌을 분리했다. report_reproduce의 inference_performed=false는 이번 재생성 시점에 재추론하지 않았다는 뜻이다.

수집 코드는 과거 실행 추적용이다. `synthesis_pipeline/collect_conditions.py`는 명시적 --capture-once와 --parrot-python이 필요하며 보관 폴더가 존재하면 중단한다. ASKCOS의 초기 로딩 오류는 별도 `adapters/askcos_savedmodel.py`에서 기존 TensorFlow의 서빙 그래프를 읽어 해결했다. 이 작업자는 해당 오류와 원본 해시를 확인하고 기존 호환 실행 폴더가 있으면 새로 실행하지 않는다. 두 파일을 보관본 재생성 과정에서 호출하거나 원본 디렉터리를 지우지 않는다. 추가 수집 시 새 결과에 맞는 검토와 해시 목록을 별도로 승인해야 한다.

구현 내역과 후속 범위는 [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md)에 기록했다.

## STEP 1 개발 상태
Skill 2.1.1 지침과 참조 문서는 STEP 4에서 확정했다. Solar Pro4의 최종 학술 보고서 작성, PDF 쪽별 검수 및 최소 요청 재현성은 STEP 5에서 확인한다. 이전에 만든 2.1.1 경로의 내용은 skill/development/step1_initial_archive로 보존했다. STEP 4에서 최종 Skill 2.1.1 스냅샷을 확정했다. 개발 코드 변환에는 과거 2.1.0의 --expected-skill을 사용하지 않는다. STEP 1 검수 결과는 report/step1_regression/STEP1_REVIEW.md 및 supplement를 참조한다. STEP 2 신규 그림은 검증된 원본 SMILES와 원자 매핑으로 `prepare-report`에서 생성되며, 별도 회귀 변환 결과는 `report/step2_visuals/deliverable6/`에 기록한다.

STEP 1 최신 회귀 시험 산출물과 전체 검수 기록: [검수 기록](report/step1_regression/STEP1_REVIEW.md), [시험 PDF](report/step1_regression/supplement/deliverable/report.pdf). 시험본은 새 Solar 본문 입력이나 최종 제출본으로 사용하지 않는다.



