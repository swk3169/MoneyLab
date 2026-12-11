# ERRATA-002: DIAG-M20-DD-01 — 반복 실패 뒤 구현 재개, 기록 보존, Ce2 사슬

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-002
TASK_ID: DIAG-M20-DD-01
STATUS: ACCEPTED
TARGET_WORK_ORDER: docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md
TARGET_WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
TARGET_WO_BYTES: 86441
TARGET_WO_BLOB: ec5c55b7fc5c97283326163c9b1a7ce9c96d9891
PRIOR_ERRATA: docs/tasks/DIAG-M20-DD-01/ERRATA-001.md (STATUS ACCEPTED)
PRIOR_ERRATA_SHA256: cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0
PRIOR_ERRATA_BYTES: 27559
PRIOR_ERRATA_BLOB: 90cca41236652ae30ad69fa6fa4e0a610d7f9255
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE_TREE: a89b4ec2322e12cf9c8d7ec0939f83081eb5b21e
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-002.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
DRAFTED: 2026-12-11 (Claude, 발행 전 최종 검토본)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-002.PROPOSED-v3.md (SHA-256 d4fbf0333f1c7affaba041b5ab6e1608ed2ee719ef2fdf175569873140a9ceed, 34050 B, 보존)
PRIOR_DRAFTS_PRESERVED: ERRATA-002.PROPOSED-v2.md (SHA-256 21949ee262a56a8c46dee47eaff898372a7fe9da096651b23605d9c434c533bb, 33431 B), ERRATA-002.PROPOSED.md (SHA-256 08215e034da61f42a46bb9ed47c04dc0abe01cccb9a9fdc2f4100cb86d22b8a9, 23129 B)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종 검토본이다. 예산, 시간 한도, 실패 분류, 식별값 이름, 수행 주체는 사용자가 확정한 조건이다.
- 그러나 발행본 바이트의 수락과 각 gate의 실행 승인은 아직 없다. 수락 전에는 어떤 효력도 없고, 효력이 생긴 뒤에도 gate마다 별도 승인이 있어야 실행한다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce2>`, `<CE2_TREE>`, `<ERRATA2_SHA256>`, `<ERRATA2_BYTES>`, `<ERRATA2_BLOB>`, `<Ci>`, `<CI_TREE>`.

## 1. 지위, 효력, 우선순위

1.1 효력의 두 단계

| 단계 | 효력 시점 | 대상 조항 |
|---|---|---|
| A (기록·고정 절차) | 사용자가 발행본의 `ERRATA2_SHA256`과 `ERRATA2_BYTES`를 채팅에서 수락한 때. Ce2의 존재를 요구하지 않는다 | §3, §4 (기록), §7.2–§7.5 (배치, Ce2 gate, 수행 주체, Ce2 gate 승인 형식), §7.3·§8.1의 Ce2 커밋 1회 예산, §8.2 (시간) |
| B (구현·검증) | Ce2가 §7.3의 사후 조건을 모두 만족해 고정된 뒤 | §5, §6 (구현), §7.1 (Ci 사슬), §7.6 (D2·인자·ATTEMPT_RESERVED), §8.1·§8.3 (횟수 예산, Ce2 커밋 1회 제외), §9 (실패 처리·검토·진입·STOP) |

- 단계 A는 Ce2를 만드는 절차의 근거다. Ce2를 만드는 조건으로 Ce2의 존재를 요구하지 않는다.
- 단계 A의 §8.2 시간 규칙은 Ce2 gate의 첫 도구 호출부터 적용된다. 그래서 단계 A에 둔다.
- Ce2 커밋 1회 예산은 Ce2 gate가 쓰므로 단계 A에 둔다. 이것은 효력 시점의 구분이며, 실행 권한을 주는 조항이 아니다.
- 수락 전에는 WO와 ERRATA-001 그대로다. Ce2 고정 전에는 단계 B 조항을 근거로 코드를 쓰거나 시험을 실행하지 않는다.

1.2 우선순위

- 안전·시스템·도구 제약과 저장소 절대 규칙(`CLAUDE.md`, `.claude/` guard·hook·settings, `docs/agent_workflow.md`)이 이 ERRATA보다 앞선다.
- 효력이 생긴 범위에서 WO, ERRATA-001과 충돌하면 번호가 큰 이 ERRATA가 앞선다. 다루지 않은 조항은 WO와 ERRATA-001 그대로다.
- WO, ERRATA-001, C1, Ce는 바꾸지 않는다.

1.3 이 ERRATA가 필요한 이유

- WO §23.2: 같은 원인으로 2회 실패하면 IMPLEMENTATION을 종료하고, 계속하려면 새 ERRATA가 필요하다.
- 당시 Claude 채팅 보고(§3.1)에 따르면 IMPLEMENTATION 3회차에서 병렬 호출 위반이 다시 생겨 이 규칙에 도달했고, 라운드 3/3과 FIX 2/2가 소진됐다.

## 2. 작성 시점 식별값 (2026-12-11 재조사, Claude 조회)

| 항목 | 값 | 등급 |
|---|---|---|
| WT | `C:/MoneyLab-diag-m20-dd-01`, branch `codex/diag-m20-dd-01` | GIT_VERIFIABLE |
| HEAD | Ce `77d066349e38852adb01a218c02b13031ea356db`, 부모 C1, C1의 부모 DIAG_BASE | GIT_VERIFIABLE |
| Ce tree | `a89b4ec2322e12cf9c8d7ec0939f83081eb5b21e` | GIT_VERIFIABLE |
| index | 비어 있음 | GIT_VERIFIABLE |
| status | ` M` 3줄: `src/moneylab/analytics/metrics.py`, `src/moneylab/backtest/explore_1m.py`, `tests/test_explore_1m.py`. untracked 없음 | GIT_VERIFIABLE |
| `diff(DIAG_BASE, C1)` | `A docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md` | GIT_VERIFIABLE |
| `diff(C1, Ce)` | `A docs/tasks/DIAG-M20-DD-01/ERRATA-001.md` | GIT_VERIFIABLE |

네 파일의 작성 시점 값 (CRLF 작업 파일, BOM 없음, `core.autocrlf=true`):

| 파일 | 원바이트 SHA-256 | 바이트 | 작업본 blob | HEAD blob |
|---|---|---|---|---|
| `src/moneylab/analytics/metrics.py` | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` | 16090 | `acd592fe48f877ad8b5bd15919abab4429239bef` | `31952da60ae34023382acae5b2547bbb5b4621d6` |
| `src/moneylab/backtest/explore_1m.py` | `c6b9481514f1280192c2e208dcf58e9722866f50d50ca81e952191e41639272d` | 91239 | `51df8f1c07be6c326e7ccc557b4c979b95e952aa` | `fe94072988ac4727b62a1a8a663cc64422081764` |
| `tests/test_explore_1m.py` | `dbed2ce70858e3edce4fd8c4a6fd27933a72d5704ecdabe16a11898921d10b54` | 66971 | `46830dd80e7c6e6ab67931e2e01bf50fd0375375` | `835652b9121a4dd83332260ba29761956743c842` |
| `tests/test_metrics.py` | `ca804c70469c53be726aa30f2bd1111a64660157158e98bb388b3560191613d5` | 1577 | `a8c2b4cadd9b2895fa27d212b66ae7b570b5a1cb` | 같음 (변경 없음) |

