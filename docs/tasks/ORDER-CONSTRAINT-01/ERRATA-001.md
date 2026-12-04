# ERRATA-001: ORDER-CONSTRAINT-01 — L4·L7 도달 가능 경로, dust_from_rounding 도달 불가 명시, IA 상한, ERRATA_FREEZE(Ce), Ce 이후 승인 식별값·커밋·감사 범위

STATUS: ACCEPTED
ERRATA_SCHEMA: moneylab.errata/1
TASK_ID: ORDER-CONSTRAINT-01
ERRATA_ID: ERRATA-001
APPLIES_TO: docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md (C1 5030d787577993b06556bfd1797840bc142b9149, parent 92824d8908fde9962af7c48a588e48a6388ac90e, sha256 c33854f9c096fd579031c99eeded8d40b2569b000a6144e18768f62dac99b1a9, blob 0656e29d2ad01428dea4e1037415ea5ac4461405, 46444 bytes)
PUBLICATION_RULE: STATUS가 PROPOSED인 파일은 계약이 아니며 Ce에 쓰지 않는다. 사용자가 이 검토본을 수락하고 ERRATA_PUBLISH를 따로 승인하면, 발행본은 이 파일에서 `STATUS: PROPOSED` 줄 하나만 `STATUS: ACCEPTED`로 바꿔 만든다. 그 발행본의 SHA-256·바이트를 ERRATA_FREEZE 승인문의 ERRATA_SHA256·ERRATA_BYTES로 쓴다.

이 파일은 발행(Ce) 후 수정하지 않는다. Work Order와 충돌하면 이 ERRATA가 앞선다. 바꾸지 않은 조항은 그대로 유효하다. 이 ERRATA는 Work Order 파일, 공용 엔진, 고정 연구, 사전등록, D1–D4·D6–D8의 계산 규칙, ALLOWED_FILES, PROTECTED_FILES 분류(E5의 복사 예외 추가만 제외)를 바꾸지 않는다.

## 사건 기록(보존)
- WORKSPACE_SETUP은 C1 5030d787577993b06556bfd1797840bc142b9149(parent = CANONICAL_BASE_SHA)로 끝났다. 이 기록은 바꾸지 않는다.
- IMPLEMENTATION 1회차(IMPLEMENTATION_ROUND 1)는 구현 파일을 쓰기 전에 계약 모순으로 STOP했다. 고정 qty_step과 0 초기 수량에서는 B 루프의 계좌 수량이 항상 qty_step의 배수이므로, TEST_GATES L4의 "내림 매도 → FLAT_WITH_DUST"에 도달할 수 없다.
- 그 회차의 소비는 IA 1, LC 0이다. 구현 파일 0, TASK_TEMP_ROOT 아래 폴더 0, 인터프리터 실행 0. 이 기록과 그 회차의 결과(IMPLEMENTATION_PASS = NO)는 소급해 바꾸지 않는다.

## E1 L4 대체 (TEST_GATES L4 전체를 대체)
L4 최소 주문 거부 dust의 연속 전이. 아래 가격 계열은 상태 전이를 손으로 계산하려고 의도적으로 만든 합성 시험 입력이다. 실제 BTC 가격 경로나 시장 관측이 아니며, 결과는 SYNTHETIC / NOT_EVIDENCE다.
- 설정: `CostModel.scenario(0, 0, 0)`, scenario E0, fill_substitution "none", rule M20, confirm_delay 기본값(120초), 초기 현금 14000. 규칙은 min_order_krw 5000(DOC_PUBLIC), qty_step 0.002(SYNTHETIC_TEST), price_tick 1000(DOC_PUBLIC). first_day = day20, last_day = day24. dayN은 2020-01-01 00:00 UTC + N일이다.
- 일봉 종가(open = high = low = close): day0–day19 = 100, day20 = 101, day21 = 100, day22 = 100, day23 = 101, day24 = 100. M20(C_D > C_{D-20})은 D20 = 1, D21 = 0, D22 = 0, D23 = 1, D24 = 0이다.
- 시간봉(하루 24개, open = high = low = close): day0–day21 = 4000000, day22–day23 = 2400000, day24–day26 = 3000000. day27 이후는 없다.
- 시각 규칙: 신호일 D의 결정은 D+1 00:02 UTC이고, 체결 bar는 D+1의 [00:00, 01:00)이며 그 종가로 체결한다. 체결 시각과 평가 시각은 모두 D+1 01:00 UTC다. 체결은 평가 행보다 먼저 기록한다.
- 기대 경로(각 단계 뒤 `Ledger.verify` 통과):

