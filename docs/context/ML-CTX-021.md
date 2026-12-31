AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2026-12-31
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / DESIGN_PROPOSAL
SOURCE_REFERENCE: 공개 X 게시물(0xCodez, 2026-12-30 게시, 2026-12-31 열람), 원 작성자 @poteto의 공개 X 게시물(2026-12-28~30, 제3자 공개 보관본으로 대조), pstack 소개 기사·발표 요약 기사(2026-09~11), 저장소 내부 문서(main ab63fc6)

# ML-CTX-021 — 외부 글 검토: 에이전트 "소프트웨어 팩토리" 5단계(개발 공정)

> 연구 참고 자료다. 사용자가 2026-12-31에 공유한 공개 X 게시물을 읽고, 그 글이 인용한 원 작성자의 게시물과 대조한 뒤 저장소의 기존 운영 규칙과 비교한 메모다. Work Order, 승인, 사전등록, knowledge record, 운영 규칙 변경, 거래 허가를 만들거나 대체하지 않는다. 글에 나온 도구를 clone·설치·실행하지 않았고, 가격·수익률 데이터를 받거나 분석하지 않았다. 게시물은 로그인 없이 읽기만 했다.

## 1. 검토 결론

- 게시물은 매매 전략이나 성과 보고가 아니라 AI 코딩 에이전트로 소프트웨어를 만드는 **개발 공정** 소개다. 수익률·위험·비용 추정과는 관계가 없다.
- 글의 다섯 단계 대부분은 저장소에 이미 있다. 원칙·목표 문서(`CLAUDE.md`, 사전등록 계약, `ML-CTX-015`), 규칙의 코드 강제(guard hook, 저장소 시험, freeze check), 구현과 검토 분리(실행 세션 구현 + Codex 정확한 head 검토), 단일 merge 경로(`agent_merge` G1–G5 + Windows CI)가 그렇다(4절).
- 새로 기록할 가치는 두 가지다. (1) 변이 시험(mutation testing)으로 **연구 판정에 쓰이는 비용·원장·평가 코드의 시험이 실제 오류를 잡는지** 확인하는 방법, (2) skill·규칙 수정을 블라인드 A/B로 평가하는 절차와, 그것을 안전 규칙에 적용하면 안 되는 이유.
- 게시물 숫자는 원 작성자 본인의 자가 보고이고, 게시물이 두 기간의 숫자를 섞었으며, "월 $20K 절감"은 원출처에 없다(3절).
- 판단: `REFERENCE_ONLY`, 후보 1개만 `DEFER`(6절). 운영 규칙 v3를 바꿀 근거가 없다. LT-FWD-01·LT-FWD-02 연구 코드는 연구 기간 중 바뀌지 않는다.

## 2. 게시물 주장 요약(미검증)

| 단계 | 게시물 주장 | MoneyLab 관점의 의미 |
|---|---|---|
| 1 DECIDE | 에이전트가 먼저 읽을 짧은 판단 파일 3개: design-principles, project-goals, empirical-research | 사람에게 반복 질문하지 않고 원칙에서 결정하게 함 |
| 2 ENFORCE | 문서 규칙은 잊힌다. 타입·lint·시험으로 바꿀 수 있는 규칙은 코드로 옮기고 문장은 지운다. 일부러 버그를 심어 시험이 잡는지 본다 | 규칙의 기계적 강제, 시험 품질 점검 |
| 3 SPLIT | 서로 못 보는 구현 2개 → 작성자를 모르는 검토 2개, 4개 모두 다른 모델, 재현 가능한 버그만 차단, 최대 2회 | 자기 검토 금지, 독립 검토 |
| 4 LAND | main에 쓰는 봇은 하나(Lander). 3개 이하 묶음, Linux·macOS·Windows 통과, 실패 시 이분 탐색으로 범인만 반려 | 단일 writer merge 큐 |
| 5 IMPROVE | 규칙 하나 바꾸면 같은 과제에서 이전/이후 버전을 블라인드로 비교, 이기면 유지·차이 없으면 삭제 | 규칙 수정의 효과 측정 |
| 결과 | 1주에 5,386 commit·3 revert, 최다 시간당 188, 버그·보안 수정 952, 검사 재실행 22:18 → 2:38 | 개발 처리량 지표이며 수익 근거가 아님 |