- 원바이트 SHA-256(작업 파일 바이트)과 git blob(정규화된 내용)은 다른 값이다. 진입 검사는 원바이트 SHA-256을 쓴다.
- 작성 시점 활성 guard: `C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py` SHA-256 `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`, settings SHA-256 `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e`.

## 3. 기존 소비·기록 보존 (초기화·복구 없음, 단계 A)

3.1 소비 기록의 두 출처

| 항목 | 파일 기록 (ERRATA-001 §6.1, Ce에 커밋됨) | 당시 Claude 채팅 보고 |
|---|---|---|
| IMPLEMENTATION 라운드 | 2/3 | 3/3 |
| `BUDGET_FIX` | 1/2 | 2/2 |
| pytest | 0/8 | 0/8 |
| ruff, mypy | 0 | 보고 없음 |
| C1 | 1/1 | — |
| Ce | 0/1 (Ce 생성 전 문서 값) | 1/1 |
| Ci | 0/1 | 0/1 |
| 반복 실패 | 병렬 호출 1, 계약 공백 1 | 병렬 호출 위반 재발로 반복 실패 규칙 도달 |

- 채팅 보고값은 `CLAUDE_REPORTED`이고 독립 검증되지 않았다. 이전 세션의 채팅 기록에만 있고, 3회차의 시작·종료 시각, 중단 사유, 소비를 적은 파일은 확인한 범위(WT, `C:/mltmp/diag-m20-dd-01-review`, 계약 외부 경로, §3.4의 원장 위치)에 없다.
- 3회차 소비 기록의 표기는 "`CLAUDE_REPORTED`, 독립 검증 미완료"로 확정한다. 이 ERRATA의 범위에서 추가 근거를 수집하지 않는다.
- 이 ERRATA는 채팅 보고값을 기준선으로 보존한다. 파일 기록과의 차이는 3회차 소비로 기록하고, 어느 쪽도 0으로 되돌리지 않는다.
- Ce 1/1은 Ce 커밋의 존재로 GIT_VERIFIABLE하다.

3.2 시간 (`BUDGET_TIME_SECONDS` 14400 계정, 동결)

| 구간 | 상한 | 근거 |
|---|---|---|
| ERRATA-001 §6.2 기록 (1회차 639 s 추정 + 2회차 166 s 측정) | 805 s | ERRATA-001 본문 |
| Ce 관련 구간 (ERRATA_FIX gate) | 157 s | 당시 채팅 보고 |
| IMPLEMENTATION 3회차 | 97 s | 당시 채팅 보고 |
| 누적 상한 | 1059 s | 위의 합 |

- 세 값 모두 당시 보고에 따른 값이고 독립 검증되지 않았다(`CLAUDE_REPORTED`). 1회차 639 s는 추정값이다.
- 14400 s 계정은 이 값으로 동결한다. 복구하거나 새 계정과 합산하지 않는다.

3.3 식별값 정정과 정황

- Ce tree는 `a89b4ec2322e12cf9c8d7ec0939f83081eb5b21e`다. WO §0의 `CANONICAL_BASE_TREE 7e4f2d655d1e286798be4b23349424301595c959`는 DIAG_BASE의 tree이고 Ce의 tree가 아니다. ERRATA-001 §5.3이 요구한 Ce tree 보고값을 적은 파일은 확인되지 않았다.
- 3회차 구현의 주 근거: `explore_1m.py`의 원바이트 SHA-256 `c6b94815…`가 ERRATA-001 §5.3 진입값 `74619643a4dc46826be4ff0e0ee5e12f5ec90f7dea0f5102268d8db3d0f0ab18`과 다르다. 나머지 세 파일은 진입값과 같다.
- 보조 정황: `explore_1m.py`의 파일 수정 시각(2026-12-09 23:15:23 KST)이 Ce 커밋 시각(23:12:16 KST)보다 늦다. 수정 시각은 근거로 쓰지 않는다.

3.4 taskctl 원장

- 확인한 위치: taskctl `LEDGER_ROOT = "data/processed/taskctl"`(`src/moneylab/taskctl/ledger.py:26`)를 `C:/MoneyLab-diag-m20-dd-01`, `C:/MoneyLab-futval-v8-01-precheck`, `C:/MoneyLab` 세 루트에서 확인했다. 셋 다 없다. 다른 worktree와 `C:/mltmp`는 찾지 않았다.
- 계약상 의무 판단: 이 task에는 taskctl 원장 생성 의무가 없다.
  - `docs/tasks/README.md` §15(계약 v1.4 Task Delegation)의 적용 범위는 "`WORK_ORDER_CONTRACT_VERSION: v1.4`를 선언하고 TEMPLATE의 `## DELEGATION` 절을 가진 Work Order"뿐이고, "소급하지 않는다"고 정한다.
  - 이 task의 WO는 `WORK_ORDER_CONTRACT_VERSION: v1.2`를 선언한다(WO §0). WO 원문에는 `DELEGATION` 절이 없다(`DELEGAT` 검색 결과 없음).
  - WO 원문에서 `taskctl`은 mypy `files`의 패키지 이름(WO §23.1 L4)으로만 나오고, "원장"은 거래 원장(`trades` 등)을 뜻한다. ERRATA-001의 "원장"도 거래 원장이다.
