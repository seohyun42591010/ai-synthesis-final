# Vortioxetine AiZynthFinder 최소 실행 요약

- 대상: Vortioxetine free base (PubChem CID 9966051)
- 입력 SMILES: `CC1=CC(=C(C=C1)SC2=CC=CC=C2N3CCNCC3)C`
- 환경: `aizynth-course`, Python 3.10.22, AiZynthFinder 4.4.1
- 테스트 설정: `course-results/vortioxetine/config-vortioxetine-test.yml`
- 정책: expansion `uspto`, filter `uspto`, stock `zinc`
- 제한: iteration_limit 200, time_limit 120 s, max_transforms 5, return_first true

## 실행 결과

- 실행 성공: 예
- `is_solved`: `true`
- `number_of_solved_routes`: `1`
- 추출된 경로 수 (`number_of_routes`): `2`
- 1위 경로 단계 수: `1`
- 실제 search time: `0.4565732479 s`
- 첫 해결 시간: `0.4565732479 s`
- 오류/경고: 로그상 없음
- RDKit-backed SMILES parsing: 성공 (CLI가 입력을 canonical SMILES로 처리함)

## 1위 경로

AiZynthFinder 출력은 역합성 순서로 target에서 출발물질을 제시한다.

1. 역합성: `Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1` → `Cc1ccc(S)c(C)c1` + `Nc1ccccc1N1CCNCC1`
   - 두 출발물질 모두 ZINC stock에 존재
   - 정책: `uspto`

정방향으로는 `Cc1ccc(S)c(C)c1`와 `Nc1ccccc1N1CCNCC1`를 반응시켜
`Cc1ccc(Sc2ccccc2N2CCNCC2)c(C)c1`를 얻는 1단계 경로이다.

출력의 `top_score`: `0.9976287063`; `number_of_precursors_in_stock`: `2`.