게시물이 소개한 도구 목록(oxc, stryker, turmoil, TLA+, Lean, Playwright, Bombadil, hyperfine, bors, promptfoo 등)과 "paste this" 프롬프트는 게시물 작성자의 정리다. 원 작성자가 그 도구를 모두 쓴다는 점은 확인하지 못했다.

## 3. 원출처 대조

원 작성자 @poteto의 게시물(2026-12-28 19:23 UTC, 2026-12-29 03:17 UTC, 2026-12-30 04:12 UTC)을 공개 제3자 보관본(게시물 원문과 첨부 그림 문자를 옮긴 GitHub issue)으로 대조했다. X 원 게시물 자체는 직접 열지 않았다.

| 게시물 주장 | 원출처 내용 | 판정 |
|---|---|---|
| 판단 skill 3개 | 원문: "/design-principles … /project-goals … /empirical-research", 2027년엔 이 3개면 충분할 것이라는 의견 | 일치(의견이며 검증 결과 아님) |
| 구현 2·검토 2, 4개 모델, 재현 가능 시만 차단 | 그림 설명에 같은 구조, 검토는 1–2회 | 대체로 일치("최대 2회"는 "1–2회") |
| Lander, 3개 이하, 3-OS, 이분 탐색 | 그림: "Sole writer · No PRs · Batches <= 3 · Core solo", 정확한 SHA에서 3-OS VM, O(log N) bisect | 일치. 원출처는 **PR 없이 main 직접 반영** |
| 1주 67,223 agent, 227건 차단 | 2026-12-22~28 기간 그림 | 일치 |
| 1주 5,386 commit, 3 revert | 2026-12-23~29 기간 그림(다음 날 게시) | 수치는 일치. 게시물이 서로 다른 두 7일 창의 숫자를 한 문단에 섞었다 |
| 952 버그·보안 수정 | 2026-12-22~28 기간 그림 | 일치(기간 혼합) |
| 22:18 → 2:38 | "Repeat runs on unchanged code, before and after one commit"(변경 없는 코드에서 검사 재실행 시간) | 일치. 모든 CI 시간이 줄었다는 뜻은 아님 |
| 월 $20K 절감 | 원출처에서 찾지 못함 | 근거 없음 |
| "Software Factory" | 원 작성자는 이전 발표에서 이 용어를 쓰지 않는다고 했다는 요약 기사가 있고, 12-29 그림 마지막 장은 "Is this a factory?"라는 농담 | 게시물의 틀짓기 |

해석 제한:

- 모든 수치는 원 작성자의 자가 보고다. 원 작성자는 자사 코딩 에이전트 제품으로 이 공정을 운영한다고 밝혔으므로 제품 홍보 성격이 있다.
- commit 수·revert 비율은 개발 처리량 지표다. 원 작성자 스스로 PR 수를 목표가 아니라 이상치 탐지용이라고 말했다는 보관본이 있다.
- pstack을 직접 써 본 제3자 시연 1건은 기준선보다 시간이 약 2배, 토큰 사용이 많았다고 보고했다(소개 기사 인용, 1회 사례).

## 4. 저장소의 기존 원칙과의 대응(main ab63fc6 기준)