- 이 ERRATA는 계약 버전을 바꾸지 않고, taskctl 원장을 만들거나 바꾸거나 되살리지 않는다.

## 4. 절차 기록 추가 (기존 기록 유지, 단계 A)

ERRATA-001 §6.4의 기록은 그대로 두고 다음을 더한다.

- IMPLEMENTATION 3회차: 병렬 호출 위반 재발, 반복 실패 규칙 도달 (당시 채팅 보고, CLAUDE_REPORTED, 파일 근거 없음)
- 2026-12-11 조사 1차 시도: DIAG WT 경로와 `.claude/hooks/guard.py` 해시 조회를 묶은 복합 읽기 명령 1건이 실제 guard에서 거부됐다(`[protected-path]`). 실행 전에 막혀 아무것도 실행되지 않았다.
  - 사실: 위 hook 응답.
  - 가설(실행 검증 없음): 문자열 전체 판정에서 `.claude/hooks`(PROTECTED)와 경로 `diag-m20-dd-01` 안의 `dd`(MUTATE `\bdd\b`)가 함께 걸렸다. 같은 guard에서 보호 경로 하나만 인자로 받는 단독 `sha256sum "<경로>"`는 통과했다.
- 2026-12-11 재조사: `wc -c` 두 호출을 병렬로 보냈다. 읽기 전용이었고 결과는 정상이었다. 순차 실행 지시를 위반한 별도 절차 기록 1건이다.

반복 실패 적용 (A안, 확정):

- 재조사의 병렬 2호출은 별도 절차 기록으로만 보존하고 `BUDGET_SAME_FAIL`에 넣지 않는다.
- 근거: WO §23.2의 반복 실패는 "같은 원인으로 2회 실패", 즉 IMPLEMENTATION 라운드 실패를 센다. ERRATA-001은 C1 검증 중 병렬 8건을 §6.4 절차 기록에만 두고, §6.3 반복 실패 표에는 1회차 위반만 넣었다.
- 기존 구현이 반복 실패 규칙에 도달했다는 기록은 바꾸지 않는다.

## 5. 남은 구현 (단계 B)

5.1 요구사항, 변경 파일, 검증

| # | 요구사항 | 근거 | 변경 파일 | 검증 |
|---|---|---|---|---|
| R1 | B0 dust 상태 전이 재구성 (§5.2) | ERRATA-001 §7, `constrained_run.py:305-308` | `explore_1m.py` | LONG 상태 매수와 FLAT_WITH_DUST 상태 매수를 구분하는 합성 시험, 수량 0 거부 매도 포함. 실데이터 RG3 `B0.dust`는 COMPUTE에서 |
| R2 | BUY_REFUSED 점 값 (§6) | WO §9.9, ERRATA-001 §2.2·§2.3·§2.5 (i-2) | `explore_1m.py`(필요할 때만), `tests/test_explore_1m.py` | (i-2), (j)의 자릿수 변조 거부 |
| R3 | `observation_check(paths_bytes) -> None` 공개 함수 | ERRATA-001 §3.2 | `explore_1m.py` | 순서 GRID → OBS_STATE → EVENT_AFTER_LAST_OBSERVATION → BH_CASH. `diagnostic_summary`·`reproduction_values`의 같은 코드 거부 시험 |
| R4 | E1 저장값 결속 검사 `BH_CASH_MISMATCH` | ERRATA-001 §2.3 | `explore_1m.py` | (i-1)–(i-4)의 "§2.3 통과", (j) 변조 거부 5종 |
| R5 | E2 `EVENT_AFTER_LAST_OBSERVATION` | ERRATA-001 §3.1 | `explore_1m.py`, `diag_run.py` C13 | (k) 경계: `fill_time = last_ref` 통과, `+1 s`는 A0 체결, B0 체결, B0 거부 주문 각각 거부. §22.3 C13 시험 |
| R6 | 합성 SOLD 입력의 유효성 | ERRATA-001 §2.5 (i-1), (i-4) | `tests/test_explore_1m.py` | §5.3의 전제 단언 |
| R7 | metrics 시험 | WO §22.2 | `tests/test_metrics.py` | §22.2 전 항목, `relative_spread` 포함 |
| R8 | CODE_ROOT 파일 | WO §6.5, §12, §22.3, ERRATA-001 §4 | `C:/mltmp/diag-m20-dd-01-script/diag_run.py`, `test_diag_run.py`, `pytest.ini` | L2, L3 외부, L4b. §7.6의 ERRATA-002 인자·키 포함 |
| R9 | 라운드 | WO §23.1 | — | L0–L5 전체 PASS |

작성 시점 정적 상태 (import·시험 없음, CLAUDE_REPORTED):

- 구현됨: WO §8.1 public 함수 4개, §8.2 Decimal 함수(`drawdown_episode`, `elapsed_days`, `classify_intervals`, `observation_index`, `window_cost_sums` 등), §8.3 한 줄, WO §22.1 (a)–(h) 시험
- 선언만 있음: `EVENT_AFTER_LAST_OBSERVATION`(explore_1m.py 1328행), `BH_CASH_MISMATCH`(1329행). 사용하는 곳이 없다.
- 없음: `observation_check`, ERRATA-001 §2.5 (i-1)–(i-4)·(j), §3.4 (k) 시험, WO §22.2 시험, CODE_ROOT 세 파일(`C:/mltmp/diag-m20-dd-01-script` 없음)
- 고쳐지지 않음: `reproduction_values`가 `side == "buy" and qty_before > 0`만으로 `DUST_CARRIED_INTO_POSITION`을 센다.
- L0–L5: 실행 기록 없음(`C:/mltmp/diag-m20-dd-01-test` 없음).

5.2 R1 상태 전이 (ERRATA-001 §7)

- 체결·거부 행을 시간순으로 따라가며 엔진의 상태 전이와 거부 이벤트 의미를 재현한다.
  - 매수 체결 → LONG. 직전 상태가 FLAT_WITH_DUST일 때만 `DUST_CARRIED_INTO_POSITION`
  - 매도 체결 → 남은 수량 > 0이면 FLAT_WITH_DUST(가상 아님이면 `DUST_FROM_ROUNDING`), 아니면 FLAT
  - 거부된 매도 → 가상 아님이면 `DUST_FROM_MIN_ORDER_REFUSAL`(수량 0 포함). 상태는 수량 > 0이면 FLAT_WITH_DUST, 아니면 FLAT
  - 거부된 매수 → 상태 변화 없음