| 단계 | 신호일 → 체결·평가 시각 | 가격 P | 처리 | 현금 | q | dust | dust 평가액 | 평가액 | 상태 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | D20 → 2020-01-22T01:00Z | 4000000 | 매수: raw 0.0035, Q 0.002, S 8000, N 8000 ≥ 5000 | 6000 | 0.002 | 0 | 0 | 14000 | LONG |
| 2 | D21 → 2020-01-23T01:00Z | 2400000 | 매도 시도: Q_s 0.002, N 4800 < 5000 → refused(sell, below_min_order), 거래 행 없음, dust_from_min_order_refusal 0.002 | 6000 | 0.002 | 0.002 | 4800 | 10800 | FLAT_WITH_DUST |
| 3 | D22 → 2020-01-24T01:00Z | 2400000 | 신호 0: 주문·refused·unfilled 없음 | 6000 | 0.002 | 0.002 | 4800 | 10800 | FLAT_WITH_DUST |
| 4 | D23 → 2020-01-25T01:00Z | 3000000 | 매수: raw 0.002, Q 0.002, S 6000, N 6000 ≥ 5000, dust_carried_into_position 0.002 | 0 | 0.004 | 0 | 0 | 12000 | LONG |
| 5 | D24 → 2020-01-26T01:00Z | 3000000 | 매도: Q_s 0.004, N 12000, 남는 수량 0 | 12000 | 0 | 0 | 0 | 12000 | FLAT |
| 6 | 마지막 단계 day25 → 2020-01-27T01:00Z | 3000000 | 주문 없음 | 12000 | 0 | 0 | 0 | 12000 | FLAT |

- DailyRow.position은 원장 규칙대로 q > 0이면 1이다(단계 2·3에서 1).
- trades는 3행(buy, buy, sell), refused는 1행, 결과 라벨에 ROUND_TRIPS_NOT_PAIRED_DUST가 있고 MODEL_VALUE_NOT_REALIZABLE은 없다.
- 시험은 각 단계의 현금, q, dust 수량, dust 평가액, 신호, 전략 상태, refused, trades, dust 사건, 평가액을 위 손계산 Decimal 리터럴과 정확히 비교한다.

## E2 dust_from_rounding의 도달 범위와 L7 (D5 187행, TEST_GATES U4·L7을 명확화)
- 고정 qty_step과 0 초기 수량의 정상 B 루프(`simulate_constrained`)에서는 매수 수량과 dust가 모두 qty_step의 배수다. 그래서 매도 뒤 남는 수량 > 0(dust_from_rounding)과 LONG 상태 가상 청산 뒤의 남는 수량에 도달할 수 없다. 그 분기는 방어 코드로만 남길 수 있다.
- U4는 qty_step의 배수가 아닌 q를 매도 계획 함수에 직접 넣어 Q_s, 남는 수량, N(수수료 제외) 기준 판단을 손계산과 대조한다. 예: q = 0.0035, s = 0.002, P = 4000000, 비용 0이면 Q_s = 0.002, 남는 수량 0.0015, N = 8000.
- 루프 시험은 dust_from_rounding을 기대하거나 도달한 것처럼 보고하지 않는다. 가짜 초기 잔고, 실행 중 규칙 변경, 원장 직접 조작으로 그 분기를 만들지 않는다. IMPLEMENTATION 보고에는 "dust_from_rounding: 계획 함수 단위에서만 확인, 정상 B 루프 도달 불가"라고 적는다.
- L7 대체(가상 청산 거부로 남은 dust_at_end). 아래 가격 계열도 의도적으로 만든 합성 시험 입력이다.
  - 설정은 E1과 같다. 단 last_day = day20, 일봉은 day0–day20(종가는 E1과 같음), 시간봉은 day0–day21 = 4000000, day22 = 2400000이다.
  - D20 매수(2020-01-22T01:00Z, P 4000000)는 E1 단계 1과 같다. 현금 6000, q 0.002, LONG.
  - 마지막 단계(day21 → 체결 bar 2020-01-23 [00:00, 01:00), 평가 2020-01-23T01:00Z, P 2400000): 가상 매도 Q_s 0.002, N 4800 < 5000 → refused(sell, below_min_order, 가상 청산), 거래 행 없음.
  - 결과: 현금 6000, q 0.002, dust_at_end 0.002, dust 평가액 4800, 평가액 10800, MODEL_VALUE_NOT_REALIZABLE 표시, trades 1행, refused 1행. `Ledger.verify` 통과.