| 게시물 단계 | 저장소에 있는 것 | 근거 문서 | 차이 |
|---|---|---|---|
| 1 DECIDE | 절대 규칙, 사전등록 계약(사전등록 전 가격 분석 금지 등), 목적·산출물·검증 기준 우선 | `CLAUDE.md`, `docs/agent_workflow.md`, `docs/context/ML-CTX-015.md` | 저장소는 판단 기준이 여러 문서에 흩어져 있다. 합치는 것은 이 메모의 범위 밖 |
| 2 ENFORCE | guard hook 규칙과 strict xfail 공백 관리, 저장소 위생 시험, 사전등록 freeze check, G5 규칙 파일 | `.claude/hooks/guard.py`, `tests/test_agent_guard.py`, `tests/test_repo_hygiene.py`, `src/moneylab/ops/policy.py`, `src/moneylab/ops/freeze_check.py` | **변이 시험 없음**(5절) |
| 3 SPLIT | 실행 세션 구현, Codex가 정확한 head를 새로 검토하고 `APPROVE`일 때만 merge, 같은 실패가 2번 반복되면 멈춤(`CLAUDE.md`) | `docs/agent_workflow.md`(운영 규칙 v3), `CLAUDE.md` | 구현은 1개. 블라인드 검토는 구현이 2개 이상일 때만 의미가 있다 |
| 4 LAND | merge는 `agent_merge` 하나로만, G1 깨끗한 checkout·G2 head 일치·G3 Windows CI `pytest`+freeze check·G4 Codex 판정·G5 금지 경로, `--match-head-commit` | `src/moneylab/ops/agent_merge.py`, `.github/workflows/ci-tests.yml` | 실행 환경이 Windows PC 하나이므로 3-OS 불필요. PR이 하루 몇 건이라 묶음·이분 탐색 불필요 |
| 5 IMPROVE | 실패 기록 → 원인 가설 → 최소 변경 → 회귀 검증 → 독립 검토 → 새 버전, guard 약화 불채택 | `docs/context/ML-CTX-015.md` | 블라인드 A/B 비교는 없음(5절) |
| 도구 도입 | 도구 1개 추가 A/B, 인기 순위는 근거 아님, 일괄 설치 기각 | `docs/research-intake/2026-11-06/reports/SRC-008_AI_DEVELOPER_TOOLS_EVALUATION.md`, `SRC-010_AI_TOOL_TRENDS_AND_SELECTION.md` | 같은 결론 |
| 단일 writer·격리 | single writer, worktree 격리, 작업 계약 | `SRC-009_AGENTIC_DEVELOPMENT_PATTERNS.md`, `SRC-011_AGENT_ORCHESTRATION.md` | 같은 결론 |

겹치지 않는 문서: ML-CTX-016(대시보드), ML-CTX-017(거래소 순유출입), ML-CTX-018(유입·유출 데이터 출처), ML-CTX-019(백테스트 신뢰 점검), ML-CTX-020(다중 에이전트 LLM 매매).

## 5. 새로 기록할 내용

### 5.1 변이 시험으로 판정 코드의 시험 품질 확인

변이 시험은 코드에 작은 오류(부등호 뒤집기, 상수 바꾸기, 줄 삭제 등)를 자동으로 넣고 기존 시험이 실패하는지 본다. 통과해 버린 변이는 시험이 그 오류를 못 잡는다는 뜻이다.

MoneyLab에서 이 점검이 의미 있는 곳은 조용한 오류 하나가 연구 판정을 바꾸는 코드다.

- 비용 계산: `src/moneylab/backtest/costs.py`, `src/moneylab/analytics/spot_costs.py` — 25 bp/side 차감 누락·이중 차감
- 원장·체결: `src/moneylab/backtest/ledger.py`, `src/moneylab/backtest/execution.py`
- 판정 계산: `src/moneylab/backtest/lt_fwd_eval.py`, `src/moneylab/backtest/lt_fwd_ddc_eval.py` — MDD·기준선 비교의 부등호·경계