5.3 R6 합성 입력 전제 (ERRATA-001 §2.5)

- 시험 안에서 전제를 먼저 단언한다. 전제가 거짓이면 시험이 실패한다. 이름이나 대역 종류로 분기를 가정하지 않는다.
- (i-1) SOLD: `S ≤ K0`, `Q > 0`, `N = Q·E_b ≥ m`, `Q_s = q ≥ s`, `N_s = Q_s·E_s ≥ m`, `bp.leg`와 `sp.leg`가 None이 아님, `sp.remainder == 0`. 기대값은 WO §9.9 식으로 손계산한 Decimal 리터럴이고, 시험 대상 출력에서 얻지 않는다.
- (i-4) 합성 주입: 초기 q가 step의 정수배가 아님, `plan_sell`의 정상 인자 검증 통과, `sp.leg`가 None이 아님, `sp.remainder > 0`. 이름과 주석에 "합성 주입 경로, 정상 BH 경로에서 도달하지 않음"을 표시한다.
- 정상 입력 검증(`CostModel`, `OrderRules`, `require_*`)을 우회하지 않는다.

## 6. BUY_REFUSED 점 값 (단계 B)

6.1 두 요구는 별개이고 둘 다 만족해야 한다.

- (a) 수치·문자열 (WO §9.9, ERRATA-001 §2.3 항목 2): 모든 점(s_0 … s_n)의 값이 K0이고, 문자열은 `format(K0, "f")` = `"1000000"`이다. `K0 + 0·price`로 다시 계산한 값이 아니다.
- (b) 결과 dict·paths 일관성 (ERRATA-001 §2.1·§2.2·§2.5 (i-2)): paths `final_cash` 문자열 = 결과 dict `buy_and_hold.BH-B.final_cash` 문자열, 마지막 점 값 문자열 = 결과 dict `final_value` 문자열. 같은 한 번의 계산에서 얻은 Decimal 값을 그대로 보존한다.

6.2 원문 대조 결과 (정적, CLAUDE_REPORTED)

- ERRATA-001 §2.2는 BUY_REFUSED의 마지막 점 값을 "기존 분기의 `final_value` = K0"로, `final_cash`를 "기존 분기 값 K0"로 정한다. 두 요구가 같은 값을 가리키도록 계약 안에서 이미 정해져 있다.
- 기존 분기(`explore_1m.py` 1295–1299행, `_buy_and_hold_full`의 `bp.leg is None` 분기, DIAG_BASE 이후 변경 없는 줄)는 `final_cash`와 `final_value`에 `k0`를 그대로 넣는다.
- 현재 부분 구현 `_bh_b_entry`는 BUY_REFUSED에서 중간 점을 `lambda r: k0`로, 마지막 점을 `bhb["final_value"]`로 만든다.
- 따라서 두 요구를 동시에 만족할 수 없다는 원문 근거는 없다. 계약 충돌로 분류하지 않는다.
- 남은 일은 (i-2) 시험과 (j) 자릿수 변조 거부 시험이다. 시험에서 문자열이 다르면 구현 문제(§9.1의 수정 가능한 검사 실패)로 처리한다. 계약 해석을 시험 결과에 맡기지 않는다.

## 7. 사슬, Ce2 고정 절차, 식별값

7.1 Ci 사슬 (WO §6.1과 ERRATA-001 §5.1 정정, 단계 B)

- DIAG_BASE → C1 → Ce → Ce2 → Ci
  - Ce2의 유일한 부모는 Ce, Ci의 유일한 부모는 Ce2다.
- `diff(Ce, Ce2)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-002.md`}, 상태 `A` 하나 (이 조건 자체는 §7.3 사후 조건으로 단계 A에서 검사한다)
- `diff(Ce2, Ci)` ⊆ CODE_ALLOWED (WO §6.2 그대로)
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001, ERRATA-002} ∪ `diff(Ce2, Ci)`
- `ERRATA-002.md` 생성에 대한 PROTECTED 예외는 단계 A의 §7.3에 둔다.
- 커밋 예산: C1 1(소비), Ce 1(소비), Ce2 최대 1(신규, 단계 A, §7.3), Ci 최대 1(단계 B)

7.2 고정 순서 (ERRATA-001 §5.2 준용, 단계 A)

1. 외부 검토: 사용자, Codex의 발행 전 계약 검토 (§9.3 항목 1)
2. 발행: 사용자 승인 시 Claude가 `C:/mltmp/diag-m20-dd-01-review/ERRATA-002.ISSUED.md`를 새 파일로 쓴다. 검토로 확정된 본문에서 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼다. `ERRATA2_SHA256`, `ERRATA2_BYTES`, `ERRATA2_BLOB`(`git hash-object --no-filters`)을 보고한다.
3. 수락: 사용자가 채팅에서 `ERRATA2_SHA256`과 `ERRATA2_BYTES`를 수락한다. 이 시점에 단계 A가 효력을 가진다. 수락 기록을 반영하려고 파일을 다시 고치지 않는다.
4. 배치: 별도 승인 시 Codex가 WT의 `docs/tasks/DIAG-M20-DD-01/ERRATA-002.md`에 발행본 바이트 그대로 둔다(§7.4).
5. Ce2 gate (§7.3, Codex 수행)

7.3 Ce2 gate (`ERRATA2_FIX`, 단계 A, Codex 수행)

