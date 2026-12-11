# ERRATA-004: DIAG-M20-DD-01 — 5회차 guard DENY 뒤 재개 설계, 검증된 진입 조회 명령, 시간 승계, Codex 구현 검토 선택화

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-004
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
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE2: 2ec6bc8378a4a5ce27c7086347e3eaca7f564138
CE3: d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386
CE3_TREE: 3a0042585ab7fd86353c958c57818d247c8240eb
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-004.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
DRAFTED: 2026-12-12 (Claude, 발행 전 최종본)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-004.PROPOSED-v2.md (SHA-256 e16636d1c3d035f3857e2021271988f0769895b7189e22fd5d2617c77d64af23, 40708 B, 보존)
EARLIER_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-004.PROPOSED.md (SHA-256 8f844f3f33875898ff6e4482f7aa72dbc605fe211e022ad0b6c853da28ac22fe, 37314 B, 보존)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종본(`PROPOSED`)이다. 발행, 배치, Ce4 커밋, 조회 실행, 구현 재개, 시험, 예산 사용의 권한을 주지 않는다.
- 조건 확정: 사용자는 2026-12-12 `APPROVE: DIAG-M20-DD-01 ERRATA-004 FINAL REVIEW DRAFT ONLY`에서 이 문서의 예산·회차·명칭(§7.7, §8), 시간 승계(§5), Codex 구현 검토 선택화(§7.4, §8.3), 인자·스키마(§7.5), 종료 코드 표기(§4.3), 추가 운영 규칙(§6.2)을 확정했다.
- 네 가지를 구분한다(§1.1).
  1. 조건 확정(위 승인): 문서 내용이 정해졌다는 뜻이다. 효력도 실행 권한도 아니다.
  2. 발행본 바이트 수락: 단계 A 효력이 생긴다.
  3. Ce4 고정: 단계 B 효력이 생긴다.
  4. 각 gate 실행 승인: gate마다 따로 받는다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce4>`, `<CE4_TREE>`, `<ERRATA4_SHA256>`, `<ERRATA4_BYTES>`, `<ERRATA4_BLOB>`, `<Ci>`, `<CI_TREE>`.
- 시각 표기: 이 문서의 UTC 값은 모두 도구 실행 결과나 Codex 관측에서 옮긴 값이다. 2026-12-11 구간 시각은 그날 UTC다.

## 1. 지위, 효력, 우선순위

1.1 효력의 두 단계 (ERRATA-003 §1.1과 같은 구조)

| 단계 | 효력 시점 | 대상 조항 |
|---|---|---|
| A (기록·절차·Ce4 고정) | 사용자가 발행본의 `ERRATA4_SHA256`과 `ERRATA4_BYTES`를 채팅에서 수락한 때. Ce4의 존재를 요구하지 않는다 | §3 (승계 기록), §4.1–§4.3 (조회 실행 조건, 검증 기록, 종료 코드 증거와 표기), §5 (시간 계정), §6 (ERRATA-003 §4 승계와 추가 운영 규칙), §7.2–§7.3 (배치, Ce4 gate와 그 PROTECTED 예외), §7.4 중 수행 주체, §7.6 중 Ce4 gate 승인 형식·필수 식별값·기대 HEAD, §7.7 (Ce4 커밋 예산과 Ce4 gate 시간 규칙) |
| B (구현·검증) | Ce4가 §7.3의 사후 조건을 모두 만족해 고정된 뒤 | §4.4 (Ce4 이후 진입 조회 명령), §7.1 (Ci 사슬), §7.4 중 Ci 인계 순서, §7.5 (인자·ATTEMPT_RESERVED), §7.6 (D2·Ce4 전환표, 단계 A 부분 제외), §8 (회차·검사·검토·커밋 예산과 Codex 구현 검토 선택화), §9 (남은 구현·실패 처리) |

- 단계 A는 Ce4를 만드는 절차의 근거다. Ce4 생성에 필요한 조건(배치, Ce4 gate, PROTECTED 예외, Ce4 gate 승인 형식과 기대 HEAD, Ce4 커밋 예산, Ce4 gate 시간 규칙)은 모두 단계 A에 둔다.
- 기록과 조건을 나눈다.
  - 승계 기록: §3의 소비·종료 기록, §4.2의 검증 기록, §4.3의 과거 종료 코드 증거 한계, §5의 시간 승계(누적 1113 s, 잔여 9687 s, T5 미측정과 273 s 차감값의 구분)
  - 확정 조건(2026-12-12): §4.3 향후 표기, §6.2, §7.4, §7.5, §7.7, §8
- 효력은 조건의 성립 시점이다. 조건 확정, 단계 A 효력, 단계 B 효력 어느 것도 gate 실행 권한이 아니다. 각 gate는 §7.6 형식의 별도 승인으로만 수행한다.
- 수락 전에는 WO, ERRATA-001, ERRATA-002, ERRATA-003 그대로다. Ce4 고정 전에는 단계 B 조항을 근거로 코드를 쓰거나 시험을 실행하지 않는다.

1.2 우선순위

- 안전·시스템·도구 제약과 저장소 절대 규칙(`CLAUDE.md`, `.claude/` guard·hook·settings, `docs/agent_workflow.md`)이 이 ERRATA보다 앞선다.
- 효력이 생긴 범위에서 WO, ERRATA-001, ERRATA-002, ERRATA-003과 충돌하면 번호가 큰 이 ERRATA가 앞선다. 다루지 않은 조항은 앞 문서 그대로다.
- WO, ERRATA-001, ERRATA-002, ERRATA-003, C1, Ce, Ce2, Ce3는 바꾸지 않는다.

1.3 이 ERRATA가 필요한 이유

- IMPLEMENTATION 5회차가 진입 대조 두 번째 호출에서 활성 guard의 DENY로 STOP했다(§3.2). ERRATA-003 §8.1에 따라 DENY는 즉시 종료 사유이고 6회차(FIX)를 쓸 수 없다. 계속하려면 새 ERRATA가 필요하다.
- DENY 원인을 guard 원문으로 대조했고(§3.3), 재개용 조회 명령 25개를 별도 승인으로 검증했다(§4).
- 사용자는 Codex 구현 검토를 필수 선행 조건에서 빼고 선택 단계로 바꾸기로 했다(§8.3).

## 2. 식별값 (기존 보고 인용, 이번 작성에서 새로 조회하지 않음)

2.1 조회 검증 시점 관측값 (2026-12-11T15:00:34Z–15:01:37Z, READ-COMMAND VALIDATION, CLAUDE_REPORTED)

| 항목 | 값 |
|---|---|
| HEAD | Ce3 `d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386` |
| HEAD tree | `3a0042585ab7fd86353c958c57818d247c8240eb` |
| branch | `codex/diag-m20-dd-01` |
| HEAD 부모 | commit header의 `parent` 한 줄, Ce2 `2ec6bc8378a4a5ce27c7086347e3eaca7f564138` |
| index | 비어 있음 |
| status | ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_explore_1m.py`. untracked 없음 |