## E3 예산과 회차 (CHECK_BUDGET 292·294행, APPROVAL_FORMATS 306행, ALLOWED_ACTIONS 75행을 대체·보완)
- IA task 전체 상한은 3에서 4로 바뀐다. 이미 소비한 IA 1은 유지하며 초기화하거나 되돌리지 않는다.
- LC 상한은 5 그대로이고, 이 ERRATA 작성 시점의 사용량은 0이다.
- IMPLEMENTATION_ROUND의 허용값은 2, 3, 4이고, 이미 소비한 IA 수 + 1과 같아야 한다. 다음 회차는 2다. 회차 1은 다시 쓰지 않는다.
- FIX_TARGETS 표현:
  - 회차 2: `FIX_TARGETS: CREATE_ALL_ALLOWED_FILES`. 시작 조건은 ALLOWED_FILES 4개가 모두 없고 status 출력이 없는 것이다. 허용 동작은 4개 신규 생성 1차례와 LC 실행 1회다.
  - 회차 3–4: `FIX_TARGETS: <수정할 ALLOWED_FILES 경로들>`. 시작 조건은 status가 ALLOWED_FILES 4개의 `??` 줄뿐인 것이다. 지정 파일만 수정한다. 파일 생성·삭제와 다른 파일 수정은 하지 않는다.
  - 형식이 회차와 맞지 않으면 승인은 INVALID다.
- run 폴더 이름은 `run-<회차>`다(회차 2는 run-2). 이미 있으면 STOP한다.
- 소비 예(294행 대체): 회차 2가 통과하면 IA 2/4·LC 1/5, PRECOMMIT_AUDIT 통과로 LC 2/5, CLEAN_COMMIT_E2E 통과로 LC 3/5다. 남는 것은 IA 2·LC 2다. 회차 2–4를 모두 쓰면 IA 4/4·LC 3/5가 되고, PRECOMMIT_AUDIT와 CLEAN_COMMIT_E2E에 LC가 하나씩 남는다.
- 커밋 예산(297행 보완): C1 1회(사용됨), Ce 1회, Ci 1회. Ci 1회 제한과 "커밋 뒤 실패는 STOP하고, 수정·추가 커밋은 먼저 별도 ACCEPTED ERRATA로 범위와 예산을 정한다"는 결정은 그대로다.
- ERRATA_PUBLISH와 ERRATA_FREEZE는 IA·LC를 소비하지 않는다.

## E4 Ce 이후 커밋 구조, 기대 HEAD, 감사 범위
- GATE_SEQUENCE(36행 보완): IMPLEMENTATION 1회차 STOP 뒤에 ERRATA_FREEZE를 넣는다. 이후 순서는 IMPLEMENTATION(회차 2부터) → PRECOMMIT_AUDIT → COMMIT → CLEAN_COMMIT_E2E → PUSH → PR_CI → MERGE → POST_MERGE_AUDIT → COMPLETE이다.
- COMMITS(134–138행 보완):
  - Ce: parent = C1. 파일 = {A docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md}. 제목 `docs(task): add ORDER-CONSTRAINT-01 ERRATA-001`. 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
  - Ci: parent = Ce(C1 대신).
  - "다른 커밋은 만들지 않는다"는 C1, Ce, Ci 밖의 커밋을 뜻한다.
- 승인 식별값과 기대 HEAD를 구분한다:
  - `WO@`는 Work Order 식별값이며 항상 C1 5030d787577993b06556bfd1797840bc142b9149다.
  - `ERRATA@`는 ERRATA-001을 고정한 Ce SHA다.
  - 기대 HEAD는 gate 상태값이다. IMPLEMENTATION·PRECOMMIT_AUDIT·COMMIT 시작 시 HEAD = Ce, COMMIT 끝·CLEAN_COMMIT_E2E·PUSH·PR_CI·MERGE에서 HEAD(또는 PR head) = Ci다.
- Work Order 불변:
  - `git diff --name-status C1 Ce`는 정확히 `A docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md` 한 줄이다.
  - Ce와 그 후손에서 WORK_ORDER.md blob은 0656e29d2ad01428dea4e1037415ea5ac4461405로 유지된다.
