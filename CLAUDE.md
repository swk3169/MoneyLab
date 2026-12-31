# CLAUDE.md

AI 코딩 에이전트를 위한 MoneyLab 작업 지침.

## 프로젝트

예측시장/투자 전략 연구용 Python 프로젝트. 최종 목표는 수익성이 검증된 자동매매이고, 현재는 연구 단계다: 읽기 전용 데이터 수집·Recorder/Replay, 오프라인 백테스트·연구 파이프라인, 동결된 사전등록에 따른 forward 모의 운용 기록(주문 없음, 가상 체결. LT-FWD-01 진행 중, LT-FWD-02 시범 운영 중이며 study 시작 전). 실데이터 판정을 마친 연구(v0.4, VT-M60)는 통과하지 못했다. 실거래 adapter는 설계 문서(`docs/live_execution_design.md`)만 있다.
자세한 내용은 README.md를 참고한다.

## 환경

- Windows, Python 3.14 (`C:\MoneyLab\.venv`). 실행할 때는 항상 `.\.venv\Scripts\python.exe`를 쓴다.
- 패키지는 `pip install -e . --no-deps`로 설치되어 있다 (src layout).
- 테스트는 `.\.venv\Scripts\python.exe -m pytest`로 돌린다. 오프라인으로 실행되며 모두 통과해야 한다.
- 실행: `python -m moneylab scan [--source fixture]`, `diagnose`, `book`, `simulate --strategy mm|mispricing [--recording <dir>]`, `record [--source fixture]`, `record --provider upbit [--source fixture] [--duration N]`, `record-verify <dir>`, `replay-check <upbit dir>`, `clock-monitor`, `research-build <upbit dir> [--dry-run]`, `research-stats <run>`, `research-final <run>`, `candles-pull --interval day|hour (--last N | --start --end) [--dry-run] [--source fixture]`, `candles-verify <pull dir>`
- 의존성을 추가하면 `pyproject.toml`(범위)과 `requirements*.txt`(고정 버전)를 함께 갱신하고, Python 3.14 호환성을 확인한다.

## 절대 규칙

1. 사용자가 명시적으로 승인하기 전에는 **실제 주문, 지갑 연결, 개인키·seed phrase 사용, 자동매매, 실거래 자금 사용을 구현하지 않는다.**
2. 비밀정보는 코드, 로그, fixture, 커밋에 넣지 않는다. 비밀값은 환경변수로만 받고, 출력은 `core/redaction.py`를 거친다.
3. `.env`는 커밋하지 않는다. `.env.example`만 커밋한다.
4. VPN, 프록시, 지역 제한 우회 기능은 구현하지 않는다. HTTP 451, 403의 원인을 단정하지 않는다. 사실과 가설을 구분해서 보고한다.
5. API 응답 구조를 추측하지 않는다. 실제 응답(`data/raw/`)을 확인한 뒤 파서를 바꾼다. 확인하지 못한 필드는 주석에 미검증이라고 표시한다.
6. 모든 네트워크 호출은 `core/http.HttpClient`를 통해 한다 (timeout, 재시도, 진단 포함).
7. git commit과 push는 main이 아닌 `agent/<작업명>` branch에서만 한다. main은 PR로만 바꾸며, PR merge는 아래 "운영 규칙 v3"의 merge 게이트로만 한다. 에이전트는 `gh pr merge`나 merge API를 직접 쓰지 않는다.

## 아키텍처 규칙