- 승인 형식은 §7.5의 "Ce2 gate" 행이다.
- 커밋 예산: Ce2 최대 1회(단계 A, §8.1).
- PROTECTED 예외: 이 gate에서 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-002.md`를 최초 생성하는 것 하나를 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 진입 조건 (Codex가 확인, 하나라도 다르면 STOP):
  - HEAD = Ce, branch `codex/diag-m20-dd-01`, index 비어 있음
  - `git status --porcelain=v1 --untracked-files=all`이 정확히 다음 4줄이다.
    - ` M src/moneylab/analytics/metrics.py`
    - ` M src/moneylab/backtest/explore_1m.py`
    - ` M tests/test_explore_1m.py`
    - `?? docs/tasks/DIAG-M20-DD-01/ERRATA-002.md`
  - 네 파일의 원바이트 SHA-256이 §2 값과 같다.
  - 배치된 ERRATA-002 파일의 원바이트 SHA-256 = `ERRATA2_SHA256`, 바이트 = `ERRATA2_BYTES`
  - 활성 guard와 settings가 승인 시점 값과 같다.
- 실행 (Codex가, 각 호출 하나씩 순차):
  1. `git add -- docs/tasks/DIAG-M20-DD-01/ERRATA-002.md` 1회. `git add .`, `git add -A`는 쓰지 않는다.
  2. staged 검사: `git diff --cached --name-status` = `A` 그 경로 하나, `git diff --cached --check` 통과, `git ls-files -s -- <경로>`의 blob = `ERRATA2_BLOB`
  3. 커밋 1회. 메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-002`와 저장소 공동 작성자 줄. amend, `--no-verify`, push 없음.