| 파일 | 원바이트 SHA-256 | 바이트 |
|---|---|---|
| `src/moneylab/analytics/metrics.py` | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` | 16090 |
| `src/moneylab/backtest/explore_1m.py` | `43554ca88bb3559e0bf1f0f4ac360285de43b0639a66721c56453ca43aef05b9` | 90892 |
| `tests/test_explore_1m.py` | `dbed2ce70858e3edce4fd8c4a6fd27933a72d5704ecdabe16a11898921d10b54` | 66971 |
| `tests/test_metrics.py` | `ca804c70469c53be726aa30f2bd1111a64660157158e98bb388b3560191613d5` | 1577 |

- 네 파일 해시는 ERRATA-003 §2.1의 4회차 종료 값과 같다. 이 일치는 그 구간에 해시가 바뀌지 않았다는 정황이고, 과거 시간 보고를 검증하지 않는다.
- 진입 기준은 이 네 해시다. ERRATA-002 §2의 과거 진입 해시와 비교하지 않는다.

## 3. 기존 소비·기록 승계 (초기화·복구·연장 없음, 단계 A)

3.1 보존하는 기록

- WO §28.5, ERRATA-001 §6, ERRATA-002 §3·§4, ERRATA-003 §3·§4의 소비·STOP·실패·정정·절차 기록을 모두 그대로 둔다.
- 미완성 구현(ERRATA-003 §3.2)은 되돌리거나 고치지 않는다.
- ERRATA-003 발행본에는 검토본 시점 표현이 남아 있다(§0의 "이 문서는 최종 검토본이고 아직 `PROPOSED`다", §10.1의 단계 표현). 사용자는 발행본 바이트를 수락할 때 이 표현을 확인했다(사용자 제시 기록). 상태는 ERRATA-003의 `STATUS: ACCEPTED` 줄이 정한다. 이 ERRATA는 ERRATA-003의 바이트를 바꾸지 않고, 이 사항을 다시 미결로 열지 않는다.

3.2 IMPLEMENTATION 5회차 (ERRATA-003 구간, CLAUDE_REPORTED)

- 승인: `GATE_AUTHORIZATION: DIAG-M20-DD-01 IMPLEMENTATION WO@ee677ccc… ERRATA-001@77d06634… ERRATA-002@2ec6bc83… ERRATA-003@d2dfa9d7…`, `EXPECTED_HEAD: d2dfa9d7…`
- 호출 1(Bash, 2026-12-11T14:51:31Z 관측): HEAD, tree, branch, 부모, Ce2→Ce3 diff, index, status가 모두 인계값과 같았다.
- 호출 2(Bash): 아래 명령이 PreToolUse 단계에서 거부됐다. 명령은 실행되지 않았다.

```text
cd C:/MoneyLab-diag-m20-dd-01 && sha256sum src/moneylab/analytics/metrics.py src/moneylab/backtest/explore_1m.py tests/test_explore_1m.py tests/test_metrics.py C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py C:/MoneyLab-futval-v8-01-precheck/.claude/settings.json && git ls-tree -l HEAD docs/tasks/DIAG-M20-DD-01/ && date -u +%Y-%m-%dT%H:%M:%SZ
```

```text
PreToolUse:Bash hook error: [timeout -k 1 8 "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe" "${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.py" || exit 2]: MoneyLab guard [protected-path]: command would change a protected path
```

- 결과: 5회차는 소비됐고 DENY로 즉시 종료됐다. 일반 FIX로 6회차를 열 수 없다.
- 소비: 도구 호출 2회(그중 DENY 1회), 편집·쓰기 0회, pytest 0회, ruff 0회, mypy 0회. CODE_ROOT는 만들지 않았다.
- 5회차 종료 시각은 관측하지 않았다.

3.3 DENY 원인 대조 (DENY ANALYSIS, 정적 판정, CLAUDE_REPORTED)

- 근거는 활성 guard(`C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py`, SHA-256 `1fcbf4ab…`) 160–204, 290–677행이다. 함수 호출, 재현, 프로브는 하지 않았다.
- 판정 경로:
  - 정규화(167–184) 뒤 명령 문자열에 보호 경로 `.claude/hooks`, `.claude/settings`가 있어 PROTECTED(294–298)와 일치했다.
  - `diag-m20-dd-01`의 `dd`가 MUTATE(299–300)의 `\bdd\b`와 일치했다. `cd` 인자와 `ls-tree` 경로 두 곳이다.
  - 그래서 577, 582–583행에 따라 `DENY protected-path`가 됐다.
  - 2차 재검토(622–627)는 `_simple_bash_words`가 금지 문자 `&`(462행) 때문에 `None`을 돌려줘 적용되지 않았다.
- `cd`라는 단어 자체는 MUTATE 목록에 없다. 따라서 "cd 때문에 거부됐다"는 설명은 원문 근거가 없다.
- 한계: guard 1–159행과 205–289행은 읽지 않았다. hook payload가 위 문자열 그대로라는 가정에 선다.

3.4 소비 승계표

| 항목 | 1–4회차 (ERRATA-002·003 기록) | ERRATA-003 구간 | 승계 상태 |
|---|---|---|---|
| IMPLEMENTATION 회차 | 1–3회차 3/3, 4회차 소비 후 즉시 종료 | 5회차 소비 후 DENY로 즉시 종료. 6회차 미개방 | 1–5회차 소비·종료 기록과 6회차 미개방 기록 유지. 새 회차는 §8.1 |
| 수정(FIX) | ERRATA-002 `BUDGET_FIX` 2/2와 미소비 1 | ERRATA-003의 6회차(수정 1회) 미사용 | 미사용분을 자동으로 재사용하지 않는다. 새 FIX는 §8.1 |
| pytest | 0 | 0 | 기존 상한의 남은 수를 자동 재사용하지 않는다. 새 한도는 §8.2 |
| ruff | 0 | 0 | 같음 |
| mypy | 0 | 0 | 같음 |
| Codex 구현 검토 | 미사용 1 (ERRATA-003 §8.3 승계분) | 미사용 | 필수 조건에서 제외. 사용자 요청 시 최대 1회(§8.3) |
| 커밋 | C1, Ce, Ce2 각 1/1 | Ce3 1/1 (GIT_VERIFIABLE), Ci 0/1 | Ce4 신규 최대 1, Ci 기존 미사용 최대 1(§8.4) |
| `srcpin` | 0/2 | 0 | 기존 한도 그대로 |
| READ-COMMAND VALIDATION | — | 27회 호출(시각 2, 조회 25), 별도 승인 | IMPLEMENTATION 회차나 예산이 아니다 |

- 기존 종료 승인(1–5회차)을 되살리지 않는다. 남은 횟수와 시간은 재개 권한을 뜻하지 않는다.

## 4. 검증된 진입 조회 명령

4.1 적용 범위와 실행 조건

- 적용 범위: 이 절의 명령은 Claude Code가 수행하는 재개 IMPLEMENTATION의 진입 대조에 쓴다. 계약에 이미 정한 L0–L5, PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E의 명령과 검사는 이 절로 바뀌지 않고 그대로다. 이 절은 진입 대조 밖의 명령을 바꾸거나 더할 권한을 주지 않는다.
- 도구: Bash. 작업 디렉터리: `C:/MoneyLab-futval-v8-01-precheck`.
- 한 도구 호출에 아래 표의 명령 하나만 둔다. 한 assistant 응답에 도구 호출은 최대 하나다.
- `cd`, 명령 연결(`&&`, `;`, `||`), 파이프, 리다이렉션, `tee`, 시각 기록, 기록 쓰기, 임의 helper, 추가 옵션을 붙이지 않는다. 경로를 변수·별칭·동적 조립으로 바꾸지 않는다.
- 증거 구분:
  - T1은 커밋 tree의 blob ID와 객체 크기(GIT_VERIFIABLE)다.
  - F·C·A는 작업 파일의 원바이트 SHA-256과 크기(CLAUDE_REPORTED)다.
  - Git status(G6)는 작업 파일 원바이트 대조를 대신하지 않는다.
- 판정: 해시 출력은 해시 토큰, `wc -c` 출력은 바이트 수 토큰을 기대값과 비교한다. 출력의 공백 정렬은 내용 변경으로 보지 않는다.

4.2 2026-12-11 검증 기록 (READ-COMMAND VALIDATION, 기대값은 Ce3 시점, CLAUDE_REPORTED)

| ID | 실행 문자열 | 기대값 |
|---|---|---|
| G1 | `git -C C:/MoneyLab-diag-m20-dd-01 rev-parse HEAD` | `d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386` |
| G2 | `git -C C:/MoneyLab-diag-m20-dd-01 rev-parse "HEAD^{tree}"` | `3a0042585ab7fd86353c958c57818d247c8240eb` |
| G3 | `git -C C:/MoneyLab-diag-m20-dd-01 branch --show-current` | `codex/diag-m20-dd-01` |
| G4 | `git -C C:/MoneyLab-diag-m20-dd-01 cat-file -p HEAD` | 첫 빈 줄 이전 header의 `parent` 행이 정확히 하나, 값 `2ec6bc8378a4a5ce27c7086347e3eaca7f564138`. 메시지 본문의 문자열은 세지 않는다 |
| G5 | `git -C C:/MoneyLab-diag-m20-dd-01 diff --cached --name-status` | 출력 없음 |
| G6 | `git -C C:/MoneyLab-diag-m20-dd-01 status --porcelain=v1 --untracked-files=all` | ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_explore_1m.py` 정확히 3줄, untracked 없음 |
| F1 | `sha256sum C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py` | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` |
| F2 | `wc -c C:/MoneyLab-diag-m20-dd-01/src/moneylab/analytics/metrics.py` | `16090` |
| F3 | `sha256sum C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py` | `43554ca88bb3559e0bf1f0f4ac360285de43b0639a66721c56453ca43aef05b9` |
| F4 | `wc -c C:/MoneyLab-diag-m20-dd-01/src/moneylab/backtest/explore_1m.py` | `90892` |
| F5 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py` | `dbed2ce70858e3edce4fd8c4a6fd27933a72d5704ecdabe16a11898921d10b54` |
| F6 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_explore_1m.py` | `66971` |
| F7 | `sha256sum C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py` | `ca804c70469c53be726aa30f2bd1111a64660157158e98bb388b3560191613d5` |
| F8 | `wc -c C:/MoneyLab-diag-m20-dd-01/tests/test_metrics.py` | `1577` |
| T1 | `git -C C:/MoneyLab-diag-m20-dd-01 ls-tree -l HEAD docs/tasks/DIAG-M20-DD-01/` | 정확히 4항목: `ERRATA-001.md` `90cca41236652ae30ad69fa6fa4e0a610d7f9255` 27559, `ERRATA-002.md` `b9eb7a7c963ce67b30b468e3f443d5da7e643838` 38307, `ERRATA-003.md` `3e7af268a80f6e623dbc83cac4e7270e5e0488e3` 38000, `WORK_ORDER.md` `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891` 86441 |
| C1 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md"` | `f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d` |
| C2 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md"` | `86441` |
| C3 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-001.md"` | `cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0` |
| C4 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-001.md"` | `27559` |
| C5 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-002.md"` | `70ee43fc0affe6a176d4a8f3b4ff23cb9ac93b79abbac7704c7167eff72b5f7f` |
| C6 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-002.md"` | `38307` |
| C7 | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-003.md"` | `dfd8d179054cc4303c7ff8413f90166817051716157a1dc7a0435babefb64a6b` |
| C8 | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-003.md"` | `38000` |
| A1 | `sha256sum C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py` | `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e` |
| A2 | `sha256sum C:/MoneyLab-futval-v8-01-precheck/.claude/settings.json` | `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e` |