`ML-CTX-019`의 "비용 1회 차감", "거래 하나 따라가기" 점검은 사람이 결과를 확인하는 방법이고, 변이 시험은 시험 묶음이 그런 오류를 기계적으로 잡는지 확인하는 방법이다. 둘은 보완 관계다.

제한:

- 변이 시험은 시험 품질 지표이며 전략 성과나 판정의 옳음을 증명하지 않는다.
- 실행 시간이 길다. 현재 Windows CI(`pytest` 약 25–40분)에 넣으면 merge가 더 느려진다. 넣는다면 CI 밖 수동 진단이 맞다.
- Python용 도구(예: mutmut, cosmic-ray)는 새 개발 의존성이다. 설치는 사용자 결정이며, SRC-008 절차(도구 1개, 읽기 전용 먼저)를 따른다.
- 진행 중인 LT-FWD 실행 폴더의 코드는 연구 기간 중 바꾸지 않는다. 변이 시험은 별도 작업 폴더의 사본에서만 의미가 있고, 그 결과로 연구 코드를 고치는 것은 다음 연구의 일이다.

### 5.2 규칙·skill 수정의 블라인드 A/B와 그 한계

원출처의 절차: 같은 과제 묶음에서 수정 전·후 skill을 돌리고, 평가자가 어느 쪽인지 모르게 비교해 이기면 유지, 차이 없으면 삭제한다.

MoneyLab에 그대로 적용하면 안 되는 이유:

- MoneyLab 규칙의 상당수는 드문 사고를 막는 안전 규칙이다(실거래·API 키 금지, 사전등록 동결, 보호 경로, 데이터 삭제 금지). 이런 규칙은 평소 과제 몇 개에서는 효과가 보이지 않는다. "차이 없으면 삭제"를 적용하면 가장 중요한 규칙부터 지워진다.
- 1인 프로젝트의 PR 수로는 과제 표본이 작아 A/B 차이를 구분할 수 없다.
- 평가 실행마다 모델 호출 비용이 든다(`ML-CTX-006`의 순시스템 손익 관점).

적용할 수 있는 범위는 작업 효율만 다루는 문서(예: 보고 형식, 요약 방식)로 한정된다. 안전·연구 무결성 규칙은 이 방식으로 바꾸지 않기를 권한다. 그런 규칙의 실제 변경 절차는 `CLAUDE.md`와 `docs/agent_workflow.md`(운영 규칙 v3)가 정하며, ML-CTX-015의 실패 기반 승격 절차는 참고용이다.

## 6. 후보 상태

| 후보 | 상태 | 시작 조건 |
|---|---|---|
| 비용·원장·판정 모듈 변이 시험 진단(CI 밖, 별도 작업 폴더) | `DEFER` | 사용자가 개발 의존성 설치를 승인하고, 진단 결과가 진행 중인 연구 코드를 바꾸지 않는다는 범위가 정해질 때 |
| skill·규칙 블라인드 A/B | `REFERENCE_ONLY` | 안전·연구 무결성 규칙 제외 범위가 정해질 때만 검토 |
| 구현 2개 병렬, 4개 모델 검토 | `REJECT` (현 규모) | PR 처리량이 병목이 될 때 재검토. 지금은 비용만 두 배 |
| 3-OS CI, merge 묶음·이분 탐색 | `REJECT` (현 규모) | 실행 환경이 Windows 하나이고 PR 수가 적음 |
| 판단 파일 3개로 문서 통합 | `REFERENCE_ONLY` | 문서 통합은 별도 작업. 보호 문서(`CLAUDE.md`, `docs/agent_workflow.md`) 변경은 기존 절차를 따름 |

## 7. 이 메모가 하지 않는 것

- 운영 규칙 v3, guard 규칙, CI, 사전등록, 설정, 코드를 바꾸지 않는다.
- 도구를 설치하거나 시험을 실행하지 않았다.
- 게시물의 수익·절감·처리량 주장을 MoneyLab의 성과 근거로 쓰지 않는다.