- `scanner/`, `strategy/`, `risk/`, `backtest/`, `paper/`, `analytics/`, `pnl/`, `sizing/`은 `providers.polymarket`를 import하지 않는다 (`tests/test_architecture_and_cli.py`가 검사). `domain`과 `providers.base`(`MarketDataProvider`, `OrderBookProvider`)에만 의존한다.
- Recorder는 HTTP 451/401/403을 재시도하지 않고 즉시 중단한다. 기록 파일은 `storage/atomic.py`로만 쓴다.
- Provider는 실패할 때 `ProviderError`만 던진다. Scanner는 이를 `ScanResult.error`로 반환하고 프로그램을 종료시키지 않는다.
- 수익성 지표는 `analytics/metrics.py`의 순수 함수로 계산한다. 백테스트, 페이퍼, 라이브가 같은 함수를 쓴다.
- 비용(수수료, spread, slippage)을 뺀 순수익(net) 기준으로 평가한다. 총수익(gross) 엣지만으로 전략을 채택하지 않는다.
- maker rebate와 liquidity reward는 `estimated_*`와 `realized_*`로 분리한다. 추정치는 실현 PnL과 채택 판단에 넣지 않는다.
- 원본 데이터는 `data/raw/<provider>/`, 가공 데이터는 `data/processed/`에 둔다. 둘 다 git에서 제외한다.
- `research/`는 provider를 import하지 않는다. 사전등록(`docs/research_v04_preregistration.md`, `configs/research_v04.toml`)을 바꾸면 새 study다. test split은 `research-final`로만, run당 한 번 연다.

## v0.6 캔들 수집 (`candles-pull`, `candles-verify`)

- 모드는 세 가지다. `--dry-run`은 요청 계획(엔드포인트, 범위 UTC·KST, page_count, 최대 요청 수, 저장 위치)만 출력하고 요청·파일 쓰기가 없다. `--source fixture`는 합성 `tests/fixtures/upbit_candles_synthetic.json`으로 네트워크 없이 돌고 `data/raw/upbit/candles_v06-fixture/`에 `provenance = fixture`로 쓴다. 기본(live)은 Upbit 공개 REST(`/v1/candles/days`, `/v1/candles/minutes/60`)를 호출하고 `data/raw/upbit/candles_v06/`에 `provenance = real`로 쓴다.
- **live 실행은 매번 사용자의 명시적 승인을 받는다.** guard와 `settings.json`에는 아직 `candles-pull` 승인 규칙이 없어서 확인 창이 뜨지 않는다. 승인 전에 먼저 같은 인자로 `--dry-run`을 실행해 보여준다. 승인 범위(구간 수, 요청 수)를 넘지 않도록 `--max-pages`를 지정한다. 예외: 동결된(게이트로 merge된) 사전등록이 정한 판정 구간을 그 판정을 위해 받는 경우는 "운영 규칙 v3"의 판정 실행 절차를 따르며, 이때도 같은 인자의 `--dry-run`을 먼저 실행하고 `--max-pages`를 사전등록 구간에 맞춘다. 그 밖의 live 수집은 예외가 아니다.
- `--last N`은 진행 중인 구간을 포함한 최근 N개 구간이다. 진행 중 캔들은 확정 규칙(구간 끝 + 120 s ≤ 로컬 수신 시각과 서버 `Date` 중 이른 쪽)에 따라 제외된다. UTC 00:00~00:05(KST 09:00~09:05)와 매 정시 직후 3분에는 실행하지 않는다.
- 수집마다 새 디렉터리(`<interval>_<market>_<UTC stamp>/`)를 만들고 기존 파일은 덮어쓰지 않는다. `pages/NNNN.json`은 gzip을 푼 응답 본문이고 SHA-256은 이 바이트에 대해 계산한다.
- live 수집 뒤에는 `candles-verify <pull dir>`로 해시·파일 목록·Replay 일치를 확인한다. 이 명령은 오프라인이고 파일을 쓰지 않는다. 수집 원본은 고치거나 지우지 않는다.
- 캔들 수집은 데이터 검증이다. 사전등록(`docs/research_v06_preregistration_draft.md`)을 고정하기 전에는 가격·수익률을 분석하지 않는다.
- 상시 승인(2026-12-21 사용자 결정): Upbit 공개 시세(캔들, 호가)만 읽고 API 키·주문·계좌 접근이 없는 기록기 실행은 미리 승인된 것으로 본다. 위의 "live 실행은 매번 승인"과 운영 규칙 v2의 "Upbit 실데이터 수집(live)" 확인을 이 승인이 채운다. 같은 기록기·같은 수집 계획(`--dry-run`과 실행마다 자동으로 바뀌는 날짜·시각을 뺀 실제 인자와 기본값)으로 처음 실행하기 전에 한 번 `--dry-run`을 실행해 보여 주고, 수집 계획이 바뀌면 다시 보여 주며, 캔들 수집은 `--max-pages`를 지정한다. 확정 규칙과 위 실행 금지 시각은 그대로 지킨다.