- 보고(CLAUDE_REPORTED): 25개 명령을 위 문자열 그대로 각 1회, 응답 하나에 호출 하나로 순차 실행했다. 출력은 모두 기대값과 같았고, 실제 hook의 DENY·확인 창·권한 거절·hook 오류는 없었다. C1–C8은 이 검증이 첫 실제 hook 통과 이력이다.
- 이 이력은 같은 guard(SHA-256 `1fcbf4ab…`)와 같은 문자열에 대한 기록이다. 이후의 통과를 보장하지 않고, 구현 재개 권한도 아니다.

4.3 종료 코드 증거와 표기 (표기 방법은 2026-12-12 확정)

- 과거 기록: 검증 보고는 "Bash 도구가 오류를 표시하지 않았으므로 종료 코드를 0으로 판정했다"고 적었다. 도구 응답에는 종료 코드 숫자가 직접 표시되지 않았다. 따라서 25개 명령의 종료 코드 0은 추정이고, 직접 확인은 완료되지 않았다. 증거를 보완하려고 명령을 재실행하거나 로그를 탐색하지 않는다.
- 향후 읽기 조회의 표기 (채택안 (b)):
  - 도구가 숫자 종료 코드를 직접 제공하면 관측값으로 보고한다. 예: `EXIT_CODE: 0 (observed)`.
  - 직접 제공하지 않으면 미관측과 추정을 나눠 보고한다. 예: `EXIT_CODE: NOT_OBSERVED; INFERRED 0 (no tool error shown)`.
  - 검증된 조회 문자열에 `echo $?` 등 종료 코드 출력 명령을 덧붙이지 않는다.
- 이 표기는 읽기 조회의 보고 방법일 뿐이다. 시험(pytest), ruff, mypy, 감사, 커밋, E2E 등 계약이 정한 성공 판정을 완화하지 않는다. 그 판정은 WO·ERRATA-001·002·003이 정한 기준 그대로다.

