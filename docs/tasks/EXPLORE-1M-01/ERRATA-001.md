# EXPLORE-1M-01 ERRATA-001

STATUS: ACCEPTED

---

## 0. 식별, 형식, 발행 규칙

0.1 대상 계약:

| 항목 | 값 |
|---|---|
| TASK_ID | EXPLORE-1M-01 |
| Work Order | `docs/tasks/EXPLORE-1M-01/WORK_ORDER.md` |
| C1 (Work Order 커밋) | e294ce3f0d6873f020e4a571d8ea761263abab57 |
| WO_SHA256 | 0dc2f3e6a697529853858fdb0fe2486a2d5a19e52a1c75643eabbd7c7e5ad870 |
| WO_BYTES | 42909 |
| BASE | 3bd5ae9a4841cfdb9191c8a7a0112fa58208d239 |
| 이 파일의 저장소 경로(발행 후) | `docs/tasks/EXPLORE-1M-01/ERRATA-001.md` |

0.2 형식: UTF-8(BOM 없음), 줄바꿈 LF, 파일 끝 줄바꿈 1개. 1행은 정확히 `# EXPLORE-1M-01 ERRATA-001`, 2행은 빈 줄, 3행은 상태 줄이다. 상태 줄은 이 파일에서 `STATUS:`로 시작하는 유일한 줄이다.

0.3 발행 규칙: 발행본은 이 검토본의 바이트에서 3행의 `STATUS: PROPOSED`를 `STATUS: ACCEPTED`로 바꾼 것 외에 한 바이트도 다르지 않다. 두 단어의 길이가 같으므로 바이트 수는 같고, 서로 다른 바이트는 3행 안의 6개다. 발행본의 SHA-256·바이트 수는 사용자가 발행 때 확정한다. 다른 수정이 필요하면 새 검토본을 만든다.

0.4 적용: Work Order + 이 ERRATA(ACCEPTED 상태일 때만). 충돌하면 이 ERRATA가 앞선다. CLAUDE.md 우선순위 (1)–(3)과 저장소 일반 보호 규칙은 바꾸지 않는다. Work Order 파일은 수정하지 않는다.

0.5 커밋 명칭: C1(Work Order) → Ce(이 ERRATA) → Ci(구현·시험). 이 계약 문서에서 다른 커밋 명칭은 쓰지 않는다. 부록 A의 `C0`–`C5`는 운영비 overlay 이름이며 커밋이 아니다.

---

## 1. 배경과 유지 기록

1.1 사실(CLAUDE_REPORTED):
- IMPLEMENTATION 1회차(RUNTMP `C:/mltmp/explore-1m-01-run/LC-1`): LC0 통과(import 위치 `<WT>/src`), LC1 `98 passed`, LC2 실패(`C:\MoneyLab\.venv\Scripts\python.exe: No module named ruff`, exit 1). LC3·LC4는 실행하지 않았다.
- 사전 확인(`importlib.util.find_spec`, 도구 미실행): `C:/MoneyLab/.venv`는 Python 3.14.8, pytest 있음, ruff·mypy 없음. `C:/MoneyLab-futval-v8-01-precheck/.venv`는 Python 3.14.8, pytest·ruff·mypy 있음. find_spec 결과는 도구 실행 성공이나 버전 일치의 근거가 아니다.
- 1회차 STOP 시점 구현 파일(untracked): `src/moneylab/backtest/explore_1m.py` SHA-256 59289c0bc16e896e43eb174fab023ac8b4d2a5a0800e0cc71291cf49d3e8c2d3, `tests/test_explore_1m.py` SHA-256 8de6179c8f51afe24c2eab79808399242e8d39322b87840972a8ee253bf7fded.