## 작업 방식

- 기능을 구현하면 직접 실행하고 테스트한다. 실패하면 원인을 분석하고 고친 뒤 다시 테스트한다.
- 새 동작에는 오프라인 테스트를 추가한다 (`tests/conftest.py`의 `FakeSession`, `make_response` 활용).
- fixture의 출처(실제 캡처인지 합성인지)를 `tests/fixtures/README.md`에 기록한다.

## 운영 규칙 v3

새 작업은 Work Order, ERRATA, Gate Authorization 없이 이 절을 따른다. 아래 "Work Order" 절과 `docs/tasks/README.md`의 계약 v1.1–v1.4는 이전 작업의 기록이며 새 작업에 적용하지 않는다. 절대 규칙 1–6, 아키텍처 규칙, v0.6 캔들 수집 규칙은 그대로다. 절차와 guard 규칙의 세부는 `docs/agent_workflow.md` §3a가 정한다.

- 역할: 실행 세션(클라우드 Claude, PC Claude Code)은 작업 지시 범위 안에서 구현, 시험, commit, push, PR 생성·수정·댓글, 그리고 merge 게이트를 통한 merge를 별도 승인 없이 한다. Codex는 독립 리뷰어이고 merge하지 않는다.
- 작업 지시: 목표, 범위(바꿀 파일), 완료 기준, 실행 주체를 적는다. 범위 밖 변경이 필요하면 멈추고 보고한다.
- branch: `agent/<작업명>` branch에서 일한다. main에는 직접 push하지 않는다. force push, amend, `git add .`·`git add -A`, `--no-verify`는 쓰지 않는다.
- PR: 본문에 변경 이유, 시험 결과(실행한 명령과 결과), 남은 위험을 적는다. merge 방식은 merge commit(`--merge`)만 쓴다.
- 리뷰: PR head마다 새 read-only Codex 리뷰를 받고, 원문 출력을 파일로 보존하며, PR에 `CODEX-REVIEW v1 head=<SHA> sha256=<파일 SHA-256> verdict=<판정>` 댓글을 단다. 출력에는 `Reviewed head: <SHA>` 줄이 하나 있고, 판정은 출력의 마지막 줄이며 게이트는 꾸밈 없는 `APPROVE`만 받는다. `APPROVE`가 아니면 고치고 CI와 리뷰를 다시 돈다.
- merge 게이트: merge는 `python -I -m moneylab.ops.agent_merge --pr <N> --head <SHA> --codex-output <파일>`로만 한다. 게이트는 G1(GitHub의 main과 같은 깨끗한 checkout, git 대체 ref 없음, origin이 GitHub 저장소, 게이트 코드가 그 checkout의 것), G2(PR OPEN·main 대상·draft 아님·mergeable·head 일치), G3(그 head에 대해 main을 대상으로 한 이 PR의 `ci-tests` run에서 필수 job `pytest`와 그 freeze check 단계 성공), G4(그 head의 최신 Codex 리뷰 댓글이 `APPROVE`이고 보존한 원문 해시와 일치, 원문의 `Reviewed head`가 그 head이고 마지막 줄도 `APPROVE`), G5(merge 결과가 raw/locked/`.env*` 경로·링크·바이너리·컴파일 파일(`policy.unreviewable`의 이름 목록으로 판정)·main에 이미 있는 사전등록을 바꾸지 않음; 새 사전등록 추가는 허용; 규칙·guard·CI·ops 파일은 같은 검사로 merge하고 기록의 `rule_files`에 남김)를 모두 확인하고, merge 직전 main이 로컬과 GitHub 모두 그대로인지 다시 확인한 뒤 merge하고, PR에 `AGENT-MERGE v1` 댓글과 `C:/MoneyLab-state/ops_log.jsonl` 한 줄을 남긴다. `gh pr merge`와 merge API의 직접 사용(`gh api`나 HTTP 클라이언트)은 guard가 막는다.
- 동결: 새 사전등록을 추가한 PR을 게이트로 merge하는 것이 동결이다. 그 뒤 그 파일의 변경은 guard(`prereg-protected`)와 CI 필수 job의 freeze check가 막는다. guard가 deny하는 이름은 `docs/research_*_preregistration.md`·`configs/research_*.toml`·`configs/bt4_*.toml`이고, 그보다 넓은 이름(초안 등 접미사 변형)은 게이트 G5와 CI freeze check가 막는다. 바꾸려면 새 study로 새 파일을 만든다.
- 판정 실행: 동결된 사전등록이 정한 구간만 받는다(같은 인자로 `--dry-run` 먼저, `--max-pages` 지정). 판정은 `C:/MoneyLab-state/<study>/`의 run-once 표식 아래 한 번만 실행하고, 산출물을 봉인한 뒤 읽어 보고하며, PR에 `JUDGMENT-RUN v1` 댓글을 단다. 실패한 판정은 재시도하지 않고 사용자에게 넘긴다. run-once 표식은 지우지 않는다.
- 규칙 파일 PR: 규칙·guard·CI·ops 파일(`.claude/`, `.github/`, `CLAUDE.md`, `AGENTS.md`, `docs/agent_workflow.md`, `docs/tasks/`, `src/moneylab/ops/` 등, 목록은 `src/moneylab/ops/policy.py`)을 바꾸는 PR도 사용자 결정(2026-12-21)에 따라 같은 게이트로 merge한다(Windows CI 통과, 그 head에 대한 새 독립 Codex `APPROVE`, G1–G5). 활성 guard 파일을 세션 루트 worktree에 복사하는 일은 사용자가 한다.
- 사용자만 하는 일: 데이터 삭제, test split 열기(`research-final` 밖), 판정 재실행, 동결된 사전등록 변경, 페이퍼·실거래 전환, worktree·원격 branch 삭제, 저장소 공개 설정 변경.
- 금지(어떤 승인으로도 하지 않음): 실제 주문, 지갑 연결, API 키·개인키·seed phrase 사용, 자동매매, 실거래 자금 사용, VPN·프록시·지역 제한 우회.
- 맞바꾼 것: 사전등록 보장은 사용자의 merge 대신 Codex 리뷰의 독립성과 기록(PR 댓글, ops log, CI)에 기댄다. 게이트는 위조된 Codex 리뷰(출력 파일과 댓글을 함께 꾸민 경우)를 감지하지 못한다.
- 멈춤: 같은 실패가 2번 반복될 때, 범위 밖 변경이 필요할 때, 보호 장치(guard deny, 권한 창 거절, CI, 게이트 실패, branch 보호 규칙)가 막을 때(우회하지 않는다), 사용자만 하는 단계에 닿았을 때.
- 도구 장치: `.claude/` guard·hook·settings와 그 확인 창은 그대로다. 확인 창이 뜨면 사용자가 그 창에서 답한다. guard·hook·settings를 바꾸거나 우회하지 않는다.
- 증거: 보고 값마다 실행 주체와 확인 방법(실행한 명령, 조회 대상)을 적는다. 다른 세션의 보고는 다시 확인하기 전까지 그 세션의 주장으로 다룬다.