4.4 Ce4 이후 진입 조회 (단계 B, 재개 IMPLEMENTATION 진입용)

- 아래는 Ce4 고정 뒤 기대값이 바뀌거나 새로 필요한 항목이다. 바뀐 기대값과 새 문자열은 아직 실측 통과한 적이 없다.

| ID | 실행 문자열 | Ce3 시점 검증 기대값 | Ce4 이후 기대값 | 실측 상태 |
|---|---|---|---|---|
| G1 | 4.2와 같음 | Ce3 | `<Ce4>` | 문자열은 검증됨, 기대값은 미검증 |
| G2 | 4.2와 같음 | Ce3 tree | `<CE4_TREE>` | 같음 |
| G3 | 4.2와 같음 | `codex/diag-m20-dd-01` | 같음 | 문자열·기대값 모두 검증됨 |
| G4 | 4.2와 같음 | parent = Ce2 | header의 `parent` 정확히 1행, 값 = Ce3 `d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386` | 문자열은 검증됨, 기대값은 미검증 |
| G5, G6 | 4.2와 같음 | 4.2 | 4.2와 같음(Ce4는 계약 파일만 추가) | 기대값 변경 없음 |
| F1–F8 | 4.2와 같음 | 4.2 | 4.2와 같음 | 기대값 변경 없음 |
| T1 | 4.2와 같음 | 4항목 | 정확히 5항목: 4.2의 4항목 + `ERRATA-004.md` `<ERRATA4_BLOB>` `<ERRATA4_BYTES>` | 문자열은 검증됨, 기대값은 미검증 |
| C1–C8 | 4.2와 같음 | 4.2 | 4.2와 같음 | 기대값 변경 없음 |
| C9 (추가) | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-004.md"` | — | `<ERRATA4_SHA256>` | 실측 이력 없음. C7과 같은 형태라 정적으로는 같은 판정 경로로 본다 |
| C10 (추가) | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-004.md"` | — | `<ERRATA4_BYTES>` | 같음 |
| A1, A2 | 4.2와 같음 | 4.2 | 4.2와 같음 | 기대값 변경 없음 |

- 재개 진입 대조는 위 27개 명령을 순서대로 하나씩 실행한다. 하나라도 DENY, 권한 거절, hook 오류, 비정상 종료 표시, 기대값 불일치가 있으면 STOP하고 남은 명령을 실행하지 않는다.

## 5. 시간 (10800 s 계정 계속 사용, 단계 A, 2026-12-12 확정)

| 항목 | 값 | 출처·성격 |
|---|---|---|
| 총한도 | 10800 s | ERRATA-002 `BUDGET_TIME_SECONDS_E2`. 변경 없음 |
| Ce2 gate | 235 s | Codex 보고값(보수값) |
| IMPLEMENTATION 4회차 | 348 s | Claude 보고값. 시작 시각은 대화 요약에서 옮긴 값이고 독립 검증되지 않았다 |
| Ce3 gate | 193 s | Codex 관측 구간을 올림한 값 |
| 기존 누적 | 776 s | 위 세 값의 합. 같은 불확실성을 가진다 |
| 5회차 실제 소비 T5 | 미측정 | 시작 2026-12-11T14:51:31Z(Claude 관측), 종료 미관측 |
| T5 예산 차감값 | 273 s | 승인된 보수적 차감값. Codex UTC 관측 2026-12-11T14:56:03Z − 14:51:31Z = 272 s + 관측 정밀도 1 s. 보고된 시작 시각과 시계 연속을 전제로 하며 조사·대기 시간을 포함한다. T5 측정값이 아니다 |
| 조회 검증 | 64 s | Claude 보고값: 2026-12-11T15:00:34Z–15:01:37Z, 63 s + 관측 정밀도 1 s |
| 누적 (예산 계산용) | 1113 s | 776 + 273 + 64 |
| 잔여 (예산 계산용) | 9687 s | 10800 − 1113 |

- 14400 s 계정은 동결 상태로 두고, 소비 상한 1059 s와 그 불확실성은 별도로 보존한다. 두 계정을 합산하지 않는다.
- 나중에 T5의 실제 근거가 나와도 273 s 차감을 자동으로 줄이거나 복구하지 않는다.
- 초기화·복구·연장하지 않는다. 남은 시간은 실행 권한이 아니다.
- 이후 Ce4 gate와 모든 후속 gate의 소비는 이 계정에서 추가로 차감한다(§7.7, §8.6).
- ERRATA 작성·검토(이 문서 포함)는 시간 계정에 넣지 않는다(ERRATA-002 §8.2 승계). gate 밖에서 진행되는 선택적 Codex 검토도 같은 규칙으로 제외한다.
- 시각 관측, 한도 판단, STOP 뒤 추가 호출 금지, 미측정 처리는 §6의 규칙(승계분과 §6.2)을 따른다.

## 6. 도구 호출과 시각 관측 운영 규칙

6.1 승계 (단계 A)

- ERRATA-003 §4의 규칙과 한계(한도 판단 포함)를 그대로 승계한다. 특히 한 assistant 응답에 도구 호출은 최대 하나이고, 위반은 즉시 종료 사유다.

6.2 추가 규칙 (2026-12-12 확정, 단계 A)

1. Claude Code가 수행하는 재개 IMPLEMENTATION의 진입 대조에는 §4에 수록된 문자열만 쓴다. 수록되지 않은 진입 대조 조회가 필요하면 실행 전에 별도 승인을 받는다.
2. 계약에 이미 정한 L0–L5, PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E의 명령과 검사는 이 규칙으로 바뀌지 않는다. 이 규칙은 그 명령을 바꾸거나 더할 권한을 주지 않는다.
3. 보호 경로 문자열(`.claude/…`, `docs/tasks/<TASK>/work_order.md`, `errata-*.md` 등)을 쓰는 조회는 다른 명령과 연결하지 않는다. 특히 보호 경로가 들어간 조회와 기록 쓰기를 한 호출에 섞지 않는다.
4. 시각 관측은 조회와 섞지 않은 독립 호출 `date -u +%Y-%m-%dT%H:%M:%SZ`로만 한다. gate 시작 때 1회, 정상 완료 때 1회 관측한다.
5. 정상 완료 시 소비 = (종료 관측 − 시작 관측) + 1 s로 보수 집계한다.
6. STOP(DENY, 권한 거절, hook 오류, 불일치, 검사 실패)이 나면 종료 시각을 얻기 위한 추가 호출을 하지 않는다. 종료 시각은 미관측으로 보고한다. 소비는 0 s로 처리하지 않고 미측정으로 둔다. 차감값은 사용자 결정(외부 관측 시각 기반 보수값 등)으로 정한다.
7. 각 gate 보고에 호출 기록표(순번, 도구, 대상, 관측된 UTC 또는 "관측하지 않음")를 넣는다.

6.3 한계

- 위 규칙은 행동 규칙이다. guard가 이를 강제한다는 것은 검증되지 않았다. 강제 장치로 표현하지 않는다.