1.2 유지 기록(Work Order 0.5에 더한다. 삭제·완화하지 않는다):
- IMPLEMENTATION 1회차에서 같은 파일(`explore_1m.py`)의 편집 3건을 순차가 아닌 병렬 호출로 실행한 절차 이탈 1건이 있었다.
- IMPLEMENTATION 1회차 STOP 뒤 보고용으로 구현 파일 2개의 SHA-256 조회 1회를 실행했다.
- 커밋 뒤 병렬 조회 4건을 포함한 기존 실패·정정·절차 이탈 기록은 그대로 유지한다.
- 1회차 LC1 결과(98 passed)는 다른 인터프리터의 결과이며 이후 회차의 통과 근거로 쓰지 않는다.

---

## 2. E1 — 인터프리터와 검사 환경 (Work Order 7.1, 7.2, 7.4, 7.5, 9, 11.1 P-7)

2.1 `<PY>` = `C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`. Ce 이후 모든 로컬 Python 검사(LC0–LC4)와 AUX-G(3.3)가 이 경로를 쓴다.

2.2 Work Order 7.2·7.3의 제한은 그대로 둔다: 프로세스 한정 `PYTHONPATH=<WT>/src`, `PYTHONDONTWRITEBYTECODE=1`, `MYPYPATH=<WT>/src`(mypy만), `-P`, 절대 경로, `cd`·파이프·명령 연결 금지, 순차 실행.

2.3 산출물 위치: 검사 산출물과 캐시(pytest basetemp, mypy 캐시, 그 밖의 도구 산출물)는 `<RUNTMP>` 안에만 생긴다(`-p no:cacheprovider`, `--basetemp=<RUNTMP>/pytest`, ruff `--no-cache`, mypy `--cache-dir <RUNTMP>/mypy`). 이 제한은 검사 산출물·캐시에만 적용되며, IMPLEMENTATION gate가 ALLOWED_FILES의 신규 2개를 편집하는 권한(Work Order 8.2)을 제한하지 않는다.

2.4 이 venv는 읽기 전용으로 쓴다. 설치·업그레이드·제거·pip 실행·venv 안 파일 변경을 하지 않는다. 이 venv가 속한 worktree(`C:/MoneyLab-futval-v8-01-precheck`)의 tracked·untracked 파일도 바꾸지 않는다.

2.5 LC0에 다음을 더한다(Work Order 7.4 LC0의 import 위치 확인 뒤, `<RUNTMP>` 생성 전, 하나씩 순차):
- `<PY> -P -m pytest --version`
- `<PY> -P -m ruff --version`
- `<PY> -P -m mypy --version`

2.6 판정(Work Order 7.5에 더함):
- 2.5의 명령 중 하나라도 exit ≠ 0이거나 도구가 실행되지 않으면 LC 실패다.
- import 위치(`moneylab.__file__`, `moneylab.backtest.explore_1m.__file__`)가 `<WT>/src/` 밖이면 STOP이다. 이 venv의 editable 설치가 다른 worktree를 가리킬 수 있으므로 P-7은 LC0마다 새 인터프리터로 다시 확인한다.
- 도구 버전은 원문을 기록하고 `requirements*.txt` 고정값과의 차이를 사실로 보고한다. 버전 차이만으로 자동 STOP하지 않는다. 차이를 이유로 설치·업그레이드·venv 수정을 하지 않는다.

---

## 3. E2 — GRID 해시 (Work Order 3.7, 6 T-G)

3.1 `EXPECTED_GRID_SHA256`은 `explore_1m.py` 안의 64자리 소문자 16진 문자열 리터럴이다. import 시점에 다른 객체에서 계산하지 않는다. 1회차의 `_GRID_LITERAL`과 그로부터의 계산은 제거한다.

