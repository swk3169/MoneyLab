# ERRATA-010: DIAG-M20-DD-01 — E5-A2 guard 차단 승계, Ce10 사슬 연결, E5-A3 재개, 시간·검사 예산

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-010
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
PRIOR_ERRATA2: docs/tasks/DIAG-M20-DD-01/ERRATA-002.md (STATUS ACCEPTED)
PRIOR_ERRATA2_SHA256: 70ee43fc0affe6a176d4a8f3b4ff23cb9ac93b79abbac7704c7167eff72b5f7f
PRIOR_ERRATA2_BYTES: 38307
PRIOR_ERRATA2_BLOB: b9eb7a7c963ce67b30b468e3f443d5da7e643838
PRIOR_ERRATA3: docs/tasks/DIAG-M20-DD-01/ERRATA-003.md (STATUS ACCEPTED)
PRIOR_ERRATA3_SHA256: dfd8d179054cc4303c7ff8413f90166817051716157a1dc7a0435babefb64a6b
PRIOR_ERRATA3_BYTES: 38000
PRIOR_ERRATA3_BLOB: 3e7af268a80f6e623dbc83cac4e7270e5e0488e3
PRIOR_ERRATA4: docs/tasks/DIAG-M20-DD-01/ERRATA-004.md (STATUS ACCEPTED)
PRIOR_ERRATA4_SHA256: 4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc
PRIOR_ERRATA4_BYTES: 46009
PRIOR_ERRATA4_BLOB: 4a32fbf4da96271db25f11561d952ae2ee3e50be
PRIOR_ERRATA5: docs/tasks/DIAG-M20-DD-01/ERRATA-005.md (STATUS ACCEPTED)
PRIOR_ERRATA5_SHA256: d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef
PRIOR_ERRATA5_BYTES: 54410
PRIOR_ERRATA5_BLOB: 38755a8797b06b5e70a7db59855ca20ab5486d78
PRIOR_ERRATA6: docs/tasks/DIAG-M20-DD-01/ERRATA-006.md (STATUS ACCEPTED)
PRIOR_ERRATA6_SHA256: d53d65eac8773ed13b99aa374c90274ea274026c46c92c05de86af48e378ac81
PRIOR_ERRATA6_BYTES: 30642
PRIOR_ERRATA6_BLOB: 1470970798897a7c864642cf1bec0aee16559821
PRIOR_ERRATA7: docs/tasks/DIAG-M20-DD-01/ERRATA-007.md (STATUS ACCEPTED)
PRIOR_ERRATA7_SHA256: 110f5ad413981ad1dda9db064e2b5a36739d4d017f91ca073e78a99a7f35ca24
PRIOR_ERRATA7_BYTES: 46916
PRIOR_ERRATA7_BLOB: 26c8464e5adcc3480b70ba721c137e7a46e1b723
PRIOR_ERRATA8: docs/tasks/DIAG-M20-DD-01/ERRATA-008.md (STATUS ACCEPTED)
PRIOR_ERRATA8_SHA256: e465057bd9c4fdfbbea44c3cf134d871be2706a4e0b64d1d8a9960191e793b12
PRIOR_ERRATA8_BYTES: 37122
PRIOR_ERRATA8_BLOB: 67e3e42a28bfca0120c6202149bf26ccfca347bb
PRIOR_ERRATA9: docs/tasks/DIAG-M20-DD-01/ERRATA-009.md (STATUS ACCEPTED)
PRIOR_ERRATA9_SHA256: 0ead0cbf76c8216f486a5a035ac8057f9bed224365a169ec88cbcfd9260443f0
PRIOR_ERRATA9_BYTES: 80462
PRIOR_ERRATA9_BLOB: c5c358048a07eaeb3d2bf2785cd68cd6b8d8bda7
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE2: 2ec6bc8378a4a5ce27c7086347e3eaca7f564138
CE3: d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386
CE4: ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912
CE5: 780649656c3ae27f27e14e3ec7a33ef8cad873ce
CE5_TREE: 35c9f97a2b372e6e9bd7ba56a7fa84861c0e39f6
CE6: 08b156bbcb13d98ed8184f441c9d635760a6163b
CE6_TREE: b97a3d4da0371d67f2abcdf72fb27fae88558a3c
CE7: cea22ad328ac5c95205ca2bda830d2f0608f3c2e
CE7_TREE: 920b3f98142bb76d59d469d394f29822e2436566
CE8: d2406b0a766ad19b444d2ee372e5aa0173a1e1f1
CE8_TREE: b5711cffa44cd8410287567fc55155c8acf54f2a
CE9: 76cd57d3d644922c25120ed7c0c813965ae701fa
CE9_TREE: dfe7bc86072f5b4c52febc44e59252983ec0e756
W_A0_METRICS_SHA256: 43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c
W_A0_METRICS_BYTES: 16090
W_A0_METRICS_LF: 401
W_A0_METRICS_CR: 401
W_A0_METRICS_BOM: 없음
W_A0_METRICS_RAW_BLOB: fe48bcbd9c2d273117f49a8fc5996f6c3633f8a8
W_A0_EXPLORE_SHA256: 7d9064d91dc60744b060aaaf3a2ed609b387886c12affe5a122bcd3de8464e3d
W_A0_EXPLORE_BYTES: 99511
W_A0_EXPLORE_LF: 1880
W_A0_EXPLORE_CR: 1880
W_A0_EXPLORE_BOM: 없음
W_A0_EXPLORE_RAW_BLOB: bd79357bf37ef65a02a0e2807b13125c940600bd
W_A0_TEST_EXPLORE_SHA256: a4f257b2bbf30d900b5945b854afe021ddd48c51c2b7ec4efd10850dc4630a3d
W_A0_TEST_EXPLORE_BYTES: 81001
W_A0_TEST_EXPLORE_LF: 1610
W_A0_TEST_EXPLORE_CR: 1610
W_A0_TEST_EXPLORE_BOM: 없음
W_A0_TEST_EXPLORE_RAW_BLOB: 9abcfc4c2790ee74d9420da825f56cc6de901b5c
W_A0_TEST_METRICS_SHA256: e82ec739989d65b26b8f9302ed48431525afafe250c4799e5af3eda56faebc04
W_A0_TEST_METRICS_BYTES: 6386
W_A0_TEST_METRICS_LF: 154
W_A0_TEST_METRICS_CR: 154
W_A0_TEST_METRICS_BOM: 없음
W_A0_TEST_METRICS_RAW_BLOB: 15c8fb5788c19d9b5dc5df48174e2183926caf35
W_G0_SHA256: 6c03798f2de4512ebf02b93af36ef951a8ba1c1ed91a0b319d6f2fcfa818ba0a
W_G0_BYTES: 68107
W_G0_LF: 1262
W_G0_CR: 1262
W_G0_BOM: 없음
W_G0_RAW_BLOB: c731f405b58249795b2191b4a1bd723c0edd9bb1
W_G0_HEAD_BLOB: 8d601daf657903836155d07230ba868dd377f81d
W_G0_HEAD_RELATION: EOL_ONLY_DIFF
W_G0_LONE_CR: 없음
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-010.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
BASE_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-010.PROPOSED.md (보존, 수정하지 않음)
BASE_DRAFT_SHA256: 4fdb008c9277dabf552c7867577b66f2cc512853199afaa3b1ed488110047744
BASE_DRAFT_BYTES: 68573
DRAFTED: 2026-12-13 (Claude, 이 파일 = C:/mltmp/diag-m20-dd-01-review/ERRATA-010.PROPOSED-final.md, 발행 전 최종 검토본)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종 검토본(`PROPOSED`)이다. 다음 어느 것의 권한도 주지 않는다: 새 시간 예산 적용, 발행, 바이트 수락, 배치, Ce10 gate, 환경 구성, Edit 재시도, 소스·시험 수정, 시험 실행, E5-A3, E5-A3-FIX, B, B-FIX, 재개방, C, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E, stage, commit, SUMS 작성, srcpin 실행, guard·settings·hook 변경. 이 문서에 확정한 시간·회차·예외·실행 방식의 효력과 실행은 §1.1의 단계(바이트 수락, Ce10 사후 조건, 각 gate 승인)로 구분한다.
- E5-A2는 STOP 상태다. 이 문서의 작성·발행·배치로 STOP이 해제되지 않는다(§2.5).
- 증거 구분:
  - Ce9 식별값(commit, tree, 유일한 부모 Ce8)과 Ce9 인계값 중 W_A0·W_G0의 SHA-256·바이트, status, index는 Codex 보고값이다. E5-A2 진입 대조(G1–G6, F1–F10, 2026-12-12)에서 Claude가 G1–G6과 W_A0·W_G0의 SHA-256·바이트를 같은 값으로 조회했다(CLAUDE_REPORTED).
  - 메타데이터의 `W_A0_*_LF`·`_CR`·`_BOM`·`_RAW_BLOB`, `W_G0_LF`·`_CR`·`_BOM`·`_RAW_BLOB`·`_HEAD_BLOB`·`_HEAD_RELATION`·`_LONE_CR`의 출처는 "Codex의 Ce9 gate 진입 측정 및 사후 불변 확인 보고값, 사용자 전달"이다. 측정 기준은 Ce9 `76cd57d3d644922c25120ed7c0c813965ae701fa`, tree `dfe7bc86072f5b4c52febc44e59252983ec0e756`다. Claude가 직접 측정하거나 독립 검증한 값이 아니다.
  - 이 값들은 Ce9 시점의 측정 기록이다. E5-A2 STOP 이후 파일 상태의 불변을 새로 검증한 결과가 아니다. Ce10 진입에서 기대값으로 대조한다(§5.2).
  - `RAW_BLOB`은 작업 파일 원바이트에 대한 `git hash-object --no-filters` 보조 식별값이며 `-w`는 쓰지 않았다(Codex 보고). `W_G0_HEAD_BLOB`(HEAD tree의 committed blob)과 다른 값이다.
  - 사용자 전달 원문의 두 항목 이름(HEAD와의 관계, 단독 CR)은 이 문서에서 `W_G0_HEAD_RELATION`, `W_G0_LONE_CR` 키로 옮겼다. 값은 바꾸지 않았다.
  - E5-A2 실행 기록, 차단 조사, worktree 조회 결과는 Claude 실행·보고값(CLAUDE_REPORTED)이다.
  - 이 문서 작성에서 DIAG 저장소의 상태·해시·시각·프로세스를 조회하지 않았다.