## 7. 재개 사슬, Ce4, 식별값

7.1 Ci 사슬 (ERRATA-003 §7.1 정정, 단계 B)

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ce4 → Ci. Ce4의 유일한 부모는 Ce3, Ci의 유일한 부모는 Ce4다.
- `diff(Ce3, Ce4)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-004.md`}, 상태 `A` 하나 (§7.3 사후 조건으로 단계 A에서 검사)
- `diff(Ce4, Ci)` ⊆ CODE_ALLOWED (WO §6.2 그대로)
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001, ERRATA-002, ERRATA-003, ERRATA-004} ∪ `diff(Ce4, Ci)`

7.2 고정 순서 (단계 A)

1. 외부 검토: 사용자가 최종본을 검토한다. Codex의 발행 전 계약 검토는 사용자가 요청할 때만 하고, 구현 검토 횟수(§8.3)에 넣지 않는다.
2. 발행: 별도 승인 시 Claude가 최종본에서 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 발행본을 새 파일로 쓰고, `ERRATA4_SHA256`, `ERRATA4_BYTES`, `ERRATA4_BLOB`(`git hash-object --no-filters`, `-w` 없이)을 보고한다.
3. 수락: 사용자가 `ERRATA4_SHA256`과 `ERRATA4_BYTES`를 수락한다(단계 A 효력).
4. 배치: 별도 승인 시 Codex가 WT의 `docs/tasks/DIAG-M20-DD-01/ERRATA-004.md`에 발행본 바이트 그대로 둔다.
5. Ce4 gate (§7.3, Codex 수행, 별도 승인)

7.3 Ce4 gate (`ERRATA4_FIX`, 단계 A, Codex 수행)