3.2 GRID 정규 객체: 부록 A의 JSON 객체다. 해시 대상 바이트는 Work Order 5.8 규칙(`sort_keys=True`, `separators=(",",":")`, `ensure_ascii=True`, 끝 줄바꿈 없음)으로 직렬화한 바이트다. 부록 A의 모든 수치는 문자열이고 JSON 리터럴은 `true`·`false`·`null`만 쓴다. 배열 순서는 부록 A 그대로다.
- `grid_sha256()`이 해시하는 `_grid_dict(GRID)`의 정규 JSON 바이트는 부록 A의 정규 JSON 바이트와 같아야 한다.
- `_grid_dict`는 각 값을 GRID 객체에서 읽는다: `rule`·`scenario`·`fill_substitution`·`initial_cash`·`impact_model`은 Grid에서, 셀의 `fee_bps`·`fee_basis`·`slippage_bps`·`impact_bps`는 셀 CostModel에서(매수·매도 수수료가 다르면 `InputError`), `qty_step`은 셀 규칙의 값에서(A0는 `null`), `comparable_to_A0`는 셀에서, overlay 값은 Overlay에서 읽는다. `order_rules`는 규칙이 있는 모든 셀에서 같은 값이어야 하며(다르면 `InputError`) 그 값을 쓴다. `schema` 문자열만 모듈 상수다.
- `qty_step`·`price_tick`의 출처 문자열은 Work Order에 정해져 있지 않으므로 정규 객체에 넣지 않는다. 구현이 내부적으로 쓰는 출처 문자열을 Work Order 출처로 표현하지 않는다.

3.3 AUX-G(보조 계산 1회):
- 허용: IMPLEMENTATION 승인문에 `AUX_GRID_HASH: YES`가 있는 회차에서만, 이 Work Order 전체에서 성공·실패 합계 1회. 그 회차 IA에 포함하며 LC로 세지 않는다. 실패했다면 다시 실행하려면 새 ACCEPTED ERRATA가 필요하다.
- 시점: 그 회차의 진입 확인 뒤, 구현 파일 편집과 LC0 전.
- 명령: 아래 한 번. `-I`가 `PYTHON*` 환경변수·사용자 site·현재 디렉터리를 무시하므로 2.2의 환경변수는 이 명령에 필요하지 않다. `moneylab`·연구 모듈·데이터·결과 파일을 import하거나 읽지 않는다. 파일·캐시 쓰기와 네트워크가 없다.

```
<PY> -I -B - <<'EOF'
import hashlib, json
def pairs(p):
    d = dict(p)
    if len(d) != len(p):
        raise SystemExit("duplicate key")
    return d
def bad(x):
    raise SystemExit("non-string number or constant")
s = '''<부록 A의 json 코드 블록 안 텍스트를 바이트 그대로>'''
o = json.loads(s, object_pairs_hook=pairs, parse_float=bad, parse_int=bad, parse_constant=bad)
b = json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
print(hashlib.sha256(b).hexdigest(), len(b))
EOF
```

- 출력 제한: 표준 출력이 정확히 한 줄 `<소문자 16진 64자리> <양의 정수>`이고 exit 0이어야 한다. 그 밖의 출력·exit ≠ 0·guard 차단·거절·hook 오류는 실패이며, 재실행·수정 없이 STOP한다. 그 회차 IA는 소비된다.
- 성공하면 그 16진 값을 `EXPECTED_GRID_SHA256` 리터럴로 고정하고, 보고에 AUX-G 출력 원문을 싣는다(CLAUDE_REPORTED). 검토자가 같은 부록 A 텍스트로 따로 계산하면 INDEPENDENT 대조가 된다(선택).

3.4 LC에서의 대조(T-G 보강):
- `grid_sha256() == EXPECTED_GRID_SHA256`(리터럴).
- 시험 파일이 따로 가진 부록 A 객체 사본에 대해: `json.loads(canonical_json(_grid_dict(GRID)))`와 같고, 시험 파일 안에서 `json`·`hashlib`로 직렬화·해시한 값이 `EXPECTED_GRID_SHA256`와 같다.
- 시험 파일의 셀별 독립 리터럴 표와 GRID가 같다(Work Order 3.7).
- monkeypatch로 변조한 GRID를 `_check_fixed`와 해시 비교가 각각 검출한다.

---

## 4. E3 — 합성 통합 시험 (Work Order 6에 T-INT 추가)

4.1 T-INT: 한 시험 안에서 정상 경로 `issue_export_permit` → `register_exports` → `prepare_record` → `issue_compute_permit` → `run_explore` → 결과 바이트 생성까지 연결한다. 결과 바이트에 대해 5.8 규칙, 같은 입력 2회 실행의 바이트 동일, 실데이터 라벨 집합(`SYNTHETIC` 없음), `record_sha256`·`grid_sha256`·bars 해시 결속을 확인한다.