- 계약 식별값 대조(Ce 이후 모든 gate의 진입, CLEAN_COMMIT_E2E, PR_CI, MERGE 사전 검증, POST_MERGE_AUDIT):
  - WORK_ORDER.md: blob 0656e29d2ad01428dea4e1037415ea5ac4461405, sha256 c33854f9c096fd579031c99eeded8d40b2569b000a6144e18768f62dac99b1a9, 46444 bytes
  - ERRATA-001.md: Ce의 blob, ERRATA_FREEZE에서 보고한 sha256·bytes
  - 각 파일의 HEAD blob과 작업 파일 sha256이 승인문의 CONTRACT_HASHES와 같아야 한다.
- LC4(252행 대체 문구): HEAD = Ce. `git -C T status --porcelain=v1 --untracked-files=all`이 ALLOWED_FILES 4개의 `??` 줄뿐이고, `git -C T diff --stat HEAD` 출력이 없다(tracked 변경 0이므로 계약 두 파일과 보호 파일의 diff도 0). 나머지 LC4 검사(G-CR, G-TRAIL)는 그대로다.
- PRECOMMIT_AUDIT와 COMMIT의 비교 기준은 Ce다. COMMIT의 STAGED_CHECKS 파일 집합은 ALLOWED_FILES 4개 A다.
- CLEAN_COMMIT_E2E(270행 대체):
  - 부모 사슬: HEAD = Ci, Ci의 parent = Ce, Ce의 parent = C1, C1의 parent = CANONICAL_BASE_SHA. status 출력 없음.
  - `git show --name-status --format= HEAD`와 `git diff --name-status Ce HEAD`가 각각 ALLOWED_FILES 4개의 A 줄뿐이다.
  - `git diff --name-status CANONICAL_BASE_SHA HEAD`는 여섯 줄뿐이다: ALLOWED_FILES 4개, `A docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md`, `A docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md`.
  - `git diff --check CANONICAL_BASE_SHA HEAD` 출력 없음. 계약 두 파일의 blob이 위 식별값과 같다.
  - 그 뒤 새 `run-<회차>` 폴더로 LC-X, LC0·LC1·LC2·LC3을 각 1회 실행한다.
- FILE_SCOPE_BY_GATE와 감사 범위(125–130행 보완):
  - ERRATA_FREEZE: 사용자 복사로 생기는 파일은 ERRATA-001.md 하나, Ce 파일 집합 = {A docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md}.
  - 구현 커밋 = ALLOWED_FILES 4개.
  - PR 전체 파일 집합 = ALLOWED_FILES 4개 + WORK_ORDER.md + ERRATA-001.md, 정확히 6개다. PR 커밋 = C1, Ce, Ci.
  - MERGE 사전 검증 3과 POST_MERGE_AUDIT도 이 6개 파일 집합과 3개 커밋을 쓴다.
- REQUIRED_EVIDENCE(316행 보완): Ce SHA·parent·tree·파일 집합과 ERRATA-001.md의 blob ID·크기·sha256은 GIT_VERIFIABLE이다.
- STOP_CONDITIONS(336–345행 보완):
  - 승인문의 `WO@`가 C1과 다르거나, Ce 이후 승인에 `ERRATA@`·`CONTRACT_HASHES`가 없거나 실제 값과 다르면 STOP한다.
  - 기대 HEAD가 다르거나, C1..Ce diff가 ERRATA 한 줄이 아니면 STOP한다.

## E5 ERRATA_FREEZE gate (WORKSPACE_SETUP 예외와 같은 방식)
- PROTECTED 예외(116행 보완): docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md에 대해 사용자의 수동 복사 1회와 ERRATA_FREEZE의 Ce 커밋만 허용한다. Claude는 이 경로에 쓰거나 복사하거나 쓰기 시험을 하지 않는다. WORK_ORDER.md는 이 예외에 포함되지 않는다.
- 절차와 승인 단계. 단계마다 별도 승인이며, 하나가 다른 것을 대신하지 않는다:
  1. 외부 후보 수락(채팅): 사용자가 이 검토본(STATUS: PROPOSED)의 SHA-256을 지정해 수락한다. 파일 변경은 없다.
  2. ERRATA_PUBLISH(저장소 밖): 승인문 `ERRATA_PUBLISH: ORDER-CONSTRAINT-01 ERRATA-001`, `REVIEW_SHA256: <수락한 검토본 64hex>`, `REVIEW_BYTES: <정수>`. Claude는 검토본 해시를 대조하고, 같은 승인 폴더에 대상 발행 파일이 없음을 확인한 뒤, 덮어쓰기 없이 PUBLICATION_RULE대로 STATUS 줄 하나만 바꾼 발행본을 만든다. 그 뒤 원문 대비 diff, 전체 읽기, 개인정보·끝 공백·끝 개행 검사, sha256·bytes·LF·CR을 보고한다.
  3. 사용자 수동 복사(Claude 밖): 사용자가 발행본을 덮어쓰기 없이 원바이트로 `C:/MoneyLab-order-constraint-01/docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md`에 복사하고, 측정한 바이트 수와 SHA-256을 진술한다.
  4. ERRATA_FREEZE(Ce): 승인문 `GATE_AUTHORIZATION: ORDER-CONSTRAINT-01 ERRATA_FREEZE WO@5030d787577993b06556bfd1797840bc142b9149`, `ERRATA_SOURCE: <저장소 밖 발행본 위치, 승인문에서만 전달>`, `ERRATA_SHA256: <64hex>`, `ERRATA_BYTES: <정수>`, `ERRATA_COPY_DONE: YES`와 사용자 진술(복사 방식, 측정값).
  5. 구현 재개: E6의 IMPLEMENTATION 승인.