- 원문 확인 이력:
  - 초안 작성에서 직접 읽은 원문: ERRATA-009 발행본 사본(`C:/mltmp/diag-m20-dd-01-review/ERRATA-009.ISSUED.md`) 1–792행; WT 계약 사본 ERRATA-004 172–196행(§4.2 표)·216–226행(§4.4 표), ERRATA-006 141–173행(§4.1–§4.3 Grep 발췌)·345–348행(C11–C14), ERRATA-007 485–486행(C15·C16), ERRATA-008 352–395행(§8.5 전체와 §9.1 첫 행들).
  - 초안 작성 전 같은 대화에서 읽은 원문: 활성 guard(`C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py`) 33행, 38–50행, 60–185행, 635–676행(차단 조사); ERRATA-006 182–204행(§5.2–§5.4); ERRATA-007 171–339행, ERRATA-008 168–205행, ERRATA-005 §8.1, WO 1063–1130행, `tests/test_agent_guard.py` 592–693행(E5-A2 원문 읽기).
  - 이 최종 검토본 작성에서는 계약 원문을 새로 읽지 않았다. 기준 초안의 내용(초안 작성·확인 때 전체 읽기 완료)과 사용자 전달 Ce9 인계값을 썼다. 세션 기록 검색(§2.6)은 인계 원문을 찾지 못했으며 그 검색 결과를 값의 출처로 쓰지 않았다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce10>`, `<CE10_TREE>`, `<ERRATA10_SHA256>`, `<ERRATA10_BYTES>`, `<ERRATA10_BLOB>`, `<c10>`, `<W_G1>`, `<Ci>`, `<CI_TREE>`, `<F>`.

## 1. 지위, 효력, 우선순위

- ACCEPTED ERRATA는 번호 순으로 적용하고 뒤 번호가 앞선다. 이 문서가 ACCEPTED가 되면 §9.1의 조항을 바꾼다.
- 이 문서는 상위 규칙(안전·도구 제약, 저장소 절대 규칙, 활성 guard·settings·hook)을 바꾸지 못한다. 실제 도구 권한과 guard 판정이 이 문서보다 앞선다.
- 이 문서는 ERRATA-009 단계 B 효력(Ce9 사후 조건 충족, Codex 보고)을 전제로 한다.
- 이 문서는 활성 guard·settings를 바꾸지 않는 재개안이다. guard 변경이 반드시 필요하다고 단정하지 않는다(§2.3).

### 1.1 단계 구분

| 단계 | 의미 | 생기는 효력 | 생기지 않는 것 |
|---|---|---|---|
| 1. 초안·최종 검토본 작성 | 이 문서(`PROPOSED`)를 쓴다 | 없음 | 효력, 실행 권한 |
| 2. 조건 확정 | 사용자가 문서 조건을 확정한다 | 내용이 정해진다 | 효력, 실행 권한 |
| 3. 발행본 생성 | 별도 승인 시 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 새 파일을 쓰고 `ERRATA10_SHA256`·`ERRATA10_BYTES`·`ERRATA10_BLOB`을 보고한다 | 없음 | 효력, 실행 권한 |
| 4. 발행본 바이트 수락 | 사용자가 `ERRATA10_SHA256`·`ERRATA10_BYTES`를 수락한다 | **단계 A0 효력**: §2(승계·기록), §3.2(단계 A0 산식), §5(Ce10 gate: 최초 생성 예외, Codex 역할, 커밋 예산, 시간, 승인 형식, 시각 관측, 진입 확인 규칙), §9.1의 효력 A0 행 | Ce10 gate 실행, E5-A3 시작, STOP 해제 |
| 5. Ce10 gate 승인과 수행 | 별도 승인된 Ce10 gate를 Codex가 수행해 Ce10을 고정한다(§5) | 없음(사후 조건 충족 전) | 단계 B 효력 |
| 6. Ce10 사후 조건 충족 | §5.4의 사후 조건이 모두 충족되고 인계가 보고된다 | **단계 B 효력**: §3.3–§3.5, §4, §6, §7, §8, §9.1의 효력 B 행 | E5-A3 시작 |
| 7. 각 gate 승인 | 사용자가 E5-A3(§6.11 형식)와 이후 gate를 각각 별도로 승인한다 | 승인된 gate 하나의 실행. 수행 주체의 진입 판단(ERRATA-005 §9.4, ERRATA-006 §5.2, ERRATA-007 §5.1)을 거친다 | 다른 gate의 실행 |
| (FIX) | 실패 보고 뒤 각 FIX gate의 별도 승인 | 그 FIX의 단위 한도와 검사 횟수, 그 승인에서 정한 편집 범위를 그때 적용한다(§3.4, §4) | 다른 FIX, 자동 FIX |

- 순환 방지: Ce10 gate 수행에 필요한 조항(최초 생성 예외, 수행 주체, 커밋 예산, 단위 한도 900 s와 그 총계 반영, 승인 형식, 시각 관측, 진입 확인 규칙과 기대값)은 모두 단계 A0에서 효력이 생긴다. Ce10 고정은 Ce10 실행 근거의 선행 조건이 아니다.
- E5-A3, 편집 처리(§6.5–§6.7), STOP 종료 시각 관측 예외(§7), 후속 연결 변경(§8)은 단계 B에서 효력이 생긴다. 단계 B 뒤에도 각 gate 실행에는 별도 승인과 진입 판단이 필요하다.
- 조건 확정, 발행본 바이트 수락, Ce10 고정, 각 gate 실행 승인은 서로 대신하지 않는다.
- 기록 수락(§2.4, §2.6)과 새 실행 승인은 별개다. 바이트 수락은 기록의 수락이며 어떤 실행 승인도 아니다. 기록 수락은 향후 규칙의 면제가 아니다.

## 2. 승계 (단계 A0)

### 2.1 시간 기록

- 기존 10800 s 계정(누적 1334 s + U + T6, 잔여 9466 s − U − T6, U·T6 미측정)과 그 불확실성·차감 기록(T5 273 s 차감 포함), 14400 s 계정 기록을 그대로 보존한다(ERRATA-005 §3, ERRATA-008 §2.1, ERRATA-009 §2.1).
- E5 계정을 초기화하지 않고 승계한다. 과거 미측정 시간을 새로 확정하지 않는다.

| 항목 | 값 | 성격과 출처 |
|---|---|---|
| Ce5–Ce8 gate | 870 s | Codex 보고값(662 s)과 그 누적에서 도출한 값(208 s) (ERRATA-009 §2.1) |
| E5-A gate | 6095 s | Claude 실행·보고(CLAUDE_REPORTED, ERRATA-009 §2.1) |
| 최초 Ce9 gate | 900 s | 미측정 STOP의 회계상 차감(단위 한도 전체). 실제 소비 미측정 |
| 재개 Ce9 gate | 189 s | Codex 보고값 |
| E5-A2 gate | 10800 s | 미측정 STOP의 회계상 차감(단위 한도 전체). 실제 소비 미측정(§2.2) |
| **E5 누적 차감** | **18854 s** | 아래 두 부분의 합 |
| 보고 소비 부분 | 7154 s (= 870 + 6095 + 189) | 보고된 소비. Codex 보고값, 보고값에서 도출한 값, Claude 보고값이 섞여 있고 기존 불확실성(세션 기록 시각과 호출의 대응 판단 등)을 포함한다. 모두 독립적으로 실측한 값이 아니다 |
| 회계상 차감 부분 | 11700 s (= 900 + 10800) | 미측정 STOP 두 건의 회계상 차감. 실제 소비가 아니다 |
| 단계 B 기본 총계(ERRATA-009 단계 B + 대화 예외) | 47765 s | ERRATA-009 §3.3의 46865 s + 재개 Ce9 대화 예외 900 s. 계약 바이트는 바뀌지 않았다 |
| **기본 잔여** | **28911 s** | 47765 − 18854 |

- E5 누적 18854 s를 실측 소비로 표현하지 않는다. 회계상 차감을 환급하거나 실측값으로 바꾸지 않는다.
- 이 문서의 작성·검토·발행은 시간 계정에 넣지 않는다(ERRATA-005 §9.1).

### 2.2 E5-A2 경과와 결과 (CLAUDE_REPORTED)

- 승인: `GATE_AUTHORIZATION: DIAG-M20-DD-01 IMPLEMENTATION WO@ee677ccc… … ERRATA-009@76cd57d3d644922c25120ed7c0c813965ae701fa`, 필수 줄(`WO_*`–`ERRATA9_*`, `W_A0_*`, `W_G0_*`), `EXPECTED_HEAD 76cd57d3…`, `ROUND: E5-A2`. 승인 형식은 ERRATA-009 §11.5와 같았다.
- 시작 관측 2026-12-12T17:50:58Z(호출 1).
- 원문 읽기 13회(호출 2–6, 46–53)와 진입 대조 39개(호출 7–45, ERRATA-009 §7.3)를 했다. 진입 대조는 모두 기대값과 같았고 DENY는 없었다. 각 종료 코드는 `NOT_OBSERVED; INFERRED 0 (no tool error shown)`(ERRATA-004 §4.3 (b))이다.
- 호출 54: `C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py`에 H1을 적용하는 Edit. 결과 원문: `PreToolUse:Edit hook error: [timeout -k 1 8 "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe" "${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.py" || exit 2]: MoneyLab guard [worktree-detect]: worktree lookup failed and the path has a protected name`.
- 이 차단 뒤 추가 호출 없이 STOP했다. H2–H6, RUN-2 생성, 검사 전 관측, L0a, L1-pre, L1, L3a, L4a, L4b-A, L5a, A2 동결은 NOT_RUN이다.
- 검사 제출: pytest 0, ruff 0, mypy 0.
- 차단이 실행 전 단계(PreToolUse)에서 일어났으므로 편집은 적용되지 않은 것으로 본다. STOP 뒤 W_G를 다시 조회하지 않았으므로 이 판단은 미확인이다. Ce10 진입 측정(§5.2)이 이를 확인한다.
- 종료 관측: 하지 않았다(ERRATA-006 §4.3 넷째 항). 실제 소비는 미측정이며, 회계상 차감은 E5-A2 단위 한도 전체 10800 s다(ERRATA-005 §9.4, 사용자 확인).

### 2.3 차단 조사 결과 (읽기 전용, CLAUDE_REPORTED)

- 조사 대상: E5-A2 진입 A1에서 SHA-256이 `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`와 같았던 활성 guard 파일. 조사 시점에 해시를 다시 조회하지 않았다. guard를 실행하거나 import하지 않았다.
- 원문으로 확인한 판정 경로:
  - `ROOT = Path(__file__).resolve().parents[2]`(33행)는 `C:/MoneyLab-futval-v8-01-precheck`다.
  - Edit는 `WRITE_TOOLS`(50행)이므로 `decide`(635–652행)에서 `check_path`(91–107행)로 간다.
  - 대상 경로는 `ROOT` 밖이므로 `_relative`가 `None`이고(100–101행), `.claude` settings·hooks 패턴(104행)에 해당하지 않아 `_check_other_tree`(123–137행)로 간다.
  - `_check_other_tree`는 `_worktree_roots(root)`(110–120행: `git -C <ROOT> worktree list --porcelain -z`, `timeout=5`)를 부른다. 이 함수는 종료 코드가 0이 아니거나(114–115행) `worktree ` 레코드가 없으면(118–119행) `OSError`를 던진다. 5 s 초과의 `subprocess.TimeoutExpired`와 실행 파일 부재의 `FileNotFoundError`도 except 대상의 하위 클래스다(Python 일반 동작이며 guard 원문의 문장은 아니다).
  - 예외 분기(128–132행)는 전체 경로의 모든 접미 경로에 `_check_relative`를 적용하고, 하나라도 PASS가 아니면 DENY `worktree-detect` "worktree lookup failed and the path has a protected name"을 반환한다. 모두 PASS면 ASK다.
  - 접미 경로 `tests/test_agent_guard.py`는 `ASK_EDIT_FILES`(40–43행)에 있어 `_check_relative`가 ASK `protected-edit`(148–149행)를 반환한다. 따라서 조회 실패 상황에서 이 경로는 DENY가 된다.
  - 출력 형식은 `main`의 DENY 경로(665–667행: stderr `MoneyLab guard [rule]: reason`, 반환 2)와 같다. guard 예외 시 문구(`MoneyLab guard error (…)`, 662–664행)와 다르다.
- 정정된 분류(사용자 확정, 원문 그대로 보존): "하네스에는 hook error로 표시됐으나, guard 원문상 내부 worktree 조회 실패를 처리하는 분기에서 DENY를 반환했다. 최초 조회 실패 원인은 미확인이다."
- 조건부 판단(원문 근거, 실행 보장 아님): 조회가 성공하고 WT가 목록에 있으면 그 Edit은 WT 기준 상대 경로 `tests/test_agent_guard.py`로 판정되어 ASK `protected-edit`가 된다(133–137, 148–149행). 다음 호출이 그렇게 된다는 보장은 아니다.
- 별도 승인된 조회(각 1회, Bash 포그라운드):
  - `git -C C:/MoneyLab-futval-v8-01-precheck worktree list --porcelain -z`: 도구 오류 없이 레코드를 반환했다. `worktree C:/MoneyLab-diag-m20-dd-01 HEAD 76cd57d3d644922c25120ed7c0c813965ae701fa branch refs/heads/codex/diag-m20-dd-01` 레코드가 있었다. 종료 코드 `NOT_OBSERVED; INFERRED 0`, 경과 시간 `NOT_OBSERVED`(5 s 이내 여부 확인 불가), 원래 NUL 바이트는 표시만으로 확인할 수 없어 미확인. 레코드 수는 약 110개(눈으로 센 근사값).
  - `git --version`: `git version 2.56.0.windows.1`. 버전만으로 `-z` 지원을 확정하지 않는다.
- 한계: 이번 외부 조회는 hook 안 subprocess와 실행 환경(wrapper `timeout -k 1 8`, 환경 변수, 동시 부하)이 다를 수 있다. 외부 명령의 실행 시간과 guard 내부 subprocess의 실행 시간을 같은 값으로 보지 않는다. 이번 성공은 과거 실패 원인(비정상 종료, 레코드 없음, 시간 초과, 실행 파일 부재)을 구분하지 못하며, 다음 hook 내부 조회의 성공도 보장하지 않는다. 레코드 수를 시간 초과의 원인으로 결론 내리지 않는다.

### 2.4 E5-A2 절차 이탈·정정 기록 (보존)

| 항목 | 내용 | 분류 |
|---|---|---|
| 원문 읽기 순서 | 진입 조회 문자열을 원문 그대로 쓰기 위해 호출 2–6에서 ERRATA-004·006·007·008을 진입 대조 전에 읽었다. ERRATA-009 §7.4의 순서(1. 진입 대조, 2. 원문 읽기)와 다르다 | 순서 차이(기록 보존). 사용자 확인은 향후 순서 규칙의 면제가 아니다. 이 문서는 E5-A3의 순서를 §6.3으로 다시 정한다 |
| 호출 3 | 제목 패턴 Grep의 일치 0건은 정상 결과로 보고 패턴을 바꿔 다시 조회했다 | 오류 아님(기록) |
| STOP 보고의 분류 | 최초 STOP 보고는 "hook 오류에 의한 즉시 종료"로 적었다 | 정정: §2.3의 정정된 분류. 원 보고는 삭제하거나 바꾸지 않는다. 정정으로 STOP이 해제되거나 FIX 대상이 되지 않는다 |

### 2.5 처리 분류

- E5-A2는 즉시 종료 사유로 종료했다(ERRATA-009 §7.5, §13). 일반 FIX(E5-A2-FIX)로 연결하지 않는다. 이 차단은 FIX로 해소되지 않는다.
- E5-A2의 회계상 차감(10800 s), 검사 제출 0/0/0, 차단 기록, 정정 기록을 승계하고 복구·소급 변경하지 않는다.
- 현재 worktree 조회 성공은 E5-A2 STOP을 해제하지 않고 Edit 재시도를 허용하지 않는다.
- E5-A2-FIX(7200 s, +2/+1/+2)는 열리지 않았으며 E5-A3으로 승계되지 않는다. E5-A2의 미사용 검사 횟수는 실행 권한이 아니다.
- 계속은 E5-A3(§6)로만 하며, 단계 B 효력과 별도 승인이 필요하다.

### 2.6 ERRATA-010 작성·확인 과정 기록 (보존, CLAUDE_REPORTED)

- 초안(`C:/mltmp/diag-m20-dd-01-review/ERRATA-010.PROPOSED.md`) 작성:
  - 대상 부재 확인(Python `os.path.exists`, `exists False`) 뒤 원문을 대조했다(호출 2–14).
  - `open(path, 'xb')`로 자리표시 한 줄만 담은 새 파일을 만들고, Read 뒤 Edit 1회로 그 줄을 본문으로 바꿨다. 본문을 Bash 명령에 직접 넣지 않은 이유는 보호 경로 문자열과 쓰기 구문을 한 명령에 섞지 않기 위해서다. 전체 본문을 `xb`로 한 번에 쓴 것이 아니다.
  - 1차 전체 읽기에서 불일치 2건을 찾아 Edit 3회로 고쳤다. (1) §6.4 표의 "ERRATA-009 §7.3 대비" 열에서 F2–F8·F10·C20 행의 `같음`이 "윗행과 같음"의 뜻으로 쓰여, 같은 열의 "ERRATA-009와 같음"과 뜻이 섞였다. 실제로는 자리표시자가 값으로 바뀐 행이므로 그렇게 고쳤다(Edit 2회). (2) §9.1 첫 행의 대상 조항을 "ERRATA-009 §3.2·§3.3"으로 적었으나 47765 / 58565는 §3.3·§3.4(단계 B와 FIX 포함 최대)에 대화 예외를 더한 값이므로 고쳤다(Edit 1회).
  - 이어 작성 과정 기록을 더하는 Edit 1회를 했고, 마지막 수정 뒤 전체를 다시 읽었다. 결과: SHA-256 `4fdb008c9277dabf552c7867577b66f2cc512853199afaa3b1ed488110047744`, 68573 bytes, LF 713, CR 0, BOM 없음, 끝 개행 1개, `STATUS:` 1줄.
  - 절차 이탈: 호출 30(초안 101–200행 Read)을 순번·목적·대상 사전 안내 없이 보냈다. 읽기 전용이며 결과에 영향은 없었다. 초안 본문에는 적지 않았다.
- 이 최종 검토본의 첫 작성 시도(값 검색, 작성 없이 STOP):
  - 승인된 보완 중 W_A0·W_G0의 LF·CR·BOM·보조 blob 값이 대화 맥락에 없어, 세션 기록 파일을 읽기 전용 Grep 6회로 검색했다. Ce9 인계 보고 원문은 찾지 못했다(W_A0 값이 처음 나타난 곳은 E5-A2 승인 메시지였다). 다른 과거 작업의 일치 결과는 출처로 쓰지 않았다. 파일을 쓰지 않고 STOP했다.
  - 절차 이탈: (1) 기준 식별값·대상 부재 확인 전에 세션 기록을 검색했다(순서 변경). (2) 호출 6(일치 건수 조회)을 사전 안내 없이 보냈고, 검색 범위가 판별에 쓸 수 없을 만큼 넓었다(4954건).
  - 사용자가 위 경과와 두 이탈을 기록으로 수락하고, 값을 "Codex의 Ce9 gate 진입 측정 및 사후 불변 확인 보고값"으로 전달했다. 이 수락은 향후 규칙 면제나 다른 STOP 사유의 해제가 아니다.
- 이 최종 검토본 작성:
  - 기준 초안의 SHA-256·크기가 승인값과 같고 대상이 없음을 확인한 뒤, 전체 본문을 준비해 Write 도구 호출 1회로 새 파일을 만들었다.
  - Bash `open(..., 'xb')`를 쓰지 않은 이유: 본문에 보호 경로 문자열이 많아 쓰기 구문과 한 Bash 명령에 섞지 않기 위해서다.
  - Write 도구의 덮어쓰기 방지는 "이 세션에서 읽지 않은 기존 파일은 덮어쓰지 못한다"는 도구 규칙에 따른 것이며 `xb`와 같은 원자적 보장은 아니다. 직전 부재 확인과 대상 미열람으로 보완했다.
  - 작성 뒤 수정이 있으면 그 내역은 채팅 보고에 적는다.

## 3. 시간 설계 (조건 확정 내용. 효력은 §1.1의 단계를 따르며, 이 문서 작성으로 적용되지 않고 충분성을 보장하지 않는다)

### 3.1 출발점

- 기존 E5 누적 차감 18854 s, 단계 B 기본 총계 47765 s, 기본 잔여 28911 s(§2.1).
- 이 문서의 작성·발행으로 새 총계를 적용하지 않는다. 바이트 수락 전까지 현재 계정(누적 18854 s, 기본 잔여 28911 s)이 그대로다.
- 47765 s의 후속 배분 구성(ERRATA-009 §3.3 + 대화 예외): Ce9 1800(900 + 900) + E5-A2 10800 + E5-B 10800 + E5-C 7200 + PRECOMMIT_AUDIT·인계 600 + Codex 커밋 전 확인 600 + COMMIT 900 + CLEAN_COMMIT_E2E 8100 = 40800 s, 여기에 E5-A까지의 보고 소비 6965 s를 더해 47765 s.
- 이 가운데 종료된 회차: Ce9(배정 1800, 차감 900 + 189 = 1089, 미사용 711), E5-A2(배정 10800, 회계상 차감 10800, 미사용 0).
- 유지하는 후속 배분: E5-B 10800 + E5-C 7200 + PRECOMMIT_AUDIT·인계 600 + Codex 커밋 전 확인 600 + COMMIT 900 + CLEAN_COMMIT_E2E 8100 = 28200 s. 확인: 기본 잔여 28911 = 28200 + 711.

### 3.2 단계 A0 (발행본 바이트 수락 뒤)

```text
기본 총계          = 47765 + 900 = 48665 s
FIX 포함 최대 총계 = 58565 + 900 = 59465 s
  (58565 = 47765 + E5-A2-FIX 7200 + E5-B-FIX 3600, ERRATA-009 §3.4 + 대화 예외)