4.2 입력은 메모리에서 만든 합성 bar와 dict뿐이다. provenance kind `real` 표기는 permit 경로용 시험 대역이며 시험 코드의 docstring·주석에 그렇게 적는다. `data/**`, 파일 fixture, provider, 네트워크를 쓰지 않는다. 결과는 근거가 아니다.

4.3 실제 `bar_quality`·`quality_summary`·`pull_stage`·`verify()`를 호출하고, 입력은 `LOCKED_SPEC`의 기존 품질 기준과 평가 기간을 실제로 충족하도록 구성한다. 구체적인 합성 입력 생성 방식은 구현에 맡긴다. 이 시험 안에서 다음을 하지 않는다: permit 생성자 직접 호출, 품질 결과나 기록 필드의 수정·monkeypatch, 검증 생략, 엔진·품질 함수 대체, `LOCKED_SPEC`·품질 기준 변경. 승인값(`approved_record_sha256`, `approved_bars` 등)은 앞 단계 출력을 옮겨 쓰며, 이는 사용자 승인 단계의 시험 대역이라고 주석에 적는다.

4.4 기존의 짧은 개별 거부 시험과 생성자로 결속한 시험은 유지한다. 전체 연결의 근거는 T-INT뿐이며, 개별 시험만으로 연결이 검증됐다고 주장하지 않는다.

4.5 provider 호출, pull 디렉터리, 파일 로더(`load_bars`), bars 내보내기(`export_bars`)와 RUN 스크립트 전체 시험은 EXPLORE-1M-01-RUN 계약 범위다.

4.6 기존 기준을 바꾸지 않고는 T-INT를 구성할 수 없거나 실행할 수 없으면 STOP하고 PROPOSED_ERRATA로 보고한다. 기준 완화·skip·xfail·단계 대체를 하지 않는다. LC1 실행 시간은 원문대로 보고한다.

---

## 5. E4 — 예산과 실패 처리 (Work Order 8.4, 8.5)

5.1 소비 기록 유지: IA 1/4, LC 1/6. 상한을 늘리지 않고 소비를 복구하지 않는다. 1회차의 LC2 실패와 LC1 98 passed 기록을 유지한다.

5.2 다음 구현은 IMPLEMENTATION 2회차다. 시작 조건은 Work Order 8.4(남은 LC 3 이상)를 따른다. 2회차는 새 `<RUNTMP>` `C:/mltmp/explore-1m-01-run/LC-2`에서 LC0–LC4 전체를 실행하며, 이미 있으면 STOP한다. `C:/mltmp/explore-1m-01-run/LC-1`은 보존하고 재사용하지 않는다.

5.3 AUX-G는 IA 안의 보조 계산이며 LC 예산에 영향을 주지 않는다(3.3).

---

## 6. E5 — 커밋, 범위, gate (Work Order 1, 7.4, 8.1–8.6, 9)

6.1 ERRATA_FREEZE gate: 이 ERRATA를 고정하기 위해 사용자가 이번 변경 절차로 명시 승인하는 새 gate다. 원래 Work Order에는 없던 gate이며, 근거는 사용자의 명시 승인과 CLAUDE.md의 ACCEPTED ERRATA 커밋 규정이다.

6.2 순서: 이 검토본 → 외부 검토 → 사용자 수락·발행(0.3 규칙, 발행본 SHA-256·바이트 수 확정) → 사용자가 발행본을 `<WT>/docs/tasks/EXPLORE-1M-01/ERRATA-001.md`에 직접 배치 → ERRATA_FREEZE 승인 → Ce 커밋 → 보고 후 멈춤. Work Order 8.1의 순서에서 이 구간은 IMPLEMENTATION 1회차와 2회차 사이에 들어간다.

