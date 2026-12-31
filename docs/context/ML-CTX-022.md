AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2027-01-01
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / TOOL_CANDIDATE
SOURCE_REFERENCE: 공개 X 게시물(KKOMABOT, 2026-12-31 00:01 UTC 게시, 2027-01-01 열람), 게시물이 링크한 공개 저장소 4개의 README(garrytan/gstack, obra/superpowers, affaan-m/ECC, github/awesome-copilot; 웹 조회 도구의 저장본 2026-10-23~12-26), 저장소 내부 문서(2027-01-01 열람한 main)

# ML-CTX-022 — 외부 글 검토: 출시 전 점검용 에이전트 skill 묶음 4개

> 연구 참고 자료다. 사용자가 2026-12-31에 공유한 공개 X 게시물과 그 게시물이 링크한 저장소 4개의 README를 읽고 저장소의 기존 문서와 비교한 메모다. Work Order, 승인, 사전등록, knowledge record, 운영 규칙 변경, 도구 도입 허가를 만들거나 대체하지 않는다. 어떤 저장소도 clone·설치·실행하지 않았고, 가격·수익률 데이터를 받거나 분석하지 않았다. 게시물은 로그인 없이 읽기만 했다.

## 1. 검토 결론

- 게시물은 매매 전략이 아니라 AI 코딩 에이전트용 skill·hook 묶음 4개(gstack, superpowers, ECC, awesome-copilot)를 "출시 전 점검 조합"으로 소개한 목록이다. 수익률·위험·비용 추정과는 관계가 없다.
- 이 주제는 저장소에 이미 있다. `ML-CTX-008`이 ECC를 포함한 AI 개발 도구 11개를 미검증 후보로 기록했고(승인된 변경 없음), `SRC-008`이 일괄 도입을 기각하고 "도구 1개 추가 A/B, 읽기 전용 검토 먼저" 절차를 정했으며, `SRC-010`은 GitHub 인기 순위를 도입 근거로 쓰지 않는다고 정했다(4절).
- 새로 기록할 가치는 두 가지다. (1) gstack과 ECC의 hook 설치는 사용자 전역 Claude Code 설정(`~/.claude/settings.json`)을 바꾸는데, MoneyLab 설정과 guard는 그 경로의 직접 편집을 막는다(설치 스크립트 안의 쓰기까지 막힌다는 보장은 없다). 즉 도입은 도구 선택이 아니라 보호된 설정 변경이다(5.1절). (2) gstack이 공개한 "과거 명령 재생으로 위험 명령 차단기의 놓침·오탐을 세는" 측정 방식은 MoneyLab guard 점검에도 참고가 된다(5.2절).
- 게시물의 "코드만 주면 리뷰부터 QA까지 한 흐름으로 점검됨"은 근거가 없다. 네 저장소는 서로 독립 프로젝트이며 함께 쓰도록 연결된 흐름은 확인되지 않았다(3절).
- 판단: `REFERENCE_ONLY`. 새로 제안하는 `DEFER`는 측정 방식 후보 1개뿐이고, 개별 묶음 도입은 `SRC-008`의 기존 `DEFER` 절차를 따른다(6절). 운영 규칙 v3, guard, 설정을 바꿀 근거가 없다.

## 2. 게시물 주장 요약(미검증)

| 번호 | 게시물 주장 | 링크 |
|---|---|---|
| 1 | gstack: 에이전트가 쓴 코드를 리뷰·QA로 검증하고 위험한 명령을 막음, 출시 전 점검 담당 | github.com/garrytan/gstack |
| 2 | superpowers: skill 프레임워크와 개발 방법론 모음, 작업 방식 담당 | github.com/obra/superpowers |
| 3 | ECC: skill·메모리·보안까지 하네스 성능 최적화, 에이전트 상태 관리 담당 | github.com/affaan-m/ECC |
| 4 | awesome-copilot: 깃허브 공식 커뮤니티 skill·에이전트 설정 모음(별 4만) | github.com/github/awesome-copilot |
| 종합 | 코드만 주면 리뷰부터 QA까지 한 흐름으로 점검됨 | — |

## 3. 원출처 대조

각 저장소의 README를 웹 조회 도구로 읽었다. 도구가 돌려준 것은 2026-10-23~12-26의 저장본이므로 별 수 등 수치는 그 시점 값이다.