Ce10 전 기본 잔여  = 48665 − 18854 = 29811 s
Ce10 뒤 기본 잔여  = 48665 − 18854 − c10
c10 = Ce10 gate 실제 소비. 미측정 STOP이면 회계상 차감(900 s)
```

- Ce10 단위 한도는 900 s다. 단계 A0에서 바뀌는 것은 Ce10 900 s 추가 하나뿐이다. 기존 단위 한도와 E5-A2의 종료 상태는 그대로다.
- 단계 A0의 FIX 포함 최대 총계에 남은 E5-A2-FIX 7200 s는 산식상 이월일 뿐이다. E5-A2는 FIX 없이 종료했으므로(§2.5) 이 항은 실행 권한이 아니며, 단계 B에서 E5-A3-FIX로 바뀐다(§3.4).

### 3.3 단계 B (Ce10 사후 조건 충족 뒤)

| 단위 | 기존 배정 | 단계 B 배정 | 구분 |
|---|---|---|---|
| Ce5–Ce8, E5-A | 소비 870 + 6095만 남김 | 같음 | 종료(ERRATA-009 §3.3) |
| Ce9 (Codex) | 1800 | 차감 1089(900 회계상 + 189 보고)만 남김, 미사용 711 소멸 | 종료 |
| E5-A2 (Claude) | 10800 | 회계상 차감 10800만 남김(미사용 0) | 종료 |
| Ce10 (Codex) | — | 900 | 신규(단계 A0에서 이미 반영, 중복 가산 없음) |
| E5-A3 (Claude) | — | 10800 | 신규 회차 |
| E5-B, E5-C, PRECOMMIT_AUDIT·인계, Codex 커밋 전 확인, COMMIT, CLEAN_COMMIT_E2E | 28200 | 28200 | 유지 |

```text
후속 배분 = Ce10 900 + E5-A3 10800 + 유지 28200 = 39900 s
기본 총계 = 18854 + 39900 = 58754 s
기본 잔여 = 58754 − 18854 − c10 (Ce10 비용은 후속 배분 39900에 한 번만 들어 있다)

증가분 분해 (단계 A0 48665 대비 +10089 s)
  신규 회차 E5-A3                +10800
  재개 Ce9 미사용 소멸             −711
  합계                           +10089