6.3 좁은 예외(일반 보호 규칙은 바뀌지 않는다):
- `docs/tasks/EXPLORE-1M-01/ERRATA-001.md`는 ALLOWED_FILES에 넣지 않으며 `docs/tasks/EXPLORE-1M-01/**` 보호를 해제하지 않는다.
- 사용자만 그 경로에 파일을 만든다. Claude는 그 파일을 쓰거나 편집하지 않는다.
- Claude는 ERRATA_FREEZE gate 안에서만 그 경로 1개를 `git -C <WT> add -- docs/tasks/EXPLORE-1M-01/ERRATA-001.md`로 stage하고 Ce 커밋 1회를 만든다. Ce 이후 그 경로는 다시 보호된다.
- guard 확인 창·차단·거절·hook 오류는 승인문으로 대신하지 않으며, 발생하면 STOP하고 우회하지 않는다.

6.4 ERRATA_FREEZE 진입 조건(하나라도 다르면 STOP):
- `<WT>` = `C:/MoneyLab-explore-1m-01`, 작업 branch는 WORKSPACE_SETUP(1)에서 정한 branch.
- HEAD = C1.
- `git -C <WT> status --porcelain=v1 --untracked-files=all`가 정확히 다음 3줄:
  - `?? docs/tasks/EXPLORE-1M-01/ERRATA-001.md`
  - `?? src/moneylab/backtest/explore_1m.py`
  - `?? tests/test_explore_1m.py`
- 배치된 ERRATA 파일의 SHA-256·바이트 수가 승인값과 같고, 1행·3행이 0.2·0.3대로(`STATUS: ACCEPTED`)이다.
- 구현 파일 2개의 SHA-256이 1.1의 값과 같다.

6.5 ERRATA_FREEZE 범위:
- 쓰기: 6.3의 stage 1회와 Ce 커밋 1회뿐. 커밋 메시지 `docs(task): add EXPLORE-1M-01 ERRATA-001`와 저장소 지정 attribution 줄.
- stage 직후 `git -C <WT> diff --cached --name-only`가 그 경로 1개만 보여야 한다.
- 구현 파일 2개는 stage·편집·이동·삭제하지 않고 해시를 대조해 보존한다. Work Order와 기존 계약 파일은 수정하지 않는다.
- 네트워크, Python 실행, push, PR은 없다.

6.6 Ce 사후 확인(모두 보고): `HEAD^` = C1; `git diff --name-status <C1> <Ce>` = `A docs/tasks/EXPLORE-1M-01/ERRATA-001.md` 1줄; 커밋된 blob id(`git rev-parse <Ce>:docs/tasks/EXPLORE-1M-01/ERRATA-001.md`) = 작업 파일의 `git hash-object` 값; 작업 파일 SHA-256 = 승인값; status가 구현 파일 2개의 untracked 2줄뿐; 구현 파일 SHA-256이 1.1과 같음.

6.7 커밋 범위(Work Order 1·7.4·8.6의 기대값을 다음으로 바꾼다):

| 범위 | 변경 파일 |
|---|---|
| C1..Ce | 1개: `docs/tasks/EXPLORE-1M-01/ERRATA-001.md` |
| Ce..Ci | 2개: `src/moneylab/backtest/explore_1m.py`, `tests/test_explore_1m.py` |
| BASE..Ci | 4개: Work Order, ERRATA-001, 위 구현·시험 2개 |

6.8 HEAD 기대값:
- ERRATA_FREEZE 진입: C1.
- IMPLEMENTATION(2회차 이후)·PRECOMMIT_AUDIT·COMMIT 진입: Ce. Work Order 8.6의 `HEAD(C1)` 표기는 이 gate들에서 `HEAD(Ce)`로 바꾼다.
- COMMIT 이후 CLEAN_COMMIT_E2E·PUSH·PR_CI·MERGE: 작업 branch HEAD = Ci. COMMIT 사후 확인은 `HEAD^` = Ce, `git diff --name-status <Ce> <Ci>`가 위 2개의 `A`다.