- ERRATA_FREEZE 진입(RESUME_ENTRY_E):
  - HEAD = C1. staged 0.
  - status가 정확히 `?? docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md` 한 줄이다.
  - 계약 폴더에는 WORK_ORDER.md와 ERRATA-001.md만 있다.
  - WORK_ORDER.md 작업 파일의 sha256이 c33854f9c096fd579031c99eeded8d40b2569b000a6144e18768f62dac99b1a9다.
- E_CHECKS(stage 전):
  - ERRATA_SOURCE와 대상의 sha256·wc -c가 서로 같고 승인값과 같으며, cmp 출력이 없다.
  - 대상 파일에 GREP_COMMANDS의 G-HOMEWIN, G-EMAIL, G-HOMEUNIX를 각각 따로 실행해 모두 출력이 없다. G-CR 결과는 `0`, G-TRAIL 출력은 없다. 끝 개행 검사가 통과한다.
  - 대상의 STATUS 줄이 정확히 `STATUS: ACCEPTED`다.
- 순서: `git add -- docs/tasks/ORDER-CONSTRAINT-01/ERRATA-001.md` → STAGED_CHECKS(파일 집합 A 1줄, `git diff --cached --check` 출력 없음, `git rev-parse :<경로>` = `git hash-object --path=<경로> <경로>`, G-CACHED-CR 출력 없음) → Ce 커밋 1회 → Ce SHA·parent·tree·파일 집합·blob·정본 동일성·status 보고.
- 네트워크, 인터프리터, 시험은 쓰지 않는다. 실패하면 STOP하고 재시도하지 않는다.

## E6 Ce 이후 승인 형식 (APPROVAL_FORMATS 306–310행 보완)
- 공통: Ce 이후의 모든 Gate Authorization은 `GATE_AUTHORIZATION: ORDER-CONSTRAINT-01 <GATE> WO@5030d787577993b06556bfd1797840bc142b9149 ERRATA@<Ce SHA>`와 다음 줄을 쓴다:
  `CONTRACT_HASHES: WORK_ORDER.md=c33854f9c096fd579031c99eeded8d40b2569b000a6144e18768f62dac99b1a9 ERRATA-001.md=<Ce의 ERRATA sha256>`
- IMPLEMENTATION: 공통 줄에 더해 `IMPLEMENTATION_ROUND: <2|3|4>`, `TASK_TEMP_ROOT: <저장소 밖 경로>`, 회차 2는 `FIX_TARGETS: CREATE_ALL_ALLOWED_FILES`, 회차 3–4는 `FIX_TARGETS: <수정할 ALLOWED_FILES 경로들>`, 필요하면 `CWD_EXCEPTION: <명령 이름> <디렉터리>`.
- PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E: 공통 줄과 `TASK_TEMP_ROOT: <저장소 밖 경로>`, 필요하면 `CWD_EXCEPTION`.
- COMMIT, PUSH, POST_MERGE_AUDIT, COMPLETE: 공통 줄.
- PR_CI, MERGE: 공통 줄에 더해 Work Order 309·310행의 값(PR_CI의 HEAD_SHA·PR 본문, MERGE의 PR 번호·HEAD_SHA·DRAFT_RELEASED_BY_USER).
- 필수 값이 빠졌거나 `WO@`가 C1이 아니면 승인은 INVALID이며 gate를 시작하지 않는다. Gate Authorization은 settings·guard 승인 창을 대신하지 않는다.
