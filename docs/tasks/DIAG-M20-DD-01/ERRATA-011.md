# ERRATA-011: DIAG-M20-DD-01 — E5-A3 폭 불일치 승계, Ce11 원바이트 검증, E5-A4 재개, 시간·검사 예산

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-011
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
PRIOR_ERRATA10: docs/tasks/DIAG-M20-DD-01/ERRATA-010.md (STATUS ACCEPTED)
PRIOR_ERRATA10_SHA256: b9ce201cbd25692435f2eb849a460c302b4ea83b148ab87b59442e720c2a2139
PRIOR_ERRATA10_BYTES: 76510
PRIOR_ERRATA10_BLOB: 6e42397a31132d1b4b43964dca981954254d85e3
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
CE10: 48581a0a223d1e573377c6a7a75db191a315e0e8
CE10_TREE: 8adad5841ca90f328384567646e8924b00f987f3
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
W_G_SNAPSHOT_SHA256: 22fdfff519ee66728e8cb77d6eb978dd602ef37834326e308176b762fa60b0f6
W_G_SNAPSHOT_BYTES: 68816
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-011.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
BASE_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-011.PROPOSED.md (보존, 수정하지 않음)
BASE_DRAFT_SHA256: 4653a94646b64c937fac8078a06ec5176866212e2289d747bf7ce5aba8f18ab9
BASE_DRAFT_BYTES: 67991
DRAFTED: 2026-12-13 (Claude, 이 파일 = C:/mltmp/diag-m20-dd-01-review/ERRATA-011.PROPOSED-final.md, 발행 전 최종 검토본)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종 검토본(`PROPOSED`)이다. 새 시간 예산 적용, 발행, 바이트 수락, 배치, Ce11 gate, 환경 구성, 구현·시험 수정, 시험 실행, E5-A4, FIX, B, 재개방, C, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E, stage, commit, SUMS 작성, srcpin 실행, guard·settings·hook 변경의 권한을 주지 않는다. 이 문서의 시간·회차·예외·진입 기준은 미승인 후보이며, 효력과 실행은 §1.1의 단계로 구분한다.
- E5-A3은 STOP 상태다. 이 문서의 작성·발행·배치로 STOP이 해제되지 않으며, E5-A3을 사후 PASS로 바꾸지 않는다(§2.2).
- 증거 구분:
  - `CE5_TREE`–`CE9_TREE`, `W_A0_*`, `W_G0_*`: ERRATA-010 발행본 메타데이터(사본 50–98행)에서 옮긴 값이다. 값은 바꾸지 않았다.
  - 그중 `W_A0_*_LF`·`_CR`·`_BOM`·`_RAW_BLOB`, `W_G0_LF`·`_CR`·`_BOM`·`_RAW_BLOB`·`_HEAD_BLOB`·`_HEAD_RELATION`·`_LONE_CR`의 출처는 ERRATA-010 §0(사본 112행)이 적은 대로 "Codex의 Ce9 gate 진입 측정 및 사후 불변 확인 보고값, 사용자 전달"이다. 측정 기준은 Ce9 `76cd57d3d644922c25120ed7c0c813965ae701fa`, tree `dfe7bc86072f5b4c52febc44e59252983ec0e756`다. 과거 Codex 인계 보고값이며, Claude가 직접 측정하거나 독립 검증한 값이 아니고, 현재 파일 상태를 새로 측정한 결과도 아니다.
  - `W_G0_HEAD_RELATION`, `W_G0_LONE_CR`은 ERRATA-010 §0(사본 115행)에서 사용자 전달 원문의 두 항목 이름을 옮긴 키다. `W_G0_RAW_BLOB`은 작업 파일 원바이트의 `git hash-object --no-filters` 보조 식별값이며 `W_G0_HEAD_BLOB`(HEAD tree의 committed blob)과 다른 값이다(ERRATA-010 §0, 사본 114행).
  - `CE10`, `CE10_TREE`와 Ce10 인계(유일한 부모 Ce9, 상태, W_A·W_G 동일, W_G 줄바꿈 CRLF 1262쌍·단독 CR 0·단독 LF 0·BOM 없음): Codex 실행·조회 보고값, 사용자 전달(E5-A3 승인문). E5-A3 진입 대조 G1–G6·F1–F10·T1에서 Claude가 HEAD·tree·부모·상태·W_A·W_G의 SHA-256·크기·계약 11항목을 같은 값으로 조회했다(CLAUDE_REPORTED).
  - E5-A3 실행 기록, 폭 조사, 조사 호출 8의 DENY, M1–M12 결과, `W_G_SNAPSHOT_*`: Claude 실행·보고값(CLAUDE_REPORTED).
  - `W_G_SNAPSHOT_*`은 H1–H6 적용 뒤 미검증 변경 상태의 조사 스냅샷이다. 검증 완료, A 동결, 새 회차 진입 기준이 아니다. 원바이트 줄바꿈·BOM·RAW_BLOB은 미확인이다.
  - 이 문서 작성에서 DIAG 저장소의 상태·해시·시각을 조회하거나 venv·guard를 실행하지 않았다.