6.9 LC4(Work Order 7.4의 `git diff --name-only <C1>`를 다음으로 바꾼다):
- IMPLEMENTATION·PRECOMMIT_AUDIT: `git -C <WT> diff --name-only <Ce>`의 출력이 비어 있고, status가 신규 2개의 untracked 2줄뿐이다.
- CLEAN_COMMIT_E2E: `git -C <E2E_PATH> diff --name-only <Ce> <Ci>`가 Ce..Ci의 2개, `git -C <E2E_PATH> diff --name-only <BASE> <Ci>`가 BASE..Ci의 4개이고 status가 비어 있다.
- 공통: 저장소 안에 바이트코드·캐시 파일이 생기지 않았다.

6.10 커밋 예산(Work Order 8.4): C1·Ce·Ci 각 1. push 1, draft PR 생성 1, merge 1, POST_MERGE_AUDIT fetch 1은 그대로다. IA·LC 상한은 바꾸지 않는다.

6.11 승인 형식(Work Order 8.6을 다음으로 바꾼다).
- 공통 계약 식별(모든 gate): 첫 줄 `GATE_AUTHORIZATION: EXPLORE-1M-01 <GATE> WO@e294ce3f0d6873f020e4a571d8ea761263abab57`. WO@는 C1을 유지한다.
- Ce 이후 모든 gate에 둘째 줄 `ERRATA: ERRATA-001@<Ce> SHA256 <발행본 SHA-256> BYTES <발행본 바이트 수>`를 더한다. 파일을 대조하는 gate(IMPLEMENTATION·PRECOMMIT_AUDIT·COMMIT·CLEAN_COMMIT_E2E)는 진입 시 Work Order와 ERRATA 둘 다의 SHA-256·바이트 수를 대조하고, 하나라도 다르면 STOP한다.
- gate별 필드(ROUND·RUNTMP·예산 필드는 해당 gate에만 둔다):

| Gate | 필드 |
|---|---|
| ERRATA_FREEZE | WORKTREE, HEAD(C1), ERRATA_PATH, ERRATA_SHA256, ERRATA_BYTES, USER_PLACED_ERRATA YES, IMPL_FILE_SHA256(신규 2개, 1.1 값), COMMIT_MESSAGE |
| IMPLEMENTATION | ROUND(2–4), HEAD(Ce), WORKTREE, INTERPRETER, IA_REMAINING_BEFORE, LC_REMAINING_BEFORE, RUNTMP, AUX_GRID_HASH(YES/NO) |
| PRECOMMIT_AUDIT | HEAD(Ce), WORKTREE, INTERPRETER, FILES(신규 2개), LC_REMAINING_BEFORE, RUNTMP |
| COMMIT | HEAD(Ce), WORKTREE, FILE_SHA256(신규 2개, 감사 보고값), COMMIT_MESSAGE |
| CLEAN_COMMIT_E2E | CI_COMMIT(Ci), TREE, E2E_PATH, INTERPRETER, LC_REMAINING_BEFORE, RUNTMP |
| PUSH, PR_CI, MERGE, POST_MERGE_AUDIT, COMPLETE | Work Order 8.6의 필드 그대로(CI_COMMIT = Ci) |

6.12 STOP 조건 추가(Work Order 9): ERRATA SHA-256·바이트 수 불일치, 0.2·0.3 형식 위반, AUX-G 실패, 2.5의 도구 실행 실패, 6.4 진입 조건 불일치, 구현 파일 해시가 ERRATA_FREEZE 전후로 달라짐.

---

## 7. Work Order 조항별 변경 목록