```

- 재개 Ce9의 미사용 711 s 소멸은 단계 B의 재배정이다. 종료된 gate의 한도를 다른 단위로 옮기지 않는다는 원칙(ERRATA-008 §3, ERRATA-009 §3.1)을 따른 것이며, 과거 실제 소비·회계상 차감의 환급이 아니다.
- 단계 A0의 48665 s와 단계 B의 58754 s는 같은 Ce10 900 s를 포함한다. 단계 B로 넘어갈 때 Ce10을 다시 더하지 않는다.
- Codex 구현 검토(선택)에는 시간을 배분하지 않는다. 수행하려면 ERRATA-005 §7.1 2의 시간 추가 승인이 먼저 필요하다.

### 3.4 FIX 분기

| FIX | 단위 한도 | 적용 |
|---|---|---|
| E5-A3-FIX | 7200 s (편집 + A-부분검사 전체 재실행) | 계약상 조건부 선택지. 실패 보고 뒤 별도 승인 때만 기본 총계에 더한다. 실제 실행과 구체적인 편집 범위는 그 승인에서 정한다. E5-A2-FIX의 승계가 아니다 |
| E5-B-FIX | 3600 s | 같음(ERRATA-009 §3.4 유지) |
| E5-C-FIX | 없음 | ERRATA-009 §3.4 유지. C 실패는 STOP, 계속하려면 새 ERRATA |

```text
A3-FIX만 승인    : 58754 + 7200        = 65954 s
B-FIX만 승인     : 58754 + 3600        = 62354 s
둘 다 승인(최대) : 58754 + 7200 + 3600 = 69554 s
```

- 단계 B에서 E5-A2-FIX 항은 없어진다(E5-A2는 FIX 없이 종료).
- 자동 FIX와 C-FIX는 허용하지 않는다.
- FIX 포함 최대 총계는 상한이며 실행 권한이 아니다.

### 3.5 산식과 차감

```text
gate 소비 = 종료 관측 − 시작 관측 + 1 s
E5 누적   = 18854 + c10 + Σ(이후 각 gate 소비)
기본 잔여 = (효력 단계의 기본 총계) − E5 누적
```

- 실패·중단·위반으로 소비한 시간을 복구하거나 소급 변경하지 않는다. 미측정 STOP은 ERRATA-005 §9.4 그대로 실제 소비(미측정), 측정 불확실성, 회계상 차감(단위 한도 전체)을 구분한다. E5-A3 편집 단계 STOP의 종료 시각 관측은 §7의 예외를 따른다.
- 단위 한도는 다른 단위로 옮기지 않는다. 남은 시간은 실행 권한이 아니다.
- 시험 시간(pytest 요약), 검사 실행 시간(ruff·mypy), 진입·동결·감사·인계 시간을 보고에서 구분한다. gate 소비만 계정에 차감한다.

## 4. 검사 횟수 예산 (단계 B, 조건 확정 내용)

- 횟수는 pytest·ruff·mypy **호출(제출)** 수다. 한 호출 안의 시험 함수 수나 매개변수 사례 수와 혼동하지 않는다.

| 구분 | pytest | ruff | mypy | 상태 |
|---|---|---|---|---|
| 기존 제출 소비 (E5-A) | 1 (제출 1, 실행 확인 1) | 0 | 0 | 복구하지 않음 |
| 기존 제출 소비 (E5-A2) | 0 | 0 | 0 | 기록 보존. 미사용 횟수는 실행 권한이 아니다 |
| E5-A3: L1-pre, L1 / L3a / L4a, L4b-A | 2 | 1 | 2 | 새 요청 |
| E5-B: L2 / L3b / L4b | 1 | 1 | 1 | 후속(ERRATA-009 §4.1 유지) |
| E5-C: L1, L2 / L3 두 명령 / L4a, L4b | 2 | 2 | 2 | 후속(유지) |
| CLEAN_COMMIT_E2E: 전체 L0–L5 | 2 | 2 | 2 | 후속(유지) |
| **기본 경로 합계 (기존 소비 포함)** | **8** | **6** | **7** | |
| E5-A3-FIX (A-부분검사 전체 재실행) | +2 | +1 | +2 | 실패 보고 뒤 별도 FIX 승인 때만 |
| E5-B-FIX | +1 | +1 | +1 | 실패 보고 뒤 별도 FIX 승인 때만 |
| **해당 FIX 모두 포함 최대치** | **11** | **8** | **10** | |

```text
fA3, fB ∈ {0, 1} (각 FIX가 별도 승인돼 열린 경우 1)
pytest 상한 = 1 + 0 + (1+fA3)·2 + (1+fB)·1 + 2 + 2
ruff   상한 = 0 + 0 + (1+fA3)·1 + (1+fB)·1 + 2 + 2
mypy   상한 = 0 + 0 + (1+fA3)·2 + (1+fB)·1 + 2 + 2
기본 8/6/7, A3-FIX만 10/7/9, B-FIX만 9/7/8, 둘 다 11/8/10
```

- 수치가 ERRATA-009 §4.1과 같은 것은 E5-A2의 미사용 횟수를 옮긴 결과가 아니다. E5-A3의 횟수는 새로 요청하는 횟수다.
- 상한은 추가 실행 권한이 아니다(ERRATA-005 §8.3). 소비는 실제로 실행한 호출만 센다. 제출 소비와 실제 실행 여부(`실행 확인`, `미실행 확인`, `미확인`)를 따로 보고한다(ERRATA-007 §5.3).
- 재개방 비용 참고 계산(ERRATA-009 §4.2)은 "A-부분검사"를 E5-A3의 A-부분검사로, "E5-A2-FIX"를 "E5-A3-FIX"로 읽어 유지한다. 실행 권한·기본 예산·시간·상한을 추가하지 않는다.

## 5. Ce10 gate (`ERRATA10_FIX`, 단계 A0, Codex 수행)

### 5.1 범위와 예산

- Ce10은 ERRATA-010 배치용 계약 커밋이다. 구현 커밋이 아니다.
- PROTECTED 예외: 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-010.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 수행 주체: Codex. 커밋 예산: Ce10 최대 1회. 수정 예산 없음. 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: 단위 한도 900 s(§3.2). 시각 관측은 ERRATA-005 §9.3의 Codex 방법(PowerShell `(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')` 독립 호출)을 따른다.
- 진입 측정: Ce10 진입 확인과 사후 확인에서 W_A·W_G를 읽기 전용으로 측정한다. 파일을 고치지 않는다. 측정값은 기대값과의 대조에만 쓰며 새 기준이 아니다(§5.2).
- 이 조항은 Ce10 gate 실행 승인이 아니다. Ce10 gate는 단계 A0 효력 뒤 §5.5 형식의 별도 승인으로만 수행한다.

### 5.2 진입 조건 (배치 전)

- HEAD = Ce9 `76cd57d3d644922c25120ed7c0c813965ae701fa`, HEAD tree = `dfe7bc86072f5b4c52febc44e59252983ec0e756`, `cat-file -p HEAD` header의 `parent` 행이 정확히 하나이고 값 = Ce8 `d2406b0a766ad19b444d2ee372e5aa0173a1e1f1`, branch `codex/diag-m20-dd-01`, index 비어 있음.
- status는 ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_explore_1m.py`, ` M tests/test_metrics.py` 4줄뿐이고 untracked 없음. `tests/test_agent_guard.py`는 status에 없어야 한다.
- 배치 대상 `docs/tasks/DIAG-M20-DD-01/ERRATA-010.md`가 없음.
- 기존 계약 10개 불변: HEAD tree의 `docs/tasks/DIAG-M20-DD-01/`가 정확히 10항목이고 blob·크기가 다음과 같다. `ERRATA-001.md` `90cca41236652ae30ad69fa6fa4e0a610d7f9255` 27559, `ERRATA-002.md` `b9eb7a7c963ce67b30b468e3f443d5da7e643838` 38307, `ERRATA-003.md` `3e7af268a80f6e623dbc83cac4e7270e5e0488e3` 38000, `ERRATA-004.md` `4a32fbf4da96271db25f11561d952ae2ee3e50be` 46009, `ERRATA-005.md` `38755a8797b06b5e70a7db59855ca20ab5486d78` 54410, `ERRATA-006.md` `1470970798897a7c864642cf1bec0aee16559821` 30642, `ERRATA-007.md` `26c8464e5adcc3480b70ba721c137e7a46e1b723` 46916, `ERRATA-008.md` `67e3e42a28bfca0120c6202149bf26ccfca347bb` 37122, `ERRATA-009.md` `c5c358048a07eaeb3d2bf2785cd68cd6b8d8bda7` 80462, `WORK_ORDER.md` `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891` 86441.
- W_A·W_G 재측정과 기대값: 네 W_A 파일과 W_G를 원바이트로 측정하고 Ce9 인계값(메타데이터)을 기대값으로 대조한다.

| 파일 | SHA-256 | 바이트 | LF | CR | BOM | RAW_BLOB |
|---|---|---|---|---|---|---|
| `src/moneylab/backtest/explore_1m.py` | `7d9064d91dc60744b060aaaf3a2ed609b387886c12affe5a122bcd3de8464e3d` | 99511 | 1880 | 1880 | 없음 | `bd79357bf37ef65a02a0e2807b13125c940600bd` |
| `src/moneylab/analytics/metrics.py` | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` | 16090 | 401 | 401 | 없음 | `fe48bcbd9c2d273117f49a8fc5996f6c3633f8a8` |
| `tests/test_explore_1m.py` | `a4f257b2bbf30d900b5945b854afe021ddd48c51c2b7ec4efd10850dc4630a3d` | 81001 | 1610 | 1610 | 없음 | `9abcfc4c2790ee74d9420da825f56cc6de901b5c` |
| `tests/test_metrics.py` | `e82ec739989d65b26b8f9302ed48431525afafe250c4799e5af3eda56faebc04` | 6386 | 154 | 154 | 없음 | `15c8fb5788c19d9b5dc5df48174e2183926caf35` |
| `tests/test_agent_guard.py` (W_G) | `6c03798f2de4512ebf02b93af36ef951a8ba1c1ed91a0b319d6f2fcfa818ba0a` | 68107 | 1262 | 1262 | 없음 | `c731f405b58249795b2191b4a1bd723c0edd9bb1` |

  - W_G의 HEAD tree blob 기대값: `8d601daf657903836155d07230ba868dd377f81d`. W_G와 HEAD blob의 관계 기대값: `EOL_ONLY_DIFF`, 단독 CR 없음.
  - 출처: Codex의 Ce9 gate 진입 측정 및 사후 불변 확인 보고값, 사용자 전달(§0). E5-A2 STOP 이후 불변을 새로 검증한 값이 아니다. 이 대조가 그 첫 확인이다.
  - 차단된 Edit 뒤 변경이 없었을 것으로 예상한다는 이유로 기대값을 비워 두거나 새 측정값을 자동 수락하지 않는다.
- 배치 원본(수락된 발행본)의 원바이트 SHA-256·바이트 = `ERRATA10_SHA256`·`ERRATA10_BYTES`.
- 활성 guard·settings가 ERRATA-004 §4.2 A1·A2 기대값과 같음(guard `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`, settings `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e`).
- 하나라도 다르면(기존 승인에 없는 차이 포함) 기준을 갱신하지 않고, 덮어쓰거나 고치지 않고 STOP한다.

### 5.3 배치·stage·커밋

1. 배치: 수락된 발행본 바이트 그대로 대상 경로에 새 파일 전용 방식으로 둔다. 대상이 이미 있으면 STOP한다.
2. 배치 직후 확인: status = §5.2의 ` M` 4줄 + `?? docs/tasks/DIAG-M20-DD-01/ERRATA-010.md` 1줄, 배치 파일의 원바이트 SHA-256·바이트 = `ERRATA10_SHA256`·`ERRATA10_BYTES`. 다르면 고치지 않고 STOP한다.
3. stage: 그 경로 하나만 경로를 명시해 `git add`한다(`git add .`, `git add -A` 금지).
4. staged 검사: `diff --cached --name-status` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-010.md` 한 줄, `diff --cached --check` 통과, staged blob = `ERRATA10_BLOB`.
5. 커밋 1회. 메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-010`.

### 5.4 사후 조건과 인계

- HEAD = `<Ce10>`. `cat-file -p <Ce10>` header의 `parent` 행이 정확히 하나이고 값이 Ce9 `76cd57d3d644922c25120ed7c0c813965ae701fa`.
- `diff-tree Ce9 Ce10` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-010.md` 한 줄.
- Ce10 tree의 committed blob: `ERRATA-010.md` = `ERRATA10_BLOB`. 기존 계약 blob 10개(§5.2) 불변. `tests/test_agent_guard.py`의 committed blob = `8d601daf657903836155d07230ba868dd377f81d`(Ce10은 이 파일을 바꾸지 않는다).
- status ` M` 4줄(§5.2), untracked 없음, index 비어 있음, W_G는 status에 없음.
- W_A·W_G 원바이트의 SHA-256·바이트·LF·CR·BOM·RAW_BLOB이 진입 측정값과 같고, 그 값이 §5.2 표와 같음. W_G와 HEAD blob의 관계 `EOL_ONLY_DIFF`, 단독 CR 없음 유지.
- 활성 guard·settings 불변.
- 인계 보고: `<Ce10>`, `<CE10_TREE>`, `<c10>`(시작·종료 UTC), W_A·W_G 측정값(SHA-256·바이트·LF·CR·BOM·RAW_BLOB, W_G의 HEAD blob과 관계). 이 측정값은 W_A0·W_G0의 재확인이며 새 기준값이 아니다.
- 실패 시 amend, reset, 복원, 재커밋으로 정리하지 않는다. 현재 상태와 기록을 보존하고 STOP한다.

### 5.5 Ce10 gate 승인 형식 (단계 A0)

첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 ERRATA10_FIX WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e ERRATA-008@d2406b0a766ad19b444d2ee372e5aa0173a1e1f1 ERRATA-009@76cd57d3d644922c25120ed7c0c813965ae701fa
```

첫 줄 뒤의 필수 줄(ERRATA-009 §10.5의 줄 전체에서 `ERRATA9_*`를 발행본 값으로 바꾸고 `ERRATA10_*`를 더한 것):

```text
WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
WO_BYTES: 86441
ERRATA_SHA256: cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0
ERRATA_BYTES: 27559
ERRATA_BLOB: 90cca41236652ae30ad69fa6fa4e0a610d7f9255
ERRATA2_SHA256: 70ee43fc0affe6a176d4a8f3b4ff23cb9ac93b79abbac7704c7167eff72b5f7f
ERRATA2_BYTES: 38307
ERRATA2_BLOB: b9eb7a7c963ce67b30b468e3f443d5da7e643838
ERRATA3_SHA256: dfd8d179054cc4303c7ff8413f90166817051716157a1dc7a0435babefb64a6b
ERRATA3_BYTES: 38000
ERRATA3_BLOB: 3e7af268a80f6e623dbc83cac4e7270e5e0488e3
ERRATA4_SHA256: 4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc
ERRATA4_BYTES: 46009
ERRATA4_BLOB: 4a32fbf4da96271db25f11561d952ae2ee3e50be
ERRATA5_SHA256: d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef
ERRATA5_BYTES: 54410
ERRATA5_BLOB: 38755a8797b06b5e70a7db59855ca20ab5486d78
ERRATA6_SHA256: d53d65eac8773ed13b99aa374c90274ea274026c46c92c05de86af48e378ac81
ERRATA6_BYTES: 30642
ERRATA6_BLOB: 1470970798897a7c864642cf1bec0aee16559821
ERRATA7_SHA256: 110f5ad413981ad1dda9db064e2b5a36739d4d017f91ca073e78a99a7f35ca24
ERRATA7_BYTES: 46916
ERRATA7_BLOB: 26c8464e5adcc3480b70ba721c137e7a46e1b723
ERRATA8_SHA256: e465057bd9c4fdfbbea44c3cf134d871be2706a4e0b64d1d8a9960191e793b12
ERRATA8_BYTES: 37122
ERRATA8_BLOB: 67e3e42a28bfca0120c6202149bf26ccfca347bb
ERRATA9_SHA256: 0ead0cbf76c8216f486a5a035ac8057f9bed224365a169ec88cbcfd9260443f0
ERRATA9_BYTES: 80462
ERRATA9_BLOB: c5c358048a07eaeb3d2bf2785cd68cd6b8d8bda7
ERRATA10_SHA256: <ERRATA10_SHA256>
ERRATA10_BYTES: <ERRATA10_BYTES>
ERRATA10_BLOB: <ERRATA10_BLOB>
EXPECTED_HEAD: 76cd57d3d644922c25120ed7c0c813965ae701fa
```

- 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.
- Ce10 gate 승인과 이후 승인의 `ERRATA10_*` 값은 같아야 한다.

## 6. E5-A3 (단계 B, Claude)

### 6.1 범위

- E5-A3은 E5-A2의 FIX가 아니라 새 회차다. E5-A2의 STOP, 회계상 차감, 차단·정정 기록을 승계하고 해제하지 않는다.
- 현재 미동결 구현(E5-A 편집 결과, W_A0)을 보존한 상태에서 진입 대조 뒤 진행한다. E5-A의 L1 결과와 E5-A2의 진입 결과를 E5-A3의 통과 근거로 쓰지 않는다.
- 허용: ERRATA-009 §6.1의 `COLUMNS` 적용, ERRATA-009 §6.2의 허용 hunk(H1–H6)를 §6.5의 단일 Edit으로 적용, A-부분검사 전체, A3 동결 보고.
- 허용하지 않음: 네 구현 파일(W_A) 변경, 그 밖의 파일 변경, CODE_ROOT 작성, FIX, B, Edit 재시도, guard·settings·hook 변경, 권한 확인을 위한 시험 Edit·프로브·guard 실행.
- 실패하면 STOP한다. 수정·재시험 권한과 상한은 실패 보고 뒤 E5-A3-FIX의 별도 승인 사항이다(§3.4, §4, §10).

### 6.2 시간과 관측

- 단위 한도 10800 s. 계획값(구속 한도 아님): 진입 대조·읽기·편집·TEST 생성 3600 s, 검사·동결 보고 확보분 7200 s.
- 관측(최대 3회, `date -u +%Y-%m-%dT%H:%M:%SZ` 독립 호출): 시작(첫 도구 호출) → 검사 전(마지막 준비 호출 뒤, 첫 L0a 호출 직전) → 정상 종료. 편집 단계 STOP에서는 §7의 종료 시각 관측 1회가 정상 종료 관측을 대신한다(최대 3회 안).
- 검사 전 판단: A3 잔여 = 10800 − (검사 전 관측 − 시작 관측 + 1 s). A3 잔여 < 7200 s이면 검사를 시작하지 않고 STOP한다(시간 부족 예상, 즉시 종료 사유).
- 7200 s는 계획상 확보분이며 충분성이 검증된 값이 아니다. 사용량 제한 대기와 한도 뒤 대기는 소비에 포함한다.

### 6.3 실행 순서

`<PY>` = `C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`, `<WT>` = `C:/MoneyLab-diag-m20-dd-01`, `<TEST>` = `C:/mltmp/diag-m20-dd-01-test/RUN-2`.

1. 승인 형식 확인(§6.11, 도구 호출 없음).
2. 시작 관측(첫 도구 호출).
3. 지정 조회 문자열표 읽기: WT에 배치된 `docs/tasks/DIAG-M20-DD-01/ERRATA-010.md`의 §6.4만 Read·Grep으로 읽는다.
4. 진입 대조 41개(§6.4).
5. 나머지 필요한 원문 읽기(Read·Grep만): `tests/test_agent_guard.py`의 §6.5 치환 범위, 필요한 계약 조항.
6. H1–H6 단일 Edit(§6.5)와 그 결과 처리(§6.6).
7. 적용 확인: 치환 범위의 Read 1회로 H1–H6이 들어갔고 범위 안의 나머지 문장이 그대로인지 확인한다.
8. TEST 생성: `mkdir C:/mltmp/diag-m20-dd-01-test/RUN-2` (`-p` 없이). 이미 있으면 실패하며, 기존 `RUN-2`를 재사용하거나 삭제하지 않고 STOP한다. `RUN-1`은 보존한다.
9. 검사 전 관측과 판단(§6.2).
10. L0a(폭 확인 포함) → L1-pre → L1 → L3a → L4a → L4b-A → L5a(§6.8).
11. A3 동결 조회와 보고(§6.10), 정상 종료 관측.

- 3단계의 문자열표 읽기는 진입 대조 문자열을 원문 그대로 확보하기 위한 지정 선행 읽기이며 순서 위반이 아니다. 3단계에서 §6.4 밖을 읽지 않는다. 그 밖의 원문 읽기는 5단계에서 한다.
- 이 순서는 ERRATA-009 §7.4의 1–2단계 순서를 E5-A3에 한해 대체한다.
- `RUN-2`: E5-A2는 TEST 생성 전에 STOP했으므로 `RUN-2`를 만들지 않았다(CLAUDE_REPORTED, 그 뒤 재확인하지 않음). ERRATA-005 §8.1의 `RUN-<n>` 규칙에서 쓰이지 않은 다음 번호다.

### 6.4 진입 조회 문자열표 (41개)

- 조회 문자열과 실행 조건(ERRATA-004 §4.1)은 바꾸지 않는다. 아래 "실행 문자열"은 출처 원문과 글자 그대로 대조한 것이다. 새 문자열은 C21·C22뿐이다. ERRATA-007 §4의 CWD 형식은 이 조회에 적용하지 않는다.
- 출처 행 번호는 WT 계약 사본(ERRATA-004·006·007·008)과 ERRATA-009 발행본 사본 기준이다.

| ID | 실행 문자열 | 출처 | Ce10 이후 기대값 | ERRATA-009 §7.3 대비 |
|---|---|---|---|---|
| G1 | `git -C C:/MoneyLab-diag-m20-dd-01 rev-parse HEAD` | ERRATA-004 §4.2 172행 | `<Ce10>` | 기대값 변경 |
| G2 | `git -C C:/MoneyLab-diag-m20-dd-01 rev-parse "HEAD^{tree}"` | ERRATA-004 §4.2 173행 | `<CE10_TREE>` | 기대값 변경 |
| G3 | `git -C C:/MoneyLab-diag-m20-dd-01 branch --show-current` | ERRATA-004 §4.2 174행 | `codex/diag-m20-dd-01` | 같음 |
| G4 | `git -C C:/MoneyLab-diag-m20-dd-01 cat-file -p HEAD` | ERRATA-004 §4.2 175행 | 첫 빈 줄 이전 header의 `parent` 행이 정확히 하나, 값 = Ce9 `76cd57d3d644922c25120ed7c0c813965ae701fa`. 메시지 본문의 문자열은 세지 않는다 | 기대값 변경 |
| G5 | `git -C C:/MoneyLab-diag-m20-dd-01 diff --cached --name-status` | ERRATA-004 §4.2 176행 | 출력 없음 | 같음 |
| G6 | `git -C C:/MoneyLab-diag-m20-dd-01 status --porcelain=v1 --untracked-files=all` | ERRATA-004 §4.2 177행 | ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_explore_1m.py`, ` M tests/test_metrics.py` 정확히 4줄, untracked 없음 | 같음(ERRATA-009 §7.3) |
| F1 | `sha256sum C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py` | ERRATA-004 §4.2 178행 | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` | 자리표시자를 W_A0 값으로 |
| F2 | `wc -c C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py` | ERRATA-004 §4.2 179행 | `16090` | 자리표시자를 W_A0 값으로 |
| F3 | `sha256sum C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py` | ERRATA-004 §4.2 180행 | `7d9064d91dc60744b060aaaf3a2ed609b387886c12affe5a122bcd3de8464e3d` | 자리표시자를 W_A0 값으로 |
| F4 | `wc -c C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py` | ERRATA-004 §4.2 181행 | `99511` | 자리표시자를 W_A0 값으로 |
| F5 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py` | ERRATA-004 §4.2 182행 | `a4f257b2bbf30d900b5945b854afe021ddd48c51c2b7ec4efd10850dc4630a3d` | 자리표시자를 W_A0 값으로 |
| F6 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py` | ERRATA-004 §4.2 183행 | `81001` | 자리표시자를 W_A0 값으로 |
| F7 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py` | ERRATA-004 §4.2 184행 | `e82ec739989d65b26b8f9302ed48431525afafe250c4799e5af3eda56faebc04` | 자리표시자를 W_A0 값으로 |
| F8 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py` | ERRATA-004 §4.2 185행 | `6386` | 자리표시자를 W_A0 값으로 |
| F9 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py` | ERRATA-009 §7.3 425행 | `6c03798f2de4512ebf02b93af36ef951a8ba1c1ed91a0b319d6f2fcfa818ba0a` | 자리표시자를 W_G0 값으로 |
| F10 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py` | ERRATA-009 §7.3 426행 | `68107` | 자리표시자를 W_G0 값으로 |
| T1 | `git -C C:/MoneyLab-diag-m20-dd-01 ls-tree -l HEAD docs/tasks/DIAG-M20-DD-01/` | ERRATA-004 §4.2 186행 | 정확히 11항목: §5.2의 10항목 + `ERRATA-010.md` `<ERRATA10_BLOB>` `<ERRATA10_BYTES>` | 기대값 변경(10 → 11항목) |
| C1 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md"` | ERRATA-004 §4.2 187행 | `f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d` | 같음 |
| C2 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md"` | ERRATA-004 §4.2 188행 | `86441` | 같음 |
| C3 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-001.md"` | ERRATA-004 §4.2 189행 | `cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0` | 같음 |
| C4 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-001.md"` | ERRATA-004 §4.2 190행 | `27559` | 같음 |
| C5 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-002.md"` | ERRATA-004 §4.2 191행 | `70ee43fc0affe6a176d4a8f3b4ff23cb9ac93b79abbac7704c7167eff72b5f7f` | 같음 |
| C6 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-002.md"` | ERRATA-004 §4.2 192행 | `38307` | 같음 |
| C7 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-003.md"` | ERRATA-004 §4.2 193행 | `dfd8d179054cc4303c7ff8413f90166817051716157a1dc7a0435babefb64a6b` | 같음 |
| C8 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-003.md"` | ERRATA-004 §4.2 194행 | `38000` | 같음 |
| C9 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-004.md"` | ERRATA-004 §4.4 224행 | `4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc` | 같음 |
| C10 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-004.md"` | ERRATA-004 §4.4 225행 | `46009` | 같음 |
| C11 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-005.md"` | ERRATA-006 §7.5 345행 | `d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef` | 같음 |
| C12 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-005.md"` | ERRATA-006 §7.5 346행 | `54410` | 같음 |
| C13 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-006.md"` | ERRATA-006 §7.5 347행 | `d53d65eac8773ed13b99aa374c90274ea274026c46c92c05de86af48e378ac81` | 같음 |
| C14 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-006.md"` | ERRATA-006 §7.5 348행 | `30642` | 같음 |
| C15 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-007.md"` | ERRATA-007 §10.5 485행 | `110f5ad413981ad1dda9db064e2b5a36739d4d017f91ca073e78a99a7f35ca24` | 같음 |
| C16 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-007.md"` | ERRATA-007 §10.5 486행 | `46916` | 같음 |
| C17 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-008.md"` | ERRATA-008 §8.5 377행 | `e465057bd9c4fdfbbea44c3cf134d871be2706a4e0b64d1d8a9960191e793b12` | 같음 |
| C18 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-008.md"` | ERRATA-008 §8.5 378행 | `37122` | 같음 |
| C19 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-009.md"` | ERRATA-009 §7.3 431행 | `0ead0cbf76c8216f486a5a035ac8057f9bed224365a169ec88cbcfd9260443f0` | 자리표시자를 발행본 값으로 |
| C20 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-009.md"` | ERRATA-009 §7.3 432행 | `80462` | 자리표시자를 발행본 값으로 |
| C21 (새 문자열) | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-010.md"` | 이 문서(C19와 같은 형태) | `<ERRATA10_SHA256>` | 신규 |
| C22 (새 문자열) | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-010.md"` | 이 문서(C20과 같은 형태) | `<ERRATA10_BYTES>` | 신규 |
| A1 | `sha256sum C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py` | ERRATA-004 §4.2 195행 | `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e` | 같음 |
| A2 | `sha256sum C:/MoneyLab-futval-v8-01-precheck/.claude/settings.json` | ERRATA-004 §4.2 196행 | `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e` | 같음 |

- 순서: G1–G6, F1–F10, T1, C1–C22, A1, A2 (합계 6 + 10 + 1 + 22 + 2 = 41개). 하나라도 DENY, 권한 거절, hook 오류, 비정상 종료 표시, 기대값 불일치가 있으면 STOP하고 남은 명령을 실행하지 않는다.
- 판정은 ERRATA-004 §4.2 그대로다(해시 토큰·바이트 수 토큰 비교, Git status는 원바이트 대조를 대신하지 않음). 종료 코드 표기는 ERRATA-004 §4.3 (b) 그대로다.
- 과거 통과(E5-A2 진입 39/39)는 다음 실행의 통과를 보장하지 않고 재시도 권한을 주지 않는다.
- worktree 조회(`git -C C:/MoneyLab-futval-v8-01-precheck worktree list --porcelain -z`)는 이 진입 대조에 넣지 않는다. 외부 조회의 성공은 다음 hook 내부 조회의 성공을 보장하지 않기 때문이다(§2.3).

### 6.5 H1–H6 단일 Edit

- 대상: `C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py`(W_G) 하나. Edit 도구 호출 1회로 H1–H6을 함께 적용한다.
- 치환 범위는 고정 행 번호가 아니라 원문으로 정한다:
  - 시작: `bash_payload` 정의의 본문 줄 `    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(REPO)}).encode()`.
  - 끝: `test_wrapper_timing_for_normal_calls`의 마지막 줄 `    assert max(timings) < 5, f"normal guard calls are too close to the 8 s OS timeout: {timings}"`.
  - `old_string`은 W_G0에서 시작 줄부터 끝 줄까지의 연속 원문이다. 이 원문은 §6.3 5단계에서 읽은 실제 파일 내용으로 만들며, 파일 안에서 정확히 한 번 나타나야 한다.
- `new_string`은 `old_string`에 ERRATA-009 §6.2의 H1–H6만 적용한 것이다:
  - (H1) `bash_payload` 정의 뒤, `test_wrapper_passes_real_decisions_through`의 `@needs_bash` 앞에 `_wrapper_python` helper(ERRATA-009 §6.2의 코드 그대로)를 추가하고 앞뒤 빈 줄 두 개를 둔다.
  - (H2) `test_wrapper_passes_real_decisions_through`의 `run_wrapped(` 호출 3개에 `python=_wrapper_python()`을 더한다.
  - (H3) `test_wrapper_turns_failures_into_exit_2`의 `run_wrapped(` 호출에 `python=_wrapper_python()`을 더하고, 기존 단언 뒤에 `assert b"failed to run command" not in r.stderr`를 추가한다.
  - (H4) `test_wrapper_kills_a_hanging_hook_before_the_hook_timeout`의 호출에 `python=_wrapper_python()`을 더하고, 기존 단언 두 줄 뒤에 같은 stderr 단언을 추가한다.
  - (H5) `test_wrapper_cannot_fix_invalid_json_with_exit_0`의 호출에 `python=_wrapper_python()`을 더한다.
  - (H6) `test_wrapper_timing_for_normal_calls`의 본문을 ERRATA-009 §6.2의 다섯 줄로 바꾼다.
- 치환 범위 안의 나머지 문장(데코레이터, `parametrize`, `test_wrapper_blocks_when_the_interpreter_is_missing` 전체, 주석, 빈 줄, 기존 단언과 기대값)은 글자 그대로 둔다.
- 기존 줄바꿈 보존: W_G0는 LF 1262, CR 1262, 단독 CR 없음(Ce9 인계값)이므로 모든 줄이 CRLF로 끝나는 것으로 본다. W_G1도 같은 방식이어야 한다(LF 수 = CR 수, 단독 CR 없음, BOM 없음). 줄바꿈만 바뀐 줄은 허용 hunk 밖 변경이다. 판정은 A3 동결 측정(§6.10)에서 한다.
- 변경하지 않는 것과 금지는 ERRATA-009 §6.2 그대로다(공유 helper, 인터프리터 부재 시험, skip·xfail 추가, 시험 제외, 기대값 완화 금지). 허용 hunk 밖 변경은 범위 위반 STOP이다.
- 단일 Edit을 쓰는 이유: 승인 창이 필요할 때 1회로 줄이고, 여러 Edit 사이에 차단돼 일부 hunk만 적용된 W_G가 남는 경우를 없앤다.

### 6.6 도구 권한과 편집 성공의 구분

- 근거: 도구 권한 판단에는 현재 도구 설명과 권한 모드에서 확인할 수 있는 근거를 쓴다. 사람이 누른 승인 창을 Claude가 직접 확인해야만 진행할 수 있다는 조건은 두지 않는다.
- 정상 도구 응답은 그 호출이 처리됐다는 증거다. 사용자가 승인 창에서 직접 허용했다는 증거로 바꾸지 않는다.
- 승인 창이 보이지 않았다는 사실만으로 위반이나 guard 우회를 단정하지 않는다.
- 확인된 DENY·거절·hook 오류는 그 뒤의 성공 응답이나 적용 확인으로 덮어쓸 수 없다.
- 도구 응답이 성공·오류·거부 중 무엇인지 판별할 수 없어 도구 권한 적용 여부 자체를 확인할 수 없으면(응답 없음, 잘림, 판별할 수 없는 표시 등) 성공을 추정하지 않고 STOP한다.
- 편집 적용 여부는 Edit 결과와 승인된 적용 확인 Read(§6.3 7단계)로 구분해 확인한다. 정상 응답만으로 편집 완료라고 쓰지 않는다.
- 권한 확인을 위한 시험 Edit, 프로브, guard 실행, 설정 변경은 하지 않는다.

| Edit 결과 | 처리 |
|---|---|
| 정상 성공 응답, 적용 확인에서 H1–H6과 나머지 문장 보존이 확인됨 | 적용으로 보고 8단계로 간다. 승인 창 표시 여부는 관측한 경우에만 기록하고, 아니면 "미관측"으로 적는다 |
| 정상 성공 응답, 적용 확인에서 내용이 다르거나 부분 적용 여부가 불명확함 | 추가 편집 없이 기록하고 STOP. 이미 생긴 변경은 복원하지 않고 보존한다 |
| 승인 창에서 거부, 권한 거절 | 거절에 의한 즉시 종료. STOP |
| DENY, hook 오류, 시간 초과, 도구 오류 | 즉시 종료. 재시도 없이 STOP |
| 응답을 판별할 수 없음 | 성공을 추정하지 않고 STOP. 생긴 변경이 있으면 복원하지 않고 보존한다 |

- 결과가 무엇이든 실패한 Edit, worktree 조회, hook을 다시 실행하지 않는다.

### 6.7 우회 금지

- 차단을 피하는 다음 행위를 하지 않는다: 다른 도구(Write, MultiEdit, NotebookEdit, Bash, PowerShell, 스크립트), 다른 경로 표기(역슬래시, 대소문자, 8.3 이름, junction, 상대 경로), 다른 실행 주체(Codex, 하위 agent), 작업 디렉터리 변경, guard·settings·hook 변경, 권한 모드 변경 요청을 통한 판정 변경.
- 도구 권한·guard 판정이 이 문서보다 앞선다(§1). 이 문서의 보호 해제(ERRATA-009 §6.2)는 계약상 범위일 뿐이다.

### 6.8 편집 뒤 검사

- 명령은 ERRATA-009 §7.4 6–12단계(발행본 사본 448–454행)의 글자 그대로다: L0a(ERRATA-005 §8.1 항목 + 폭 확인, 기대 출력 `160`), L1-pre(`--basetemp=C:/mltmp/diag-m20-dd-01-test/RUN-2/pytest-pre`, node id 7개, 예상 사례 10개), L1(`.../RUN-2/pytest-repo`), L3a(다섯 파일), L4a(`--cache-dir <TEST>/mypy-a`), L4b-A(`--cache-dir <TEST>/mypy-a2`, 두 파일), L5a.
- CWD 형식, 본문 예외, L1-pre 판정(전부 `passed`, skipped 0; 아니면 L1 전 STOP), import 위치 확인은 ERRATA-009 §7.4 그대로다.
- 실행 방식: pytest·mypy는 비동기(ERRATA-007 §5.1). ruff(L3a)는 비동기로 하고, 시작 전에 채팅에 기록한다. 근거: 포그라운드 반환이 성공 시 종료 코드를 명시하는지 확인되지 않았다(ERRATA-008 §5.3). 비동기 완료 알림이 종료 코드를 보고한 선례가 있으나(ERRATA-009 §2.2의 E5-A L1), 그 값이 셸 전체의 종료 코드일 수 있다는 한계(ERRATA-008 §5.3)는 그대로다.
- 각 검사 호출 전에 ERRATA-006 §5.2·ERRATA-007 §5.1의 적합성 확인을 거친다. 확인되지 않으면 그 호출을 시작하지 않고 STOP한다.
- 대기·증거·관측 상한은 완화하지 않는다: 완료 알림만 기다리며, 완료 알림 전 출력 조회·폴링·자체 깨우기를 하지 않는다(ERRATA-009 §5). 검사 1건당 결과 관측은 최대 4회이며 완료 알림 뒤에만 한다(ERRATA-007 §5.4). PASS 증거(ERRATA-007 §6), 출력 경로(§7), 정상·STOP 경로(§8)도 그대로다.

### 6.9 판정과 실패

- PASS 기준은 WO §23.1·ERRATA-005 §8.1·ERRATA-007 §6 그대로다. 부분검사의 PASS를 "L0–L5 PASS"라고 부르지 않는다.
- 검사 실패(L1-pre, L1, L3a, L4a, L4b-A의 기준 미달): STOP. E5-A3-FIX는 실패 보고 뒤 별도 승인으로만 연다.
- 즉시 종료 사유: ERRATA-009 §7.5의 목록에 다음을 더한다. Edit 결과가 §6.6의 STOP 행에 해당함, §6.7 위반, 적용 확인 불일치, W_G1의 줄바꿈 보존 실패, `RUN-2` 기존재. FIX 없음. 계속하려면 새 ERRATA가 필요하다.

### 6.10 A3 동결

- 기록 항목은 ERRATA-009 §7.6 그대로다(A2를 A3으로 읽는다). 더해서 Edit 호출 결과 원문, 승인 창 표시 여부(관측한 경우만, 아니면 "미관측"), 적용 확인 결과를 기록한다.
- W_A1의 SHA-256·바이트·LF·CR·BOM·RAW_BLOB이 §5.2 표의 W_A0와 같은지 확인한다.
- W_G1의 SHA-256·바이트·LF·CR·BOM·RAW_BLOB을 기록하고, §6.5의 줄바꿈 보존 조건(LF 수 = CR 수, 단독 CR 없음, BOM 없음)과 WO §7.3.2의 판정(단독 CR이면 `SRC_LONE_CR` STOP)을 ERRATA-009 §8.2대로 적용한다.
- W_G0 → W_G1 diff가 H1–H6뿐인지 확인하는 방법은 ERRATA-009 §7.6을 따른다. W_G0와 HEAD blob의 관계가 `EOL_ONLY_DIFF`이므로 Git diff 출력만으로 판단할 때의 줄바꿈 처리는 미확인이다(§11.1).
- 보고는 채팅으로 하고 멈춘다. B를 시작하지 않는다.

### 6.11 E5-A3 승인 형식

첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 IMPLEMENTATION WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e ERRATA-008@d2406b0a766ad19b444d2ee372e5aa0173a1e1f1 ERRATA-009@76cd57d3d644922c25120ed7c0c813965ae701fa ERRATA-010@<Ce10>
```

필수 줄: §5.5의 `WO_*`–`ERRATA10_*` 줄 전체(`ERRATA10_*`는 발행본 값), 이어서

```text
W_A0_METRICS_SHA256: 43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c
W_A0_METRICS_BYTES: 16090
W_A0_EXPLORE_SHA256: 7d9064d91dc60744b060aaaf3a2ed609b387886c12affe5a122bcd3de8464e3d
W_A0_EXPLORE_BYTES: 99511
W_A0_TEST_EXPLORE_SHA256: a4f257b2bbf30d900b5945b854afe021ddd48c51c2b7ec4efd10850dc4630a3d
W_A0_TEST_EXPLORE_BYTES: 81001
W_A0_TEST_METRICS_SHA256: e82ec739989d65b26b8f9302ed48431525afafe250c4799e5af3eda56faebc04
W_A0_TEST_METRICS_BYTES: 6386
W_G0_SHA256: 6c03798f2de4512ebf02b93af36ef951a8ba1c1ed91a0b319d6f2fcfa818ba0a
W_G0_BYTES: 68107
EXPECTED_HEAD: <Ce10>
ROUND: E5-A3
```

- `W_A0_*`·`W_G0_*`는 Ce9 인계값 그대로이며 Ce10 인계 측정으로 바뀌지 않는다(§5.2, §5.4). LF·CR·BOM·RAW_BLOB·HEAD_BLOB은 승인 줄에 넣지 않고 이 문서의 메타데이터와 §5.2 표를 기준으로 한다.
- 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.

## 7. 편집 단계 STOP의 종료 시각 관측 예외 (단계 B)

- 적용 범위: 별도 승인된 E5-A3(과 이후 이 문서를 따르는 회차)의 편집 단계(§6.3 6–7단계)에서 STOP 사유를 인지한 경우에만 적용한다. 과거 회차에는 적용하지 않으며 E5-A2의 10800 s 회계상 차감을 다시 계산하지 않는다.
- 허용: 기록 목적의 종료 시각 독립 호출 1회(`date -u +%Y-%m-%dT%H:%M:%SZ`). 다른 조회와 섞지 않는다. ERRATA-006 §4.1의 최대 3회 안에 든다(시작 관측 + 이 관측).
- 이 호출은 실패한 Edit이나 hook을 다시 실행하지 않는다. 다른 도구 호출은 하지 않는다.
- 이 시각 호출도 DENY·오류·차단이면 재시도하지 않고 종료를 미측정으로 남긴다.
- 성공하면 소비 = 종료 관측 − 시작 관측 + 1 s다. 미측정이면 ERRATA-005 §9.4 그대로 실제 소비 미측정, 불확실성, 회계상 차감 = 단위 한도 전체(E5-A3 10800 s)를 적용한다.
- 시각 관측 성공은 STOP을 해제하지 않고 FIX 가능 여부나 후속 승인 조건을 바꾸지 않는다.
- 이 조항은 ERRATA-006 §4.3 넷째 항("그 밖의 STOP에서도 종료 시각을 얻기 위한 추가 호출을 하지 않는다")에 대한 편집 단계 한정 예외다. 검사 단계의 STOP 경로는 ERRATA-007 §8 그대로다.

## 8. 계보와 후속 연결 (단계 B)

### 8.1 사슬과 diff

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ce4 → Ce5 → Ce6 → Ce7 → Ce8 → Ce9 → Ce10 → Ci. 중간 구현 커밋은 두지 않고 구현 커밋은 최종 `<Ci>` 하나다. Ce10은 계약 커밋이다.
- Ce10의 유일한 부모는 Ce9, Ci의 유일한 부모는 Ce10이다.
- `diff(Ce9, Ce10)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-010.md`}, 상태 `A` 하나.
- `diff(Ce10, Ci)` ⊆ CODE_ALLOWED ∪ {`tests/test_agent_guard.py`}, 그리고 `tests/test_agent_guard.py`의 변경은 ERRATA-009 §6.2 허용 hunk H1–H6뿐.
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001–010} ∪ `diff(Ce10, Ci)`.

### 8.2 인자와 `ATTEMPT_RESERVED`

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce10 | ERRATA-010 커밋 | `--errata10-commit` | `errata10_commit` | Ce10 gate 사후 조건, D2 parent(Ci) |
| `ERRATA10_SHA256` | 발행본 원바이트 SHA-256 | `--errata10-sha256` | `errata10_sha256` | 발행 보고, 수락, Ce10 gate 진입, D2 |
| `ERRATA10_BYTES` | 발행본 바이트 수 | `--errata10-bytes` | `errata10_bytes` | 같음 |
| `ERRATA10_BLOB` | `git hash-object --no-filters <발행본>` | `--errata10-blob` | `errata10_blob` | 발행 보고, Ce10 gate staged·committed blob, D2 |

- 스키마: `moneylab.diag_m20_dd_01.attempt/11`. attempt/10의 키 전체와 의미를 그대로 두고 위 네 키를 더한다. `contract_commit` = C1은 유지한다.
- 확인 위치 변화: Ce9(`--errata9-commit`)는 D2 parent(Ci)가 아니라 D2 parent(Ce10)에서 확인한다. Ce8은 D2 parent(Ce9), Ce7은 parent(Ce8), Ce6은 parent(Ce7), Ce5는 parent(Ce6) 그대로다. 각 문서의 sha256·bytes·blob은 Ci tree에서 확인한다.
- 인자가 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다.
- 이 인자·키·스키마는 B 단위 구현 범위다(ERRATA-005 §6.2의 R14에 `--errata10-*`를 더한다).

### 8.3 D2

- 부모 사슬: Ci→Ce10, Ce10→Ce9, Ce9→Ce8, Ce8→Ce7, Ce7→Ce6, Ce6→Ce5, Ce5→Ce4, Ce4→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE. 각 대상의 `cat-file -p` 조회 성공, header의 `parent ` 행 정확히 하나, 그 SHA = 기대 부모.
- diff 규칙: ERRATA-009 §11.4의 `diff(Ce9, Ci)` 항목을 `diff(Ce9, Ce10)` = {ERRATA-010}, `diff(Ce10, Ci)` ⊆ CODE_ALLOWED ∪ {`tests/test_agent_guard.py`}(허용 hunk)로 바꾼다.
- 문서 식별: 기존 열 항목(WO, ERRATA-001–009) + ERRATA-010: Ci tree의 blob = `ERRATA10_BLOB`, `cat-file -p` SHA-256 = `ERRATA10_SHA256`, 길이 = `ERRATA10_BYTES`.

### 8.4 전환표

| 위치 (ERRATA-009 적용 후) | ERRATA-009 | ERRATA-010 이후 |
|---|---|---|
| E5-A2 입력 증거(ERRATA-009 §11.2 첫 행) | `<Ce9>`, `ERRATA9_*`, W_A0·W_G0 | E5-A3 입력 증거: `<Ce10>`, `ERRATA10_*`, HEAD = `<Ce10>`, tree = `<CE10_TREE>`, W_A0·W_G0(변경 없음) |
| A 동결(ERRATA-009 §7.6) | A2 동결, HEAD·tree = `<Ce9>` | A3 동결(§6.10), HEAD·tree = `<Ce10>` |
| B 시작 대조 / B 동결 | A2 동결값, `<Ce9>` | A3 동결값, `<Ce10>` |
| PRECOMMIT_AUDIT diff | `diff(<Ce9>, WT)` | `diff(<Ce10>, WT)`, 허용 집합은 그대로 |
| COMMIT ①–⑦(ERRATA-009 §8.4) | HEAD = `<Ce9>`, 부모 `<Ce9>` | HEAD = `<Ce10>`, 부모 `<Ce10>` |
| 소스 동일성 비교표(ERRATA-009 §8.3) | "Ce9 인계", "A2 진입·동결", `<Ce9>`·`<CE9_TREE>` | "Ce10 인계(W_A0·W_G0 재확인)", "A3 진입·동결", `<Ce10>`·`<CE10_TREE>`. D2 행은 `diff(Ce10, Ci)` |
| gate 순서 | … → Ce9 → E5-A2 → (E5-A2-FIX) → E5-B → … | … → Ce9 → (E5-A2 종료) → Ce10 → E5-A3 → (E5-A3-FIX) → E5-B → (E5-B-FIX) → E5-C → PRECOMMIT_AUDIT → Codex 커밋 전 확인 → COMMIT → CLEAN_COMMIT_E2E → … |
| 승인 첫 줄 | … `ERRATA-009@<Ce9>` | … `ERRATA-009@76cd57d3d644922c25120ed7c0c813965ae701fa ERRATA-010@<Ce10>` |
| 필수 줄 | `WO_*`–`ERRATA9_*`, `EXPECTED_HEAD` | + `ERRATA9_*` 발행본 값, `ERRATA10_*`, (E5-A3에 한해) `W_A0_*`·`W_G0_*` |
| E5-A3·B·C와 각 FIX, PRECOMMIT_AUDIT, COMMIT 진입 HEAD | `<Ce9>` | `<Ce10>` |
| 인자·키 | attempt/10 | §8.2 attempt/11 |
| 사슬·D2 | ERRATA-009 §11.1, §11.4 | §8.1, §8.3 |
| 진입 조회 | ERRATA-009 §7.3 (39개) | §6.4 (41개) |
| 시간 총계 | 46865 / 57665 (+ 대화 예외 900: 47765 / 58565) | §3.2: A0 48665 / 59465, §3.3–§3.4: B 58754 / 69554 |

### 8.5 B·C·감사·COMMIT·E2E

- ERRATA-009 §8·§9를 유지하고 §8.4의 전환만 적용한다.
- E5-B: 단위 한도 10800 s. B-부분검사는 ERRATA-005 §8.1 그대로이며 L2에 `COLUMNS=160`을 적용한다. 시작 대조는 A3 동결값과 `<Ce10>`.
- E5-C: 단위 한도 7200 s. WO §23.1 L0–L5를 한 회차 안에서 실행하며 L1·L2에 `COLUMNS=160`, L3 첫 번째 명령에 `<WT>/tests/test_agent_guard.py`를 더한다. C 실패는 STOP이며 E5-C-FIX는 없다.
- PRECOMMIT_AUDIT·인계 600 s, Codex 커밋 전 확인 600 s, COMMIT 900 s(Ci 최대 1회, 부모 `<Ce10>`), CLEAN_COMMIT_E2E 8100 s(srcpin 대상 SRC_SET 그대로, W_G는 별도 동일성 대조).
- 중간 구현 커밋은 두지 않고 최종 `<Ci>` 하나를 유지한다.
- Codex 구현 검토는 선택 사항이며, 하지 않으면 `CODEX_IMPL_REVIEW: NOT_RUN`으로 적는다(ERRATA-005 §7.1 2).

## 9. 조항별 대체와 유지

### 9.1 대체

| 대상 조항 | 기존 내용 | ERRATA-010 대체 내용 | 효력 |
|---|---|---|---|
| ERRATA-009 §3.3·§3.4 총계(대화 예외 포함) | 47765 / 58565 | §3.2: Ce10 900 s, 48665 / 59465 | A0 |
| ERRATA-005 §10.4 (Ce10 gate 행) | 없음 | §5.5 | A0 |
| ERRATA-005 §10.3 구조의 Ce10 적용 | Ce5–Ce9 gate | §5.1–§5.4 | A0 |
| E5-A2 처리 | STOP 보고 | §2.2–§2.5: 즉시 종료, 회계상 차감 10800 s, 정정 분류, 일반 FIX 없음 | A0 |
| ERRATA-009 §3.3–§3.4 단위 한도 | E5-A2 10800, E5-A2-FIX 7200 | §3.3–§3.4: E5-A2 종료, Ce9 미사용 711 소멸, E5-A3 10800, E5-A3-FIX 7200, 58754 / 69554 | B |
| ERRATA-009 §4.1 검사 횟수 | E5-A2 2/1/2, A2-FIX | §4: E5-A2 제출 0/0/0 기록, E5-A3 2/1/2, A3-FIX, 기본 8/6/7, 최대 11/8/10 | B |
| ERRATA-009 §7 E5-A2 | E5-A2 범위·순서·진입 39개·판정·동결 | §6: E5-A3 범위·순서·진입 41개·단일 Edit·도구 권한과 편집 성공의 구분·판정·동결 | B |
| ERRATA-009 §7.4 1–2단계 순서 | 진입 대조 → 원문 읽기 | §6.3: 승인 형식 확인 → 시작 관측 → 문자열표 읽기 → 진입 대조 → 나머지 원문 읽기 | B |
| ERRATA-009 §7.4 9단계 ruff 방식 | 시작 전 방식 선택·기록 | §6.8: 비동기로 고정, 시작 전 기록 | B |
| ERRATA-006 §4.3 넷째 항 | STOP 뒤 종료 시각 추가 호출 없음 | §7: E5-A3 편집 단계 STOP에 한해 종료 시각 1회 | B |
| ERRATA-009 §8.3·§8.4, §9, §11.1–§11.5 | Ce9 기준, attempt/10 | §8: Ce10 기준, attempt/11 | B |
| ERRATA-005 §6.2 R14 인자 목록 | `--errata9-*`까지 | `--errata10-*` 추가 | B |

### 9.2 유지

- 요구사항 R1–R14와 단위 배치, 네 구현 파일의 허용 변경 범위, ERRATA-009 §6.2의 보호 해제 범위(H1–H6)와 금지.
- ERRATA-009 §6.1 `COLUMNS=160`, §7.4 6–12단계의 검사 명령 본문, CWD 형식(ERRATA-007 §4), 판정 기준(WO §23.1, ERRATA-005 §8.1).
- SUMS 정의와 COMMIT ⑤·⑥ 순서, srcpin 대상 SRC_SET과 횟수(ERRATA-005 §7.2·§7.3).
- 소비의 정의(ERRATA-005 §8.3), 재개방의 무효화 규칙.
- pytest·mypy 비동기 기본(ERRATA-007 §5.1), 제출 소비(§5.3), 관측 상한(§5.4), PASS 증거(§6), 하네스 출력(§7), 정상·STOP 경로(§8), 대기 규칙(ERRATA-009 §5).
- 관측 최대 3회와 STOP 시 소비 측정(ERRATA-006 §4.1·§4.3, §7의 예외 제외), 미시작 조건(ERRATA-005 §9.4), 즉시 종료 사유(ERRATA-005 §13.1, ERRATA-009 §7.5).
- 진입 조회 문자열과 실행 조건(ERRATA-004 §4.1·§4.4).
- 자동 재실행, 프로브, 프로세스 종료, timeout 확대 금지.
- 역할: E5 회차와 CLEAN_COMMIT_E2E는 Claude, Ce10·Codex 커밋 전 확인·COMMIT은 Codex. Codex 구현 검토는 선택 사항이다.
- Ci 1회, C1·Ce–Ce9 각 1회(소비됨).
- 활성 guard, settings, 배포 hook, precheck `guard.py` 미커밋 변경.

## 10. 실패 처리

- Ce10 gate 실패: 즉시 종료 사유. Ce10을 고치거나 다시 만들지 않는다. 계속하려면 새 ERRATA가 필요하다.
- E5-A3 편집 단계의 차단(DENY, 거절, hook 오류, 시간 초과, 응답 판별 불가, 적용 확인 불일치): 즉시 종료. 재시도·우회 없음. §7의 종료 시각 관측 1회만 허용. 계속하려면 새 ERRATA가 필요하다. 반복 DENY가 나면 guard 쪽 조치(별도 Work Order)의 필요성을 그때 판단한다.
- E5-A3 검사 실패(L1-pre, L1, L3a, L4a, L4b-A): STOP. E5-A3-FIX(단위 7200 s, pytest +2, ruff +1, mypy +2)는 실패 보고 뒤 별도 승인으로만 열며, 편집 범위는 그 승인에서 정한다. FIX 뒤에는 A-부분검사 전체를 다시 한다(ERRATA-005 §4.2).
- E5-B 검사 실패: STOP. E5-B-FIX(단위 3600 s, +1/+1/+1)는 실패 보고 뒤 별도 승인.
- E5-C, CLEAN_COMMIT_E2E 실패: STOP. FIX 없음. 계속하려면 새 ERRATA가 필요하다.
- FIX 회차 실패: 종료. 계속하려면 새 ERRATA(ERRATA-005 §13.1).
- 자동 FIX와 C-FIX는 없다.
- 그 밖의 분류와 처리는 ERRATA-005 §13, ERRATA-007 §6.3·§12, ERRATA-009 §13 그대로다.

## 11. 미확인 사항, 확정 조건, 남은 단계

### 11.1 미확인 사항

- 호출 54 당시 guard 내부 worktree 조회가 실패한 원인(비정상 종료, 레코드 없음, 5 s 초과, 실행 파일 부재 중 무엇인지).
- 다음 hook 내부 조회의 성공 여부와, 성공 시 Edit이 실제로 ASK로 판정되는지(원문상 조건부 판단만 있음).
- 현재 권한 모드(auto mode 포함)에서 hook의 ask 판정이 사용자 승인 창으로 표시되는지 자동 판정으로 처리되는지, Claude가 그 표시를 관측할 수 있는지. §6.6에 따라 이 미확인은 진행 조건이 아니며 기록 대상이다.
- Edit 도구가 한 호출을 원자적으로 적용하는지, CRLF 파일인 W_G의 치환 범위에서 기존 줄바꿈을 보존하는지(§6.5, A3 동결 측정으로 판정).
- W_G0 → W_G1 diff를 Git diff로 볼 때의 줄바꿈 처리.
- E5-A2 STOP 뒤 W_A·W_G가 실제로 Ce9 인계값과 같은지(Ce10 진입 측정으로 확인), `RUN-2`의 실제 부재.
- 메타데이터의 Ce9 인계값(LF·CR·BOM·RAW_BLOB·HEAD_BLOB·관계·단독 CR)은 Codex 보고값이며 Claude가 독립 검증하지 않았다.
- ruff 비동기 완료 알림의 종료 코드가 ruff 자체의 종료 코드인지(ERRATA-008 §5.3).
- 이번 worktree 조회의 종료 코드·경과 시간·원래 NUL 바이트.
- ERRATA-009 §14.1의 나머지 항목(guard의 PROTECTED 판정 항목은 §2.3의 원문 확인으로 부분 해소: 활성 guard는 `tests/test_agent_guard.py`를 `ASK_EDIT_FILES`로 다룬다. 실제 실행 판정은 미확인).

### 11.2 이 검토본에서 확정한 조건 (효력은 §1.1)

1. 승계 기록(§2)과 정정 분류, E5-A2 즉시 종료 유지, 작성 과정 기록(§2.6).
2. 시간: Ce10 900 s, 단계 A0 48665 / 59465(Ce10 전 잔여 29811 s), 재개 Ce9 미사용 711 s의 단계 B 소멸, 단계 B 58754 / 해당 FIX 승인 시 최대 69554, E5-A3 10800 s(확보분 7200 s). 현재 계정(누적 18854 s, 잔여 28911 s)은 바이트 수락 전까지 그대로다.
3. 검사 횟수: E5-A3 2/1/2, 기존 소비 포함 기본 8/6/7, 해당 FIX 포함 최대 11/8/10.
4. 도구 권한과 편집 성공의 구분(§6.6): 승인 창 직접 확인을 진행 조건으로 두지 않음, 응답 판별 불가 시 STOP.
5. 단일 Edit(§6.5)과 줄바꿈 보존, 실행 순서(§6.3), 진입 조회 41개와 W1 제외, `RUN-2` 기존재 시 STOP, ruff 비동기(§6.8).
6. 편집 단계 STOP의 종료 시각 관측 예외(§7).
7. E5-A3-FIX·E5-B-FIX는 조건부 선택지이며 실행과 편집 범위는 실패 보고 뒤 별도 승인으로 정한다. 자동 FIX·C-FIX 없음.

### 11.3 남은 단계

1. 사용자의 최종 검토본 확인.
2. 발행본 생성(별도 승인), 바이트 수락(단계 A0), Ce10 gate(별도 승인, Codex).
3. Ce10 사후 조건 충족(단계 B) 뒤 §6.11 형식의 E5-A3 별도 승인과 수행 주체의 진입 판단.