## Work Order (`docs/tasks/`, 계약 v1.2) — 이전 작업 기록

2026-12-19 전에 시작한 작업의 기록이다. 새 작업에는 위 "운영 규칙 v3"을 적용한다.

task별 계약은 이 파일에 넣지 않는다. 운영 방법과 템플릿은 `docs/tasks/README.md`, `docs/tasks/TEMPLATE.md`를 따른다.

- 찾는 법: task 계약은 `docs/tasks/<TASK_ID>/WORK_ORDER.md` 하나와 `docs/tasks/<TASK_ID>/ERRATA-<NNN>.md` 중 `STATUS: ACCEPTED`인 것이다. ACCEPTED ERRATA는 번호 순으로 적용하고 뒤 번호가 앞선다.
- 우선순위: (1) 안전·시스템·도구 제약 (2) 저장소 절대 규칙(이 파일, `.claude/` guard·hook·settings, `docs/agent_workflow.md`) (3) 고정·사전등록 계약 (4) Work Order + ACCEPTED ERRATA (5) 구현 판단. 충돌하면 상위 규칙을 따르고 멈춰서 보고한다. Work Order는 (1)–(3)을 바꾸지 못한다.
- Gate Authorization: 사용자가 대화에서 명시적으로 승인한 gate(`GATE_AUTHORIZATION: <TASK_ID> <GATE> WO@<commit>`) 하나만 수행하고, 그 gate의 보고 후 멈춘다. 이전 gate의 승인이나 Work Order 자체는 다음 gate의 승인이 아니다.
- 예외: v1.3 Work Order에서는 `BUNDLE_AUTHORIZATION` 하나로 docs/tasks/README.md §14가 정한 연속 gate 구간을 진행할 수 있다. PUSH·PR_CI·MERGE·후퇴는 개별 승인이다. BGA는 settings·guard 승인 창을 대신하지 않는다.
- 불변: Work Order와 ERRATA는 수정하지 않는다. 최초 생성은 WORKSPACE_SETUP의 C1 커밋(Work Order)과 ACCEPTED ERRATA 커밋에서만, 승인된 문구 그대로 하고 sha256을 보고한다. 계약 문제는 파일을 고치지 않고 `PROPOSED_ERRATA`로 채팅에 보고한다.
- 파일 범위: `ALLOWED_FILES`는 allowlist다. `ALLOWED_FILES ∩ PROTECTED_FILES = ∅`이 아니면 Work Order는 INVALID다. `docs/tasks/<TASK_ID>/**`는 항상 PROTECTED다. 목록 밖 tracked 변경이나 PROTECTED 변경이 생기면 멈춘다. 보호 해제는 새 Work Order나 ACCEPTED ERRATA로만 한다.
- 변경 승인 세 겹: Work Order가 정한 gate의 최대 범위, 사용자의 Gate Authorization, 도구 권한·guard 승인이 모두 있어야 변경한다. 셋 중 어느 것도 다른 것을 대신하지 않는다.
- 멈춤: base/HEAD/tree가 기대와 다를 때, 범위 밖·보호 파일 변경, guard deny나 권한 거절, 테스트 실패, 계약 모순, 예상 밖 untracked 파일, Work Order sha256 불일치.
- 보존: 다른 branch·worktree, untracked·ignored 파일, 기존 실행 출력·reference 산출물을 정리하거나 지우지 않는다.
- 우회 금지: guard·hook·settings를 바꾸거나 우회해서 승인을 피하지 않는다. `git add .`·`git add -A`, `--no-verify`, amend, force push를 쓰지 않는다. PR은 merge commit으로 합친다.
- 증거 등급: 보고 값마다 `GIT_VERIFIABLE`(SHA·tree·diff처럼 누구나 재현 가능), `CLAUDE_REPORTED`(Claude가 실행한 테스트·E2E·계산), `INDEPENDENT`(CI, GitHub 화면, 사용자·ChatGPT의 재확인)를 붙인다. Claude가 실행한 결과를 `INDEPENDENT`로 쓰지 않는다. gate 보고는 채팅으로만 한다.