| WO 조항 | 변경 | ERRATA 조항 |
|---|---|---|
| 0.5 | 유지 기록 추가 | 1.2 |
| 1 (ALLOWED·PROTECTED) | 목록 변경 없음. ERRATA 경로의 사용자 배치·지정 stage·Ce 커밋에 대한 좁은 예외 | 6.3 |
| 3.7 | `EXPECTED_GRID_SHA256` 리터럴, 정규 객체 = 부록 A, `_grid_dict` 읽기 규칙 | 3.1–3.2 |
| 6 (시험 표) | T-G 보강, T-INT 추가 | 3.4, 4 |
| 7.1 | `<PY>` 변경 | 2.1 |
| 7.2·7.3 | 변경 없음(유지 명시), 산출물 위치 한정 명확화 | 2.2–2.3 |
| 7.4 LC0 | 도구 버전 명령 3개 추가 | 2.5 |
| 7.4 LC4 | 기준 커밋 C1 → Ce, CLEAN_COMMIT_E2E 범위 정의 | 6.9 |
| 7.5 | 도구 실행 실패 = 실패, 버전 차이는 보고만 | 2.6 |
| 8.1 | IMPLEMENTATION 1회차와 2회차 사이에 ERRATA_FREEZE 삽입 | 6.1–6.2 |
| 8.2 | ERRATA_FREEZE 행 추가(네트워크 없음, 쓰기: 지정 stage 1회·Ce 커밋); AUX-G는 쓰기 없음 | 6.5, 3.3 |
| 8.3 | ERRATA_FREEZE 절차 추가 | 6.4–6.6 |
| 8.4 | 커밋 C1·Ce·Ci 각 1, AUX-G 1회, IA·LC 상한 불변 | 6.10, 3.3, 5 |
| 8.5 | AUX-G 실패 처리 추가 | 3.3 |
| 8.6 | 승인 형식 재정의(ERRATA 줄, gate별 필드, HEAD(Ce)) | 6.8, 6.11 |
| 9 | STOP 조건 추가 | 6.12 |
| 10.1 | 보존 대상에 `C:/mltmp/explore-1m-01-run/LC-1`, `<PY>`의 venv와 그 worktree(읽기 전용) 추가 | 2.4, 5.2 |
| 11.1 P-7 | 새 `<PY>`로 LC0마다 재확인 | 2.6 |
| 2, 3.1–3.6, 4, 5 | 변경 없음 | — |

---

## 8. 검토 시 확인할 미결 사항

8.1 T-INT 구성 가능성(미확인): `LOCKED_SPEC.min_eval_days = 1825`와 품질 기준을 채우려면 수년 치 일봉과 수만 개의 시간봉이 메모리에 필요할 수 있다. 메모리·실행 시간은 확인하지 않았다. 불가능하면 4.6에 따라 STOP한다.

8.2 `<PY>`는 다른 작업(futval-v8-01-precheck)의 venv다. 그 작업이 venv를 바꾸면 결과가 달라질 수 있으므로 LC0마다 도구 버전을 기록한다(2.5).

8.3 이 ERRATA의 형식(1행 제목, 3행 상태 줄)이 `docs/tasks/README.md`의 ERRATA 형식 규정과 맞는지는 이 검토본 작성 때 확인하지 않았다. 검토자가 확인한다.

8.4 부록 A의 `impact_bps` 값 `"1"`은 Work Order 3.2(`impact_bps_for_capital(Decimal(1000000))`의 첫 값, `impact_model = "ASSUMED_CAPITAL_SCALED_1BP"`)에서 도출했다. 함수 반환값 1은 1회차 LC1의 T-G 시험이 확인한 값(CLAUDE_REPORTED)이며, 시험은 계속 함수 반환값을 직접 대조한다.

---

## 부록 A. GRID 정규 객체

출처: Work Order 3.1(규칙·시나리오·대체 규칙·K0), 3.2(ι·`impact_model`), 3.3(주문 규칙 값·상태·min_order 출처), 3.4(셀), 3.5(overlay), 3.6(`comparable_to_A0`). overlay 이름 `C0_M0`, `C0_M10000`과 `schema` 값은 이 ERRATA가 정한다. AUX-G 입력은 아래 json 코드 블록의 여는 줄과 닫는 줄 사이 텍스트다.