- 원문 확인 이력:
  - 초안 작성 전 같은 대화에서 읽은 원문: ERRATA-010 발행본 사본 전체, ERRATA-009 §6.1–§6.2(340–395행)·§7.4–§7.6(439–482행)·제목 목록, ERRATA-005 §8.1–§8.3(355–395행)·제목 목록, ERRATA-007 §5–§8(171–339행), WO §7.1–§7.3.2(200–259행)·§23.1(1063–1130행), Rich 원문(§2.3), `src/moneylab/display/console.py`의 Grep 결과. 이 행 번호들은 그때의 읽기 기록이며 이번 작성에서 다시 대조하지 않았다.
  - 초안 내부 대조에서 직접 대조한 원문: ERRATA-010 발행본 사본(`C:/mltmp/diag-m20-dd-01-review/ERRATA-010.ISSUED.md`)의 메타데이터 줄, 시간 총계·누적 분해·승인 첫 줄·진입 조회 표 일부·`basetemp`·`ERRATA10_FIX`·`RUN-<n>`·552행·599행(Grep).
  - 이 최종 검토본 작성에서 직접 읽은 원문: ERRATA-010 발행본 사본 480–539행(§6.4 전체)·99–120행(§0 증거 구분), WT 계약 사본 ERRATA-005의 `E2E-`·`RUN-<n>` Grep 발췌(311–315행, 349–359행, 381–385행).
  - §6.4의 출처 열은 ERRATA-010 §6.4(사본 488–530행)의 출처 열을 옮긴 것이다. ERRATA-004·006·007·008·009의 해당 행을 이번에 다시 읽어 대조하지 않았다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce11>`, `<CE11_TREE>`, `<ERRATA11_SHA256>`, `<ERRATA11_BYTES>`, `<ERRATA11_BLOB>`, `<c11>`, `<W_G2_SHA256>`, `<W_G2_BYTES>`, `<W_G2_*>`, `<Ci>`.
- 이름: `W_G1`은 ERRATA-010 §6.5·§6.10에서 정한 "E5-A3 편집 뒤 A3 동결 W_G"의 이름으로 그대로 둔다. 이 문서는 Ce11 사후에 사용자가 수락할 E5-A4 진입 기준을 `W_G2_*`로 부른다(§5.7).

## 1. 지위, 효력, 우선순위

- ACCEPTED ERRATA는 번호 순으로 적용하고 뒤 번호가 앞선다. 이 문서가 ACCEPTED가 되면 §8.1의 조항을 바꾼다.
- 이 문서는 상위 규칙(안전·도구 제약, 저장소 절대 규칙, 활성 guard·settings·hook)을 바꾸지 못한다. 실제 도구 권한과 guard 판정이 이 문서보다 앞선다.
- 이 문서는 ERRATA-010 단계 B 효력(Ce10 사후 조건 충족, Codex 보고)을 전제로 한다.

### 1.1 단계 구분

| 단계 | 의미 | 생기는 효력 | 생기지 않는 것 |
|---|---|---|---|
| 1. 초안·검토본 작성 | 이 문서(`PROPOSED`)를 쓴다 | 없음 | 효력, 실행 권한 |
| 2. 조건 확정 | 사용자가 문서 조건을 확정한다 | 내용이 정해진다 | 효력, 실행 권한 |
| 3. 발행본 생성 | 별도 승인 시 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 새 파일을 쓰고 `ERRATA11_SHA256`·`ERRATA11_BYTES`·`ERRATA11_BLOB`을 보고한다 | 없음 | 효력, 실행 권한 |
| 4. 발행본 바이트 수락 | 사용자가 `ERRATA11_SHA256`·`ERRATA11_BYTES`를 수락한다 | **단계 A0 효력**: §2(승계·기록), §3.1·§3.2(단계 A0 산식), §3.6(조사 시간 정책), §5(Ce11 gate 전체: 최초 생성 예외, Codex 역할, 커밋 예산, 시간, 진입·사후 검증, 실패 처리, 승인 형식, 시각 관측), §8.1의 효력 A0 행 | Ce11 gate 실행, E5-A4 시작, STOP 해제 |
| 5. Ce11 gate 승인과 수행 | 별도 승인된 Ce11 gate를 Codex가 수행한다(§5) | 없음(사후 조건 충족 전) | 단계 B 효력 |
| 6. Ce11 사후 조건 충족 | §5.6의 사후 조건이 모두 충족되고 인계가 보고된다 | **단계 B 효력**: §3.3–§3.5, §4, §6, §7, §8.1의 효력 B 행 | E5-A4 시작, W_G2 수락 |
| 7. W_G2 수락 | 사용자가 Ce11 사후 보고의 W_G 측정값을 `W_G2_*`로 수락한다(§5.7) | E5-A4 진입 기대값이 정해진다 | E5-A4 실행 |
| 8. 각 gate 승인 | 사용자가 E5-A4(§6.11 형식)와 이후 gate를 각각 별도로 승인한다 | 승인된 gate 하나의 실행. 수행 주체의 진입 판단을 거친다 | 다른 gate의 실행 |
| (FIX) | 실패 보고 뒤 각 FIX의 별도 승인 | 그 FIX의 단위 한도·검사 횟수, 그 승인에서 정한 실행과 편집 범위 | 다른 FIX, 자동 FIX |

- 순환 방지: Ce11 gate 수행에 필요한 조항(최초 생성 예외, 수행 주체, 커밋 예산, 단위 한도 900 s와 그 총계 반영, 진입·사후 검증과 실패 처리, 승인 형식, 시각 관측)은 모두 단계 A0에서 효력이 생긴다. Ce11 고정은 Ce11 실행 근거의 선행 조건이 아니다.
- 단계 B 뒤에도 각 gate 실행에는 별도 승인과 진입 판단이 필요하다. 조건 확정, 바이트 수락, Ce11 고정, W_G2 수락, 각 gate 승인은 서로 대신하지 않는다.
- 기록 수락(§2)은 새 실행 승인이나 향후 규칙의 면제가 아니다.

## 2. 승계 (단계 A0)

### 2.1 시간 기록

- 기존 10800 s 계정(누적 1334 s + U + T6, 잔여 9466 s − U − T6, U·T6 미측정)과 그 불확실성·차감 기록, 14400 s 계정 기록을 그대로 보존한다(ERRATA-005 §3, ERRATA-008 §2.1, ERRATA-009 §2.1, ERRATA-010 §2.1).
- E5 계정을 초기화하지 않고 승계한다. 과거 미측정 시간을 새로 확정하지 않는다.

| 항목 | 값 | 성격과 출처 |
|---|---|---|
| ERRATA-010 §2.1까지의 E5 누적 차감 | 18854 s | 보고 소비 7154 s + 회계상 차감 11700 s (ERRATA-010 §2.1, 사본 163–165행) |
| Ce10 gate | 175 s | Codex 보고값(사용자 전달) |
| E5-A3 gate | 10800 s | 미측정 STOP의 회계상 차감(단위 한도 전체). 실제 소비 미측정(§2.2) |
| **E5 누적 차감** | **29829 s** | 아래 두 부분의 합 |
| 보고 소비 부분 | 7329 s (= 7154 + 175) | Codex 보고값, 보고값에서 도출한 값, Claude 보고값이 섞여 있다. 독립 실측값이 아니다 |
| 회계상 차감 부분 | 22500 s (= 11700 + 10800) | 미측정 STOP 세 건(최초 Ce9, E5-A2, E5-A3)의 회계상 차감. 실제 소비가 아니다 |
| ERRATA-010 단계 B 기본 총계 | 58754 s | ERRATA-010 §3.3 |
| **기본 잔여** | **28925 s** | 58754 − 29829 |

- E5 누적 29829 s를 실측 누적으로 표현하지 않는다. 회계상 차감을 환급하거나 실측값으로 바꾸지 않는다.
- E5-A3의 보고 구간(시작부터 검사 전까지 298 s)은 전체 소비를 대신하지 않는다.
- 이 문서의 작성·검토·발행은 시간 계정에 넣지 않는다(ERRATA-005 §9.1).

### 2.2 E5-A3 경과와 결과 (CLAUDE_REPORTED)

- 승인: ERRATA-010 §6.11 형식, `ERRATA-010@48581a0a223d1e573377c6a7a75db191a315e0e8`, `ERRATA10_*` 발행본 값, `W_A0_*`, `W_G0_*`, `EXPECTED_HEAD: 48581a0a223d1e573377c6a7a75db191a315e0e8`, `ROUND: E5-A3`. 형식 일치를 도구 호출 없이 확인했다.
- 시작 관측 `2026-12-12T18:43:16Z`. 이 값은 E5-A2 시작 관측(`2026-12-12T17:50:58Z`)보다 약 52분 뒤다. 그 사이의 작업량에 비해 짧다는 점을 사실로만 기록하고 원인은 판단하지 않는다.
- ERRATA-010 §6.4 문자열표(발행본 사본 483–535행. 이 범위는 이 최종 검토본 작성에서 대조했다)를 읽고 진입 조회 41개를 각각 독립 호출로 실행했다. 모두 기대값과 같았고 DENY는 없었다. 종료 코드는 각각 `NOT_OBSERVED; INFERRED 0`.
- 원문 읽기(Read·Grep) 뒤 H1–H6 단일 Edit을 했다. 도구는 정상 성공 응답을 반환했고 승인 창은 미관측이다. 적용 확인 Read(630–707행)에서 H1–H6 반영과 범위 안 나머지 문장의 보존을 확인했다.
- `mkdir C:/mltmp/diag-m20-dd-01-test/RUN-2`가 오류 출력 없이 끝났다.
- 검사 전 관측 `2026-12-12T18:48:13Z`, 경과 298 s, A3 잔여 10502 s ≥ 7200 s.
- L0a 항목: Python 3.14.8, WO §7.3.1 import 위치 8개 모두 WT `src` 아래(`moneylab.__file__` 정확히 일치), HEAD·tree = Ce10, status ` M` 5줄(W_A 4개 + `tests/test_agent_guard.py`), pytest 9.1.1·ruff 0.17.2·mypy 2.4.0.
- L0a 폭 확인(ERRATA-009 §7.4 6단계 명령 그대로): 출력 `159`, 기대값 `160`과 다름. 즉시 종료 사유로 STOP했다.
- 검사 제출: pytest 0, ruff 0, mypy 0. L1-pre, L1, L3a, L4a, L4b-A, L5a, A3 동결은 NOT_RUN.
- E5-A3은 STOP해 A3 동결 기록(ERRATA-010 §6.10의 `W_G1` 측정·기록 포함)이 생성되지 않았다. 이는 기록이 없다는 뜻이며, H1–H6이 적용된 W_G 파일 자체는 WT에 있다(§2.5의 조사 스냅샷).
- 종료 관측은 하지 않았다. STOP이 편집 단계(ERRATA-010 §6.3 6–7단계)가 아니어서 ERRATA-010 §7의 예외에 해당하지 않고, 진행 중인 비동기 검사가 없어 ERRATA-007 §8.4 마지막 항목의 기존 규칙을 적용했다. 사용자가 회계상 차감 10800 s를 확인했다.
- 기대값 160에 따른 STOP을 유지한다. 159를 사후 PASS로 처리하지 않는다.

### 2.3 폭 159 원문 대조 (읽기 전용, CLAUDE_REPORTED)

- 실행 명령: `COLUMNS=160 PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe -P -B -c "import rich.console as c; print(c.Console().width)"`, 출력 `159`.
- 소스상 가능한 설명(원문: `C:/MoneyLab-futval-v8-01-precheck/.venv/Lib/site-packages/rich/console.py`, `rich/_windows.py`):
  - `Console.__init__` 684–687행: `width` 인자가 없고 `COLUMNS`가 숫자이면 `width = int(columns) - self.legacy_windows`. 694행에서 `self._width`에 대입한다.
  - 678–682행: `legacy_windows = detect_legacy_windows() and not self.is_jupyter`. 576–578행: `detect_legacy_windows()`는 `WINDOWS and not get_windows_console_features().vt`.
  - `_windows.py` 46–53행: 표준 핸들의 `GetConsoleMode`가 실패(`LegacyWindowsError`)하거나 `ENABLE_VIRTUAL_TERMINAL_PROCESSING` 비트가 없으면 `vt = False`.
  - `size`(1005–1043행): `LINES`가 없어 `_height`가 None이면 1040–1041행에서 `self._width`를 그대로 반환한다. `LINES`가 있으면 1013행에서 다시 1을 빼므로 158이 된다. `is_dumb_terminal`이면 80이다.
  - 따라서 159는 "Windows에서 `legacy_windows`가 참이고 `LINES`가 없음"과 원문상 맞는다.
- 실제 실행 경로는 미확인이다. 어느 분기가 실행됐는지, 표준 핸들이 콘솔이 아니어서 `GetConsoleMode`가 실패했는지, `LINES`가 실제로 없었는지는 실행 없이 확인할 수 없고 재측정·프로브는 하지 않았다.
- CLI 분기 원문: `src/moneylab/display/console.py:19` `WIDE_LAYOUT_MIN = 130`, 40행 `wide = console.width >= WIDE_LAYOUT_MIN`. 시험 안에서 생성되는 Console의 폭이 L0a 측정값과 같은지는 미확인이다. 159가 CLI 시험을 통과시킨다고 단정하지 않는다.

### 2.4 조사 호출 8의 DENY (CLAUDE_REPORTED)

- 사용자가 승인한 읽기 전용 조사에서, W_A·W_G 원바이트 식별값·줄바꿈 구성·Ce10 대비 diff·RUN-2 목록을 한 번에 얻는 Python 복합 명령을 Bash 1회로 보냈다.
- 확인된 핵심 문구: `MoneyLab guard [protected-path]: command would change a protected path`. 이 문서 작성자는 이 핵심 문구 앞에 붙은 hook 오류 접두 전체의 원문을 보유하지 않으므로 접두는 인용하지 않는다(원문 미확인). 초안의 접두 인용은 보고에서 재구성한 것이었다.
- 실행 전에 DENY되어 측정은 이루어지지 않았다. 재시도·변형 없이 STOP했다.
- 보호 경로 이름과 복합 측정 구문(`open(`, `git hash-object` 등)을 한 명령에 넣은 것은 Claude의 판단 실수다. guard가 무엇을 근거로 판정했는지는 미확인이다. 기존 STOP을 유지한다.
- 이 DENY를 이유로 구현 gate의 단위 시간을 추가 차감하거나 기존 차감을 환급하지 않는다.

### 2.5 M1–M12 결과 (읽기 전용, CLAUDE_REPORTED)

| ID | 명령 | 결과 |
|---|---|---|
| M1–M8 | W_A 네 파일의 `sha256sum`·`wc -c` (E5-A3 진입 F1–F8과 같은 문자열) | 모두 기존 기대값과 일치 |
| M9 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py` | `22fdfff519ee66728e8cb77d6eb978dd602ef37834326e308176b762fa60b0f6` (조사 스냅샷) |
| M10 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py` | `68816` (조사 스냅샷, W_G0 대비 +709 B) |
| M11 | `git --no-pager -C C:/MoneyLab-diag-m20-dd-01 diff --no-ext-diff --no-textconv 48581a0a223d1e573377c6a7a75db191a315e0e8 -- tests/test_agent_guard.py` | hunk 4개, 내용 변경이 H1–H6에 대응(§5.3 V3의 허용 변경 목록과 같음). 출력 잘림 없음 |
| M12 | `ls -A C:/mltmp/diag-m20-dd-01-test/RUN-2` | 출력 없음(빈 디렉터리) |

- 종료 코드: 12개 모두 도구가 숫자 종료 코드를 제공하지 않았다(`NOT_OBSERVED`). 도구 오류 표시가 없어 정상 종료로 추정한다. 경과 시간은 제공되지 않았다.
- 한계: M9·M10은 해시·크기만 확인한다. M11은 Git의 줄바꿈·필터 처리를 거친 내용 비교이며 CRLF 보존, 단독 CR·LF, BOM, RAW_BLOB, 원바이트 수준의 H1–H6 밖 줄바꿈 변경을 확인하지 않는다. M11 헤더의 `index 8d601da..a9e7a0e`에서 `a9e7a0e`는 필터 적용 결과의 blob이며 RAW_BLOB이 아니다.
- 이번 확인은 시험 통과, A 동결, 측정 전체 완료가 아니다.

### 2.6 처리 분류

- E5-A3은 L0a 불일치라는 즉시 종료 사유로 종료했다(ERRATA-009 §7.5). FIX로 연결하지 않는다. E5-A3-FIX는 열리지 않았고 E5-A4로 승계되지 않는다.
- E5-A3의 회계상 차감, 검사 제출 0/0/0, H1–H6 적용 상태, RUN-2를 승계하고 복구·소급 변경하지 않는다.
- ERRATA-010의 `W_G1`(A3 동결 W_G)은 기록되지 않은 채로 남는다. 이 문서는 그 이름의 의미를 바꾸지 않고, 새 진입 기준을 `W_G2_*`로 따로 정한다.
- 계속은 E5-A4(§6)로만 하며, 단계 B 효력, Ce11 사후 보고에 대한 W_G2 수락, 별도 승인이 필요하다.

### 2.7 ERRATA-010 발행·ERRATA-011 작성 과정 기록 (보존, CLAUDE_REPORTED)

- ERRATA-010 최종 검토본은 Write 도구로 썼다(사용자가 원자적 새 파일 전용 쓰기 미충족, 호출 2·4의 사전 안내 누락, 쓰기 뒤 기준 초안 대조를 기록으로 수락). 발행본(`C:/mltmp/diag-m20-dd-01-review/ERRATA-010.ISSUED.md`)은 원본 바이트에서 `STATUS:` 한 줄만 바꿔 `open(..., 'xb')`로 썼다. ERRATA-010 §6.5(발행본 사본 552행)는 LF·CR 개수와 단독 CR 부재에서 CRLF 구성을 추론하는 문장으로 남아 있으며, 발행본 바이트 유지 지시에 따라 고치지 않았다.
- ERRATA-011 초안 작성 방식: 본문에 보호 경로 문자열이 필요해 Bash `xb` 쓰기는 보호 경로 이름과 쓰기 구문을 한 명령에 섞게 된다. Claude는 이를 실행하지 않고 쓰기 전에 멈췄다(실행 전 판단이며 DENY 관측이 아니다). 사용자가 초안 파일에 한해 Write 도구를 승인했고, 대상 부재 확인(`target_exists False`) 직후 다른 작업 없이 Write 1회로 썼다.
- 초안 내부 대조에서 정정 사항 4개(이름 충돌, §6.4 출처 열과 G4 단서 누락, DENY 접두 재구성, 메타데이터 누락)와 미확인 1개(E2E 경로)를 보고했고, 초안은 고치지 않았다.
- 이 최종 검토본은 사용자가 이 파일에 한해 같은 방식을 승인해, 기준 초안 식별값 확인 → 원문 대조 → 대상 부재 확인(`target_exists False`) 직후 Write 1회로 썼다.
- Write 도구에는 `xb`와 같은 원자적 덮어쓰기 거부 보장이 없다. 부재 확인은 그와 동등한 보장이 아니며, 확인과 쓰기 사이에 다른 주체가 파일을 만들 가능성을 완전히 배제하지 않는다.

## 3. 시간 설계 (미승인 후보. 효력은 §1.1의 단계를 따르며 충분성을 보장하지 않는다)

### 3.1 출발점

- E5 누적 차감 29829 s, ERRATA-010 단계 B 기본 총계 58754 s, 기본 잔여 28925 s(§2.1). 이 문서의 작성·발행으로 새 총계를 적용하지 않는다. 바이트 수락 전까지 현재 계정이 그대로다.
- 58754 s의 후속 배분(ERRATA-010 §3.3): Ce10 900 + E5-A3 10800 + 유지 28200 = 39900 s.
- 종료된 회차: Ce10(배정 900, 보고 소비 175, 미사용 725), E5-A3(배정 10800, 회계상 차감 10800, 미사용 0).
- 유지하는 후속 배분: E5-B 10800 + E5-C 7200 + PRECOMMIT_AUDIT·인계 600 + Codex 커밋 전 확인 600 + COMMIT 900 + CLEAN_COMMIT_E2E 8100 = 28200 s. 확인: 기본 잔여 28925 = 28200 + 725.

### 3.2 단계 A0 (발행본 바이트 수락 뒤)

```text
기본 총계          = 58754 + 900 = 59654 s
FIX 포함 최대 총계 = 69554 + 900 = 70454 s
  (69554 = 58754 + E5-A3-FIX 7200 + E5-B-FIX 3600, ERRATA-010 §3.4)
Ce11 전 기본 잔여  = 59654 − 29829 = 29825 s
Ce11 뒤 기본 잔여  = 59654 − 29829 − c11
c11 = Ce11 gate 실제 소비. 미측정 STOP이면 회계상 차감(900 s)
```

- Ce11 단위 한도는 900 s다. 단계 A0에서 바뀌는 것은 Ce11 900 s 추가 하나뿐이다.
- 단계 A0의 FIX 포함 최대 총계에 남은 E5-A3-FIX 7200 s는 산식상 이월일 뿐이며 실행 권한이 아니다. 단계 B에서 E5-A4-FIX로 바뀐다.

### 3.3 단계 B (Ce11 사후 조건 충족 뒤)

| 단위 | 기존 배정 | 단계 B 배정 | 구분 |
|---|---|---|---|
| Ce5–Ce9, E5-A, E5-A2 | 기존 차감만 남김 | 같음 | 종료(ERRATA-010 §3.3) |
| Ce10 (Codex) | 900 | 보고 소비 175만 남김, 미사용 725 소멸 | 종료 |
| E5-A3 (Claude) | 10800 | 회계상 차감 10800만 남김(미사용 0) | 종료 |
| Ce11 (Codex) | — | 900 | 신규(단계 A0에서 이미 반영, 중복 가산 없음) |
| E5-A4 (Claude) | — | 10800 | 신규 회차 |
| E5-B, E5-C, PRECOMMIT_AUDIT·인계, Codex 커밋 전 확인, COMMIT, CLEAN_COMMIT_E2E | 28200 | 28200 | 유지 |

```text
후속 배분 = Ce11 900 + E5-A4 10800 + 유지 28200 = 39900 s
기본 총계 = 29829 + 39900 = 69729 s
기본 잔여 = 69729 − 29829 − c11 = 39900 − c11

증가분 분해 (단계 A0 59654 대비 +10075 s)
  신규 회차 E5-A4                +10800
  Ce10 미사용 소멸                 −725
  합계                           +10075
```

- Ce10 미사용 725 s의 소멸은 단계 B의 재배정이다. 종료된 gate의 한도를 다른 단위로 옮기지 않는다는 원칙(ERRATA-008 §3, ERRATA-009 §3.1)을 따른 것이며, 실제 소비·회계상 차감의 환급이 아니다.
- 단계 A0의 59654 s와 단계 B의 69729 s는 같은 Ce11 900 s를 포함한다. Ce11 비용은 한 번만 반영한다.
- 재개방과 선택적 Codex 구현 검토에는 기본 배정이 없다. Codex 구현 검토를 수행하려면 ERRATA-005 §7.1 2의 시간 추가 승인이 먼저 필요하다.

### 3.4 FIX 분기

| FIX | 단위 한도 | 적용 |
|---|---|---|
| E5-A4-FIX | 7200 s | 계약상 조건부 선택지. 실패 보고 뒤 별도 승인 때만 더한다. 실행과 편집 범위는 그 승인에서 정한다. E5-A3-FIX의 승계가 아니다 |
| E5-B-FIX | 3600 s | 같음(ERRATA-010 §3.4 유지) |
| E5-C-FIX | 없음 | C 실패는 STOP, 계속하려면 새 ERRATA |

```text
A4-FIX만 승인    : 69729 + 7200        = 76929 s
B-FIX만 승인     : 69729 + 3600        = 73329 s
둘 다 승인(최대) : 69729 + 7200 + 3600 = 80529 s
```

- 자동 FIX, C-FIX, 재개방 권한은 만들지 않는다. FIX 포함 최대 총계는 상한이며 실행 권한이 아니다.

### 3.5 산식과 차감

```text
gate 소비 = 종료 관측 − 시작 관측 + 1 s
E5 누적   = 29829 + c11 + Σ(이후 각 gate 소비)
기본 잔여 = (효력 단계의 기본 총계) − E5 누적
```

- 실패·중단·위반으로 소비한 시간을 복구하거나 소급 변경하지 않는다. 미측정 STOP은 ERRATA-005 §9.4 그대로 실제 소비(미측정), 측정 불확실성, 회계상 차감(단위 한도 전체)을 구분한다. E5-A4의 L0a 실패 종료 시각은 §6.9를 따른다.
- 단위 한도는 다른 단위로 옮기지 않는다. 남은 시간은 실행 권한이 아니다.

### 3.6 gate 밖 조사 시간 (정책 제안)

- gate 밖에서 사용자가 별도로 승인한 읽기 전용 조사(예: E5-A2 뒤 guard 조사, E5-A3 뒤 폭 조사·M1–M12)는 구현 gate 소비와 별도로 기록하고 E5 실행 계정에서 제외한다.
- 과거 조사 시간은 미측정이다. 0 s로 간주하지 않는다.
- 이미 적용한 gate 차감은 환급하지 않는다. 이 정책으로 과거 차감을 다시 계산하지 않는다.

## 4. 검사 횟수 예산 (단계 B, 미승인 후보)

- 횟수는 pytest·ruff·mypy **호출(제출)** 수다(ERRATA-007 §5.3).

| 구분 | pytest | ruff | mypy | 상태 |
|---|---|---|---|---|
| 기존 제출 소비 (E5-A) | 1 | 0 | 0 | 복구하지 않음 |
| 기존 제출 소비 (E5-A2) | 0 | 0 | 0 | 기록 보존 |
| 기존 제출 소비 (E5-A3) | 0 | 0 | 0 | 기록 보존 |
| E5-A4: L1-pre, L1 / L3a / L4a, L4b-A | 2 | 1 | 2 | 새 요청 |
| E5-B: L2 / L3b / L4b | 1 | 1 | 1 | 후속 |
| E5-C: L1, L2 / L3 두 명령 / L4a, L4b | 2 | 2 | 2 | 후속 |
| CLEAN_COMMIT_E2E: 전체 L0–L5 | 2 | 2 | 2 | 후속 |
| **기본 경로 합계 (기존 소비 포함)** | **8** | **6** | **7** | |
| E5-A4-FIX (A-부분검사 전체 재실행) | +2 | +1 | +2 | 실패 보고 뒤 별도 승인 때만 |
| E5-B-FIX | +1 | +1 | +1 | 실패 보고 뒤 별도 승인 때만 |
| **해당 FIX 모두 포함 최대치** | **11** | **8** | **10** | |

```text
fA4, fB ∈ {0, 1}
pytest 상한 = 1 + 0 + 0 + (1+fA4)·2 + (1+fB)·1 + 2 + 2
ruff   상한 = 0 + 0 + 0 + (1+fA4)·1 + (1+fB)·1 + 2 + 2
mypy   상한 = 0 + 0 + 0 + (1+fA4)·2 + (1+fB)·1 + 2 + 2
기본 8/6/7, A4-FIX만 10/7/9, B-FIX만 9/7/8, 둘 다 11/8/10
```

- E5-A4의 횟수는 새로 요청하는 횟수이며 E5-A2·A3의 미사용 횟수를 옮긴 것이 아니다. 상한은 추가 실행 권한이 아니다.

## 5. Ce11 gate (`ERRATA11_FIX`, 단계 A0, Codex 수행)

### 5.1 범위와 예산

- Ce11은 ERRATA-011 배치용 계약 커밋이다. 구현 커밋이 아니다.
- PROTECTED 예외: 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-011.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 수행 주체: Codex. 커밋 예산: Ce11 최대 1회. 수정 예산 없음. 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: 단위 한도 900 s(§3.2). 시각 관측은 ERRATA-005 §9.3의 Codex 방법(PowerShell `(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')` 독립 호출)을 따른다.
- 검증 범위: §5.3의 읽기 전용 대조는 이 계약 배치 gate에 필요한 별도 승인된 검증 범위다. Claude에서 DENY된 명령을 다른 실행 주체로 그대로 우회하는 수단이 아니다. 측정 방법은 Codex의 실제 도구 권한과 활성 guard 판정을 따르며, 막히면 STOP한다(§5.4).
- 이 조항은 Ce11 gate 실행 승인이 아니다. Ce11 gate는 단계 A0 효력 뒤 §5.8 형식의 별도 승인으로만 수행한다.

### 5.2 진입 조건 (배치 전)

- HEAD = Ce10 `48581a0a223d1e573377c6a7a75db191a315e0e8`, HEAD tree = `8adad5841ca90f328384567646e8924b00f987f3`, `cat-file -p HEAD`의 첫 빈 줄 이전 header에서 `parent` 행이 정확히 하나이고 값 = Ce9 `76cd57d3d644922c25120ed7c0c813965ae701fa`(메시지 본문의 문자열은 세지 않는다), branch `codex/diag-m20-dd-01`, index 비어 있음.
- status는 ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_agent_guard.py`, ` M tests/test_explore_1m.py`, ` M tests/test_metrics.py` 5줄뿐이고 untracked 없음.
- 배치 대상 `docs/tasks/DIAG-M20-DD-01/ERRATA-011.md`가 없음.
- 기존 계약 11개 불변: HEAD tree의 `docs/tasks/DIAG-M20-DD-01/`가 정확히 11항목이고 blob·크기가 ERRATA-010 §5.2의 10항목과 `ERRATA-010.md` `6e42397a31132d1b4b43964dca981954254d85e3` 76510과 같다.
- §5.3 V1–V4의 진입 측정이 모두 통과.
- 배치 원본(수락된 발행본)의 원바이트 SHA-256·바이트 = `ERRATA11_SHA256`·`ERRATA11_BYTES`.
- 활성 guard·settings가 ERRATA-004 §4.2 A1·A2 기대값과 같음(guard `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`, settings `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e`).
- 하나라도 다르면 기준을 갱신하지 않고, 덮어쓰거나 고치지 않고 STOP한다.

### 5.3 읽기 전용 검증 (진입과 사후에 각각)

- **V1 W_A 원바이트:** 네 파일을 `open(path, "rb")`로 읽은 원바이트의 SHA-256·바이트·LF·CR·BOM과 `git hash-object --no-filters <path>`(`-w` 없음)의 RAW_BLOB이 메타데이터의 `W_A0_*`와 모두 같아야 한다.
- **V2 W_G 원바이트:**
  - SHA-256 = `22fdfff519ee66728e8cb77d6eb978dd602ef37834326e308176b762fa60b0f6`, 바이트 = 68816이어야 한다. 다르면 STOP.
  - 측정해 보고한다: LF 수, CR 수, CRLF 쌍 수, 단독 CR 수(= CR 수 − CRLF 쌍 수), 단독 LF 수(= LF 수 − CRLF 쌍 수), BOM 유무, RAW_BLOB(`git hash-object --no-filters`, `-w` 없음).
  - 보존 조건: 단독 CR 0, 단독 LF 0, BOM 없음. 줄바꿈 형식은 LF·CR 개수의 일치만으로 판정하지 않고 CRLF 쌍과 단독 CR·단독 LF를 구분해 판정한다.
  - 참고 계산(기대값 아님): W_G0의 1262줄에 M11의 순증 10줄(+5, +1, +1, +3)을 더하면 CRLF 1272쌍이 된다. 판정은 실측으로 한다.
- **V3 H1–H6 내용 대조:**
  - B = `git cat-file -p 48581a0a223d1e573377c6a7a75db191a315e0e8:tests/test_agent_guard.py`의 원출력(`--filters`·`--textconv` 없음). N(x) = x의 모든 CRLF를 LF로 바꾼 바이트열(그 밖의 바이트는 바꾸지 않음).
  - N(W_G)를 줄 단위로 N(B)와 비교해, 차이가 아래 허용 변경과 정확히 같고 나머지 줄이 모두 같아야 한다. hunk 개수만으로 판정하지 않는다.
  - 허용 변경(ERRATA-009 §6.2, ERRATA-010 §6.5):
    - (H1) `bash_payload`의 return 줄 뒤 빈 줄 두 개 다음, `test_wrapper_passes_real_decisions_through`의 `@needs_bash` 앞에 다음 세 줄과 빈 줄 두 개를 삽입:
      `def _wrapper_python() -> str | None:` /
      `    """Interpreter for the wrapper tests below: the configured WT venv when it exists, else this interpreter."""` /
      `    return None if (REPO / ".venv" / "Scripts" / "python.exe").exists() else Path(sys.executable).as_posix()`
    - (H2) `test_wrapper_passes_real_decisions_through`의 세 줄 교체: `run_wrapped(bash_payload("git status"))` → `run_wrapped(bash_payload("git status"), python=_wrapper_python())`; `run_wrapped(bash_payload("git push --force"))` → `run_wrapped(bash_payload("git push --force"), python=_wrapper_python())`; `run_wrapped(bash_payload("git push origin feature/x"))` → `run_wrapped(bash_payload("git push origin feature/x"), python=_wrapper_python())`(각 줄의 `    r, _ = ` 접두는 그대로).
    - (H3) `test_wrapper_turns_failures_into_exit_2`: `    r, _ = run_wrapped(bash_payload("git status"), script=fake)` → `    r, _ = run_wrapped(bash_payload("git status"), script=fake, python=_wrapper_python())`, `    assert r.returncode == 2` 뒤에 `    assert b"failed to run command" not in r.stderr` 한 줄 삽입.
    - (H4) `test_wrapper_kills_a_hanging_hook_before_the_hook_timeout`: `    r, elapsed = run_wrapped(bash_payload("git status"), script=fake)` → `    r, elapsed = run_wrapped(bash_payload("git status"), script=fake, python=_wrapper_python())`, `    assert elapsed < guard_hook()["timeout"], f"took {elapsed:.1f}s"` 뒤에 `    assert b"failed to run command" not in r.stderr` 한 줄 삽입.
    - (H5) `test_wrapper_cannot_fix_invalid_json_with_exit_0`: `    r, _ = run_wrapped(bash_payload("git status"), script=fake)` → `    r, _ = run_wrapped(bash_payload("git status"), script=fake, python=_wrapper_python())`.
    - (H6) `test_wrapper_timing_for_normal_calls`: `    timings = [run_wrapped(bash_payload("git status"))[1] for _ in range(3)]` 한 줄을 다음 네 줄로 교체하고 다음 줄 `    assert max(timings) < 5, f"normal guard calls are too close to the 8 s OS timeout: {timings}"`는 그대로:
      `    runs = [run_wrapped(bash_payload("git status"), python=_wrapper_python()) for _ in range(3)]` /
      `    for r, _ in runs:` /
      `        assert r.returncode == 0 and r.stdout == b"", (r.returncode, r.stdout, r.stderr)` /
      `    timings = [elapsed for _, elapsed in runs]`
  - 변경되지 않아야 하는 것: `test_wrapper_blocks_when_the_interpreter_is_missing` 전체, 공유 helper, 데코레이터, `parametrize`, 주석, 기존 단언과 기대값, 그 밖의 모든 줄.
- **V4 필터와 원바이트의 구분:** `git diff`, `git status`, 필터를 적용하는 `git hash-object`의 결과는 내용 비교의 보조로만 쓴다. V1–V3의 원바이트 판정을 대신하지 않는다. W_G의 committed blob(HEAD tree)은 `W_G0_HEAD_BLOB` = `8d601daf657903836155d07230ba868dd377f81d`이어야 한다.

### 5.4 검증 실패 처리

- V1–V4 중 하나라도 실패하면(W_A 불일치, W_G 스냅샷 불일치, 단독 LF·단독 CR·BOM 발견, 허용 밖 내용·인코딩·줄바꿈 변경):
  - 배치·stage·커밋을 진행하지 않고 STOP한다.
  - 파일을 복원하거나 줄바꿈을 보정하지 않는다.
  - 측정값을 새 기준으로 자동 수락하지 않는다.
  - 이후 처리(복원, 보정, 현 상태 유지, 새 ERRATA)는 결과 보고 뒤 별도 결정으로 남긴다.
- 측정 도구가 DENY·거절·오류로 막히면 다른 도구·경로 표기·실행 주체로 우회하지 않고 STOP한다.
- 사후 검증 실패(커밋 뒤)는 amend, reset, 복원, 재커밋으로 정리하지 않는다. 현재 상태와 기록을 보존하고 STOP한다.

### 5.5 배치·stage·커밋

1. 배치: 수락된 발행본 바이트 그대로 대상 경로에 새 파일 전용 방식으로 둔다. 대상이 이미 있으면 STOP한다.
2. 배치 직후 확인: status = §5.2의 ` M` 5줄 + `?? docs/tasks/DIAG-M20-DD-01/ERRATA-011.md` 1줄, 배치 파일의 원바이트 SHA-256·바이트 = `ERRATA11_SHA256`·`ERRATA11_BYTES`. 다르면 고치지 않고 STOP한다.
3. stage: 그 경로 하나만 경로를 명시해 `git add`한다(`git add .`, `git add -A` 금지). W_A·W_G는 stage하지 않는다.
4. staged 검사: `diff --cached --name-status` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-011.md` 한 줄, `diff --cached --check` 통과, staged blob = `ERRATA11_BLOB`.
5. 커밋 1회. 메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-011`.

### 5.6 사후 조건과 인계

- HEAD = `<Ce11>`. `cat-file -p <Ce11>`의 첫 빈 줄 이전 header에서 `parent` 행이 정확히 하나이고 값이 Ce10 `48581a0a223d1e573377c6a7a75db191a315e0e8`(메시지 본문의 문자열은 세지 않는다).
- `diff-tree Ce10 Ce11` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-011.md` 한 줄.
- Ce11 tree의 committed blob: `ERRATA-011.md` = `ERRATA11_BLOB`. 기존 계약 blob 11개(§5.2) 불변. `tests/test_agent_guard.py`의 committed blob = `W_G0_HEAD_BLOB` `8d601daf657903836155d07230ba868dd377f81d`.
- status ` M` 5줄(§5.2), untracked 없음, index 비어 있음.
- §5.3 V1–V4의 사후 측정이 모두 통과하고, 측정값이 진입 측정값과 같음.
- 활성 guard·settings 불변.
- 인계 보고: `<Ce11>`, `<CE11_TREE>`, `<c11>`(시작·종료 UTC), V1의 W_A 측정값, V2의 W_G 측정값(SHA-256, 바이트, LF, CR, CRLF 쌍, 단독 CR, 단독 LF, BOM, RAW_BLOB), V3의 대조 결과, V4의 committed blob.

### 5.7 W_G2 수락 순서

1. Codex가 §5.6의 인계를 보고한다.
2. 사용자가 그 보고를 확인하고, W_G 측정값을 E5-A4 진입 기대값 `W_G2_*`(`W_G2_SHA256`, `W_G2_BYTES`, `W_G2_LF`, `W_G2_CR`, `W_G2_CRLF`, `W_G2_LONE_CR`, `W_G2_LONE_LF`, `W_G2_BOM`, `W_G2_RAW_BLOB`)로 명시적으로 수락한다.
3. 그 뒤 E5-A4를 §6.11 형식으로 별도 승인한다.

- 현재 조사 스냅샷(`W_G_SNAPSHOT_*`)만으로 검증 완료를 선언하지 않는다. Ce11 보고를 거치지 않은 값은 `W_G2_*`가 될 수 없다.
- `W_G2_*`는 ERRATA-010의 `W_G1`(A3 동결 W_G, 기록되지 않음)과 다른 이름이며 그것을 대신 채우지 않는다.

### 5.8 Ce11 gate 승인 형식 (단계 A0)

첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 ERRATA11_FIX WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e ERRATA-008@d2406b0a766ad19b444d2ee372e5aa0173a1e1f1 ERRATA-009@76cd57d3d644922c25120ed7c0c813965ae701fa ERRATA-010@48581a0a223d1e573377c6a7a75db191a315e0e8
```

첫 줄 뒤의 필수 줄:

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
ERRATA10_SHA256: b9ce201cbd25692435f2eb849a460c302b4ea83b148ab87b59442e720c2a2139
ERRATA10_BYTES: 76510
ERRATA10_BLOB: 6e42397a31132d1b4b43964dca981954254d85e3
ERRATA11_SHA256: <ERRATA11_SHA256>
ERRATA11_BYTES: <ERRATA11_BYTES>
ERRATA11_BLOB: <ERRATA11_BLOB>
W_G_SNAPSHOT_SHA256: 22fdfff519ee66728e8cb77d6eb978dd602ef37834326e308176b762fa60b0f6
W_G_SNAPSHOT_BYTES: 68816
EXPECTED_HEAD: 48581a0a223d1e573377c6a7a75db191a315e0e8
```

- 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.
- Ce11 gate 승인과 이후 승인의 `ERRATA11_*` 값은 같아야 한다.

## 6. E5-A4 (단계 B, Claude)

### 6.1 범위

- E5-A4는 E5-A3의 FIX가 아니라 새 회차다. E5-A3의 STOP, 회계상 차감, 기록을 승계하고 해제하지 않는다.
- 편집 단계는 없다. H1–H6은 이미 W_G에 적용돼 있으며 같은 편집을 반복하지 않는다. ERRATA-010 §6.5(단일 Edit)와 §7(편집 단계 STOP의 종료 시각 예외)은 E5-A4에 적용하지 않는다.
- 허용: 진입 대조, 원문 읽기(Read·Grep), RUN-3 생성, A-부분검사 전체(L0a–L5a), A4 동결 보고.
- 허용하지 않음: W_A·W_G를 포함한 모든 파일 변경, CODE_ROOT 작성, FIX, B, guard·settings·hook 변경, 권한 확인을 위한 시험 Edit·프로브·guard 실행, 환경 변경.
- 실패하면 STOP한다. 수정·재시험은 실패 보고 뒤 E5-A4-FIX의 별도 승인 사항이다.

### 6.2 시간과 관측

- 단위 한도 10800 s. 계획값(구속 한도 아님): 진입 대조·읽기·TEST 생성 3600 s, 검사·동결 보고 확보분 7200 s.
- 관측(최대 3회, `date -u +%Y-%m-%dT%H:%M:%SZ` 독립 호출): 시작(첫 도구 호출) → 검사 전(마지막 준비 호출 뒤, 첫 L0a 호출 직전) → 정상 종료. §6.9의 L0a 실패 종료 시각 관측은 정상 종료 관측의 자리를 쓴다(최대 3회 안).
- 검사 전 판단: A4 잔여 = 10800 − (검사 전 관측 − 시작 관측 + 1 s). A4 잔여 < 7200 s이면 검사를 시작하지 않고 STOP한다(시간 부족 예상, 즉시 종료 사유).

### 6.3 실행 순서

`<PY>` = `C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`, `<WT>` = `C:/MoneyLab-diag-m20-dd-01`, `<TEST>` = `C:/mltmp/diag-m20-dd-01-test/RUN-3`.

1. 승인 형식 확인(§6.11, 도구 호출 없음).
2. 시작 관측(첫 도구 호출).
3. 지정 조회 문자열표 읽기: WT에 배치된 `docs/tasks/DIAG-M20-DD-01/ERRATA-011.md`의 §6.4만 Read·Grep으로 읽는다.
4. 진입 대조 43개(§6.4).
5. 나머지 필요한 원문 읽기(Read·Grep만).
6. TEST 생성: `mkdir C:/mltmp/diag-m20-dd-01-test/RUN-3` (`-p` 없이). 이미 있으면 실패하며, 재사용하거나 삭제하지 않고 STOP한다. `RUN-1`·`RUN-2`는 보존한다.
7. 검사 전 관측과 판단(§6.2).
8. L0a(폭 확인 포함, §6.5) → L1-pre → L1 → L3a → L4a → L4b-A → L5a(§6.6).
9. A4 동결 조회와 보고(§6.10), 정상 종료 관측.

- 3단계의 문자열표 읽기는 지정 선행 읽기이며 순서 위반이 아니다. 3단계에서 §6.4 밖을 읽지 않는다.

### 6.4 진입 조회 문자열표 (43개)

- 조회 문자열과 실행 조건(ERRATA-004 §4.1)은 바꾸지 않는다. 아래 "실행 문자열"과 "출처"는 ERRATA-010 §6.4(발행본 사본 488–530행)와 글자 그대로 같다. 새 문자열은 C23·C24뿐이다. ERRATA-007 §4의 CWD 형식은 이 조회에 적용하지 않는다.
- 출처 행 번호는 ERRATA-010 §6.4가 적은 값(WT 계약 사본 ERRATA-004·006·007·008과 ERRATA-009 발행본 사본 기준)을 옮긴 것이다. 이 문서 작성에서 그 원문 행을 다시 읽지 않았다.

| ID | 실행 문자열 | 출처 | Ce11 이후 기대값 | ERRATA-010 §6.4 대비 |
|---|---|---|---|---|
| G1 | `git -C C:/MoneyLab-diag-m20-dd-01 rev-parse HEAD` | ERRATA-004 §4.2 172행 | `<Ce11>` | 기대값 변경 |
| G2 | `git -C C:/MoneyLab-diag-m20-dd-01 rev-parse "HEAD^{tree}"` | ERRATA-004 §4.2 173행 | `<CE11_TREE>` | 기대값 변경 |
| G3 | `git -C C:/MoneyLab-diag-m20-dd-01 branch --show-current` | ERRATA-004 §4.2 174행 | `codex/diag-m20-dd-01` | 같음 |
| G4 | `git -C C:/MoneyLab-diag-m20-dd-01 cat-file -p HEAD` | ERRATA-004 §4.2 175행 | 첫 빈 줄 이전 header의 `parent` 행이 정확히 하나, 값 = Ce10 `48581a0a223d1e573377c6a7a75db191a315e0e8`. 메시지 본문의 문자열은 세지 않는다 | 기대값 변경 |
| G5 | `git -C C:/MoneyLab-diag-m20-dd-01 diff --cached --name-status` | ERRATA-004 §4.2 176행 | 출력 없음 | 같음 |
| G6 | `git -C C:/MoneyLab-diag-m20-dd-01 status --porcelain=v1 --untracked-files=all` | ERRATA-004 §4.2 177행 | ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_agent_guard.py`, ` M tests/test_explore_1m.py`, ` M tests/test_metrics.py` 정확히 5줄, untracked 없음 | 기대값 변경(4 → 5줄) |
| F1 | `sha256sum C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py` | ERRATA-004 §4.2 178행 | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` | 같음 |
| F2 | `wc -c C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py` | ERRATA-004 §4.2 179행 | `16090` | 같음 |
| F3 | `sha256sum C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py` | ERRATA-004 §4.2 180행 | `7d9064d91dc60744b060aaaf3a2ed609b387886c12affe5a122bcd3de8464e3d` | 같음 |
| F4 | `wc -c C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py` | ERRATA-004 §4.2 181행 | `99511` | 같음 |
| F5 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py` | ERRATA-004 §4.2 182행 | `a4f257b2bbf30d900b5945b854afe021ddd48c51c2b7ec4efd10850dc4630a3d` | 같음 |
| F6 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py` | ERRATA-004 §4.2 183행 | `81001` | 같음 |
| F7 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py` | ERRATA-004 §4.2 184행 | `e82ec739989d65b26b8f9302ed48431525afafe250c4799e5af3eda56faebc04` | 같음 |
| F8 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py` | ERRATA-004 §4.2 185행 | `6386` | 같음 |
| F9 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py` | ERRATA-009 §7.3 425행 | `<W_G2_SHA256>` | 기대값 변경(W_G0 → W_G2) |
| F10 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py` | ERRATA-009 §7.3 426행 | `<W_G2_BYTES>` | 기대값 변경(W_G0 → W_G2) |
| T1 | `git -C C:/MoneyLab-diag-m20-dd-01 ls-tree -l HEAD docs/tasks/DIAG-M20-DD-01/` | ERRATA-004 §4.2 186행 | 정확히 12항목: §5.2의 11항목 + `ERRATA-011.md` `<ERRATA11_BLOB>` `<ERRATA11_BYTES>` | 기대값 변경(11 → 12항목) |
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
| C19 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-009.md"` | ERRATA-009 §7.3 431행 | `0ead0cbf76c8216f486a5a035ac8057f9bed224365a169ec88cbcfd9260443f0` | 같음 |
| C20 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-009.md"` | ERRATA-009 §7.3 432행 | `80462` | 같음 |
| C21 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-010.md"` | ERRATA-010 §6.4 C21(그 문서의 새 문자열, C19와 같은 형태) | `b9ce201cbd25692435f2eb849a460c302b4ea83b148ab87b59442e720c2a2139` | 자리표시자를 발행본 값으로 |
| C22 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-010.md"` | ERRATA-010 §6.4 C22(그 문서의 새 문자열, C20과 같은 형태) | `76510` | 자리표시자를 발행본 값으로 |
| C23 (새 문자열) | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-011.md"` | ERRATA-011 신규(이 문서, C21과 같은 형태) | `<ERRATA11_SHA256>` | 신규 |
| C24 (새 문자열) | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-011.md"` | ERRATA-011 신규(이 문서, C22와 같은 형태) | `<ERRATA11_BYTES>` | 신규 |
| A1 | `sha256sum C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py` | ERRATA-004 §4.2 195행 | `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e` | 같음 |
| A2 | `sha256sum C:/MoneyLab-futval-v8-01-precheck/.claude/settings.json` | ERRATA-004 §4.2 196행 | `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e` | 같음 |

- 순서: G1–G6, F1–F10, T1, C1–C24, A1, A2 (합계 6 + 10 + 1 + 24 + 2 = 43개). 각각 독립 호출이다. 하나라도 DENY, 권한 거절, hook 오류, 비정상 종료 표시, 기대값 불일치가 있으면 STOP하고 남은 명령을 실행하지 않는다.
- 판정은 ERRATA-004 §4.2 그대로다(해시 토큰·바이트 수 토큰 비교, Git status는 원바이트 대조를 대신하지 않음). 종료 코드 표기는 ERRATA-004 §4.3 (b) 그대로다.
- 기대값은 승인값을 쓴다. 새 측정값으로 기준을 자동 갱신하지 않는다. 과거 통과(E5-A3 진입 41/41)는 다음 실행의 통과를 보장하지 않고 재시도 권한을 주지 않는다.
- worktree 조회(W1)는 넣지 않는다(ERRATA-010 §6.4와 같은 이유).
- 진입 대조의 SHA-256·크기 일치는 W_G2의 LF·CR·BOM·RAW_BLOB 동일성을 증명하지 않는다. 그 값들은 A4 동결(§6.10)에서 측정해 `W_G2_*`와 대조한다.

### 6.5 L0a 폭 확인 판정 변경

- 명령은 ERRATA-009 §7.4 6단계 그대로다(`COLUMNS=160` 유지): `COLUMNS=160 PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B -c "import rich.console as c; print(c.Console().width)"`.
- 판정: 출력이 한 줄의 10진 정수(숫자만)이고 그 값이 130 이상이면 통과. 정수가 아니거나 130 미만이면 L0a 실패.
- 근거: CLI 분기 원문 `src/moneylab/display/console.py:19, 40`(`console.width >= 130`). Rich 폭 계산의 원문 설명(§2.3)은 근거로 쓰지 않으며, 실제 분기는 미확인이다.
- 폭 확인 통과는 CLI 시험 통과를 보장하지 않는다. L1-pre에서 지정 사례(`test_redaction_and_cli.py::test_cli_scan_fixture_offline` 포함)가 모두 `passed`이고 skipped 0인지로만 판정한다.
- 이 판정 변경은 E5-A4부터 적용한다. E5-A3에는 소급 적용하지 않는다.
- 환경을 바꿔 160을 강제로 만들거나 시험 기대값을 완화하지 않는다.
- L0a의 다른 항목(Python 버전, WO §7.3.1 import 위치, WT HEAD·tree·status, pytest·ruff·mypy 버전)은 ERRATA-005 §8.1 그대로다. status 기대값은 §6.4 G6의 5줄이다. 도구 버전은 WO §23.1 L0 그대로 보고만 하며, 새 버전 실패 기준을 만들지 않는다.

### 6.6 검사 명령의 변경 부분

- 바뀌는 것은 `<TEST>`가 `RUN-2`에서 `RUN-3`으로 바뀌는 것뿐이다. 그 밖의 글자는 ERRATA-009 §7.4 7–12단계 그대로다.

| 검사 | 바뀌는 부분 (ERRATA-009 §7.4 → ERRATA-011) |
|---|---|
| L1-pre | `--basetemp=C:/mltmp/diag-m20-dd-01-test/RUN-2/pytest-pre` → `--basetemp=C:/mltmp/diag-m20-dd-01-test/RUN-3/pytest-pre` |
| L1 | `--basetemp=C:/mltmp/diag-m20-dd-01-test/RUN-2/pytest-repo` → `--basetemp=C:/mltmp/diag-m20-dd-01-test/RUN-3/pytest-repo` |
| L3a | 변경 없음(TEST 경로를 쓰지 않음) |
| L4a | `--cache-dir <TEST>/mypy-a`의 `<TEST>` = `C:/mltmp/diag-m20-dd-01-test/RUN-3` |
| L4b-A | `--cache-dir <TEST>/mypy-a2`의 `<TEST>` = `C:/mltmp/diag-m20-dd-01-test/RUN-3` |
| L5a | 회차 디렉터리 = `C:/mltmp/diag-m20-dd-01-test/RUN-3` |

- CWD 형식(ERRATA-007 §4.1), 본문 예외(ERRATA-009 §7.4: `COLUMNS=160`은 L1·L1-pre에, W_G 경로는 L3a 대상 끝에), L1-pre 구성(node id 7개, 예상 사례 10개, pytest 호출 1회), L1-pre 판정(전부 `passed`, skipped 0; 아니면 L1 전 STOP)은 그대로다.
- 실행 방식: pytest·mypy는 비동기, ruff(L3a)는 비동기로 하고 시작 전에 채팅에 기록한다(ERRATA-010 §6.8). 각 검사 호출 전에 ERRATA-006 §5.2·ERRATA-007 §5.1의 적합성 확인을 거친다.
- 대기·관측: 검사는 한 번에 하나. 완료 알림 전 출력 조회·폴링·자체 깨우기·다른 호출 금지(ERRATA-009 §5). 결과 관측은 같은 실행의 지정 출력 경로에 한해 검사당 최대 4회, 완료 알림 뒤에만(ERRATA-007 §5.4). PASS 증거(ERRATA-007 §6), 하네스 출력(§7), 정상·STOP 경로(§8)는 그대로다.

### 6.7 도구 권한

- ERRATA-010 §6.6(도구 권한과 결과의 구분)과 §6.7(우회 금지)을 E5-A4의 모든 도구 호출에 그대로 적용한다. 정상 응답을 사용자 허용의 증거로 바꾸지 않고, 확인된 DENY·거절·hook 오류는 뒤의 응답으로 덮어쓸 수 없으며, 응답을 판별할 수 없으면 STOP한다.

### 6.8 판정과 실패

- PASS 기준은 WO §23.1·ERRATA-005 §8.1·ERRATA-007 §6 그대로다. 부분검사의 PASS를 "L0–L5 PASS"라고 부르지 않는다.
- 검사 실패(L1-pre, L1, L3a, L4a, L4b-A의 기준 미달): STOP. E5-A4-FIX는 실패 보고 뒤 별도 승인으로만 연다.
- 즉시 종료 사유: ERRATA-009 §7.5의 목록(L0a 폭 불일치는 §6.5의 판정으로 읽음)에 `RUN-3` 기존재, W_G 진입값 불일치를 더한다. FIX 없음. 계속하려면 새 ERRATA가 필요하다.

### 6.9 L0a 실패의 종료 시각 관측 예외

- 적용 범위: 정상적으로 완료된 L0a 호출(도구가 DENY·거절·hook 오류·시간 초과 없이 결과를 반환한 호출)의 결과가 L0a 필수 조건(§6.5의 폭 판정, WO §7.3.1 import 위치, WT HEAD·tree·status)에 맞지 않아 STOP하는 경우에만 적용한다.
- 허용: 종료 시각 독립 호출 1회(`date -u +%Y-%m-%dT%H:%M:%SZ`). 다른 조회와 섞지 않는다. §6.2의 최대 3회 안에 든다.
- 적용하지 않음: 진입 조회 실패, `RUN-3` 기존재, 검사 전 시간 부족, DENY, 거절, hook 오류, 도구 시간 초과, 그 밖의 검사 전 STOP. 이 경우는 기존 규칙(ERRATA-005 §9.4, ERRATA-006 §4.2·§4.3, ERRATA-007 §8.4 마지막 항목)대로 추가 호출을 하지 않는다.
- 시각 호출이 실패하면 재시도하지 않고 종료를 미측정으로 남긴다. 회계상 차감은 E5-A4 단위 한도 전체 10800 s다.
- 시각 호출이 성공하면 소비 = 종료 관측 − 시작 관측 + 1 s다. 시각 관측 성공은 STOP을 해제하지 않고 FIX 가능 여부를 바꾸지 않는다.
- 이 예외는 과거 회차(E5-A3 등)에 적용하지 않으며 과거 차감을 다시 계산하지 않는다.
- ERRATA-007 §8.3의 "검사"는 L1–L4의 제출 검사(pytest·ruff·mypy)를 뜻한다고 명시한다. L0a는 검사 전 환경 확인이며, 그 실패의 종료 시각은 이 절로만 정한다.

### 6.10 A4 동결

- 기록 항목은 ERRATA-009 §7.6과 ERRATA-010 §6.10 그대로다(A2·A3을 A4로 읽는다). 편집이 없으므로 Edit 결과와 적용 확인 항목은 해당 없음으로 적는다. ERRATA-010 §6.10의 `W_G1` 자리는 이 회차에서 `W_G2_*` 대조로 읽는다.
- A4 동결 시점 W_A의 SHA-256·바이트·LF·CR·BOM·RAW_BLOB이 `W_A0_*`와 같은지 확인한다.
- W_G의 SHA-256·바이트·LF·CR·CRLF 쌍·단독 CR·단독 LF·BOM·RAW_BLOB을 측정해 `W_G2_*`와 같은지 확인한다. 다르면 범위 밖 변경으로 STOP한다.
- 측정 명령은 보호 경로 이름과 쓰기 계열 구문을 한 명령에 섞지 않는 형태로 구성하고, 실제 도구 권한과 guard 판정을 따른다. 막히면 STOP한다.
- 보고는 채팅으로 하고 멈춘다. B를 시작하지 않는다.

### 6.11 E5-A4 승인 형식

첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 IMPLEMENTATION WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e ERRATA-008@d2406b0a766ad19b444d2ee372e5aa0173a1e1f1 ERRATA-009@76cd57d3d644922c25120ed7c0c813965ae701fa ERRATA-010@48581a0a223d1e573377c6a7a75db191a315e0e8 ERRATA-011@<Ce11>
```

필수 줄: §5.8의 `WO_*`–`ERRATA11_*` 줄 전체(`ERRATA11_*`는 발행본 값, `W_G_SNAPSHOT_*`와 Ce11용 `EXPECTED_HEAD`는 제외), 이어서

```text
W_A0_METRICS_SHA256: 43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c
W_A0_METRICS_BYTES: 16090
W_A0_EXPLORE_SHA256: 7d9064d91dc60744b060aaaf3a2ed609b387886c12affe5a122bcd3de8464e3d
W_A0_EXPLORE_BYTES: 99511
W_A0_TEST_EXPLORE_SHA256: a4f257b2bbf30d900b5945b854afe021ddd48c51c2b7ec4efd10850dc4630a3d
W_A0_TEST_EXPLORE_BYTES: 81001
W_A0_TEST_METRICS_SHA256: e82ec739989d65b26b8f9302ed48431525afafe250c4799e5af3eda56faebc04
W_A0_TEST_METRICS_BYTES: 6386
W_G2_SHA256: <W_G2_SHA256>
W_G2_BYTES: <W_G2_BYTES>
EXPECTED_HEAD: <Ce11>
ROUND: E5-A4
```

- `W_G2_SHA256`·`W_G2_BYTES`는 §5.7에서 사용자가 수락한 Ce11 보고값이다. 그 밖의 `W_G2_*`(LF·CR·CRLF·단독 CR·단독 LF·BOM·RAW_BLOB)는 수락 기록을 기준으로 한다.
- 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.

## 7. 계보와 후속 연결 (단계 B)

### 7.1 사슬과 diff

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ce4 → Ce5 → Ce6 → Ce7 → Ce8 → Ce9 → Ce10 → Ce11 → Ci. 중간 구현 커밋은 두지 않고 구현 커밋은 최종 `<Ci>` 하나다. Ce11은 계약 커밋이다.
- Ce11의 유일한 부모는 Ce10, Ci의 유일한 부모는 Ce11이다.
- `diff(Ce10, Ce11)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-011.md`}, 상태 `A` 하나.
- `diff(Ce11, Ci)` ⊆ CODE_ALLOWED ∪ {`tests/test_agent_guard.py`}, `tests/test_agent_guard.py`의 변경은 허용 hunk H1–H6뿐.
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001–011} ∪ `diff(Ce11, Ci)`.

### 7.2 인자와 `ATTEMPT_RESERVED`

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce11 | ERRATA-011 커밋 | `--errata11-commit` | `errata11_commit` | Ce11 gate 사후 조건, D2 parent(Ci) |
| `ERRATA11_SHA256` | 발행본 원바이트 SHA-256 | `--errata11-sha256` | `errata11_sha256` | 발행 보고, 수락, Ce11 gate 진입, D2 |
| `ERRATA11_BYTES` | 발행본 바이트 수 | `--errata11-bytes` | `errata11_bytes` | 같음 |
| `ERRATA11_BLOB` | `git hash-object --no-filters <발행본>` | `--errata11-blob` | `errata11_blob` | 발행 보고, Ce11 gate staged·committed blob, D2 |

- 스키마: `moneylab.diag_m20_dd_01.attempt/12`. attempt/11의 키 전체와 의미를 그대로 두고 위 네 키를 더한다. `contract_commit` = C1은 유지한다.
- 확인 위치 변화: Ce10(`--errata10-commit`)은 D2 parent(Ci)가 아니라 D2 parent(Ce11)에서 확인한다. Ce9 이하는 ERRATA-010 §8.2 그대로다.
- 인자가 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다.
- 이 인자·키·스키마는 B 단위 구현 범위다(ERRATA-005 §6.2의 R14에 `--errata11-*`를 더한다).

### 7.3 D2

- 부모 사슬: Ci→Ce11, Ce11→Ce10, Ce10→Ce9, 이하 ERRATA-010 §8.3 그대로. 각 대상의 `cat-file -p` 조회 성공, 첫 빈 줄 이전 header의 `parent ` 행 정확히 하나, 그 SHA = 기대 부모.
- diff 규칙: `diff(Ce10, Ce11)` = {ERRATA-011}, `diff(Ce11, Ci)` ⊆ CODE_ALLOWED ∪ {`tests/test_agent_guard.py`}(허용 hunk).
- 문서 식별: 기존 열 항목(WO, ERRATA-001–010) + ERRATA-011: Ci tree의 blob = `ERRATA11_BLOB`, `cat-file -p` SHA-256 = `ERRATA11_SHA256`, 길이 = `ERRATA11_BYTES`.

### 7.4 전환표

| 위치 (ERRATA-010 적용 후) | ERRATA-010 | ERRATA-011 이후 |
|---|---|---|
| 회차 입력 증거 | E5-A3: `<Ce10>`, `ERRATA10_*`, W_A0·W_G0 | E5-A4: `<Ce11>`, `ERRATA11_*`, HEAD = `<Ce11>`, tree = `<CE11_TREE>`, W_A0, W_G2 |
| A 동결 | A3 동결(ERRATA-010 §6.10, `W_G1` 기록. E5-A3 STOP으로 생성되지 않음) | A4 동결(§6.10, `W_G2_*` 대조) |
| B 시작 대조 / B 동결 | A3 동결값, `<Ce10>` | A4 동결값, `<Ce11>` |
| PRECOMMIT_AUDIT diff | `diff(<Ce10>, WT)` | `diff(<Ce11>, WT)`, 허용 집합은 그대로 |
| COMMIT ①–⑦ | HEAD = `<Ce10>`, 부모 `<Ce10>` | HEAD = `<Ce11>`, 부모 `<Ce11>` |
| 소스 동일성 비교표 | "Ce10 인계(W_A0·W_G0 재확인)", "A3 진입·동결" | "Ce11 인계(W_A0·W_G2)", "A4 진입·동결". D2 행은 `diff(Ce11, Ci)` |
| gate 순서 | … → Ce10 → E5-A3 → (E5-A3-FIX) → E5-B → … | … → Ce10 → (E5-A3 종료) → Ce11 → (W_G2 수락) → E5-A4 → (E5-A4-FIX) → E5-B → (E5-B-FIX) → E5-C → PRECOMMIT_AUDIT → Codex 커밋 전 확인 → COMMIT → CLEAN_COMMIT_E2E → … |
| 승인 첫 줄 | … `ERRATA-010@<Ce10>` | … `ERRATA-010@48581a0a223d1e573377c6a7a75db191a315e0e8 ERRATA-011@<Ce11>` |
| 필수 줄 | `WO_*`–`ERRATA10_*`, `EXPECTED_HEAD` | + `ERRATA10_*` 발행본 값, `ERRATA11_*`, (E5-A4에 한해) `W_A0_*`·`W_G2_*` |
| E5-A4·B·C와 각 FIX, PRECOMMIT_AUDIT, COMMIT 진입 HEAD | `<Ce10>` | `<Ce11>` |
| 인자·키 | attempt/11 | §7.2 attempt/12 |
| 사슬·D2 | ERRATA-010 §8.1, §8.3 | §7.1, §7.3 |
| 진입 조회 | ERRATA-010 §6.4 (41개) | §6.4 (43개) |
| 회차 디렉터리 | `RUN-2` | `RUN-3` |
| 시간 총계 | A0 48665 / 59465, B 58754 / 69554 | §3.2: A0 59654 / 70454, §3.3–§3.4: B 69729 / 80529 |

### 7.5 B·C·감사·COMMIT·E2E

- ERRATA-010 §8.5를 유지하고 §7.4의 전환만 적용한다. E5-B 10800 s, E5-C 7200 s(C 실패 STOP, C-FIX 없음), PRECOMMIT_AUDIT·인계 600 s, Codex 커밋 전 확인 600 s, COMMIT 900 s(Ci 최대 1회, 부모 `<Ce11>`), CLEAN_COMMIT_E2E 8100 s.
- 회차 디렉터리:
  - E5-B·E5-C(와 각 FIX)는 ERRATA-005 §8.1의 규칙을 따른다: "`<TEST>`: E5-A, E5-A-FIX, E5-B, E5-B-FIX, E5-C, E5-C-FIX 회차마다 `C:/mltmp/diag-m20-dd-01-test/RUN-<n>`을 새로 만든다. `<n>`은 그 회차의 진입 대조에서 확인한 기존 번호 다음 값이다."(WT 계약 사본 358행)
  - CLEAN_COMMIT_E2E는 ERRATA-005 §8.1의 "CLEAN_COMMIT_E2E는 `TEST_RUNTMP_BASE/E2E-1`을 쓴다(WO §23.1). `RUN-<n>` 규칙을 적용하지 않는다."(359행)와 §7.3의 "Ci clean 상태 확인 → `TEST_RUNTMP_BASE/E2E-1` 라운드(L0–L5)"(313행)를 그대로 따른다.
- 중간 구현 커밋은 두지 않고 최종 `<Ci>` 하나를 유지한다. Codex 구현 검토는 선택 사항이며, 하지 않으면 `CODEX_IMPL_REVIEW: NOT_RUN`으로 적는다.

## 8. 조항별 대체와 유지

### 8.1 대체

| 대상 조항 | 기존 내용 | ERRATA-011 대체 내용 | 효력 |
|---|---|---|---|
| ERRATA-010 §3.2 총계 | 48665 / 59465 | §3.2: Ce11 900 s, 59654 / 70454 | A0 |
| ERRATA-005 §10.4 (Ce11 gate 행) | 없음 | §5.8 | A0 |
| ERRATA-005 §10.3 구조의 Ce11 적용 | Ce5–Ce10 gate | §5.1–§5.7 (원바이트 검증 포함) | A0 |
| E5-A3 처리 | STOP 보고 | §2.2–§2.6: 즉시 종료, 회계상 차감 10800 s, 사후 PASS 없음, FIX 없음, A3 동결 기록 미생성 | A0 |
| gate 밖 조사 시간 | 정함 없음 | §3.6 | A0 |
| ERRATA-010 §3.3–§3.4 단위 한도와 총계 | E5-A3 10800, E5-A3-FIX 7200, 58754 / 69554 | §3.3–§3.4: E5-A3 종료, Ce10 미사용 725 소멸, E5-A4 10800, E5-A4-FIX 7200, 69729 / 80529 | B |
| ERRATA-010 §4 검사 횟수 | E5-A3 2/1/2, A3-FIX | §4: E5-A3 제출 0/0/0 기록, E5-A4 2/1/2, A4-FIX, 기본 8/6/7, 최대 11/8/10 | B |
| ERRATA-010 §6 E5-A3 | 범위·순서·진입 41개·단일 Edit·판정·동결(`W_G1`) | §6: E5-A4 범위·순서·진입 43개·편집 없음·판정·동결(`W_G2_*`) | B |
| ERRATA-009 §7.4 6단계 폭 판정 | 출력 `160` 정확히 일치 | §6.5: 10진 정수이고 130 이상(E5-A4부터) | B |
| ERRATA-009 §7.4 7–12단계의 `RUN-2` | `RUN-2` | §6.6: `RUN-3` | B |
| ERRATA-010 §6.5·§7 | 단일 Edit, 편집 단계 STOP 시각 예외 | E5-A4에 적용하지 않음(편집 없음) | B |
| ERRATA-007 §8.3 "검사"의 범위 | 정의 없음 | §6.9: L1–L4 제출 검사. L0a 실패 시각은 §6.9 | B |
| ERRATA-006 §4.3 넷째 항 | STOP 뒤 종료 시각 추가 호출 없음 | §6.9: 정상 완료된 L0a의 필수 조건 불일치 STOP에 한해 1회 | B |
| ERRATA-010 §8 | Ce10 기준, attempt/11 | §7: Ce11 기준, attempt/12 | B |
| ERRATA-005 §6.2 R14 인자 목록 | `--errata10-*`까지 | `--errata11-*` 추가 | B |

### 8.2 유지

- 요구사항 R1–R14와 단위 배치, 네 구현 파일의 허용 변경 범위, ERRATA-009 §6.2의 보호 해제 범위(H1–H6)와 금지.
- ERRATA-009 §6.1 `COLUMNS=160`, §7.4의 검사 명령 본문(§6.6의 TEST 경로 제외), CWD 형식(ERRATA-007 §4), 판정 기준(WO §23.1, ERRATA-005 §8.1).
- SUMS 정의와 COMMIT ⑤·⑥ 순서, srcpin 대상 SRC_SET과 횟수(ERRATA-005 §7.2·§7.3).
- 소비의 정의(ERRATA-005 §8.3, ERRATA-007 §5.3), 재개방의 무효화 규칙.
- 비동기 실행·관측 상한·PASS 증거·하네스 출력·정상·STOP 경로(ERRATA-007 §5–§8), 대기 규칙(ERRATA-009 §5), ruff 비동기(ERRATA-010 §6.8).
- 도구 권한과 결과의 구분, 우회 금지(ERRATA-010 §6.6·§6.7).
- 관측 최대 3회와 STOP 시 소비 측정(§6.9의 예외 제외), 미시작 조건(ERRATA-005 §9.4), 즉시 종료 사유(ERRATA-005 §13.1, ERRATA-009 §7.5).
- 진입 조회 문자열과 실행 조건(ERRATA-004 §4.1·§4.4).
- 회차 디렉터리 규칙(ERRATA-005 §8.1 `RUN-<n>`, CLEAN_COMMIT_E2E `TEST_RUNTMP_BASE/E2E-1`, §7.3).
- 자동 재실행, 프로브, 프로세스 종료, timeout 확대 금지.
- 역할: E5 회차와 CLEAN_COMMIT_E2E는 Claude, Ce11·Codex 커밋 전 확인·COMMIT은 Codex.
- Ci 1회, C1·Ce–Ce10 각 1회(소비됨).
- ERRATA-010의 `W_G1` 이름과 의미, 그 역사 기록.
- RUN-1·RUN-2와 그 내용, 기존 실행 출력.
- 활성 guard, settings, 배포 hook, precheck `guard.py` 미커밋 변경.

## 9. 실패 처리

- Ce11 gate 검증 실패(§5.3): 배치·stage·커밋 없이 STOP. 복원·보정·자동 수락 없음. 이후 처리는 별도 결정(§5.4).
- Ce11 gate의 그 밖의 실패: 즉시 종료 사유. Ce11을 고치거나 다시 만들지 않는다. 계속하려면 새 ERRATA가 필요하다.
- E5-A4 진입·검사 전 실패(진입 불일치, `RUN-3` 기존재, 시간 부족, DENY·거절·hook 오류·시간 초과): 즉시 종료. 기존 규칙대로 추가 호출 없음.
- E5-A4 L0a 실패(정상 완료된 호출의 필수 조건 불일치): 즉시 종료. §6.9의 종료 시각 관측 1회만 허용.
- E5-A4 검사 실패(L1-pre, L1, L3a, L4a, L4b-A): STOP. E5-A4-FIX(단위 7200 s, pytest +2, ruff +1, mypy +2)는 실패 보고 뒤 별도 승인으로만 열며, 실행과 편집 범위는 그 승인에서 정한다. FIX 뒤에는 A-부분검사 전체를 다시 한다.
- E5-B 검사 실패: STOP. E5-B-FIX(단위 3600 s, +1/+1/+1)는 실패 보고 뒤 별도 승인.
- E5-C, CLEAN_COMMIT_E2E 실패: STOP. FIX 없음. 계속하려면 새 ERRATA가 필요하다.
- 자동 FIX, C-FIX, 재개방 권한은 없다.
- 그 밖의 분류와 처리는 ERRATA-005 §13, ERRATA-007 §6.3·§12, ERRATA-009 §13, ERRATA-010 §10 그대로다.

## 10. 미확인 사항, 확정 후보, 남은 단계

### 10.1 미확인 사항

- Rich가 실제로 `legacy_windows` 분기를 탔는지, Bash 도구 아래 표준 핸들의 콘솔 모드, `LINES` 유무(§2.3).
- 시험 안에서 생성되는 Console의 폭이 L0a 측정값과 같은지, `test_cli_scan_fixture_offline`이 E5-A4 조건에서 통과하는지.
- 현재 W_G의 원바이트 LF·CR·CRLF 쌍·단독 CR·단독 LF·BOM·RAW_BLOB(Ce11 V2로 측정). Edit 도구가 CRLF 파일의 새 줄을 CRLF로 썼는지.
- 조사 호출 8의 DENY 판정 근거와 그 hook 오류 접두 전체의 원문.
- E5-A3 시작 관측이 E5-A2 시작보다 약 52분 뒤인 이유.
- M1–M12와 E5-A3 진입 조회의 종료 코드·경과 시간(미관측).
- gate 밖 조사 시간(미측정).
- ruff 비동기 완료 알림의 종료 코드가 ruff 자체의 종료 코드인지(ERRATA-008 §5.3).
- 호출 54(E5-A2) 당시 guard 내부 worktree 조회 실패의 원인(ERRATA-010 §11.1).
- §6.4 출처 열과 §0 원문 확인 이력의 과거 행 번호(이번에 원문 행을 다시 읽지 않은 것).

### 10.2 확정 후보 (사용자 결정 대상)

1. 승계 기록(§2)과 E5-A3 STOP 유지, 사후 PASS 없음, A3 동결 기록 미생성.
2. 시간: Ce11 900 s, 단계 A0 59654 / 70454(Ce11 전 잔여 29825 s), Ce10 미사용 725 s의 단계 B 소멸, 단계 B 69729 / 해당 FIX 승인 시 최대 80529, E5-A4 10800 s(확보분 7200 s). 현재 계정(누적 29829 s, 잔여 28925 s)은 바이트 수락 전까지 그대로다.
3. gate 밖 조사 시간 정책(§3.6).
4. 검사 횟수: E5-A4 2/1/2, 기본 8/6/7, 최대 11/8/10.
5. Ce11 원바이트 검증(§5.3)과 실패 처리(§5.4), W_G2 수락 순서(§5.7).
6. E5-A4: 편집 없음, RUN-3, 폭 판정 ≥130, L1-pre 조건 유지, L0a 실패 종료 시각 예외(§6.9)와 그 범위 제한.
7. E5-A4-FIX·E5-B-FIX는 조건부 선택지이며 실행과 편집 범위는 실패 보고 뒤 별도 승인. 자동 FIX·C-FIX 없음.

### 10.3 남은 단계

1. 사용자의 최종 검토본 검토와 조건 확정.
2. 발행본 생성(별도 승인), 바이트 수락(단계 A0), Ce11 gate(별도 승인, Codex).
3. Ce11 사후 보고 확인과 W_G2 수락(§5.7).
4. Ce11 사후 조건 충족(단계 B) 뒤 §6.11 형식의 E5-A4 별도 승인과 수행 주체의 진입 판단.