- 사후 조건 (Codex가 확인, 하나라도 다르면 STOP, 고치지 않음):
  - HEAD = Ce2
  - Ce2 부모 검사: `git cat-file -p <Ce2>` 조회가 성공하고, 출력 머리의 `parent ` 행이 정확히 하나이며, 그 SHA가 Ce(`77d066349e38852adb01a218c02b13031ea356db`)와 같다. 조회 실패, `parent` 행 수 ≠ 1, SHA 불일치는 모두 STOP
  - `git diff-tree --no-commit-id --name-status -r Ce Ce2` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-002.md` 한 줄
  - `git ls-tree Ce2 -- <ERRATA-002 경로>`의 blob = `ERRATA2_BLOB`, `git cat-file -s <blob>` = `ERRATA2_BYTES`
  - Ce2 tree의 WO blob = `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891`, ERRATA-001 blob = `90cca41236652ae30ad69fa6fa4e0a610d7f9255`
  - index 비어 있음, status는 정확히 ` M` 3줄(untracked 없음)
  - 네 파일의 원바이트 SHA-256이 진입값과 같다. stage하거나 고치지 않는다.
  - stash, restore, checkout, reset, clean을 쓰지 않는다.
- 보고: Ce2, `CE2_TREE`, 부모, 변경 집합, staged·committed blob (GIT_VERIFIABLE). 이 gate는 구현을 재개하지 않는다. 보고 뒤 멈춘다.
- Ce2 gate에서 진입·사후 조건 불일치, guard DENY, 권한 거절, hook 오류, 병렬 도구 호출, 시간 한도 도달이 생기면 즉시 STOP하고 재시도하지 않는다. 이 gate에는 수정 예산이 없다.

7.4 수행 주체 (확정)

| 주체 | 담당 |
|---|---|
| Claude Code | 외부 검토본 작성, 발행본 작성(§7.2 항목 2), 별도 승인된 IMPLEMENTATION 4·5회차의 구현·시험, PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E |
| Codex | 별도 승인된 ERRATA-002 배치, Ce2 gate 전체(진입 확인, stage, staged 검사, 커밋, 사후 조건), COMMIT gate의 Ci 커밋, 필요한 독립 검토(§9.3) |

- 위에 없는 gate(PRECHECK, COMPUTE, INTEGRITY, SUMMARY_VIEW)의 수행 주체는 WO와 ERRATA-001 그대로다.
- 각 주체는 실제 도구 권한, guard, 승인 창을 그대로 따른다. DENY나 권한 거절이면 우회하거나 변형해 재시도하지 않고 STOP한다.
- 보호 경로 stage가 자동 허용된다고 가정하지 않는다.
  - ERRATA 경로는 활성 guard의 PROTECTED 패턴 `docs/tasks/[^/\s]+/(work_order\.md|errata-[^/\s]*\.md)`에 해당한다.
  - 관련된 실제 판정 기록은 기존 GUARD-HOOK-ACTIVATE-01 활성화 프로브(2026-12-11T12:47Z, `C:/mltmp/guard-hook-activate-01/probe/PROBE_V3_RESULT.json`) 하나다. 거기서 `git add -- "docs/tasks/T-DD/WORK_ORDER.md"`의 판정은 DENY(`protected-path`)였다.
  - ERRATA-002 경로의 stage 판정은 따로 시험하지 않았다. 이 검토본 작성에서 새 프로브를 실행하지 않았다.

Ci 인계 순서:

1. Claude: IMPLEMENTATION 라운드 L0–L5 PASS를 보고한다(CLAUDE_REPORTED).
2. Codex: 통과한 최종 소스를 구현 검토한다(§9.3 항목 2). 지적이 있으면 STOP한다.
3. Claude: PRECOMMIT_AUDIT를 수행하고 결과(`diff(Ce2, WT)`, WO §8.3 한 줄 검사, 감사 시점 소스 해시)를 보고한다.
4. Codex: Claude가 보고한 구현 검증·감사 결과와 소스 해시를 읽기 전용으로 확인한다. 하나라도 다르면 STOP한다.
5. Codex: 별도 승인된 COMMIT gate에서 `srcpin`을 대조하고 Ci를 커밋한다(최대 1회). 감사와 커밋 사이 소스가 바뀌었으면 STOP한다.
6. Claude: 별도 승인된 CLEAN_COMMIT_E2E를 수행한다.

7.5 gate별 기대 HEAD와 승인 형식

ERRATA-001 식별값은 ERRATA-001 §5.5의 의미 그대로 쓴다: `ERRATA_SHA256` = `cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0`, `ERRATA_BYTES` = `27559`, `ERRATA_BLOB` = `90cca41236652ae30ad69fa6fa4e0a610d7f9255`, Ce = `77d066349e38852adb01a218c02b13031ea356db`.

| gate | 승인 첫 줄 | `EXPECTED_HEAD` (진입) | gate 뒤 HEAD | 수행 |
|---|---|---|---|---|
| Ce2 gate `ERRATA2_FIX` | `GATE_AUTHORIZATION: DIAG-M20-DD-01 ERRATA2_FIX WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db` | Ce | `<Ce2>` | Codex |
| IMPLEMENTATION 4회차 | `GATE_AUTHORIZATION: DIAG-M20-DD-01 IMPLEMENTATION WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@<Ce2>` | `<Ce2>` | `<Ce2>` (작업 트리만 변경) | Claude |
| IMPLEMENTATION 5회차 (FIX) | 4회차 행과 같은 문장 | `<Ce2>` | `<Ce2>` | Claude |
| PRECOMMIT_AUDIT | 4회차 행에서 `IMPLEMENTATION`만 `PRECOMMIT_AUDIT`로 바꾼 문장 | `<Ce2>` | `<Ce2>` | Claude |
| COMMIT | 같은 방식, gate 이름 `COMMIT` | `<Ce2>` | `<Ci>` | Codex |
| CLEAN_COMMIT_E2E | 같은 방식, gate 이름 `CLEAN_COMMIT_E2E` | `<Ci>` | `<Ci>` | Claude |
| PRECHECK, COMPUTE, INTEGRITY, SUMMARY_VIEW | 같은 방식, 각 gate 이름 | `<Ci>` | `<Ci>` | WO·ERRATA-001 그대로 |

- 승인문의 첫 줄 뒤에는 다음 줄을 모두 쓴다. 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.

```text
WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
WO_BYTES: 86441
ERRATA_SHA256: cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0
ERRATA_BYTES: 27559
ERRATA_BLOB: 90cca41236652ae30ad69fa6fa4e0a610d7f9255
ERRATA2_SHA256: <ERRATA2_SHA256>
ERRATA2_BYTES: <ERRATA2_BYTES>
ERRATA2_BLOB: <ERRATA2_BLOB>
EXPECTED_HEAD: <위 표의 진입 HEAD>
```

- Ce2 gate 승인에는 `ERRATA-002@<Ce2>`가 없다(Ce2가 아직 없다). Ce2 이후 승인부터 붙인다.
- Ce2 gate 승인과 이후 승인의 `ERRATA2_*` 값은 같아야 한다.

7.6 D2 계보, `diag_run.py` 인자, `ATTEMPT_RESERVED` (단계 B)

D2 계보 (WO §13 D2와 ERRATA-001 §5.4의 D2 행을 대체):

| 검사 | 기대값 | git 읽기 명령 (WO §13 D2 제한 안) |
|---|---|---|
| HEAD | `<Ci>` | `rev-parse HEAD` |
| 부모 사슬 | parent(Ci) = Ce2, parent(Ce2) = Ce, parent(Ce) = C1, parent(C1) = DIAG_BASE. 대상 커밋 Ci, Ce2, Ce, C1 각각에 대해: `cat-file -p <x>` 조회가 성공하고, 출력 머리의 `parent ` 행이 정확히 하나이며, 그 SHA가 기대 부모와 같다. 조회 실패, `parent` 행 수 ≠ 1, SHA 불일치는 모두 STOP | `cat-file -p <x>` |
| diff 규칙 | `diff(DIAG_BASE, C1)` = {WO}, `diff(C1, Ce)` = {ERRATA-001}, `diff(Ce, Ce2)` = {ERRATA-002}, `diff(Ce2, Ci)` ⊆ CODE_ALLOWED | `diff --name-only <a> <b>` |
| WO 식별 | Ci tree의 WO blob = `ec5c55b7…`, `cat-file -p <Ci>:<WO>`의 SHA-256 = WO_SHA256, 길이 = 86441 | `ls-tree`, `cat-file -p` |
| ERRATA-001 식별 | Ci tree의 blob = `ERRATA_BLOB`, `cat-file -p` SHA-256 = `ERRATA_SHA256`, 길이 = `ERRATA_BYTES` | `ls-tree`, `cat-file -p` |
| ERRATA-002 식별 | Ci tree의 blob = `ERRATA2_BLOB`, `cat-file -p` SHA-256 = `ERRATA2_SHA256`, 길이 = `ERRATA2_BYTES` | `ls-tree`, `cat-file -p` |
| 그 밖 | WO §13 D2의 status, code_state, 소스 동일성 검사 그대로 | WO 그대로 |

식별값 대응 (확정):

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce | ERRATA-001 커밋 (의미 유지) | `--errata-commit` | `errata_commit` | D2 parent(Ce2) |
| `ERRATA_SHA256` | ERRATA-001 원바이트 SHA-256 (의미 유지) | `--errata-sha256` | `errata_sha256` | D2 |
| `ERRATA_BYTES` | ERRATA-001 바이트 수 (의미 유지) | `--errata-bytes` | `errata_bytes` | D2 |
| `ERRATA_BLOB` | ERRATA-001 blob (의미 유지) | `--errata-blob` | `errata_blob` | D2 |
| Ce2 | ERRATA-002 커밋 | `--errata2-commit` | `errata2_commit` | Ce2 gate 사후 조건, D2 parent(Ci) |
| `ERRATA2_SHA256` | ERRATA-002 발행본 원바이트 SHA-256 | `--errata2-sha256` | `errata2_sha256` | 발행 보고, 수락, Ce2 gate 진입, D2 |
| `ERRATA2_BYTES` | ERRATA-002 바이트 수 | `--errata2-bytes` | `errata2_bytes` | 발행 보고, 수락, Ce2 gate 사후 조건, D2 |
| `ERRATA2_BLOB` | `git hash-object --no-filters <발행본>` | `--errata2-blob` | `errata2_blob` | 발행 보고, Ce2 gate staged·committed blob, D2 |

- 기존 `errata_*` 인자와 키는 ERRATA-001의 값만 뜻한다. ERRATA-002 값을 넣지 않는다.
- 인자 값은 승인값과 같아야 한다(WO §12.1). 하나라도 다르면 STOP한다.

`ATTEMPT_RESERVED` 스키마 (확정):

- 바꾼다. `schema` = `moneylab.diag_m20_dd_01.attempt/3`
- 키: ERRATA-001 §5.4의 attempt/2 키 전체(WO §16 키 + `errata_*` 4개) + `errata2_commit`, `errata2_sha256`, `errata2_bytes`, `errata2_blob`. `contract_commit` = C1 유지.
- 적용 범위: Ce2 고정 뒤 처음 만드는 COMPUTE 시도의 표식부터. 작성 시점에 OUT_ROOT(`C:/MoneyLab-diag-m20-dd-01/data/processed/diag_m20_dd_01`)가 없으므로 attempt/1·attempt/2 표식은 존재하지 않는다.
- WO §14 C1–C8의 "읽을 수 없거나 스키마가 다른 표식은 사용된 것으로 본다"는 그대로다.

## 8. 예산 (조건 확정, 실행 승인 없음)

8.1 횟수 예산의 누적 관계 (단계 B. 단, Ce2 커밋 1회는 단계 A)

| 항목 | 기존 상한 / 소비 | 추가 | 누적 상한 |
|---|---|---|---|
| IMPLEMENTATION 라운드 | 3 / 3 (채팅 보고) | 최대 +2 (4·5회차) | 5 |
| `BUDGET_FIX` | 2 / 2 (채팅 보고) | 최대 +1 (수정 가능한 검사 실패 뒤 5회차 진입에만) | 3 |
| pytest | 8 (IMPLEMENTATION 6 + E2E 예약 2) / 0 | 추가 없음 | 8, 그중 실제 사용 최대 6: 4회차 2, 5회차 2, E2E 예약 2 (§8.3) |
| ruff | 라운드당 2, E2E 2 / 0 | 같은 규칙 | 실제 사용 최대 6 |
| mypy | 라운드당 2, E2E 2 / 0 | 같은 규칙 | 실제 사용 최대 6 |
| Codex 구현 검토 | — | 1 (통과한 최종 소스) | 1 |
| 커밋 | C1 1/1, Ce 1/1, Ci 0/1 | Ce2 최대 1 (단계 A, §7.3) | C1·Ce 각 1(소비), Ce2 최대 1, Ci 최대 1 |
| `srcpin` | COMMIT 1, E2E 1 / 0 | 추가 없음 | 2 |
| `BUDGET_SAME_FAIL` | 기존 계수 보존 (도달) | 새 계수 (§9.2) | — |

- 기존 소비, STOP, 반복 실패 기록은 그대로 보존한다(§3, §4).
- 4회차는 새 ERRATA로 재개하는 첫 작성이므로 FIX를 쓰지 않는다(WO §23.3 "최초 작성은 FIX가 아님" 준용).
- 수정은 수정 가능한 검사 실패(§9.1) 뒤 최대 1회(FIX 1, 5회차)다.
- pytest 기존 한도 8회 중 남는 2회는 추가 실행 권한이 아니다.
- Codex의 발행 전 계약 검토(§9.3 항목 1)와 이 문서의 작성·검토는 구현 검토 예산을 소비하지 않는다.

8.2 시간 (단계 A, 확정)

- 기존 계정: 14400 s 계정의 소비 상한 1059 s를 출처와 불확실성(§3.2: 805 s는 ERRATA-001 본문, 그중 639 s 추정, 157 s·97 s는 당시 채팅 보고, 모두 CLAUDE_REPORTED)과 함께 보존한다. 동결하며 새 계정과 합산하지 않는다.
- 새 계정: `BUDGET_TIME_SECONDS_E2` = 10800 s
- 시작점: Ce2 gate의 첫 도구 호출 UTC 시각
- 측정: gate마다 첫 도구 호출 시작과 마지막 도구 호출 종료의 UTC 차이를 합한다(WO §23.3 방식). 각 gate 구간은 그 gate의 수행 주체(§7.4)가 측정·보고하고, 보고 주체에 맞는 증거 등급을 붙인다.
- 포함: Ce2 gate, IMPLEMENTATION 4·5회차, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E 각 gate 안의 도구 실행, 수행 주체(Claude 또는 Codex)의 작업 시간, 명령 대기(pytest 등)
- 제외: gate 사이 사용자 승인 대기, ERRATA 작성·검토, gate 밖에서 진행되는 Codex 검토
- 한도 판단 시점:
  - 각 도구 호출을 시작하기 전에 `누적 + 현재 gate 경과`를 계산한다. 한도 이상이면 그 호출을 시작하지 않는다.
  - pytest 호출 직전에는 직전 E2E·라운드에서 관측한 실행 시간을 근거로 남은 시간이 부족해 보이면 시작하지 않고 STOP한다(호출 미소비).
- 보고 구분 (둘 다 STOP):
  - "잔여 부족 미시작": 한도에 이르지 않았으나 남은 시간이 부족해 호출을 시작하지 않은 경우. 시작하지 않은 호출과 그 시점 누적값을 보고한다.
  - "한도 도달": 호출 시작 전 계산에서 누적이 한도 이상이거나, 실행 중에 한도를 넘은 경우. 도달 시점과 누적값을 보고한다.
- 실행 중 한도 도달:
  - 이미 시작한 호출은 강제로 끊지 않고 종료를 기다린다. 그 호출은 소비로 센다.
  - 도구 자체 시간 한도로 끊긴 호출도 소비로 세고 STOP한다(WO §23.3).
  - 한도 도달 뒤 허용하는 것: (1) 이미 시작한 호출의 결과를 채팅으로 보고, (2) 상태 확인용 읽기 전용 `git status` 1회.
  - 그 밖의 후속 호출, 파일 쓰기(STOP 기록 파일 포함), 검사, 수정, 시험, 커밋은 금지한다.
  - (2)의 `git status`가 DENY·권한 거절되면 재시도하지 않고 채팅 보고로 끝낸다.
- 시간 연장과 복구는 허용하지 않는다.

8.3 분기별 실제 호출 최대치 (단계 B)

라운드 구성: L1 pytest 1, L2 pytest 1, L3 ruff 2, L4a·L4b mypy 2. 라운드가 실패하면 즉시 STOP하므로 아래는 최대치다. 실패·중단된 pytest도 1회로 센다.

| 분기 | 경로 | pytest (IMPLEMENTATION / E2E) | ruff | mypy | Codex 구현 검토 | 결과 |
|---|---|---|---|---|---|---|
| A | 4회차 통과 | 2 / 2 | 2 + 2 | 2 + 2 | 1 | PRECOMMIT_AUDIT → COMMIT → E2E |
| B | 4회차 수정 가능 실패 → FIX 승인 → 5회차 통과 | 4 / 2 | 4 + 2 | 4 + 2 | 1 | 같음 |
| C | 5회차 실패, 같은 사유 재발, 또는 즉시 종료 사유 | 최대 4 / 최대 2 | 최대 6 | 최대 6 | 최대 1 | 해당 gate에서 STOP. 실제 소비량과 이미 생성된 Ci를 보존하고 후속 실행을 금지한다. 계속하려면 새 ERRATA가 필요하다. 이 값은 실패가 생길 수 있는 단계별 소비의 상한이며, 실행하지 않은 호출을 소비로 세거나 실패 뒤 남은 횟수를 사용 권한으로 해석하지 않는다 |

- 실제 사용 pytest 최대치는 6회다(분기 B). 기존 한도 8회 중 남는 2회는 재시험, 추가 실행, 임의 확인 권한으로 해석하지 않는다.
- E2E 예약 2회는 IMPLEMENTATION에서 쓰지 않는다.
- Codex 발행 전 계약 검토는 이 표의 구현 검토 횟수에 넣지 않는다.

## 9. 실패 처리, 검토, 진입 조건 (단계 B)

9.1 실패 분류 (확정)

| 분류 | 해당 | 처리 |
|---|---|---|
| 수정 가능한 검사 실패 | 4회차 L1·L2의 시험 실패·오류, L3 ruff 위반, L4a·L4b mypy 오류. §6.2처럼 구현 문제로 분류된 문자열 불일치 포함 | 즉시 STOP·보고. 사용자 "IMPLEMENTATION 수정 재개" 승인이 있으면 FIX 1회로 5회차 |
| 즉시 종료 사유 | 병렬 도구 호출, guard DENY, 권한 거절, hook 오류, CODE_ALLOWED 밖·PROTECTED 변경, 예상 밖 untracked, 식별값·해시·계보 불일치, L0 import 위치 불일치·`SRC_*` 실패, 시간 한도 도달·잔여 부족 미시작, 예산 초과, Codex 구현 검토 지적, E2E 실패, 계약 모순 | 즉시 STOP. FIX를 쓰지 않는다. IMPLEMENTATION(또는 해당 gate) 종료. 계속하려면 새 ERRATA |
| 5회차 실패 | 분류와 관계없이 | 남은 라운드·FIX가 없으므로 IMPLEMENTATION 종료 |

- 기존 반복 실패 기록(ERRATA-001 §6.3과 §3.1의 채팅 보고)은 유지한다. 새 계수와 합치지 않는다.

9.2 "같은 사유 재발" (새 계수, 확정)

- 비교 범위: 이 ERRATA의 IMPLEMENTATION 4회차와 5회차 사이만 비교한다. 기존 1–3회차 사유와는 비교하지 않는다(기존 기록은 보존만 한다).
- 사유 키: 실패한 검사 단위로 만든다.
  - L1·L2: 실패·오류 시험의 pytest node id
  - L3: `(파일, ruff 규칙 코드)`
  - L4a·L4b: `(파일, mypy 오류 코드)`
- 계산: 5회차 실패의 사유 키 집합이 4회차 사유 키 집합과 하나라도 겹치면 "같은 사유 재발"로 기록한다.
- FIX 1회와의 관계: 5회차는 마지막 라운드이므로, 5회차 실패는 재발 여부와 관계없이 IMPLEMENTATION을 종료한다. 재발 판정은 종료 사유를 기록하는 데만 쓰고, 추가 FIX를 만들지 않는다.

9.3 Codex 검토 (필요한 부분만, 읽기 전용)

1. 발행 전 계약 검토: 이 검토본의 계약 해석, 예산·기록 표현, §6·§7.5·§7.6 판단. 구현 검토 예산을 소비하지 않는다.
2. 구현 검토 1회: 통과한 최종 소스에 대해 PRECOMMIT_AUDIT 전. R1 상태 전이, R3–R5 검사, BH 현금·K0 처리, ERRATA-002 인자·키
- 구현 검토에서 지적이 1건이라도 나오면 STOP한다(§9.1 즉시 종료). 검토 뒤 수정 예산은 없다.

9.4 진입 조건

- 4회차: HEAD = `<Ce2>`, status ` M` 3줄, 네 파일 원바이트 SHA-256이 §2 값과 같음, 활성 guard·settings 일치
- 5회차: 4회차가 수정 가능한 검사 실패로 STOP하고 FIX 승인이 있음. 진입 해시는 4회차 종료 시점 값으로 보고하고 대조한다.
- COMMIT: 라운드 L0–L5 PASS, Codex 구현 검토 NO_FINDINGS, PRECOMMIT_AUDIT 통과(`diff(Ce2, WT)` ⊆ CODE_ALLOWED, WO §8.3 한 줄 검사), Codex의 Claude 검증·감사 결과 확인(§7.4 인계 순서 4), 감사와 커밋 사이 소스 불변, `srcpin` 1회 일치(WO §7.3.3)

9.5 STOP 조건 (WO §25, ERRATA-001 §4 추가분에 더해)

- §9.1의 모든 분류
- §3의 기록과 다른 사실 발견(소비, 해시, 계보)

## 10. 확정 사항과 남은 단계

확정된 조건 (발행·수락 뒤 효력):

1. 예산: 라운드 최대 +2, FIX 최대 +1, pytest 실제 사용 최대 6, ruff·mypy 각 최대 6, Codex 구현 검토 1, Ce2·Ci 커밋 각 최대 1 (§8.1, §8.3)
2. 시간: 새 계정 10800 s, 시작점·포함·제외·판단·보고 구분·한도 도달 뒤 허용 범위 (§8.2). 기존 1059 s 보존
3. 재조사 병렬 위반: A안, 별도 절차 기록 (§4)
4. L0 import 위치 불일치와 `SRC_*` 실패: 즉시 종료 사유 (§9.1)
5. 같은 사유 재발의 비교 범위와 사유 키 (§9.2)
6. `attempt/3`, `--errata2-*` 인자, `errata2_*` 키 (§7.6)
7. 3회차 소비 기록 표기: CLAUDE_REPORTED, 독립 검증 미완료 (§3.1)
8. 수행 주체와 Ci 인계 순서 (§7.4)
9. taskctl 원장: 생성·변경하지 않음 (§3.4)

남은 단계 (각각 별도 승인):

1. Codex의 이 검토본 계약 검토
2. 발행본 `ERRATA-002.ISSUED.md` 작성과 `ERRATA2_SHA256`·`ERRATA2_BYTES`·`ERRATA2_BLOB` 보고
3. 사용자의 발행본 바이트 수락
4. ERRATA-002 배치와 Ce2 gate (Codex)
5. 이후 각 gate의 `GATE_AUTHORIZATION`