```json
{
  "schema": "moneylab.explore_1m.grid/1",
  "rule": "M20",
  "scenario": "E0",
  "fill_substitution": "prereg_6_3",
  "initial_cash": "1000000",
  "impact_model": "ASSUMED_CAPITAL_SCALED_1BP",
  "order_rules": {
    "min_order_krw": {
      "value": "5000",
      "status": "DOC_PUBLIC",
      "source": "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
    },
    "qty_step": {
      "status": "UNCONFIRMED"
    },
    "price_tick": {
      "value": "1000",
      "status": "DOC_PUBLIC"
    }
  },
  "cells": [
    {
      "name": "A0",
      "engine": "portfolio.simulate",
      "fee_bps": "25",
      "fee_basis": "inclusive",
      "slippage_bps": "5",
      "impact_bps": "1",
      "qty_step": null,
      "comparable_to_A0": false
    },
    {
      "name": "B0",
      "engine": "constrained_run._run",
      "fee_bps": "25",
      "fee_basis": "inclusive",
      "slippage_bps": "5",
      "impact_bps": "1",
      "qty_step": "0.00000001",
      "comparable_to_A0": true
    },
    {
      "name": "B1",
      "engine": "constrained_run._run",
      "fee_bps": "5",
      "fee_basis": "inclusive",
      "slippage_bps": "5",
      "impact_bps": "1",
      "qty_step": "0.00000001",
      "comparable_to_A0": false
    },
    {
      "name": "B2",
      "engine": "constrained_run._run",
      "fee_bps": "25",
      "fee_basis": "on_top",
      "slippage_bps": "5",
      "impact_bps": "1",
      "qty_step": "0.00000001",
      "comparable_to_A0": false
    },
    {
      "name": "B3",
      "engine": "constrained_run._run",
      "fee_bps": "25",
      "fee_basis": "inclusive",
      "slippage_bps": "10",
      "impact_bps": "1",
      "qty_step": "0.00000001",
      "comparable_to_A0": false
    },
    {
      "name": "B4",
      "engine": "constrained_run._run",
      "fee_bps": "25",
      "fee_basis": "inclusive",
      "slippage_bps": "20",
      "impact_bps": "1",
      "qty_step": "0.00000001",
      "comparable_to_A0": false
    },
    {
      "name": "B5",
      "engine": "constrained_run._run",
      "fee_bps": "25",
      "fee_basis": "inclusive",
      "slippage_bps": "5",
      "impact_bps": "1",
      "qty_step": "0.0001",
      "comparable_to_A0": false
    }
  ],
  "overlays": [
    {"name": "C0", "cell": "B0", "opex_krw_per_month": "5000"},
    {"name": "C1", "cell": "B1", "opex_krw_per_month": "5000"},
    {"name": "C2", "cell": "B2", "opex_krw_per_month": "5000"},
    {"name": "C3", "cell": "B3", "opex_krw_per_month": "5000"},
    {"name": "C4", "cell": "B4", "opex_krw_per_month": "5000"},
    {"name": "C5", "cell": "B5", "opex_krw_per_month": "5000"},
    {"name": "C0_M0", "cell": "B0", "opex_krw_per_month": "0"},
    {"name": "C0_M10000", "cell": "B0", "opex_krw_per_month": "10000"}
  ]
}
```

---

## 부록 B. 1회차 구현과의 차이 (정보, 계약 아님)

1회차 `explore_1m.py`(1.1의 해시)를 이 ERRATA와 Work Order에 대조한 결과이며, IMPLEMENTATION 2회차에서 맞춘다.
- `EXPECTED_GRID_SHA256`을 `_GRID_LITERAL`에서 import 시점에 계산한다(3.1 위반 대상).
- `_grid_dict`의 키 구조가 부록 A와 다르다: `buy_fee_bps`·`sell_fee_bps`·`fee_status`·`label`·`first_day`·`last_day`를 포함하고, 셀마다 규칙 dict를 넣는다.
- `qty_step`·`price_tick`에 Work Order에 없는 출처 문자열을 붙였다(`price_tick`은 min_order 출처 URL, `qty_step`은 자체 문구).
- 셀·결과의 키 이름이 `comparable_to_a0`이다. Work Order 3.6·T-X와 부록 A는 `comparable_to_A0`이다.
- T-INT가 없다.