- PROTECTED 예외: 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-004.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 승인 형식과 기대 HEAD는 §7.6의 Ce4 gate 행이다.
- ERRATA-003 §7.3의 절차를 준용하고 다음 값을 바꾼다.
  - 진입:
    - HEAD = Ce3, index 비어 있음
    - status는 ` M` 3줄(§2.1)과 `?? docs/tasks/DIAG-M20-DD-01/ERRATA-004.md` 1줄
    - 네 구현 파일의 원바이트 SHA-256이 §2.1 값과 같음
    - 배치 파일의 원바이트 SHA-256·바이트 = `ERRATA4_SHA256`·`ERRATA4_BYTES`
    - 활성 guard·settings가 §4.2 A1·A2 기대값과 같음
  - 실행: 그 경로 하나만 경로를 명시해 `git add`, staged 검사(`A` 한 줄, `--check`, blob = `ERRATA4_BLOB`), 커밋 1회(메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-004`)
  - 사후:
    - HEAD = Ce4, `cat-file -p <Ce4>` header의 `parent` 행이 정확히 하나이고 Ce3
    - `diff-tree Ce3 Ce4` = `A` ERRATA-004 한 줄
    - Ce4 tree의 WO·ERRATA-001·002·003 blob 불변
    - status ` M` 3줄, 네 파일 해시 불변
- 수행 주체 Codex의 조회 수단은 Codex 환경 규칙을 따른다. §4의 조회 문자열 제한(§4.1, §6.2 항목 1)은 Claude Code가 수행하는 재개 IMPLEMENTATION의 진입 대조에만 적용한다.

7.4 수행 주체와 Ci 인계 순서 (2026-12-12 확정)

| 주체 | 담당 |
|---|---|
| Claude Code | 최종본·발행본 작성, 재개 IMPLEMENTATION의 진입 대조·구현·검증, PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E |
| Codex | ERRATA-004 배치, Ce4 gate의 Ce4 커밋, COMMIT gate 전 구현 검증·감사 결과 확인과 Ci 커밋, 사용자가 요청한 경우의 선택적 구현 검토(§8.3) |

- 각 실행은 별도 승인으로 남긴다. Codex가 다지점 구현 편집을 맡는 역할 대안은 ERRATA-003 §7.4대로 채택하지 않는다.
- Ci 인계 순서 (ERRATA-002 §7.4 "Ci 인계 순서"를 대체한다. 기준 커밋은 Ce4이고, 항목 2를 선택 단계로 바꾼다):
  1. Claude: IMPLEMENTATION 회차의 L0–L5 PASS를 보고한다.
  2. (선택) Codex 구현 검토: 사용자가 별도로 요청한 경우에만, PRECOMMIT_AUDIT 전에 통과한 최종 소스를 1회 검토한다. 지적이 있으면 STOP한다. 요청이 없으면 이 단계를 건너뛰고 `CODEX_IMPL_REVIEW: NOT_RUN`으로 기록한다.
  3. Claude: 별도 승인된 PRECOMMIT_AUDIT를 수행하고 결과(`diff(Ce4, WT)`, WO §8.3 한 줄 검사, 감사 시점 소스 해시)를 보고한다. 항목 2를 수행하지 않았어도 진행할 수 있다.
  4. Codex: 커밋 전 확인으로, Claude가 보고한 구현 검증·감사 결과와 소스 해시를 읽기 전용으로 대조한다. 하나라도 다르면 STOP한다. 이 확인은 구현 검토가 아니고 §8.3의 횟수에 넣지 않는다.
  5. Codex: 별도 승인된 COMMIT gate에서 `srcpin`을 대조하고 Ci를 커밋한다(최대 1회). 감사와 커밋 사이 소스가 바뀌었으면 STOP한다.
  6. Claude: 별도 승인된 CLEAN_COMMIT_E2E를 수행한다.
- 이 순서는 실제 gate 실행을 승인하지 않는다.

7.5 `diag_run.py` 인자와 `ATTEMPT_RESERVED` (단계 B, 2026-12-12 확정)

- 기존 `errata_*`(ERRATA-001), `errata2_*`(ERRATA-002), `errata3_*`(ERRATA-003)의 의미는 바꾸지 않는다.

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce4 | ERRATA-004 커밋 | `--errata4-commit` | `errata4_commit` | Ce4 gate 사후 조건, D2 parent(Ci) |
| `ERRATA4_SHA256` | 발행본 원바이트 SHA-256 | `--errata4-sha256` | `errata4_sha256` | 발행 보고, 수락, Ce4 gate 진입, D2 |
| `ERRATA4_BYTES` | 발행본 바이트 수 | `--errata4-bytes` | `errata4_bytes` | 같음 |
| `ERRATA4_BLOB` | `git hash-object --no-filters <발행본>` | `--errata4-blob` | `errata4_blob` | 발행 보고, Ce4 gate staged·committed blob, D2 |

- 스키마: `moneylab.diag_m20_dd_01.attempt/5`를 채택한다. attempt/4의 키 전체와 의미를 그대로 두고 `errata4_commit`, `errata4_sha256`, `errata4_bytes`, `errata4_blob` 네 키를 더한다. `contract_commit` = C1은 유지한다.
- 인자가 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다. WO §14의 "읽을 수 없거나 스키마가 다른 표식은 사용된 것으로 본다"는 그대로다.

7.6 Ce4 전환표 (ERRATA-003 조항의 대체. 단계 B. 단 Ce4 gate 승인 형식·필수 식별값·기대 HEAD는 단계 A)

공통 승인문 첫 줄 형식 (ERRATA-003 §7.6 첫 줄에 `ERRATA-004@<Ce4>`를 더함):

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 <GATE> WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@<Ce4>
```

첫 줄 뒤에 모두 쓰는 줄 (하나라도 다르거나 빠지면 그 승인은 무효이고 STOP):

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
ERRATA4_SHA256: <ERRATA4_SHA256>
ERRATA4_BYTES: <ERRATA4_BYTES>
ERRATA4_BLOB: <ERRATA4_BLOB>
EXPECTED_HEAD: <아래 표의 진입 HEAD>
```

gate별 기대 HEAD (ERRATA-003 §7.6 gate 표 대체):

| gate | 승인 첫 줄 | 진입 HEAD | 종료 HEAD | 수행 | 효력 |
|---|---|---|---|---|---|
| Ce4 gate `ERRATA4_FIX` | 위 형식에서 `ERRATA-004@<Ce4>`를 뺀 줄, gate 이름 `ERRATA4_FIX` | Ce3 `d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386` | `<Ce4>` | Codex | A |
| ERRATA-004 재개 회차 | 위 형식, gate 이름 `IMPLEMENTATION` | `<Ce4>` | `<Ce4>` (작업 트리만 변경) | Claude | B |
| ERRATA-004 FIX 회차 | 재개 회차와 같은 문장 | `<Ce4>` | `<Ce4>` | Claude | B |
| PRECOMMIT_AUDIT | gate 이름 `PRECOMMIT_AUDIT` | `<Ce4>` | `<Ce4>` | Claude | B |
| COMMIT | gate 이름 `COMMIT` | `<Ce4>` | `<Ci>` | Codex | B |
| CLEAN_COMMIT_E2E | gate 이름 `CLEAN_COMMIT_E2E` | `<Ci>` | `<Ci>` | Claude | B |
| PRECHECK, COMPUTE, INTEGRITY, SUMMARY_VIEW | 각 gate 이름 | `<Ci>` | `<Ci>` | WO·ERRATA-001 그대로 | B |

- Ce4 gate 승인문에서는 `ERRATA4_*` 세 줄을 발행본 값으로, `EXPECTED_HEAD`를 Ce3로 쓴다. Ce4 gate 승인과 이후 승인의 `ERRATA4_*` 값은 같아야 한다.
- 선택적 Codex 구현 검토는 gate가 아니다. 사용자가 채팅에서 별도로 요청한다(§8.3).

조항별 대체:

| ERRATA-003 조항 | 기존 내용 | ERRATA-004 대체 내용 | 효력 |
|---|---|---|---|
| §7.1 Ci 사슬 | … → Ce2 → Ce3 → Ci, Ci의 유일한 부모 Ce3, `diff(Ce3, Ci)` ⊆ CODE_ALLOWED | §7.1: … → Ce3 → Ce4 → Ci, Ci의 유일한 부모 Ce4, `diff(Ce4, Ci)` ⊆ CODE_ALLOWED, `diff(DIAG_BASE, Ci)` = {WO, E1, E2, E3, E4} ∪ `diff(Ce4, Ci)` | B |
| §7.4 수행 주체 표의 Codex 행 | "필요한 독립 검토(§8.3의 구현 검토 포함)" | §7.4: 커밋 전 확인과 Ci 커밋은 유지, 구현 검토는 사용자 요청 시의 선택 단계 | 주체 A, 순서 B |
| §7.6 승인 형식 | 첫 줄 `… ERRATA-003@<Ce3>`, 뒤 줄 `ERRATA3_*`까지 | 위 공통 형식(`ERRATA-004@<Ce4>`, `ERRATA4_*` 세 줄 추가) | Ce4 gate 행은 A, 나머지 B |
| §7.6 gate별 HEAD | IMPLEMENTATION·PRECOMMIT_AUDIT·COMMIT 진입 Ce3 | 위 gate별 표: 진입 `<Ce4>` | Ce4 gate 행은 A, 나머지 B |
| §7.6 "§9.4 4회차 진입" 행 (ERRATA-003의 5회차 진입) | HEAD = Ce3, 네 파일 해시 = ERRATA-003 §2.1 값 | ERRATA-004 재개 회차 진입: §4.4의 27개 명령으로 대조. HEAD = `<Ce4>`, index 비어 있음, status ` M` 3줄, 네 파일 원바이트 SHA-256 = 이 문서 §2.1 값, 계약 5개 blob·원바이트, 활성 guard·settings 일치. 다르면 STOP | B |
| §7.6 "§9.4 5회차 진입" 행 (ERRATA-003의 6회차 진입) | 5회차 수정 가능 실패 + FIX 승인 | ERRATA-003의 6회차는 열리지 않는다. ERRATA-004 FIX 회차 진입: 재개 회차가 수정 가능한 검사 실패로 STOP하고 FIX 승인이 있음. 진입 해시는 재개 회차 종료 보고값 | B |
| §7.6 "§9.4 COMMIT 진입" 행 | `diff(Ce3, WT)` ⊆ CODE_ALLOWED, WO §8.3 한 줄 검사, 그 밖의 조건(L0–L5 PASS, Codex 구현 검토 지적 없음, 감사·커밋 사이 소스 불변, `srcpin` 일치) 그대로 | COMMIT 진입: L0–L5 PASS; Codex 구현 검토는 `NOT_RUN` 또는 (요청돼 수행된 경우) 지적 없음; PRECOMMIT_AUDIT 통과(`diff(Ce4, WT)` ⊆ CODE_ALLOWED, WO §8.3 한 줄 검사); Codex의 커밋 전 확인 일치(§7.4 항목 4); 감사·커밋 사이 소스 불변; `srcpin` 1회 일치(WO §7.3.3) | B |
| §7.6 D2 HEAD | `<Ci>` | 그대로 `<Ci>` | B |
| §7.6 D2 부모 사슬 | Ci→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE | Ci→Ce4, Ce4→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE. 대상 커밋 Ci, Ce4, Ce3, Ce2, Ce, C1 각각에 대해 `cat-file -p <x>` 조회 성공, header의 `parent ` 행이 정확히 하나, 그 SHA = 기대 부모. 하나라도 어긋나면 STOP | B |
| §7.6 D2 diff 규칙 | `diff(DIAG_BASE, C1)` = {WO}, `diff(C1, Ce)` = {E1}, `diff(Ce, Ce2)` = {E2}, `diff(Ce2, Ce3)` = {E3}, `diff(Ce3, Ci)` ⊆ CODE_ALLOWED | 앞 네 항목 그대로, `diff(Ce3, Ce4)` = {ERRATA-004}, `diff(Ce4, Ci)` ⊆ CODE_ALLOWED | B |
| §7.6 D2 문서 식별 | WO, ERRATA-001, ERRATA-002, ERRATA-003 (Ci tree의 blob, `cat-file -p` SHA-256, 길이) | 네 항목 그대로 + ERRATA-004: Ci tree의 blob = `ERRATA4_BLOB`, `cat-file -p` SHA-256 = `ERRATA4_SHA256`, 길이 = `ERRATA4_BYTES` | B |
| §7.6 식별값 대응 | Ce는 parent(Ce2), Ce2는 parent(Ce3), Ce3는 parent(Ci)에서 확인 | 의미는 그대로. 확인 위치: Ce(`--errata-commit`)는 D2 parent(Ce2), Ce2(`--errata2-commit`)는 D2 parent(Ce3), Ce3(`--errata3-commit`)는 D2 parent(Ce4), Ce4(`--errata4-commit`)는 D2 parent(Ci). 각 문서의 sha256·bytes·blob은 Ci tree에서 확인 | B |
| §7.6 ATTEMPT_RESERVED | `attempt/4` = attempt/3 키 + `errata3_*` | `attempt/5` = attempt/4 키 + `errata4_*` (§7.5) | B |
| §8.3 Codex 구현 검토 | ERRATA-002의 미사용 1회 승계, L0–L5 통과 최종 소스 1회 검토(필수) | §8.3: 선택 단계, 요청 시 최대 1회 | B |
| §9.2 회차 명칭 | ERRATA-002 표의 "4회차" → ERRATA-003의 5회차, "5회차" → 6회차 | ERRATA-002 §9.1 표의 "4회차"는 ERRATA-004 재개 회차, "5회차"는 ERRATA-004 FIX 회차로 읽는다 | B |

7.7 Ce4 gate의 예산과 시간 (단계 A, 2026-12-12 확정)

- Ce4 커밋: 신규 최대 1회. 수정 예산 없음(ERRATA-003 §7.7 준용). 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: Ce4 gate의 소비는 10800 s 계정(§5)에서 추가로 차감한다. 측정·보고는 수행 주체(Codex)가 하고, ERRATA-002 §8.2와 §6의 규칙을 따른다.
- 이 확정은 Ce4 gate 실행 승인이 아니다. Ce4 gate는 단계 A 효력이 생긴 뒤 §7.6 형식의 별도 승인으로만 수행한다.

## 8. 회차·검증 예산과 Codex 구현 검토 (단계 B, 2026-12-12 확정)

- 아래는 확정된 조건이다. 실행 권한이 아니며, 각 회차와 gate는 별도 승인이 필요하다.
- 기존 소비(§3.4)와 새 한도를 분리한다. 기존 상한의 남은 수를 자동으로 재사용 가능하다고 해석하지 않는다.
- 실패하거나 중단된 호출과 커밋 시도도 소비로 센다. `srcpin`은 기존 한도 그대로다.

8.1 회차

| 항목 | 한도 | 조건 |
|---|---|---|
| ERRATA-004 재개 회차 | 최대 1회. FIX가 아니다 | §7.6 재개 회차 진입 조건 |
| ERRATA-004 FIX 회차 | 최대 1회 | 재개 회차가 수정 가능한 검사 실패로 STOP한 뒤에만. 즉시 종료 사유(병렬 호출, DENY, 권한 거절, hook 오류, 절차 위반 등)에는 쓸 수 없다 |

- 1–5회차의 소비·종료 기록과 ERRATA-003 6회차 미개방 기록은 그대로 둔다. 새 회차에는 번호를 붙이지 않고 위 명칭만 쓴다.

8.2 검사

| 검사 | ERRATA-004 재개 회차 | ERRATA-004 FIX 회차 | CLEAN_COMMIT_E2E | 실제 최대 |
|---|---|---|---|---|
| pytest | 최대 2 | 최대 2 | 최대 2 | 6 |
| ruff | 최대 2 | 최대 2 | 최대 2 | 6 |
| mypy | 최대 2 | 최대 2 | 최대 2 | 6 |

- pytest는 WO 한도 8 안의 값이다. 남는 2는 추가 실행 권한이 아니다. 회차 사이에 남은 횟수를 옮겨 쓰지 않는다.

8.3 Codex 구현 검토 (선택 단계)

- Codex 구현 검토는 구현·감사·커밋의 필수 선행 조건이 아니다. L0–L5를 통과하면 Claude는 별도 승인에 따라 PRECOMMIT_AUDIT로 진행할 수 있다.
- 사용자가 필요할 때 채팅에서 별도로 요청한다. 요청 시 최대 1회, 대상은 L0–L5를 통과한 최종 소스이고 시점은 PRECOMMIT_AUDIT 전이다(§7.4 항목 2).
- 기록:
  - 수행하지 않으면 `CODEX_IMPL_REVIEW: NOT_RUN`으로 기록한다. `NO_FINDINGS`로 표시하거나 검토를 통과했다고 보고하지 않는다.
  - 수행해서 지적이 없으면 `CODEX_IMPL_REVIEW: NO_FINDINGS`로 기록한다.
  - 수행해서 지적이 1건이라도 나오면 STOP한다(즉시 종료). 검토 뒤 수정·재검토 권한은 없다. 계속하려면 새 ERRATA가 필요하다.
- Codex의 커밋 전 확인(§7.4 항목 4), ERRATA-004 배치, Ce4·Ci 커밋 역할은 유지한다. 커밋 전 확인은 구현 검토가 아니며 이 횟수에 넣지 않는다.
- 이번 작성 전 대조 범위와 대체 조항: 필수 Codex 구현 검토를 정한 조항으로 ERRATA-002와 ERRATA-003 발행본에서 아래를 확인했다. 이 ERRATA의 효력 범위에서 아래 조항을 대체한다.

| 대상 조항 | 기존 내용 | 대체 내용 |
|---|---|---|
| ERRATA-002 §7.4 Ci 인계 순서 항목 2 | Codex가 통과한 최종 소스를 구현 검토(필수) | §7.4 항목 2: 사용자 요청 시의 선택 단계 |
| ERRATA-002 §7.4 수행 주체 표 Codex 행 | "필요한 독립 검토(§9.3)" | §7.4 수행 주체 표 |
| ERRATA-002 §8 예산 표의 "Codex 구현 검토 1" | 1회(통과한 최종 소스) | 요청 시 최대 1회, 미요청 시 0 |
| ERRATA-002 §9.3 항목 2 | 구현 검토 1회: PRECOMMIT_AUDIT 전 | 요청 시 최대 1회, 같은 시점·대상. 검토 관점(R1 상태 전이, R3–R5 검사, BH 현금·K0 처리, 인자·키)은 수행할 때 참고하고 ERRATA-004 인자·키를 더한다 |
| ERRATA-002 §9.4 COMMIT 진입의 "Codex 구현 검토 NO_FINDINGS" | 필수 | `NOT_RUN` 또는 (수행한 경우) `NO_FINDINGS` (§7.6 COMMIT 진입 행) |
| ERRATA-002 §9.1 즉시 종료 사유의 "Codex 구현 검토 지적" | 즉시 STOP | 그대로. 검토를 실제로 수행한 경우에만 해당 |
| ERRATA-003 §7.4 수행 주체 표 Codex 행 | "필요한 독립 검토(§8.3의 구현 검토 포함)" | §7.4 수행 주체 표 |
| ERRATA-003 §7.6 "§9.4 COMMIT 진입" 행 | Codex 구현 검토 지적 없음 | §7.6 COMMIT 진입 행 |
| ERRATA-003 §8.3 | 미사용 1회 승계, 1회 검토(필수) | 이 절 |

- 한계: WO와 ERRATA-001 본문에서 필수 Codex 구현 검토 조항을 이번 작성에서 확인하지 않았다. 그런 조항이 있으면 이 절과 충돌하므로, 발견하는 즉시 STOP하고 보고한다(§10.2).

8.4 커밋

- Ce4: 신규 최대 1회(§7.7). Ci: 기존 미사용 최대 1회. 실패하거나 중단된 시도도 소비로 센다.

8.5 분기별 실제 소비 상한 (§7.4 인계 순서에 따름)

| 분기 | IMPL 회차 | pytest | ruff | mypy | Codex 구현 검토 | Ci 커밋 | 결과 |
|---|---|---|---|---|---|---|---|
| 재개 회차 진입 대조 STOP | 1 | 0 | 0 | 0 | 0 | 0 | STOP, 새 ERRATA 필요 |
| 재개 회차 즉시 종료 사유로 STOP | 1 | ≤2 | ≤2 | ≤2 | 0 | 0 | STOP, 새 ERRATA 필요 |
| 재개 회차 수정 가능 실패 → FIX 회차 실패나 즉시 종료 | 2 | ≤4 | ≤4 | ≤4 | 0 | 0 | STOP, 새 ERRATA 필요 |
| 통과 → 요청된 Codex 검토 지적 | 1 또는 2 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | 1 | 0 | STOP, 수정·재검토 없음 |
| 통과 → PRECOMMIT_AUDIT 실패 | 1 또는 2 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | 0 또는 1 | 0 | STOP |
| 통과 → 감사 통과 → Codex 커밋 전 확인 불일치 | 1 또는 2 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | 0 또는 1 | 0 | STOP |
| 통과 → 감사·확인 통과 → COMMIT 실패 | 1 또는 2 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | 0 또는 1 | 시도했으면 1 | STOP |
| 통과 → Ci → E2E 실패 | 1 또는 2 | ≤4 또는 ≤6 | ≤4 또는 ≤6 | ≤4 또는 ≤6 | 0 또는 1 | 1 | STOP. Ci는 소비됨. E2E 뒤 수정 예산 없음 |
| 통과 → Ci → E2E 통과 | 1 또는 2 | ≤4 또는 ≤6 | ≤4 또는 ≤6 | ≤4 또는 ≤6 | 0 또는 1 | 1 | 이후 gate는 별도 승인 |

- Codex 구현 검토 열: 사용자가 요청해 수행했으면 1, 아니면 0(`NOT_RUN`). Codex의 커밋 전 확인은 이 열에 넣지 않는다.
- 표의 값은 상한이다. 실제 보고는 실패·중단 호출을 포함한 실제 횟수로 한다.

8.6 시간

- 모든 gate는 10800 s 계정을 이어 쓰고 소비를 추가로 차감한다(§5). 초기화·복구·연장하지 않는다.

## 9. 남은 구현과 실패 처리 (단계 B)

9.1 남은 구현

- ERRATA-003 §9.1의 R1–R14와 다른 구현·검증 기준을 그대로 승계한다. 새 구현 범위를 더하지 않는다.
- R14(D2·인자·ATTEMPT_RESERVED)는 계약 식별값을 반영하는 항목이다. 계약 사슬에 ERRATA-004가 더해지므로, §7.5의 확정 인자와 attempt/5, §7.6의 D2 검사를 반영하는 것은 R14 범위 안의 작업이다. 새 진단 기능이나 CODE_ALLOWED 밖의 파일 수정 범위를 만들지 않는다.
- 재개 회차의 진입 해시는 §2.1 값이다. 미완성 상태를 진입 전에 고치지 않는다.

9.2 실패 처리

- ERRATA-002 §9.1의 분류를 그대로 쓴다(회차 명칭은 §7.6 마지막 행). "Codex 구현 검토 지적"은 검토를 실제로 수행한 경우에만 해당한다.
- 병렬 도구 호출, DENY, 권한 거절, hook 오류는 즉시 종료 사유로 유지한다.
- "같은 사유 재발" 비교 범위는 ERRATA-004 재개 회차와 ERRATA-004 FIX 회차 사이다.

## 10. 남은 단계와 미결

10.1 남은 단계 (각각 별도 승인, 순서대로)

1. 최종본 검토(사용자. Codex 계약 검토는 사용자가 요청할 때만)
2. 발행본 생성과 `ERRATA4_*` 보고
3. 바이트 수락(단계 A 효력)
4. 배치(Codex)
5. Ce4 gate(Codex, §7.6 형식 승인)
6. ERRATA-004 재개 회차, (필요 시) ERRATA-004 FIX 회차, (요청 시) Codex 구현 검토, PRECOMMIT_AUDIT, Codex 커밋 전 확인, COMMIT, CLEAN_COMMIT_E2E와 그 뒤 gate

10.2 남은 미결

1. WO와 ERRATA-001에 필수 Codex 구현 검토 조항이 있는지 이번 작성에서 확인하지 않았다(§8.3 한계).
2. C9·C10과 Ce4 이후 기대값은 실측 통과 이력이 없다(§4.4).
3. T5 실제 소비는 미측정이다(§5). 과거 25개 조회의 종료 코드 0은 추정이다(§4.3).

10.3 확정·해소된 사항

- 2026-12-12 확정: §5 시간 승계, §6.2 추가 운영 규칙, §4.3 종료 코드 표기 (b), §7.4 수행 주체와 인계 순서(Codex 구현 검토 선택화), §7.5 인자와 attempt/5, §7.7 Ce4 커밋 예산과 시간, §8 회차·명칭·검사·검토·커밋 예산.
- 이 확정은 발행본 바이트 수락, 단계 A/B 효력, gate 실행 승인 어느 것도 아니다.
- 검토·감사 순서: ERRATA-002 §7.4의 Ci 인계 순서를 바탕으로 §7.4에 정리했다. L0–L5 통과 → (선택) Codex 구현 검토 → PRECOMMIT_AUDIT → Codex 커밋 전 확인 → COMMIT → E2E.
- ERRATA-003 발행본의 검토본 시점 표현: 사용자가 발행본 바이트 수락 때 확인했다(§3.1). 다시 미결로 열지 않는다.