| 게시물 주장 | 원출처 내용 | 판정 |
|---|---|---|
| gstack 리뷰·QA | `/review`, `/qa`(실제 브라우저로 시험), `/gstack-ship`(시험·검토 묶음·문서 확인 후 PR), MIT | 일치 |
| gstack "위험한 명령을 막아줌" | 설치 시 `~/.claude/settings.json`에 `PreToolUse`(Bash/PowerShell) hook 추가. "in headless runs its confirmation prompts become warnings; only its hard blocks still stop the agent." 자체 재생 실험에서 위험 명령 948개 중 930개 포착, 무해 명령 253,084개 중 981개(0.39%)에 확인·차단, 위험 명령의 98%가 한 벤치마크의 시스템 관리 과제 | 부분 일치. 무인 실행에서는 대부분 경고로 바뀌고, 수치는 자체 실험 |
| gstack 리뷰 품질 | 검토 묶음이 심어 둔 버그 90개 중 71개(78.9%), 단순 검토 1회는 38개(42.2%). 심은 버그는 gstack 자신의 PR에서 가져옴. 효과가 없던 skill 2개는 삭제했다고 밝힘 | 자체 평가. 독립 재현은 이번 검토에서 찾지 않음 |
| superpowers 방법론 | brainstorming → writing-plans → git worktree → subagent 실행 → TDD("Deletes code written before tests") → code review → branch 마무리, "Evidence over claims", MIT | 일치 |
| ECC "하네스 성능 최적화" | 에이전트 72·skill 329·hook·memory·보안 점검기(AgentShield), MIT. 성능·토큰 절감 수치는 README에 없음. memory는 "unreviewed context, not executable policy"라고 스스로 적음 | 성능 주장은 근거 없음 |
| awesome-copilot "깃허브 공식", 별 4만 | 소유 조직은 `github`, 별 40.3k(2026-10-23 저장본). 그러나 "The customizations here are sourced from third-party developers", "Please inspect any agent and its documentation before installing" | 별 수 일치. 내용물은 제3자 작성이라 "공식 skill"로 읽으면 과장 |
| 네 개를 한 흐름으로 | 네 저장소 어디에도 서로를 연결하는 설명이 없음. ECC는 설치 방법을 겹치면 skill·hook이 중복 실행된다고 경고 | 근거 없음 |

해석 제한:

- 별 수(gstack 약 14만, superpowers 약 34만, ECC 약 33만, awesome-copilot 약 4만)는 인기 지표이며 품질 근거가 아니다(`SRC-010`).
- gstack·ECC의 일부 기능은 코드 diff를 외부 모델(Codex, OpenAI)로 보낸다. gstack은 두 번째 모델 검토가 기본으로 켜져 있다고 적었다. MoneyLab 저장소는 공개지만 `C:\MoneyLab-state` 같은 비공개 상태 파일이 검토 대상에 섞이지 않는지는 별도로 봐야 한다.
- 설치 방식에 스크립트 실행(`./setup`, `install.sh`, `npx` 패키지)과 런타임 자동 설치(gstack의 Bun)가 포함된다. ECC는 비공식 사본에 악성 코드가 있을 수 있다고 경고한다.

## 4. 저장소의 기존 문서와의 대응

| 게시물 항목 | 저장소에 있는 것 | 근거 문서 | 차이 |
|---|---|---|---|
| 도구 묶음 도입 | `ML-CTX-008`: 11개 미검증 후보 기록(승인된 변경 없음). `SRC-008`: 일괄 설치 기각, 도구 1개 추가 A/B, 기본 권한 read-only | `docs/context/ML-CTX-008.md`, `docs/research-intake/2026-11-06/reports/SRC-008_AI_DEVELOPER_TOOLS_EVALUATION.md` | ECC는 이미 후보였고 `DEFER`. gstack·superpowers·awesome-copilot은 새 이름이지만 같은 절차가 적용됨 |
| 인기·추천 목록 | 인기 순위는 근거가 아님, 보안·라이선스·데이터 경계 필수 통과 | `SRC-010_AI_TOOL_TRENDS_AND_SELECTION.md` | 같은 결론 |
| 위험 명령 차단 | fail-closed PreToolUse guard(Bash/PowerShell/Write/Edit/Read/Grep), 알려진 공백은 strict xfail 시험으로 관리 | `.claude/hooks/guard.py`, `.claude/settings.json`, `tests/test_agent_guard.py` | MoneyLab guard가 더 넓다(파일 도구·사전등록 동결·merge 경로까지). gstack guard는 무인 실행에서 대부분 경고로 바뀜 |
| 리뷰·QA | 실행 세션 구현, Codex가 정확한 head를 새로 검토, `agent_merge` G1–G5와 Windows CI `pytest` | `CLAUDE.md`(운영 규칙 v3), `docs/agent_workflow.md`, `src/moneylab/ops/agent_merge.py` | 독립 검토가 이미 merge 조건. 추가 검토 묶음은 비용만 늘림 |
| 시험 품질 | 변이 시험을 CI 밖 진단 후보로 기록(`DEFER`) | `docs/context/ML-CTX-021.md` | gstack의 "심은 버그" 평가와 같은 생각 |
| 개발 방법론 | 구현·검토 분리, 같은 쟁점이 반복되면 사용자에게 멈춤 | `CLAUDE.md`, `ML-CTX-015`, `ML-CTX-021` | superpowers의 TDD·계획 단계는 참고 수준 |

