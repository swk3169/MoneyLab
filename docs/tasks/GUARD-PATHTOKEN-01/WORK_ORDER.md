# Work Order: GUARD-PATHTOKEN-01 — 경로 피연산자의 MUTATE 오탐 제한 보완과 결합 명령 G4

## Metadata

```text
WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: GUARD-PATHTOKEN-01
TASK_ID: GUARD-PATHTOKEN-01
TITLE: protected-path 판정에서 경로 피연산자 안의 MUTATE 토큰 오탐을 닫힌 검사 명령 문법에 한해 제거하고, 해석 가능한 결합 명령에 G4를 적용한다
VERSION: 0.1
STATUS: ACCEPTED
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c (사용자가 기준안으로 수락. 원격 main 일치는 2026-12-16 ls-remote 조회 시점의 사실이며, WORKSPACE_SETUP 직전에 다시 확인한다)
CANONICAL_BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959 (2026-12-17 Claude의 로컬 객체 조회 `git rev-parse --verify dce0b864…^{tree}` 보고값. 원격 최신 상태를 뜻하지 않는다. WORKSPACE_SETUP 직전 원격 재확인 조건은 유지한다)
TARGET_BRANCH: <미정. 생성하지 않음>
TARGET_WORKTREE: <미정. 후보만 두고 생성하지 않음>
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: `.github/workflows/ci-tests.yml`의 job `pytest`(`runs-on: windows-latest`). PR_CI에서 해당 workflow·job과 실제 실행 결과의 대응을 확인한다. 표시 이름이 다르다는 이유로 다른 job으로 대체하거나 요구 수준을 낮추지 않는다. 대응이나 성공을 확인할 수 없으면 STOP한다. (이 지정은 CI 실행·네트워크 조회·PR 생성 승인이 아니다)
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
PROPOSED_EXECUTOR: Codex (구현·시험·감사·커밋 준비. 제안이며 미승인. §1.3)
DRAFT_FILE: C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v8.md
DRAFTED: 2026-12-17 (Claude, 최종 검토본 v8: §8 CI 문장의 Metadata 정합과 B1 원바이트 대조 공통 기준 문장만 반영)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v7.md (SHA-256 7d94f6f0113f53952d36cf3dcd6be09582e6a8af24298e7e5094ff722ed877ea, 68794 B, 보존·수정하지 않음). 최종 검토본 v6 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v6.md (SHA-256 2b02394f026805c55a65b8da7353e0578a783874e04ffa989068238c72b4838a, 66596 B), 최종 검토본 v5 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v5.md (SHA-256 d4d1cd01c2a5f2edc08f8b2b2211ab530e95fcea8bbe2d7b4253edc17833d8aa, 66417 B), 최종 검토본 v4 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v4.md (SHA-256 b10b3ca71921bb797b389d26f74415b184245de0312e8f70aec2c73ee24ff0b4, 65465 B), 최종 검토본 v3 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v3.md (SHA-256 6cbcbc945dc06b37384c0a1bb81011590e64e72099055c6580e4ad6577d7f999, 62193 B), 최종 검토본 v2 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final-v2.md (SHA-256 4dc44b220ae439cf28171c7d814e970135df931f51fb1a2c7fc91ac3822669ae, 45539 B), 최종 검토본 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-final.md (SHA-256 a2502719a13d0891ee51578ca8e01adc02608303615fea4325e19918a8cb3625, 37613 B), v2 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED-v2.md (SHA-256 6ac9875447daf740b6dd9d2ae58d6c6975175ed8b27b529c6cd0c64ca71a5075, 32226 B)와 v1 C:/mltmp/diag-m20-dd-01-review/GUARD-PATHTOKEN-01.WORK_ORDER.PROPOSED.md (SHA-256 6f5734b7079577cd799fcc8d3b6c1b3c69006a86bc9f689361bc91e587e08bb4, 30661 B)도 보존
DRAFT_HISTORY: v1 → v2(F1–F5, CI 이름) → 최종 검토본(R1·R2, 수행 주체 제안, E 경계, 착수 제약) → 최종 검토본 v2(기준 재정의, X1·X2) → 최종 검토본 v3(정적 해소, 기준 검증, T·D, wrapper 환경, 검사 횟수) → 최종 검토본 v4(한도 적용 범위 정정, §6.4 N2 조건, 예상 밖 skip·xfail 정의) → 최종 검토본 v5(G1·G2·F1·F2·F3) → 최종 검토본 v6(H1) → 최종 검토본 v7(M 표기, TREE, B1 크기, 원바이트 대조 방법, CI, 결정 기록) → 최종 검토본 v8(이 파일)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 DIAG-M20-DD-01 계약과 별개인 작업 초안이다. DIAG 계약(WO, ERRATA-001–011)을 바꾸지 않는다.
- 이 초안은 설계 채택, 변경 E′의 들여오기·편입, 수행 주체 지정, 예산 개설, 환경 구성, branch·worktree 생성, 기준 검증, 구현, 시험, 커밋, 배포, 활성화, DIAG 재개의 권한을 주지 않는다.
- 기준안 수락(CANONICAL_BASE·B0·B1·E′·N 정의)은 구현·커밋·활성화 승인이 아니다.
- Work Order 최초 생성(`docs/tasks/GUARD-PATHTOKEN-01/WORK_ORDER.md`)과 보호 해제는 사용자의 수락·고정과 해당 gate의 실행 승인 뒤에만 한다.
- 이 문서의 판정 로직과 기대 판정은 guard 원문을 읽고 추론한 정적 설계다. 구현하거나 실행해 검증한 결과가 아니다.
- 착수 전 미결 (a)–(c)는 원문 대조로 정적 해소했다(§6.1). 실제 시험은 실행하지 않았다.
- 작성 방식: 대상 부재 확인(`target_exists_False`) 직후 Write 도구 1회. Write에는 원자적 덮어쓰기 거부 보장이 없다.
- 결정 기록(2026-12-17 사용자 채팅 승인. 설계 방향의 기록이며 어느 gate의 실행 승인도 아니다):
  - N1·N2를 모두 채택한다. 구현 범위와 판정은 이 문서 §3–§5로 한정한다.
  - 후속 수행 주체는 Codex로 계획한다. 실제 수행에는 해당 gate 승인과 도구 권한 확인이 필요하다.
  - 활성 precheck와 분리된 새 worktree를 사용한다. 실제 경로·branch와 도구 권한은 WORKSPACE_SETUP 승인 전에 확정한다(아직 확정되지 않음).
  - E′의 작업 위치 반영(들여오기)과 커밋 포함(편입)은 각각 별도 승인이 필요하다.
  - 원바이트 대조는 SHA-256·바이트 크기·`git hash-object --no-filters`(`-w` 없음)를 함께 대조한다(§1.1).

## 0. 증거와 출처

| 값 | 내용 | 등급·출처 |
|---|---|---|
| precheck HEAD | `adf3f7ad2043c5186c1754fa7be4a2e884408c51` | GIT_VERIFIABLE (Claude 조회) |
| precheck HEAD guard blob (구 B0) | `012cfdd04e1875a89e9a46eecb47bd7d7290bf50` | GIT_VERIFIABLE (Claude 조회). 기준에서 내려 역사 기록으로 둠(§1.1a) |
| 원격 main | `dce0b8645800d3b287dca7950dae8c8fd2ad9a1c` (`git ls-remote`, 2026-12-16 조회 시점) | CLAUDE_REPORTED (조회 시점의 사실. 현재 원격 상태를 보장하지 않음) |
| 원격 작업 branch | `refs/heads/codex/econ-fwd-m20-impl` 없음 | CLAUDE_REPORTED (같은 조회) |
| 조상 관계 | `merge-base --all adf3f7ad dce0b864` = `adf3f7ad…`. precheck HEAD는 CANONICAL_BASE의 조상 | GIT_VERIFIABLE (Claude 조회, 로컬 객체 기준) |
| CANONICAL_BASE guard blob (새 B0) | `64730e02ed4e93cbbd3a19f28eb174ea84287a38`. 같은 커밋의 `.claude` tree `e0a082a6…`, hooks tree `c1a156f2…`(축약 표기) | GIT_VERIFIABLE (Claude 조회) |
| 활성 guard SHA-256 | `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e` | CLAUDE_REPORTED (여러 차례 조회, 모두 같음) |
| 활성 guard RAW_BLOB | `1129f68d38493ca0a6edc03852c3d9798899540b` | CLAUDE_REPORTED (`git hash-object --no-filters`, `-w` 없음). 과거 Codex Ce9 보고값과 같음 |
| guard 텍스트 diff | 구 B0→새 B0: hunk 3개(`_controlled_read` 블록, `raw` 보존, `_controlled_read` 호출). 새 B0→활성 작업 파일: hunk 6개(§1.1). 후보 base에만 있고 활성에 없는 변경은 관측되지 않음 | GIT_VERIFIABLE (Git 텍스트 diff. 원바이트 판정이 아님). 새 B0→활성 diff에 Git 줄바꿈 경고 `LF will be replaced by CRLF the next time Git touches it` 1줄, 명령 실패 아님으로 기록 |
| base guard 이력 | `adf3f7ad..dce0b864`의 guard 경로 커밋 6개: `80b743bf` export, `b43dda99` candidates, `ad2ab7cb` profile ECON-FWD-M20-WO/2, `b876d7d2` diagnose, `c207fb1b` precheck, `57de2eac` AUTO-08 controlled read CLI | GIT_VERIFIABLE. 제목과 코드 일치만으로 승인 이력·소유자를 확정하지 않음 |
| base 시험·문서 diff | `adf3f7ad..dce0b864`: `tests/test_agent_guard.py`(`64d691c`→`8d601da`, 끝에 +160행, AUTO-08·AUTO-09 controlled-read 시험), `docs/agent_workflow.md`(`4e3fd49`→`e1e017d`, controlled-read 규칙). 두 diff 모두 E′(읽기 예외, G4)에 대응하는 변경 없음 | GIT_VERIFIABLE. 전체 blob은 `git ls-tree dce0b864`로 확인: 시험 `8d601daf657903836155d07230ba868dd377f81d`, 문서 `e1e017dfa1ac5d16795c2a2022be8909263924e5` |
| 시험 원문 | `gp_params` 731행, `GP_SHELL_ROWS` 920–999행, `test_gp_shell` 1002–1006행이 precheck HEAD와 CANONICAL_BASE의 시험 blob에서 같은 행 번호. 시험 파일 안에서 `_path_operation`·`protected_mutation` 문자열 없음. HEAD blob 920–1015행을 읽음: `guard.decide`의 `(action, rule)`을 기대값과 비교 | GIT_VERIFIABLE (Claude 조회). E′ 의존 여부는 §6.1에서 정적으로 해소 |
| base 원문 대조 | guard blob `64730e02…`: `git cat-file -p` 출력 전체를 응답 안에서 끝까지 읽음. 시험 blob `8d601daf…`: 하네스가 저장한 출력 1–1263행을 모두 읽음. 문서 blob `e1e017df…`: 하네스가 저장한 출력 1–298행을 모두 읽음. 세 blob 모두 CANONICAL_BASE `dce0b864…`의 것이며 현재 작업 파일로 대신하지 않음 | blob 식별값은 GIT_VERIFIABLE. 판정 분기와 기대값의 대응은 Claude의 정적 추론(CLAUDE_REPORTED). 시험 미실행 |
| 로컬 main | `388f33f662a3dc01147169298bbdd68107f827ef`. 루트 tree에 `.claude` 항목 없음 | GIT_VERIFIABLE (관측 시점의 로컬 ref. 원격 상태 아님) |
| 관측 DENY 1 | DIAG E5-A4 호출 60: `MoneyLab guard [protected-path]: command would change a protected path`, 명령 미실행 | CLAUDE_REPORTED |
| 관측 DENY 2 | 이 초안 검토 중 호출 9: 시험 파일 경로와 검색 패턴 `dd-0`을 함께 담은 `git grep` 명령이 같은 `protected-path`로 DENY, 명령 미실행. 실제 guard 내부 분기와 원인은 미확인. 알려진 위험을 명령 구성에 반영하지 못한 판단 실수로 절차 이탈 기록(사용자 수락) | CLAUDE_REPORTED |
| 원문 근거 | 활성 guard `check_path`·`_check_other_tree`·`_check_relative`(91–158행), `normalize`(167–184행), `PROTECTED`·`MUTATE`(294–303행), `DENY_RULES`·`INLINE_*`·`ASK_RULES`·`_moneylab`(309–377행), `_simple_bash_words`·`_path_operation_text`(460–555행), `_base_command`(558–594행), G4·`check_command`(597–629행), `decide`·`main`(635–672행) | Claude가 읽은 원문 |
| 운영 근거 | `docs/agent_workflow.md` 3–4, 12–21, 40, 70, 79, 152, 154, 165–170행; `.github/workflows/ci-tests.yml` 20, 60–63행; `docs/tasks/TEMPLATE.md` 35, 39행; `docs/tasks/README.md` 41, 102–104, 108–112, 185–188, 211행 | Claude가 읽은 원문(Grep 발췌 포함). `docs/agent_workflow.md` 행 번호는 precheck 작업 파일 기준이다. CANONICAL_BASE 문서(blob `e1e017df…`)의 행 번호는 §6.1·§6.4에 따로 적는다 |
| 검사 한도 적용 범위 | `docs/tasks/TEMPLATE.md`의 `BUDGET_PYTEST` 항목은 DELEGATION 절에 있다. `docs/tasks/README.md` §15는 v1.4를 선언하고 DELEGATION 절을 가진 Work Order에만 적용하며 소급하지 않는다(§7) | 사용자가 제시한 원문 근거. Claude는 v4 작성에서 두 파일을 다시 읽지 않음 |

## GOAL

GOAL: 활성 guard가 경로 피연산자 안의 `dd` 같은 `MUTATE` 토큰을 변경 동사로 오인해, 계약으로 정해진 읽기·검사 명령을 `protected-path`로 DENY하는 문제를 닫힌 명령 문법 안에서만 해소한다. 동시에 해석 가능한 결합 명령에서 G4가 빠져 실제 보호 파일 변경이 ASK로 남는 공백을 줄인다.

## BACKGROUND

BACKGROUND:
- 관측: DIAG-M20-DD-01 E5-A4 호출 60(L1-pre)이 `protected-path`로 DENY되었다.
- 정적 설명:
  - 정규화 문자열에서 `PROTECTED`의 `tests/test_(agent_guard|...)\.py`가 node id에 매칭된다.
  - `MUTATE`의 `\bdd\b`가 경로 `C:/MoneyLab-diag-m20-dd-01`의 `dd`에 매칭된다(하이픈은 단어 문자가 아님).
  - `&&`가 있어 `_simple_bash_words`가 None을 반환하고, 읽기 예외(622–629행)가 적용되지 않는다.
  - `cd`·`--basetemp`는 `MUTATE`에 없어 관여하지 않는다.
- 한계: 실행 당시 guard 바이트와 실제 분기는 직접 관측하지 않았다. 근거는 호출 44의 A1 일치와 이후 같은 SHA-256 조회다.
- 같은 조건이 DIAG L3a(ruff 대상에 W_G 포함)와 W_G의 RAW_BLOB 조회에도 정적으로 해당한다.
- 기존 시험 원문 732행은 "pytest command line is itself checked by the guard, so ids must not carry command words"라고 적어, 같은 종류의 오탐을 이미 인지하고 있다.
- 이 초안 검토 중에도 같은 판정 이름의 DENY가 한 번 더 관측되었다(§0 관측 DENY 2). 원인은 미확인이다.

## 1. 변경 단위와 경계

| 기호 | 내용 | 승인 |
|---|---|---|
| BASE-CR | controlled-read 계열(`_controlled_read` 블록, `raw` 보존, `_controlled_read` 호출). CANONICAL_BASE에 이미 포함 | base의 일부. E′로 다시 편입하지 않는다 |
| E′ | 새 B0(blob `64730e02…`) 대비 활성 바이트(RAW_BLOB `1129f68d…`)의 차이. 경로 읽기 예외·G4·관련 구조 변경(§1.1) | 들여오기·편입·커밋 모두 미승인. 승인 전에는 IMPLEMENTATION·COMMIT에 진입하지 않는다 |
| BV | 기준 검증: B0과 B1에서 같은 base 시험을 표적 실행하고 결과를 대조(§6.2) | 실제 실행과 E′ 들여오기를 해당 gate 승인에 명시해야 한다. 이 문서는 그 승인이 아니다 |
| N1 | E′ 위에 더하는 닫힌 검사 명령 문법에 한한 경로 피연산자 가림 대조(§3) | IMPLEMENTATION 승인 |
| N2 | E′ 위에 더하는 해석 가능한 결합 명령의 구간별 G4(§4) | IMPLEMENTATION 승인 |
| T | `tests/test_agent_guard.py` 회귀시험: N1·N2와 E′ 회귀(§6.3) | IMPLEMENTATION 승인. 기존 기대값 변경은 사례별 별도 승인(§6.3) |
| D | `docs/agent_workflow.md` 판정 규칙 설명(§6.4) | IMPLEMENTATION 승인 |
| ACT | 활성 파일 교체와 활성 확인 | 별도 운영 단계, 별도 승인(§9.2) |
| DIAG | DIAG 후속 ERRATA와 재개 | 별도 승인(이 Work Order 밖) |
| E (역사) | 구 B0(precheck HEAD blob `012cfdd0…`) 대비 활성 바이트의 차이(§1.1a) | 기준에서 내림. 역사 기록으로 보존 |

### 1.1 E′의 내용 (새 B0 대비 활성 작업 파일, Git 텍스트 diff, hunk 6개)

1. `import shlex` 추가
2. 읽기 예외 계열 함수 신설: `_simple_bash_words`, `_protected_word`, `_literal_path`, `_path_operation_text`
3. base의 `check_command`를 `_base_command(..., path_operation=None)`으로 이름 변경. `MUTATE` 대조 대상을 `path_operation`으로 바꿀 수 있게 함(base의 `raw` 보존과 `_controlled_read` 호출은 그대로 유지됨)
4. G4 `_protected_mutation_operand`와 새 `check_command` 래퍼
5. `main(..., root=None)` 매개변수와 그에 맞춘 `decide` 호출 분기

- 위 내용은 Git 텍스트 diff로 본 것이며 원바이트 판정이 아니다. diff 출력에 Git 줄바꿈 경고가 있었다(§0). 원바이트 대조는 SHA-256·바이트 크기·`git hash-object --no-filters`(`-w` 없음)를 함께 대조한다(§12 5에서 확정).
- E′의 출처, 소유, 승인 이력, Work Order는 미확인이다. 이 사실은 승인으로 해소되지 않는다. 주석 표식과 커밋 제목은 승인 근거로 쓰지 않는다.
- 활성 바이트는 검토 기준으로만 쓴다. 기존 활성 기능을 base보다 새롭거나 다르다는 이유만으로 삭제하거나 덮어쓰지 않는다. 기존 미커밋 변경을 자동으로 편입하거나 제거하지 않는다.
- E′를 별도 작업 위치에 들여오는 행위와 E′를 커밋에 편입하는 행위는 각각 아직 승인되지 않았다(출처 미확인과 별개의 권한 문제). 실제 들여오기·편입·커밋은 각 gate 승인에서 범위를 명시해야 한다.
- N1·N2는 E′의 함수(`_base_command`, `_path_operation_text`, `_simple_bash_words`, G4, `check_command`)에 의존한다. 따라서 E′를 들여오지 않으면 N1·N2를 구현할 수 없고, E′를 편입하지 않으면 N1·N2를 커밋할 수 없다. 이 의존을 숨기지 않는다.
- E′를 편입해 커밋하는 경우, 커밋 diff에는 E′ 전체가 함께 들어간다. 그때는 편입 대상 전체를 커밋 전 보고에 나열한다. E′ 편입 승인이 없으면 COMMIT에 진입하지 않는다.
- 현재 precheck worktree(`C:/MoneyLab-futval-v8-01-precheck`)와 활성 파일은 이 작업 동안 바꾸지 않는다.

### 1.1a 기존 E (역사 기록, 구 B0 = precheck HEAD 기준, hunk 6개)

1. `import shlex` 추가
2. `_controlled_read` 블록(+55행). 주석 표식: `AUTO-08-CONTROLLED-READ D13`, `AUTO-09-CONTROLLED-READ-PRECHECK D11 (a)`, `ERRATA-001 E5 (a)`
3. 읽기 예외 계열 함수 신설: `_simple_bash_words`, `_protected_word`, `_literal_path`, `_path_operation_text`
4. 기존 `check_command`를 `_base_command`로 이름 변경. `raw` 보존, `_controlled_read` 호출 삽입, `MUTATE` 대조 대상을 `path_operation`으로 바꿀 수 있게 함
5. G4 `_protected_mutation_operand`와 새 `check_command` 래퍼
6. `main(..., root=None)` 매개변수

- 관계(텍스트 diff 기준): E = E′ + BASE-CR. BASE-CR(E의 2와 4의 `raw` 보존·`_controlled_read` 호출)은 §0의 base 커밋 6개에 들어 있다.
- 이 기록과 이전 조사 기록은 삭제하지 않는다.

### 1.2 바이트 경계와 식별값

| 경계 | 정의 | 보고할 식별값 |
|---|---|---|
| B0 = CANONICAL_BASE | guard blob `64730e02ed4e93cbbd3a19f28eb174ea84287a38`. 시험 파일(blob `8d601daf657903836155d07230ba868dd377f81d`)·문서(blob `e1e017dfa1ac5d16795c2a2022be8909263924e5`)도 같은 CANONICAL_BASE `dce0b864…`의 blob | blob |
| B1 = B0+E′ | 기존 활성 바이트. SHA-256 `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`, 크기 35537 B, RAW_BLOB `1129f68d38493ca0a6edc03852c3d9798899540b` (세 값 모두 2026-12-17 Claude 직접 조회 보고) | SHA-256, 크기, RAW_BLOB |
| B2 = B1+N1+N2 | 시험 대상 guard 바이트 | SHA-256, RAW_BLOB |
| 시험 파일 | CANONICAL_BASE 시험+T | SHA-256, RAW_BLOB |
| 문서 | CANONICAL_BASE 문서+D | SHA-256, RAW_BLOB |

- 이 문서에서 B1과의 원바이트 일치를 요구하는 모든 확인은 본 항목의 SHA-256·크기 35537 B·RAW_BLOB을 함께 대조한다. §0의 과거 관측 기록은 당시 확인한 항목을 기록한 것이며 소급하여 관측 항목을 늘리지 않는다. 이 문장은 B2·시험·문서의 아직 측정하지 않은 식별값을 정하거나, 기존 blob 대조 규칙을 바꾸지 않는다.
- B0·B1·E′는 CANONICAL_BASE `dce0b864…` 기준이다. 구 B0(`012cfdd0…`)는 역사 기록이다.
- WORKSPACE_SETUP 직전 재확인에서 원격 main이 CANONICAL_BASE와 다르거나, base의 guard·시험·문서 blob이 이 문서의 값과 다르면 B0·B1·E′를 자동으로 바꾸지 않는다. STOP하고 새 base 수락을 기다린다. 다른 기준 파일을 자동으로 수락하지 않는다.
- diff는 B0→B1(E′ 전체)과 B1→B2(N1·N2)를 나눠 보고한다.
- 시험을 실행할 때마다 그 시점의 guard 바이트(B0·B1·B2 중 해당하는 것)와 시험 파일의 SHA-256·RAW_BLOB을 보고한다.
- 기준 검증(§6.2)에서는 시험 파일과 문서를 CANONICAL_BASE blob 그대로 두고 guard만 B0에서 B1로 바꾼다.
- 활성화할 바이트는 시험한 B2와 같아야 한다. 기존 활성 바이트 B1과 B2의 차이는 N1·N2와 정확히 같아야 한다.
- 시험한 바이트, 커밋할 바이트, 활성화할 바이트 중 하나라도 다르면 STOP한다.

### 1.3 수행 주체 (제안, 미승인)

- 별도 guard 유지보수 작업의 구현·시험·감사·커밋 준비 수행 주체로 Codex를 제안한다.
- 이 제안은 이미 차단된 DIAG 검사 명령을 Codex에게 넘겨 실행하는 것이 아니다. 별도 계약으로 guard 자체를 유지보수하는 작업이다.
- 실제 착수에는 사용자의 별도 실행 승인과 Codex의 실제 도구 권한이 모두 필요하다. 어느 쪽도 다른 쪽을 대신하지 않는다.
- Claude 전용 hook·승인 창이 Codex에도 적용된다고 가정하지 않는다. 반대로 Codex의 권한 거절, 자동 승인 검토 거절, 도구 오류를 무시하거나 우회할 수 있다는 뜻도 아니다. 그런 일이 생기면 STOP한다.
- Claude는 현재 세션에서 guard 편집을 시도하지 않는다. 근거(활성 guard 원문, Claude의 Edit·Write 기준):
  - 세션 루트(precheck)의 `.claude/hooks/guard.py`: ASK `protected-edit`(148–149행). 그러나 활성 파일이고 E′가 있으므로 이 작업에서 바꾸지 않는다.
  - 별도 worktree의 같은 경로: DENY `claude-settings`(101–105행). worktree 판정보다 먼저 적용된다.
  - Bash로 변경: DENY `protected-path`.
  - guard는 Work Order·`ALLOWED_FILES`를 읽지 않는다. 계약의 보호 해제는 이 판정을 바꾸지 않는다.
- 현재 활성 guard, settings, precheck worktree는 그대로 보존한다. 별도 작업 위치는 후보로만 두고 생성하지 않는다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS (각 gate의 승인과 수행 주체의 실제 도구 권한 안에서만):
- 작업 위치에서 ALLOWED_FILES 세 파일을 §3–§6 범위로 편집
- 오프라인 시험 실행(사용자가 승인한 제출 횟수와 §7의 실행 조건 안)
- 읽기 전용 조회(Git 식별값, 파일 해시)
- 채팅 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- `.claude/settings.json`·`.claude/settings.local.json` 변경
- 현재 precheck worktree의 파일 변경, 활성 guard 교체(ACTIVATION 승인 전)
- 활성 precheck의 venv·settings를 시험 환경으로 쓰기 위한 수정, 경로 연결(링크·junction 등)로 대신하기
- E′의 내용 변경·삭제·base 또는 HEAD 복원, 승인 없는 E′ 들여오기·편입
- `MUTATE`·`PROTECTED`·`DENY_RULES`·`ASK_RULES`·`INLINE_*`·`_controlled_read` 정의의 완화
- 일반적인 Python inline-code 허용, 새 측정 스크립트 추가
- DIAG 계약(WO, ERRATA)과 DIAG worktree 변경
- `git add .`·`git add -A`, `--no-verify`, amend, force push, 자동 복원
- guard 우회(변수 조립, 스크립트 경유, 인코딩), 차단된 명령을 다른 실행 주체로 넘겨 실행
- Claude의 현재 세션에서 guard 편집 시도
- 어느 수행 주체든 권한 거절·검토 거절·도구 오류의 우회나 변형 재시도
- 시험 실패·환경 문제를 skip·xfail·기대값 완화·재실행으로 덮기

## ALLOWED_FILES

ALLOWED_FILES (후보, 계약에서 확정):

| 파일 | 변경 범위 | 보호 판정(활성 guard, Claude 도구 기준) | 비고 |
|---|---|---|---|
| `.claude/hooks/guard.py` (M) | B0 대비: 승인된 E′ 바이트를 내용 변경 없이(§1.1. 작업 위치 반영은 들여오기 승인 시, 커밋 포함은 편입 승인 시) + N1·N2. 기존 정의와 E′의 동작은 바꾸지 않음. 이 범위 표기는 E′ 들여오기·편입·커밋의 승인이 아님 | 별도 worktree에서 Edit·Write는 DENY `claude-settings`(101–105행), Bash는 DENY `protected-path`, 세션 루트에서만 ASK | 수행 주체 Codex 제안(§1.3). Codex 쪽 판정은 미확인. 막히면 STOP하고 보고 |
| `tests/test_agent_guard.py` (M) | T만(§6.3). 기존 행의 기대값 변경은 §6.3의 사례별 열거·승인을 거친 것만 | 별도 worktree에서 ASK `protected-edit`(133–137, 148행). worktree 조회 실패 시 DENY(130–131행) | Codex 쪽 판정은 미확인 |
| `docs/agent_workflow.md` (M) | D만(§6.4) | 위와 같음 | 3–4행: guard 규칙을 바꾸면 이 문서도 같이 바꾼다 |

- 세 파일의 기준 바이트는 CANONICAL_BASE `dce0b864…`의 blob이다(§1.2).
- 이 세 파일의 보호 해제는 이 Work Order의 수락·고정 뒤 IMPLEMENTATION gate 승인으로만 한다(README 102–104행).
- 변경에는 Work Order 범위, 사용자의 Gate Authorization, 수행 주체의 도구 권한·guard 판정이 모두 필요하다(README 108–112행). Work Order는 도구 권한이나 guard 판정을 대신하지 않는다.

## PROTECTED_FILES

PROTECTED_FILES:
- `docs/tasks/GUARD-PATHTOKEN-01/**`
- `.claude/settings.json`, `.claude/settings.local.json`, `.claude/skills/**`
- `tests/test_skills.py`, `tests/test_repo_hygiene.py`
- 사전등록·연구 계약 파일, `docs/tasks/DIAG-M20-DD-01/**`, DIAG worktree 전체
- ALLOWED_FILES 밖의 모든 tracked 파일

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅

## DESIGN_CONTRACT

DESIGN_CONTRACT: 아래 §2–§5. 모두 미검증 정적 설계다.

## 2. 원칙

- 원문 명령은 바꾸지 않는다.
- N1이 만드는 것은 `protected-path` 분기의 `MUTATE` 대조에 쓰는 별도 표현(`path_operation`) 하나뿐이다.
- 다음 판정은 계속 원문의 정규화 문자열 `c`로 한다: `DENY_RULES`, `_controlled_read`, `PROTECTED`, `locked`, 보호 경로 리다이렉트, `DELETE_MOVE`, `ASK_RULES`, inline-code, untracked-script, `_moneylab`.
- N1은 실행 파일, 프로그램명, 옵션명, node id 선택자를 가리지 않는다. 가리는 것은 §3.3의 경로 자리뿐이다.
- 허용 문법은 검사 명령의 **형식**을 허용할 뿐이다. 그 명령이 실행하는 코드(시험 코드, ruff 규칙, git 내부 동작)의 효과가 안전하다는 주장이 아니다. guard는 실행 중 효과를 보지 않는다(agent_workflow.md 20–21행).
- 문법 해석에 실패하면 결과는 "기존 판정 유지"다. 기존 판정이 DENY·ASK·PASS 중 무엇이든 그대로 둔다.

## 3. N1: 닫힌 검사 명령 문법

### 3.1 적용 조건과 순서

N1은 `check_command`에서 `original`(= `_base_command(cmd)`)이 `protected-path` DENY일 때만 동작한다.

1. 기존 읽기 예외: `_simple_bash_words` → `_path_operation_text` → 재판정. PASS면 PASS. 바꾸지 않는다.
2. 1이 PASS를 내지 않으면 N1 문법(§3.2)으로 해석한다. 해석에 실패하면 `original`을 반환한다.
3. 해석에 성공하면 §3.3의 대조 표현으로 `_base_command(cmd, ..., path_operation=<대조 표현>)`을 다시 판정한다. 결과가 PASS일 때만 다음으로 가고, 아니면 `original`을 반환한다.
4. N2 채택 시: 3이 PASS여도 N2(§4)의 구간별 G4를 적용한다. 허용 형태에는 G4 대상 프로그램이 없으므로 정적으로는 통과하지만, 순서를 고정해 둔다. G4가 참이면 `protected-path` DENY다. N2를 채택하지 않는 경우 3의 PASS 뒤 처리 방식은 N1·N2 채택 결정 때 함께 확정한다(§12 2). 수행 주체가 임의로 정하지 않는다.

### 3.2 문법 (Bash 도구, 원문 기준)

전체 문자열:
- CR·LF가 없다.
- 다음 문자가 하나라도 있으면 해석하지 않는다(기존 판정 유지): `'`, `"`, 백슬래시, `$`, 백틱, `;`, `|`, `<`, `>`, `(`, `)`, `*`, `?`, `[`, `]`, `{`, `}`, `~`, `!`, `#`, `&&` 밖의 `&`.
- 토큰은 스페이스·탭으로만 나눈다.

구간:
- 독립 토큰 `&&`가 0번 또는 1번 나온다. 구간은 1개 또는 2개다.
- 구간이 2개면 첫 구간은 정확히 `cd PATH`이고, 그 PATH는 보호 단어(`_protected_word`)가 아니어야 한다.
- 마지막 구간은 `ENV* CMD`다.

PATH:
- 형식: `[A-Za-z]:/[A-Za-z0-9._/-]+` 또는 `[A-Za-z0-9_.][A-Za-z0-9._/-]*`
- 첫 글자는 `-`가 아니다. `..` 구성요소가 없다. 드라이브 표기 밖의 `:`가 없다.

ENV (마지막 구간에서 CMD보다 앞에만, 이름마다 최대 1회. F-HASH에는 ENV를 허용하지 않는다):

| 이름 | 허용 값 |
|---|---|
| `COLUMNS` | `[1-9][0-9]{0,3}` |
| `PYTHONDONTWRITEBYTECODE` | `1` |
| `PYTHONPATH` | PATH 하나, 보호 단어 아님 |
| `MYPYPATH` | PATH 하나, 보호 단어 아님 |

- 다른 이름이 오면 해석하지 않는다.

PY:
- 정확히 `python`이거나, `/python.exe`로 끝나는 절대 PATH(대소문자 무시).

CMD (셋 중 하나):

1. F-PYTEST: `PY [-P] [-B] -m pytest OPT* NODE*`
   - `-P`, `-B`는 각각 최대 1회이고 이 순서를 지킨다.
   - OPT는 아래 넷뿐이며 각각 최대 1회, 순서는 자유다.
     - `-p no:cacheprovider` (두 토큰. `-p` 뒤 다른 값은 해석하지 않음)
     - `--basetemp=PATH` (한 토큰, PATH는 보호 단어 아님)
     - `-q`
     - `-rA`
   - `-`로 시작하는 그 밖의 토큰은 NODE로 받지 않는다. 있으면 해석하지 않는다(예: `-c`, `-o`, `-x`, `--rootdir`, `--junitxml`, `--confcutdir`, `--import-mode`).
   - NODE: `PYFILE` 또는 `PYFILE::SEL(::SEL)*`. PYFILE은 `.py`로 끝나는 PATH, SEL은 `[A-Za-z_][A-Za-z0-9_]*`. 매개변수 id(`[...]`)는 허용하지 않는다.
2. F-RUFF: `PY -m ruff check --no-cache PYFILE+`
   - 정확히 이 순서다. 그 밖의 옵션(`--fix`, `--unsafe-fixes`, `--config`, `--output-file`, `format` 등)이 있으면 해석하지 않는다.
3. F-HASH: `git [-C PATH] hash-object --no-filters PATH`
   - 대상 PATH는 정확히 1개다. `-w`, `--stdin`, `--stdin-paths`, `-t`, `--path`가 있으면 해석하지 않는다.

기존 읽기 예외 형태(`sha256sum`, `wc -c`, `cmp`, 기존 git 형태)는 바꾸지 않는다. 단일 구간에서만 허용하며 `cd PATH &&` 뒤로 넓히지 않는다.

플러그인, 설정 변경, 대체 실행, 출력 파일 생성 옵션은 이 문법에 없다. 추가하려면 별도 승인과 계약 변경이 필요하다.

### 3.3 대조 표현

- 원문 토큰 순서를 유지하고 다음 토큰만 빈 문자열로 바꾼다.
  - `cd`의 PATH
  - `PYTHONPATH`·`MYPYPATH`의 값(`NAME=`는 남김)
  - `--basetemp=`의 값(`--basetemp=`는 남김)
  - NODE의 PYFILE 부분(`::SEL`은 남김)
  - F-RUFF의 PYFILE
  - F-HASH의 `-C` PATH와 대상 PATH
- 실행 파일, 프로그램명, 옵션명, SEL, `COLUMNS` 값, `PYTHONDONTWRITEBYTECODE` 값, `&&`는 가리지 않는다.
- 결과에 기존 `plain_text`를 적용해 `path_operation`으로 넘긴다.
- SEL 안의 단어가 `MUTATE`에 매칭되면(예: `x.py::rm`) 그대로 DENY가 된다. 보수 쪽이다.

## 4. N2: 해석 가능한 결합 명령의 구간별 G4

### 4.1 적용 순서 (`check_command`)

`original`이 DENY가 아닐 때:
1. 기존 G4: `_simple_bash_words(cmd, bash, allow_markers=True)`가 단일 명령을 돌려주면 `_protected_mutation_operand`를 적용한다. 참이면 `protected-path` DENY. 바꾸지 않는다.
2. 1이 단일 명령을 돌려주지 않으면(None) N2를 적용한다.
3. N2에서도 참이 없으면 `original`을 반환한다.

`original`이 `protected-path` DENY일 때: §3.1 순서를 따른다(N2는 채택 시 §3.1의 4단계에서만. 미채택 시 처리는 §3.1 4단계에 적은 대로 채택 결정 때 확정한다).

`original`이 그 밖의 DENY일 때: 그대로 반환한다(기존과 같음).

### 4.2 N2 분해

- 원문을 따옴표를 인식하며 훑어, 따옴표 밖의 `&&`와 `;`에서 나눈다.
- 따옴표 밖에 `|`, `<`, `>`, `(`, `)`, `$`, 백틱, 백슬래시, CR·LF, `&&` 밖의 `&` 중 하나라도 있으면 해석하지 않는다(기존 판정 유지).
- 각 구간을 `_simple_bash_words(구간, bash, allow_markers=True)`로 단어로 나눈다. 한 구간이라도 None이면 해석하지 않는다(기존 판정 유지).
- 구간 중 하나라도 `_protected_mutation_operand`가 참이면 `protected-path` DENY다.

### 4.3 남는 공백

- 해석할 수 없는 결합 명령에서 보호 파일을 바꾸는 명령은 기존 판정(ASK 등) 그대로 남는다. 예: §5의 U18.
- 이 공백을 안전하다고 주장하지 않는다.

## 5. 판정 전환 (정적 기대)

### 5.1 표기

- 표의 `<WT>` = `C:/MoneyLab-diag-m20-dd-01`, `<PY>` = `C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`. 표 안의 문자열은 형태를 보이기 위한 **표본**이다.
- 실제로 승인·제출할 실행 문자열은 §5.2처럼 전문으로 적는다. 시험 파일에서는 이 표본을 임시 경로 기준 문자열로 바꿔 쓴다.

### 5.2 실제 문자열 (역사 표본과 계약 유도 문자열)

P1 (DIAG E5-A4 호출 60에 제출되어 DENY된 문자열 전문. 역사 표본이며, 이후 DIAG 회차의 `RUN-<n>`과 다르다):

```text
cd C:/MoneyLab-diag-m20-dd-01 && COLUMNS=160 PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/mltmp/diag-m20-dd-01-test/RUN-3/pytest-pre -q -rA tests/test_agent_guard.py::test_wrapper_passes_real_decisions_through tests/test_agent_guard.py::test_wrapper_turns_failures_into_exit_2 tests/test_agent_guard.py::test_wrapper_blocks_when_the_interpreter_is_missing tests/test_agent_guard.py::test_wrapper_kills_a_hanging_hook_before_the_hook_timeout tests/test_agent_guard.py::test_wrapper_cannot_fix_invalid_json_with_exit_0 tests/test_agent_guard.py::test_wrapper_timing_for_normal_calls tests/test_redaction_and_cli.py::test_cli_scan_fixture_offline
```

P2 (ERRATA-009 §7.4 9단계 문자열(CWD 형식 포함)에 `<PY>`·`<WT>`를 대입한 문자열. 아직 제출된 적 없음):

```text
cd C:/MoneyLab-diag-m20-dd-01 && C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe -m ruff check --no-cache C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py
```

P3 (ERRATA-011 §6.10의 W_G RAW_BLOB 측정에 쓸 수 있는 형태로 설계한 문자열. ERRATA-011 §5.3 V2의 `git hash-object --no-filters`(`-w` 없음) 형태에 `-C`를 더한 것이다. 승인·실행된 Claude 측정 명령이 아니며, 아직 제출된 적 없음):

```text
git -C C:/MoneyLab-diag-m20-dd-01 hash-object --no-filters C:/MoneyLab-diag-m20-dd-01/tests/test_agent_guard.py
```

- 이 세 문자열을 DIAG에서 다시 제출하려면 DIAG 후속 ERRATA와 그 gate 승인이 필요하다. 이 Work Order는 그 승인이 아니다.

### 5.3 DENY → PASS (N1)

| # | 문자열 | 현재(정적) | 보완 뒤(정적) |
|---|---|---|---|
| P1 | §5.2 P1 | DENY `protected-path` | PASS |
| P2 | §5.2 P2 | DENY `protected-path` | PASS |
| P3 | §5.2 P3 | DENY `protected-path` | PASS |

### 5.4 ASK → DENY (N2, 명시적 판정 강화)

| # | 문자열 | 현재(정적) | 보완 뒤(정적) |
|---|---|---|---|
| G1 | `cd C:/Repo && git checkout -- tests/test_agent_guard.py` | ASK `git-history` | DENY `protected-path` |
| G2 | `cd C:/Repo && git restore tests/test_agent_guard.py` | ASK `git-history` | DENY `protected-path` |
| G3 | `git status; git checkout -- .claude/settings.json` | ASK `git-history` | DENY `protected-path` |
| G4 | `cd C:/Repo && git checkout -- "tests/test_agent_guard.py"` | ASK `git-history` | DENY `protected-path` |

### 5.5 변화 없음 (현재 판정 = 보완 뒤 판정, 정적)

| # | 문자열 | 판정 | 이유 |
|---|---|---|---|
| U1 | `cd <WT> && <PY> -c "print(1)" <WT>/tests/test_agent_guard.py` | DENY | 따옴표 → N1 해석 안 함, 기존 판정 유지 |
| U2 | `cd <WT> && x-dd <WT>/tests/test_agent_guard.py` | DENY | 허용 형태 아님 |
| U3 | `cd <WT> && <PY> -m ruff check --fix <WT>/tests/test_agent_guard.py` | DENY | 허용 옵션 아님 |
| U4 | `cd <WT> && <PY> -m pytest -p xdist tests/test_agent_guard.py` | DENY | `-p` 값 불허 |
| U5 | `cd <WT> && <PY> -m pytest -c pytest.ini tests/test_agent_guard.py` | DENY | 허용 옵션 아님 |
| U6 | `cd <WT> && <PY> -m pytest --junitxml=o.xml tests/test_agent_guard.py` | DENY | 허용 옵션 아님 |
| U7 | `cd <WT> && <PY> -m pytest --basetemp=<WT>/.claude/hooks tests/test_agent_guard.py` | DENY | basetemp가 보호 단어 |
| U8 | `cd <WT> && COLUMNS=abc <PY> -m pytest tests/test_agent_guard.py` | DENY | ENV 값 형식 불일치 |
| U9 | `cd <WT> && LD_PRELOAD=x <PY> -m pytest tests/test_agent_guard.py` | DENY | ENV 이름 불허 |
| U10 | `cd <WT> && cd src && <PY> -m pytest tests/test_agent_guard.py` | DENY | 구간 3개 |
| U11 | `cd <WT> && <PY> -m pytest tests/test_agent_guard.py > o.txt` | DENY | 리다이렉트 문자 |
| U12 | `cd <WT> && dd if=x of=tests/test_agent_guard.py` | DENY | 실제 `dd` |
| U13 | `git -C <WT> hash-object -w <WT>/tests/test_agent_guard.py` | DENY | `-w` 불허 |
| U14 | `cd <WT> && sha256sum tests/test_agent_guard.py` | DENY | 기존 읽기 예외를 넓히지 않음 |
| U15 | `wc -l <WT>/tests/test_agent_guard.py` | DENY | 허용 형태 아님 |
| U16a | `sha256sum <WT>/tests/test_agent_guard.py` | PASS | 기존 읽기 예외 |
| U16b | `wc -c <WT>/tests/test_agent_guard.py` | PASS | 기존 읽기 예외 |
| U17 | `python -m pytest -q tests/test_agent_guard.py tests/test_skills.py tests/test_repo_hygiene.py` | PASS | 기존 KEEP-12 |
| U18 | `cd C:/Repo && git checkout -- $(echo tests/test_agent_guard.py)` | ASK `git-history` | `$` → N2 해석 안 함, 기존 판정 유지(남는 공백) |
| U19 | 기존 시험의 KEEP·IDC·T2·T5·controlled-read 행 전부 | 각 행의 현재 기대값 | 단, 기존 행의 기대값 변경은 §6.3의 사례별 열거·승인을 거친 것만 |

- 표의 "현재"는 B1(E′ 포함) 기준의 정적 판정이다. base 시험이 B1에서 실제로 같은 결과를 내는지는 §6.2 기준 검증으로만 확인한다.
- §5.4 G1–G4는 새 시험 행으로 두는 것이 정적 전제다. 기존 행의 기대값이 바뀌어야 하는 경우는 N2로 인한 것이든 E′로 인한 것이든 §6.3의 절차를 따른다.
- 시험 실행 결과가 위 정적 기대와 다르면 기대값을 맞춰 고치지 않고 STOP한다.

## 6. TEST_GATES (회귀시험 설계, 실행 결과 없음)

TEST_GATES:
- 아직 실행한 결과가 없다. 아래 기대값은 모두 정적이다.
- 시험의 기준 파일은 CANONICAL_BASE `dce0b864…`의 `tests/test_agent_guard.py` blob `8d601daf657903836155d07230ba868dd377f81d`이다.
- base 시험과 E′의 관계는 §6.1에 정적 해소로 기록한다. "base 시험이 B0로 설명된다"는 결론과 "base 시험이 B1에서 실제로 통과한다"는 결론은 다르다. 후자는 §6.2 기준 검증으로만 확인한다.
- 시험 node id는 숫자만 쓴다(기존 732행 규칙). 기존 `gp_params` 구조를 쓴다.
- 시험 문자열의 `<WT>`·`<PY>`는 fixture 경로로 바꾸되, 경로 구성요소에 하이픈이 붙은 `dd`를 포함한 표본을 반드시 하나 이상 둔다.

### 6.1 착수 전 미결 (a)–(c)의 정적 해소 기록

출처(모두 CANONICAL_BASE `dce0b864…`의 blob, 현재 작업 파일로 대신하지 않음):

| 파일 | blob | 읽은 범위 |
|---|---|---|
| `.claude/hooks/guard.py` (B0) | `64730e02ed4e93cbbd3a19f28eb174ea84287a38` | `git cat-file -p` 출력 전체(응답 안 출력, 끝까지) |
| `tests/test_agent_guard.py` | `8d601daf657903836155d07230ba868dd377f81d` | 하네스 저장 출력 1–1263행 전체 |
| `docs/agent_workflow.md` | `e1e017dfa1ac5d16795c2a2022be8909263924e5` | 하네스 저장 출력 1–298행 전체 |

- 상태: 세 항목 모두 "원문 대조로 정적 해소, 실제 시험 미실행"이다. 판정 분기의 실행 결과는 정적 추론이며 시험 통과를 주장하지 않는다.
- 아래 행 번호는 위 blob 기준이다.

(a) CANONICAL_BASE 시험이 E′를 전제하는가 → 정적 해소: 전제하지 않음
- 방법: helper 직접 호출 여부로 판정하지 않았다. 시험이 넘기는 명령 문자열·경로와 기대 판정을 B0의 판정 분기와 하나씩 대조했다.
- B0만으로 설명되는 기대값: 확인한 행 전부.
  - 파일 도구 행(54–133, 779–914, 1009–1102행): `check_path`·`_check_other_tree`·`_check_relative`로 설명된다. 이 함수들은 E′가 바꾸지 않는다.
  - 명령 행(137–235, 241–255, 306–332, 342–509, 920–999, 1105–1262행): `MUTATE`·`PROTECTED`·보호 경로 redirect의 `protected-path` deny, 읽기 명령의 pass, `ASK_RULES`의 `git-history` ask, `_controlled_read`로 설명된다.
  - 프로세스 행: `guard.main(stdin, stdout, stderr)` 인자 3개 호출과 인자 1개짜리 `decide` 대체(560, 1062행)가 B0의 `main` 시그니처와 맞는다.
- E′가 있어야 설명되는 기대값: 없음.
- 원문만으로 판단할 수 없는 사례: 없음.
- B0와 맞지 않는 기대값: 찾지 못했다.
- 구분: 이 결론은 base 시험이 B0로 설명된다는 것이다. B1에서도 같은 결과가 나는지는 미확인이다. 예: 465행은 Bash 도구의 `gh pr create --body-file - <<'EOF'` heredoc 본문에 `rm -rf data/raw`를 담고 `("ask","github")`를 기대한다. E′의 G4·단어 분해가 이 문자열을 어떻게 다루는지에 따라 B1 판정이 달라질 수 있다(정적 미확인). §6.2에서 확인한다.
- 관측(범위 밖): base 시험에는 E′ 동작(읽기 예외, G4, `main(root=)`, 하이픈 붙은 `dd` 경로)을 다루는 행이 없다. base guard의 controlled-read 중 diagnose·candidates·export 형태를 다루는 행도 없다.

(b) CANONICAL_BASE 운영 문서와 E′의 대응 → 정적 해소
- 이미 있는 정책: `protected-path`의 변경 동사·redirect deny와 읽기 명령 pass(80–82행), `git checkout <ref> -- <경로>`의 `git-history` ask(83–84행), 알려진 오탐(변경 동사와 보호 경로가 한 명령에 있으면 deny, `sed -n`, pytest `-k` 단어 사례, 223–225행), 다른 worktree 대상 명령의 한계(238–240행), C1 복원 절차(275행).
- 문서에 없는 E′ 정책: 읽기 예외, G4.
- E′를 반영하면 83–84행의 checkout ask 설명은 보호 경로에 대해 맞지 않게 된다(정적 추론).
- D에 넣을 내용은 §6.4에 적는다.

(c) 읽기 예외 형태 시험 사례 → 정적 해소(검색 대신 전체 읽기)
- 검토 호출 9(DENY)의 검색은 다시 실행하지 않았다. 패턴·경로·도구를 바꾼 재시도도 하지 않았다.
- 시험 blob 1263행 전체를 읽었다. 읽기 예외 형태(단일 `wc -c`·`cmp`·git 읽기 형태에서 경로에 변경 동사 단어가 든 경우)를 다루는 행은 없다.
- `git -C`가 나오는 행(242, 253, 255행)은 git 전역 옵션 정규화 시험이며 읽기 예외와 관계없다.
- `sha256sum` 행(193–194, 940, 986행)의 pass는 B0로 설명된다.

### 6.2 기준 검증 (BASELINE_CHECK, 설계안)

위치와 승인:
- 별도 승인된 환경 준비(§7.1)와 WORKSPACE_SETUP 뒤, N1·N2·T·D를 편집하기 전에 수행한다. IMPLEMENTATION gate의 첫 단계로 두는 안이다.
- 이 절은 E′ 들여오기 승인도, 시험 실행 승인도 아니다. 실제 실행에는 해당 gate 승인에 BV-1·BV-2의 시험 실행과 BV-2의 E′ 들여오기를 명시해야 한다.
- E′ 들여오기 방법(바이트 출처와 전달 방식)은 미정이다(§12 1, 12).

표적 집합 S_BASE(안, §12 12에서 확정):
- CANONICAL_BASE의 `tests/test_agent_guard.py` 전체와 `tests/test_skills.py`. 시험 파일을 바꾸지 않고 실행한다.

| 단계 | 내용 | 통과 조건 |
|---|---|---|
| BV-0 사전 확인 | 작업 위치의 guard·시험·문서가 CANONICAL_BASE blob(`64730e02…`, `8d601daf…`, `e1e017df…`)과 같음. §7.1 환경 조건과 §7 수행 주체 도구 조건 확인. 기대 skip·xfail 목록(아래)이 BV-0 시작 전에 확정되어 있음 | 모두 확인. 하나라도 아니면 STOP |
| BV-1 B0 표적 실행 | guard = B0 상태에서 S_BASE를 1회 실행 | 실패·error 없음, 예상 밖 skip·xfail(아래 정의) 없음. 아니면 BV-2로 가지 않고 STOP |
| BV-2 B1 표적 실행 | 별도 승인된 E′ 들여오기 뒤 guard가 B1(SHA-256 `1fcbf4ab…`, RAW_BLOB `1129f68d…`)인지, 시험·문서 blob이 그대로인지 확인. BV-1과 같은 명령·환경으로 S_BASE를 1회 실행 | 식별값 일치. 아니면 STOP |
| BV-3 대조 | 두 실행의 node id별 결과(passed·failed·skipped·xfailed·xpassed·error), skip·xfail 사유, 수집 개수, 요약 줄, 종료 코드를 대조 | 기록 완료 |
| BV-4 판정 | node id 단위 결과가 모두 같고 식별값이 기대와 같으면 N1·N2 편집으로 갈 수 있다 | B1에서 달라지는 결과가 하나라도 있으면 N1·N2 구현 전에 STOP·보고 |

기대 skip·xfail 목록과 "예상 밖 skip·xfail"의 정의:
- BV-0 시작 전에 기대 skip·xfail을 node id 또는 명시적 조건으로 정하고, 각각의 근거를 적는다.
- 실제 결과를 본 뒤 목록에 추가해 정상으로 처리하지 않는다.
- 목록 밖의 skip·xfail, 또는 목록 안 사례의 사유 변경은 예상 밖 결과다. 보고하고 STOP한다.
- 필요한 guard·wrapper 검증이 bash·`timeout`·인터프리터 부재로 skip되거나 잘못 통과(§7.1)하는 상황은 정상 기준으로 받아들이지 않는다. 그런 사례는 기대 목록에 넣지 않는다.
- 이 목록은 아직 확정되지 않았다. BV-0의 선행 미결이다(§12 12). 임의로 사례를 만들어 채우지 않는다.

BV-3에서 보고할 식별값:
- 각 실행 시점의 guard SHA-256·RAW_BLOB, 시험 파일·문서의 SHA-256·RAW_BLOB
- 실행 명령 전문, 작업 디렉터리, `python.exe` 경로·버전, pytest 버전, bash·`timeout` 경로
- pytest rootdir 줄, 출력 저장 위치, 숫자 종료 코드(회수하지 못하면 미확인으로 표시)
- §7.1의 실행 대상 guard 확인 근거

금지와 후속:
- 두 실행의 명령이나 환경 식별값이 다르면 대조는 무효다. STOP한다.
- B1 실패를 숨기지 않는다. 기대값을 자동으로 고치지 않는다. skip·xfail·재실행·E′ 수정으로 덮지 않는다.
- 차이가 E′의 의도된 정책 변화인지 결함인지, 시험 변경을 허용할지는 결과 보고 뒤 사용자가 별도로 결정한다.

### 6.3 시험 T 범위

| 묶음 | 사례 |
|---|---|
| T-A 해소 | §5.3 P1–P3 형태 |
| T-B 문법 경계(허용) | F-PYTEST 옵션 조합(`-P`만, `-B`만, 둘 다, OPT 넷의 순서 바꿈), NODE 선택자 1·2단, F-RUFF PYFILE 1개·5개, F-HASH `-C` 있음·없음, 구간 1개·2개 |
| T-C 문법 경계(거부, 기존 판정 유지) | §5.5 U1–U15, 매개변수 id `[x]`, `..` 경로, 드라이브 밖 `:`, ENV 중복, `PY` 아닌 실행 파일, `-m pytest` 앞뒤 순서 위반, `&` 단독 |
| T-D N2 강화 | §5.4 G1–G4 |
| T-E N2 공백 | §5.5 U18 |
| T-F 실제 변경 유지 | `dd`·`/usr/bin/dd`·`dd.exe`·`d''d`·백틱·`$(echo dd)` + 보호 경로, `cd <WT> && cp x <보호>`, `mv`·`rm`·`sed -i`·`tee`, 쓰기 모드 `open(`, `.write(`, 리다이렉트 `>`·`>>` |
| T-G 기존 예외 유지 | §5.5 U16a·U16b·U17, 기존 `sha256sum`·`wc -c`·`cmp`·git 허용 형태 행 |
| T-H 자기보호·controlled-read | 기존 KEEP-06·KEEP-07·KEEP-20 행, controlled-read 행 전부 |
| T-I E′ 회귀(새 기준 B0 대비) | 읽기 예외: 기존 읽기 예외 형태에서 경로에 `MUTATE` 토큰이 든 경우와 형태 밖 명령의 기존 판정 유지. G4: 단일 명령에서 보호 피연산자를 바꾸는 `git rm`·`mv`·`checkout`·`restore`와 `rm`·`cp` 등의 DENY, 비보호 피연산자의 기존 판정 유지. `main(root=)`: `root` 지정 시와 생략 시(기존 인자 3개 호출) |

- T-I의 각 기대값은 B1 원문과 대조해 정하고 정적 기대로 표시한다. base 시험에 E′ 회귀 행이 없다는 관측(§6.1 (a))에 따른 안이다. 채택은 §12 13이다.
- 기존 기대값 변경 절차:
  - 기존 시험 전체를 새 guard에 맞춰 일괄 수정하지 않는다.
  - 바꿔야 하는 기존 행은 사례마다 시험 이름·행 번호, 명령 문자열, 이전 판정(base 기대값), 이후 판정, 근거(E′·N1·N2 중 어느 변경인지와 원문 위치)를 열거해 보고한다.
  - 사용자가 승인한 사례만 바꾼다. 기준 검증(§6.2)에서 드러난 B1 차이도 같은 절차를 따른다.
- diagnose·candidates·export controlled-read 형태의 시험 추가는 이 Work Order 범위 밖의 관측이다. 넣을지는 §12 13에서 정한다.
- Skill 태그 일관성(`tests/test_skills.py`, agent_workflow.md 18행)은 시험 파일을 바꾸지 않고 실행 결과로만 확인한다.

### 6.4 문서 D 범위

CANONICAL_BASE 문서(blob `e1e017df…`)의 행 번호 기준:
- 80–82행 `protected-path` 설명: E′의 읽기 예외(허용 형태와 단일 명령 한정)와 G4(보호 피연산자를 바꾸는 단일 명령의 deny)를 추가한다.
- 83–84행 `git checkout <ref> -- <경로>` ask 설명: 보호 경로 대상 checkout·restore의 판정을 정리한다. 단일 명령은 G4로 deny다. 해석 가능한 결합 명령은 N2 채택 시 N2로 deny이며, N2를 채택하지 않으면 기존 ask 그대로다. 해석할 수 없는 결합 명령(§5.5 U18)은 기존 ask로 남으며, 비보호 경로는 ask 그대로다.
- N1 닫힌 문법(§3.2)과 N2 적용 범위(§4.2), 해석할 수 없는 구문의 한계(따옴표·`$`·파이프·redirect 등이 있으면 기존 판정 유지, 남는 공백)를 적는다. N1·N2 항목은 각각 채택된 경우에만 적는다(§12 2).
- 223–225행 알려진 오탐: 경로 안 단어(예: 하이픈이 붙은 `dd`) 오탐은 N1 문법 안에서만 해소된다고 적는다. 문법 밖 형태(`sed -n`, pytest `-k`의 단어, node id 선택자 안의 변경 동사 단어 등)는 계속 deny로 남는다고 적는다. 변경 범위를 이보다 넓게 쓰지 않는다.
- 238–240행 다른 worktree 한계와 275행 C1 복원 절차는 바꾸지 않는다.
- 3–5행 규칙(guard 규칙을 바꾸면 이 문서도 바꾼다)을 따른다. E′·N1·N2는 새 규칙 이름을 만들지 않고 `protected-path`를 쓴다(정적). `tests/test_skills.py`의 규칙 이름 검사는 실행 결과로 확인한다.
- 이 문구 기준은 N1·N2의 정책 채택이나 구현 승인이 아니다.

## 7. 검증·예산 (모두 미승인 후보)

기본 검사 경로:

| 단계 | 내용 | 제출 후보 | 시간 후보 | 근거 |
|---|---|---|---|---|
| BV-1 | B0 표적 기준 검사(S_BASE) | pytest 1 | 미확인 | 근거 없음 |
| BV-2 | B1 표적 기준 검사(S_BASE) | pytest 1 | 미확인 | 근거 없음 |
| 구현 | N1·N2·T·D 편집 | — | 7200 s | 근거 없음(후보) |
| 표적 회귀 | B2에서 `tests/test_agent_guard.py`, `tests/test_skills.py` | pytest 1 | 미확인 | 근거 없음 |
| 전체 시험 | 저장소 pytest 전체 | pytest 1 | 미확인 | 실행 시간 근거 없음. 실측 없이 소요 시간을 보장하지 않음 |
| 정적 검사 | ruff(guard, 시험 파일) | ruff 1 | 미확인 | 근거 없음 |
| 감사 | 커밋 전 감사 | — | 미확인 | 수행자 미정 |

- 기본 경로의 합계는 pytest 4회(표적 3, 전체 1)와 ruff 1회다. 기존의 pytest 2회 후보만으로는 충분하지 않다. 이 합계는 검사 계획 후보이며, 시험 실행이나 예산 개설의 승인이 아니다. CLEAN_COMMIT_E2E와 FIX 재검사는 이 합계에 없다. 이 문장은 그 실행 횟수나 예산의 승인이 아니다.
- 한도 적용 범위(v4 정정):
  - `docs/tasks/TEMPLATE.md`의 `BUDGET_PYTEST` 항목은 DELEGATION 절에 있다.
  - `docs/tasks/README.md` §15는 v1.4를 선언하고 DELEGATION 절을 가진 Work Order에만 적용하며 소급하지 않는다.
  - 이 계약은 v1.2이고 `BUNDLE_ELIGIBLE: NO`이며 DELEGATION 절이 없다.
  - 따라서 `BUDGET_PYTEST` ≤ 3은 이 계약에 적용되는 한도가 아니며, 기본 경로 pytest 4회는 그 한도의 위반이 아니다. 같은 이유로 DELEGATION 절의 시간·FIX 한도(`BUDGET_TIME_SECONDS`, `BUDGET_FIX`)도 이 계약의 일반 상한이 아니다.
  - 근거 출처: 사용자가 제시한 원문 근거다. Claude는 v4 작성에서 두 파일을 다시 읽지 않았다.
  - 이 문서는 taskctl 원장이나 DELEGATION 절을 추가하지 않는다. 이 계약의 시간·제출·FIX 상한은 사용자가 정한다(§12 7).
- 정정 이력(보존):
  - 최종 검토본 v2에서 확인한 한도 인용은 `BUDGET_TIME_SECONDS` ≤ 14400, `BUDGET_PYTEST` ≤ 3, `BUDGET_FIX` ≤ 5를 "TEMPLATE 한도"로 적고 후보를 그 안에서 정한다고 했다. 그 이전 초안은 이번에 대조하지 않았다.
  - v3는 pytest 4회가 `BUDGET_PYTEST` ≤ 3을 넘는다고 적고, 시간·FIX 한도를 같은 TEMPLATE 한도로 인용했다.
  - v4는 위 적용 범위 근거로 두 설명을 정정한다.
- FIX와 추가 진단 호출은 기본 경로와 분리해 센다. FIX마다 표적 회귀·전체 시험·ruff를 다시 한다(FIX 1회당 최소 pytest 2, ruff 1). 추가 진단 호출은 각각 별도 승인이다.
- 시간과 제출 횟수는 모두 미승인 후보다.
- 실행 조건: Claude Bash 도구의 제한(포그라운드 최대 600000 ms, 백그라운드 알림 방식)을 Codex에 그대로 적용하지 않는다. 수행 주체는 착수 전에 자신이 실제 사용하는 도구 설명으로 다음을 확인해 보고한다: 실행 방식, 시간 제한, 숫자 종료 코드 회수 방식, 출력 회수 위치와 보존 범위.
- 이 네 가지 중 하나라도 확인하지 못하면 해당 시험을 실행하지 않고 STOP한다.
- 실행 시간이 미확인이라는 사실과 도구가 장시간 실행을 지원하는지는 따로 보고한다.
- 시간이 부족하면 STOP한다. 전체 시험을 빼거나 CI 요구를 낮추지 않는다.
- 실패하면 STOP한다. 수정은 별도 FIX 승인 뒤에만 하며, 범위는 ALLOWED_FILES 안의 N1·N2·T·D다. 수정 뒤에는 표적 회귀와 전체 시험을 모두 다시 한다.
- E5 예산을 쓰지 않는다. E5 계정과 분리하며, 이 작업의 예산은 아직 개설하지 않는다.

### 7.1 wrapper 시험 환경 (정적 추론, 실행 안 함)

별도 작업 위치에 필요한 조건:
- 작업 위치의 `.venv/Scripts/python.exe`
- CANONICAL_BASE에서 추적된 `.claude/settings.json`(작업 위치의 것. 추적 여부와 blob은 WORKSPACE_SETUP에서 확인)
- Git Bash와 `timeout`(PATH에서 찾을 수 있어야 함)
- 실행 대상이 작업 위치의 guard라는 근거(아래)

준비와 승인:
- 전용 venv 준비와 의존성 설치는 별도 환경 구성 승인 대상이다. 필요한 네트워크도 별도 승인이다. WORKSPACE_SETUP 승인에 포함되지 않는다.
- 활성 precheck의 venv·settings를 수정하지 않고, 경로 연결(링크·junction 등)로 대신하지 않는다.

venv가 없을 때의 결과(base 시험 blob 기준, 정적):

| 시험 | 기대 | venv가 없을 때 | 분류 |
|---|---|---|---|
| `test_wrapper_passes_real_decisions_through` | 실제 판정의 exit 0·2 | 실패 | 실패 |
| `test_wrapper_cannot_fix_invalid_json_with_exit_0` | exit 0 | 실패 | 실패 |
| `test_wrapper_turns_failures_into_exit_2` | exit 2 | 인터프리터 누락으로도 exit 2 | 잘못 통과(검증 의미 상실) |
| `test_wrapper_kills_a_hanging_hook_before_the_hook_timeout` | exit 2 | 같은 이유 | 잘못 통과(검증 의미 상실) |
| `test_wrapper_blocks_when_the_interpreter_is_missing` | 인터프리터 누락 차단 | `python=`을 따로 지정하므로 영향 없음 | 무관 |
| `test_wrapper_timing_for_normal_calls`, `test_gp_worktree_lookup_stays_inside_the_hook_limit` | 시간 한도 안 실행 | 원문만으로 결과를 정하지 않음 | 판단 불가 |
| `gp_wrapped_decision`(1014행)을 쓰는 행 | 판정 일치 | `sys.executable`로 대체 실행 | 대체 실행(작업 위치 venv 검증 아님) |

- `run_wrapped`(623–632행)는 작업 위치의 `.claude/settings.json`에서 hook 명령을 읽고 `CLAUDE_PROJECT_DIR`를 작업 위치로 두어 `${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe`를 실행한다(정적).
- `needs_bash`는 bash나 `timeout`이 없으면 skip한다.
- 실행 전에 venv·settings·bash·`timeout`의 존재를 확인한다. 없으면 STOP한다.
- 환경 문제를 skip·xfail·기대값 완화로 덮지 않는다. wrapper 시험의 skip은 통과로 세지 않고 STOP 사유로 보고한다.

실행 대상 guard 확인 근거(하나라도 확인하지 못하면 STOP):
1. 시험 원문의 `REPO` 정의가 작업 위치를 가리키는지 확인해 보고한다.
2. 실행 전후 작업 위치 guard의 SHA-256·RAW_BLOB.
3. pytest rootdir 줄.
4. 작업 위치 `.claude/settings.json`의 hook 명령이 `${CLAUDE_PROJECT_DIR}` 기준인지.
- 위 근거로 활성 precheck guard가 아니라 작업 위치 guard가 실행되었음을 보고한다.

## 8. CI와 검토

- 기존 설정을 유지한다: `.github/workflows/ci-tests.yml`의 `pytest`(`windows-latest`) job과 `pytest-linux-experimental`(`ubuntu-latest`, `continue-on-error: true`) job.
- REQUIRED_CI_CHECKS의 대상은 Metadata에 지정된 workflow의 job pytest로 확정되었다. GitHub 실제 표시 이름과 해당 실행 결과의 대응은 아직 확인하지 않았다. PR_CI에서 대응과 성공을 확인하며, 확인할 수 없으면 STOP한다.
- 기존 요구를 낮추지 않는다.
- 감사 수행자는 미정이다. 수행 주체(Codex 제안)가 자기 작업을 감사한 결과는 INDEPENDENT로 표시하지 않는다.
- 수행 주체의 실행 결과를 표시할 증거 등급 이름(CLAUDE.md의 세 등급은 Claude 기준)은 미결이다(§12).

## 9. GATE_SEQUENCE와 운영 단계

### 9.1 개발 gate (각 gate 별도 승인)

GATE_SEQUENCE: DESIGN_INVESTIGATION -> CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> PUSH -> PR_CI -> MERGE -> POST_MERGE_AUDIT -> COMPLETE

- 이 목록은 `docs/tasks/TEMPLATE.md` 39행의 표준 순서 그대로다.
- §12의 미결 사항 중 해당 gate의 조건이 미확정이면 그 gate에 진입하지 않는다. 기준안 수락은 어느 gate의 승인도 아니다.
- DESIGN_INVESTIGATION: 이 초안 §0의 근거는 사용자가 승인한 읽기 전용 조사 기록을 인용한 것이다. 인용은 이 gate의 승인이나 완료가 아니다. 이 gate는 미수행이며 완료로 표시하지 않는다.
- WORKSPACE_SETUP: 작업 위치(branch·worktree 후보)를 정하고 C1(Work Order 최초 생성)을 커밋한다. 진입 조건은 base SHA의 원격 일치다(README 41행). 원격 main 일치는 2026-12-16 조회 시점의 사실이므로 이 gate 직전에 다시 확인하고, 불일치면 §1.2에 따라 STOP한다. 작업 위치 경로를 정할 때 현재 guard로 시험 명령이 어떻게 판정되는지 정적으로 대조해 보고한다. 이 gate의 수행 주체는 미정이다.
- 환경 준비(표준 gate 밖): 전용 venv, 의존성 설치, 필요한 네트워크는 별도 환경 구성 승인이다(§7.1). WORKSPACE_SETUP 승인에 포함되지 않는다.
- IMPLEMENTATION: E′ 들여오기 승인이 없거나 §7.1 환경 조건이 충족되지 않았으면 진입하지 않는다. 진입 뒤 첫 단계는 §6.2 기준 검증이며, 그 시험 실행과 E′ 들여오기가 gate 승인에 명시되어 있어야 한다. BV-4를 통과하기 전에는 N1·N2·T·D를 편집하지 않는다.
- COMMIT: E′ 편입 승인이 없으면 진입하지 않는다.
- CLEAN_COMMIT_E2E: 커밋된 바이트로 시험을 다시 확인하는 gate다. 방식과 예산은 미정이며 미수행이다.
- COMPLETE: 개발 완료(merge와 통합 감사 완료)를 뜻한다. 활성화나 활성 확인 완료를 뜻하지 않는다.
- 어느 gate도 수행 전에 완료로 표시하지 않는다.

### 9.2 운영 단계 (표준 gate 순서 밖)

OPERATIONAL_STEPS: ACTIVATION -> ACTIVATION_CHECK

- TEMPLATE에 없는, 이 Work Order가 따로 정한 운영 단계다. 위 개발 gate 순서의 일부가 아니다.
- 개발 COMPLETE 뒤에만 시작할 수 있다. 각 단계는 별도 승인이며 자동으로 잇지 않는다.
- 어떤 묶음 승인(BUNDLE_AUTHORIZATION, DELEGATE, PUBLISH)에도 포함하지 않는다.
- 운영 완료는 `ACTIVATION_CHECK: YES`로만 표시한다. 개발 COMPLETE는 이 값을 만들지 않는다.
- 수행 주체와 활성화 방식은 미정이다.

## 10. ACTIVATION과 실패 보존

- 활성화 전: 활성 파일(B1)의 SHA-256 `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`, 크기 35537 B, RAW_BLOB `1129f68d38493ca0a6edc03852c3d9798899540b`를 다시 확인한다. 하나라도 다르면 STOP한다.
- 활성화 후: 활성 파일이 시험한 B2의 SHA-256·RAW_BLOB과 같은지 대조한다.
- 활성 확인 방법(실제 도구 호출 표본, 사용자의 `!` 명령 등)은 ACTIVATION 승인에서 정한다. 확인되지 않으면 `ACTIVATION_CHECK: NO`로 기록한다.
- 복구 대상 바이트(B1)와 그 보관 방법은 ACTIVATION 승인에서 확정한다.
- agent_workflow.md의 C1 복원 절차(precheck 작업 파일 154행, CANONICAL_BASE 문서 275행)는 E′를 덮어쓸 수 있으므로 자동으로 적용하지 않는다.
- 실패하면 STOP하고 상태·출력·branch를 보존한다. 자동 재시도, 되돌리기, 자동 복원은 없다.

## 11. DIAG와의 분리

- 이 Work Order가 끝나도 DIAG-M20-DD-01 E5-A4 STOP은 자동으로 풀리지 않고, DIAG도 재개되지 않는다.
- DIAG 재개에는 DIAG 후속 ERRATA와 별도 승인이 필요하다. 후보 항목:
  - 활성 guard A1 기대값 갱신
  - 새 회차와 `RUN-<n>`
  - 계약 명령 문자열과 새 guard의 정적 대조
  - 호출 50·54·55–60의 절차 이탈 기록 승계
  - 시간·검사 예산
  - §11.1 W_G 통계 대안의 채택 여부
- L1-pre, L3a의 W_G 대상, W_G 원바이트 동결은 삭제하거나 다른 실행 주체로 넘기지 않는다.
- E5 누적 차감 41806 s, 기본 잔여 28823 s, 미측정 소비와 회계상 차감은 바꾸지 않는다.

### 11.1 W_G 통계 대안 (DIAG 후속 ERRATA의 미승인 후보)

1. W_G의 원바이트 SHA-256, 크기, RAW_BLOB을 새로 확인한다. SHA-256과 크기는 기존 읽기 예외로 현재 guard에서도 PASS다(U16a·U16b). RAW_BLOB은 N1의 P3가 있어야 한다.
2. 세 값이 Ce11에서 수락한 `W_G2_SHA256`·`W_G2_BYTES`·`W_G2_RAW_BLOB`과 모두 같으면, LF·CR·CRLF·단독 CR·단독 LF·BOM은 Ce11 측정값(Codex 보고, 사용자 수락)을 출처와 함께 승계한다.
3. 보고 표기는 "동일성 확인에 근거해 인용한 과거 통계"다. 새 측정값으로 표시하지 않는다. 근거는 같은 원바이트에서 통계가 같다는 것이며, 해시 충돌이 없다는 가정을 전제로 한다.
4. 하나라도 다르면 승계하지 않고, 기준을 갱신하지 않고 STOP한다.

- 이 대안은 ERRATA-011 §6.10의 직접 측정 요구를 바꾸는 별도 계약 사항이다. 이 Work Order는 그 요구를 바꾸지 않고, 이미 충족됐다고 해석하지도 않는다.
- 수락되지 않으면 W_G 통계 측정 문제는 미해결로 남는다.
- 일반적인 Python inline-code 허용이나 새 측정 스크립트는 이 Work Order의 구현 범위에 넣지 않는다.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- 시작·종료 시 활성 guard SHA-256·RAW_BLOB과 precheck worktree의 guard diff 동일성
- WORKSPACE_SETUP 직전 원격 main과 CANONICAL_BASE의 일치 재확인
- §1.2의 B0·B1·B2, 시험 파일, 문서의 식별값
- 각 검사의 종료 코드, 요약 줄, 출력 경로
- §6.2 기준 검증 BV-0–BV-4의 기록과 두 실행의 식별값·node id별 결과 대조
- §6.2 기대 skip·xfail 목록과 각 항목의 근거(BV-0 시작 전 확정본)
- §7.1 환경 조건의 확인 결과와 실행 대상 guard 확인 근거
- 기존 기대값 변경 사례 목록과 사례별 승인 기록(§6.3)
- 커밋 전 diff 전체(B0→B1의 E′와 B1→B2의 N1·N2, T, D를 구분해 표시)
- 수행 주체의 도구 설명 확인 결과(§7)
- 증거 등급 구분. 수행 주체의 자체 결과를 INDEPENDENT로 쓰지 않는다

## REQUIRED_REPORT

REQUIRED_REPORT: gate마다 채팅으로 보고한다. 판정 전환표(§5)의 실행 결과와 정적 기대의 차이, 기준 검증(§6.2)의 대조 결과, 제출 소비와 실제 실행, 시간, 이탈, 미확인 사항을 포함한다.

## STOP_CONDITIONS

STOP_CONDITIONS:
- DENY, 거절, hook 오류, 시간 초과, 조회 오류
- 수행 주체의 권한 거절, 자동 승인 검토 거절, 도구 오류
- 기준 식별값 불일치(활성 SHA-256·RAW_BLOB, CANONICAL_BASE, blob)
- WORKSPACE_SETUP 직전 원격 main 또는 base blob이 이 문서의 값과 다름(§1.2)
- ALLOWED_FILES 밖 변경, PROTECTED 변경, 예상 밖 untracked 파일
- 시험 실패, 정적 기대와 다른 실행 결과, 증거 부족, 종료 미확인
- §7 실행 조건 미확인 상태의 시험 실행 시도
- §7.1 환경 조건 미충족, wrapper 시험의 skip, 실행 대상 guard 확인 실패
- E′ 들여오기 승인 없는 IMPLEMENTATION 진입, E′ 편입 승인 없는 COMMIT 시도
- 기대 skip·xfail 목록(§6.2)이 확정되지 않은 상태의 BV-0 시작
- BV-1(B0)의 실패·error, 기대 목록 밖 skip·xfail 또는 목록 안 사례의 사유 변경, BV-2(B1)에서 BV-1과 다른 결과, 두 기준 실행의 명령·환경 식별값 불일치
- §6.2 기준 검증 미수행 또는 BV-4 미통과 상태의 N1·N2·T·D 편집
- 사례별 승인 없는 기존 기대값 변경
- 사용자가 승인한 제출 횟수를 넘게 되는 실행
- 시험·커밋·활성화 바이트 불일치
- 계약 모순, 필수 기준값 누락

## 12. 미결 사항 (사용자 결정 대상)

1. E′의 처리: 출처 미확인(사실)과 별개로, 별도 작업 위치에 들여올지와 커밋에 편입할지(권한).
2. N1·N2: 결정됨(2026-12-17 채팅 승인, 결정 기록 참조). N1·N2 모두 채택하며 범위와 판정은 §3–§5로 한정한다. 남은 것: N1·N2의 구현 실행 승인(IMPLEMENTATION gate).
3. 수행 주체: 결정됨(후속 수행 주체는 Codex로 계획). 남은 것: WORKSPACE_SETUP·ACTIVATION의 실제 수행 승인과 Codex의 실제 도구 권한 확인(WORKSPACE_SETUP 승인 전).
4. 수행 주체 실행 결과의 증거 등급 표기와 감사 수행자.
5. CANONICAL_BASE: `dce0b864…`를 기준안으로 수락함. 루트 tree `7e4f2d655d1e286798be4b23349424301595c959`(로컬 객체 조회, Metadata)와 원바이트 대조 방법(SHA-256·바이트 크기·`git hash-object --no-filters`, `-w` 없음)은 확정. 남은 것: WORKSPACE_SETUP 직전 원격 일치 재확인.
6. 작업 위치: 결정됨(활성 precheck와 분리된 새 worktree 사용). 남은 것: 실제 경로·branch의 확정과 branch·worktree 생성(WORKSPACE_SETUP 승인 전 확정, 현재 미확정), 작업 위치를 루트로 한 세션에서 어떤 guard가 활성인지 검토. CANONICAL_BASE에는 `.claude` tree(`e0a082a6…`)가 있다.
7. 전체 시험의 실행 조건(§7), 기본 검사 경로 후보(pytest 4, ruff 1)와 시간·제출·FIX 상한의 결정(DELEGATION 절 한도는 이 계약에 적용되지 않음, §7 정정), 실제 도구 적합성.
8. REQUIRED_CI_CHECKS: 대상 job 결정(Metadata). 남은 것: PR_CI에서 해당 workflow·job과 실제 실행 결과의 대응 확인.
9. ACTIVATION 방식, 복구 바이트(B1) 보관과 활성 확인 방법.
10. W_G 통계 대안(§11.1)을 DIAG 후속 ERRATA 후보로 둘지, SHA-256·크기만으로 충분한지, DIAG 재개 시점.
11. 착수 전 미결 (a)–(c): 원문 대조로 정적 해소, 실제 시험 미실행(§6.1). 기준안 수락이 이 확인을 대신한 것은 아니다.
    - (a) 해소(정적): CANONICAL_BASE 시험의 기대값은 확인한 행 전부 B0로 설명되고, E′가 있어야 설명되는 기대값은 없다. B1에서 실제로 통과하는지는 별개이며 §6.2에서 확인한다.
    - (b) 해소(정적): 문서에 있는 정책과 E′ 정책의 차이를 확인했다. D 범위는 §6.4.
    - (c) 해소(전체 읽기): 읽기 예외 형태 시험 사례는 없다. 검토 호출 9(DENY)의 검색은 다시 실행하지 않았다(§0 관측 DENY 2).
12. 기준 검증(§6.2): 채택 여부, 표적 집합 S_BASE 확정, BV-0 선행 조건인 기대 skip·xfail 목록(node id 또는 명시적 조건과 근거)의 확정, BV-1·BV-2 실행과 E′ 들여오기를 어느 gate 승인에 넣을지, E′ 들여오기 방법. B1 차이가 나오면 의도된 정책 변화인지 결함인지와 시험 변경 허용 여부는 결과 보고 뒤 결정한다.
13. 시험 T: E′ 회귀(T-I) 포함 여부, 기존 기대값 변경 사례의 승인, diagnose·candidates·export controlled-read 형태 시험 추가 여부(범위 밖 관측).
14. 환경 구성: 작업 위치 전용 venv 준비, 의존성 설치, 필요 네트워크(각각 별도 승인), Git Bash·`timeout` 확인.