겹치지 않는 문서: ML-CTX-016(대시보드), ML-CTX-017·018(거래소 순유출입), ML-CTX-019(백테스트 신뢰 점검), ML-CTX-020(다중 에이전트 LLM 매매).

## 5. 새로 기록할 내용

### 5.1 설치가 곧 보호된 설정 변경이다

- gstack의 `./setup`과 ECC의 hook 설치는 사용자 전역 `~/.claude/settings.json`에 hook을 추가한다.
- MoneyLab에서는 이 경로가 두 겹으로 막혀 있다. `.claude/settings.json`의 deny 목록이 `~/.claude/settings.json` 편집을 막고, `guard.py`의 `claude-settings` 규칙이 프로젝트 밖 `~/.claude/settings*.json`·`hooks/` 쓰기를 DENY한다. 다만 `docs/agent_workflow.md`가 적듯 스크립트가 고르는 경로는 문자열 검사가 알 수 없으므로, 설치 스크립트의 부수 쓰기까지 막힌다는 보장은 없다.
- 전역 hook을 하나 더 얹으면 MoneyLab guard와 같은 시점(PreToolUse)에 두 hook이 함께 돈다. 어느 쪽이 먼저 막는지, 두 규칙이 충돌할 때 어떻게 되는지는 시험되지 않았다.
- 따라서 이런 묶음의 도입은 에이전트가 정할 일이 아니다. 사용자 전역 설정 변경과 guard 활성화(세션 루트로의 복사)는 사용자가 하고, 추적되는 guard·설정 파일 변경은 규칙 파일 PR로 같은 merge 게이트를 거치며, `SRC-008` 절차(도구 1개, 읽기 전용 검토 먼저)를 거친다.

### 5.2 차단기 측정 방식: 과거 명령 재생

gstack은 과거 Bash 명령 254,322개를 차단기에 다시 넣어, 위험 명령을 몇 개 놓쳤는지와 무해 명령을 몇 개 잘못 멈췄는지를 셌다.

MoneyLab guard는 규칙별 시험, 알려진 공백(strict xfail), 실제 오탐 사례를 계기로 한 개별 정정 작업(예: `docs/tasks/GUARD-PATHTOKEN-01`, DIAG 회차의 호출 60이 DENY된 것이 계기)이 있다. 그러나 명령 묶음 전체로 오탐·놓침 비율을 센 기록은 이번 검토에서 찾지 못했다. 같은 방식은 다음처럼 적용할 수 있다.

- 입력: 이미 있는 세션 기록이나 시험 고정 자료의 명령 문자열. 새 데이터 수집은 하지 않는다.
- 실행: guard 판정 함수만 오프라인으로 호출한다. 명령 자체는 실행하지 않는다.
- 출력: DENY·ASK·PASS 건수와, 사람이 위험·무해로 분류한 표본과의 대조.

제한:

- 측정 결과로 guard를 약화하지 않는다. 오탐이 많다는 결과는 정책 변경 제안일 뿐이며, guard 변경은 규칙 파일 PR로 merge 게이트를 거치고, 활성화는 사용자가 한다.
- 세션 기록에 비밀값이 섞일 수 있으므로 입력 자료는 공개 저장소에 올리지 않는다.
- gstack의 수치(놓침 18개, 오탐 0.39%)를 MoneyLab guard의 기준치로 쓰지 않는다. 명령 분포가 다르다.

## 6. 후보 상태

| 후보 | 상태 | 시작 조건 |
|---|---|---|
| 네 묶음 일괄 설치 | `REJECT` | `SRC-008`이 일괄 설치를 기각함. 전역 설정 변경이 guard와 충돌 |
| 개별 묶음(gstack `/review` 등) 도입 | `DEFER` → `SRC-008` 절차 | 사용자가 특정 도구 1개의 읽기 전용 검토를 요청할 때. 설치는 설정 변경이라 사용자 결정 |
| guard 오탐·놓침 재생 측정(오프라인, 명령 미실행) | `DEFER` | 입력 자료 범위와 비공개 보관 위치가 정해질 때. 결과는 제안만 |
| superpowers TDD·계획 단계 | `REFERENCE_ONLY` | 현재 운영 규칙 v3와 Codex 검토가 같은 역할 |
| awesome-copilot | `REFERENCE_ONLY` | 주로 GitHub Copilot용 설정이며 MoneyLab 개발 흐름(Claude Code 구현 + Codex 검토)에는 Copilot이 없음. 내용물은 제3자 작성 |

## 7. 이 메모가 하지 않는 것

- 운영 규칙 v3, guard, `.claude/settings.json`, 사용자 전역 Claude Code 설정, CI, 사전등록, 코드를 바꾸지 않는다.
- 어떤 저장소도 clone·설치·실행하지 않았다.
- 별 수나 저장소가 스스로 보고한 수치를 도입 근거로 쓰지 않는다.
