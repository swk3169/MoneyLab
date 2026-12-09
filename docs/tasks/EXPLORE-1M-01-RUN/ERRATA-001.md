# EXPLORE-1M-01-RUN ERRATA-001

STATUS: ACCEPTED

## 0. 식별

| 이름 | 값 |
|---|---|
| TASK_ID | EXPLORE-1M-01-RUN |
| 대상 계약 | `docs/tasks/EXPLORE-1M-01-RUN/WORK_ORDER.md` @ C1 `712abd0286547e8dda60f5386d1ac6da24a7d784` |
| WO_SHA256 | `67927758d39b8d965881f7271aaced75d5da413626853ee8e2c637eb01943132` |
| WO_BYTES | 76015 |
| EXEC_COMMIT | `d78d1f872ec702761ff59a2e8b422851c5af0d19` (변경 없음) |
| EXEC_TREE | `7e4f2d655d1e286798be4b23349424301595c959` (변경 없음) |
| EXPLORE_1M_SHA256 | `99451692af2f83ed94b2c79e50a055d55af41e605ba153059d3d277776c934b7` (변경 없음) |
| 원인 | G2 SCRIPT_AUDIT 결함 D2: `data` 생성 뒤 `data/processed` 생성이 실패하면 §9.8의 `OUT_PARENTS_CREATED` 값 목록으로 실제 생성 상태를 표현할 수 없다 |

- 이 ERRATA는 E1–E9만 바꾼다. 그 밖의 계약 문구는 그대로다.
- 계약과 충돌하면 이 ERRATA가 앞선다. 다만 상위 규칙(안전·시스템·도구 제약, 저장소 절대 규칙, 고정·사전등록 계약)은 바꾸지 못한다.

## E1. §9.8 `OUT_PARENTS_CREATED` 허용 값

- 형식: `NONE|DATA|PROCESSED|DATA_AND_PROCESSED`
- 출력 조건: prepare (변경 없음)
- 의미. 이번 프로세스의 `exist_ok=False` mkdir 성공만 센다.
  - `NONE`: `data`, `data/processed` 어느 것도 이번 실행에서 만들지 않았다
  - `DATA`: `EXEC_WORKTREE/data`만 만들었다
  - `PROCESSED`: 이미 있던 `EXEC_WORKTREE/data` 아래 `processed`만 만들었다
  - `DATA_AND_PROCESSED`: 둘 다 만들었다

## E2. §12.3 생성 대상 사전 검사와 생성 상태의 유지

- 사전 검사
  - `OUT_ROOT_CREATE: YES`이면 첫 mkdir 전에 아래를 모두 확인한다.
    - 없는 상위 중 `data`는 EXEC_WORKTREE의 직속 자식이고 이름이 `data`다.
    - 없는 상위 중 `processed`는 그 `data`의 직속 자식이고 이름이 `processed`다.
    - OUT_ROOT는 `processed`의 직속 자식이고 이름이 `explore_1m_01`이다.
  - 어긋나면 아무 디렉터리도 만들지 않고 A10에서 거부한다.
- 생성 상태의 갱신
  - 생성 순서는 `data`, `data/processed`, OUT_ROOT다.
  - 각 mkdir이 성공한 직후 메모리의 생성 상태(`OUT_PARENTS_CREATED`, `OUT_ROOT_CREATED`)를 갱신한다.
- 생성 상태의 유지
  - 이후 어떤 실패에서도 이미 생긴 사실을 유지한다.
  - 대상: OUT_ROOT 생성 실패, stage 생성 실패, B단계 실패, 출력 형식 검증 실패 때 내보내는 고정 실패 출력, 예상하지 못한 예외의 내부 오류 출력.
  - 모든 prepare 출력은 그 시점의 `OUT_PARENTS_CREATED`, `OUT_ROOT_CREATED` 실제 값을 낸다.
- `data`만 만들어진 뒤의 실패
  - 즉시 멈춘다. `processed`, OUT_ROOT, stage를 만들지 않는다.
  - `export_bars` 등 다른 쓰기를 하지 않는다.
  - `owned_stage`가 없으므로 `error.txt`를 쓰지 않는다.
  - 만든 `data`는 지우지 않는다(§21).

## E3. §9.7·§10.6 출력 검증

- 스크립트의 자식 출력 검증과 `watchcheck`의 `CHILD.` 줄 검증은 E1의 형식을 쓴다.
- `DATA`는 허용 값이다. 그 밖의 값은 계속 `BAD_VALUE`다.

## E4. §15.6 시험 항목 추가 (T-RUN-OWNED)

- 배치 구분
  - §4.1 합성 배치(`tmp_path/out/explore_1m_01`)를 쓰는 일반 시험에서는 상위 `out`을 미리 만들어 둔다. 이 배치에서는 상위를 만들지 않는다.
  - 상위 생성은 아래 합성 생성 배치에서만 시험한다. EXEC = `tmp_path/<case>`, OUT_ROOT = EXEC/`data/processed/explore_1m_01`.
- (d) 합성 생성 배치에서 `OUT_ROOT_CREATE: YES`로 실행한다.
  - `data` 없음 → `DATA_AND_PROCESSED`
  - `data`만 있음 → `PROCESSED`
  - 둘 다 있음 → `NONE`
- (e) `data` mkdir 성공 직후 `processed` mkdir 실패를 주입한다.
  - 출력: `FAILED_STEP=A10`, `OUT_PARENTS_CREATED=DATA`, `OUT_ROOT_CREATED=NO`, `OWNED_STAGE=NO`, `ERROR_FILE=NOT_WRITTEN`
  - 파일 상태: `data`는 남아 있다. `processed`, OUT_ROOT, stage, `error.txt`는 없다.
  - `export_bars` 등 이후 호출이 일어나지 않는다.
  - 출력은 §9.7·§9.8(E1 반영) 형식에 맞는다.
- (f) 생성 대상 상위의 이름이나 위치가 E2와 다르면 A10에서 거부하고 아무 디렉터리도 만들지 않는다.
- (g) 상위를 만든 뒤 출력 형식 실패 경로(고정 실패 출력)에서도 E2대로 실제 생성 값이 유지된다.

## E5. §14 G7 비교와 부분 산출물

- `data/`와 `data/processed/` 직속 항목을 G4 기준과 비교할 때 허용하는 추가 항목은 G5가 `OUT_PARENTS_CREATED`(E1)와 `OUT_ROOT_CREATED`로 보고한 디렉터리뿐이다. `DATA`이면 `data` 하나뿐이다.
- 이 규칙은 실패한 실행이 남긴 디렉터리를 보존하고 설명하기 위한 것이다.
- `DATA`를 포함한 어떤 `OUT_PARENTS_CREATED` 값도 실패한 PREPARE를 성공으로 바꾸지 않는다. 다음 gate 진행도 허용하지 않는다. 실패 분류, PREPARE 실행 소비, 재시도 조건은 §10.5·§12.6을 그대로 따른다.

## E6. ERRATA 고정 (G0e ERRATA_FREEZE)

- 순서
  - 외부 검토, 수락, 발행 → 사용자가 직접 최초 배치 → Claude가 Ce 커밋 1회.
- 승인
  - `GATE_AUTHORIZATION: EXPLORE-1M-01-RUN G0e ERRATA_FREEZE WO@712abd0286547e8dda60f5386d1ac6da24a7d784`
  - 필드: `WO_SHA256`, `WO_BYTES`, `ERRATA_SHA256`, `ERRATA_BYTES`, `USER_PLACED_ERRATA: YES`
- 좁은 예외
  - 대상 경로는 CONTRACT_WORKTREE의 `docs/tasks/EXPLORE-1M-01-RUN/ERRATA-001.md` 하나다.
  - 허용 동작은 세 가지뿐이다.
    - 사용자의 최초 배치. Claude는 이 파일을 쓰지 않는다.
    - Claude의 그 경로 하나에 대한 stage.
    - Ce 커밋 1회.
  - 이 예외는 ALLOWED_FILES 항목이 아니다. ALLOWED_FILES는 여전히 ∅이다.
  - 일반 보호 규칙(§5.3 `docs/tasks/EXPLORE-1M-01-RUN/**`)은 그대로다. Ce 이후 이 파일은 PROTECTED다.
- 예산
  - Ce 커밋 1회를 예산에 추가한다. 재시도는 없다.
  - IA·LC 상한은 바꾸지 않는다(E8).
- Stage 전 확인
  - CONTRACT_WORKTREE의 HEAD = C1, branch = `codex/explore-1m-01-run`
  - index가 비어 있다(staged 변경 없음).
  - status가 그 untracked 파일 1개뿐이다.
  - 배치된 파일의 SHA-256·바이트 수가 승인값과 같다.
  - LF만 있고, CR이 없고, BOM이 없고, 끝 개행이 있다.
  - 3행이 `STATUS: ACCEPTED`이다(E9).
  - WORK_ORDER.md blob과 작업 파일 바이트가 C1과 같다.
- Stage
  - `git add -- docs/tasks/EXPLORE-1M-01-RUN/ERRATA-001.md` 1회
- Stage 후 확인
  - staged 집합이 그 파일 하나뿐이다.
  - `git diff --cached --check`
  - 작업 파일 원본 바이트의 blob(`hash-object --no-filters`)과 staged blob이 같다.
- 커밋
  - 메시지 제목: `docs(task): add EXPLORE-1M-01-RUN ERRATA-001`
  - 본문: 저장소 규정 attribution을 적용한다.
  - push하지 않는다.
- Ce 사후 확인
  - Ce의 parent가 C1 하나뿐이다.
  - `C1..Ce` 변경이 `A docs/tasks/EXPLORE-1M-01-RUN/ERRATA-001.md` 하나뿐이다.
  - CONTRACT_WORKTREE가 clean이다.
  - WORK_ORDER.md blob이 C1과 같다.
  - Ce에 커밋된 ERRATA 바이트가 발행본(`ERRATA_SHA256`, `ERRATA_BYTES`)과 같다.
- 실행 worktree 대조 (G0e 전후)
  - EXEC_WORKTREE의 HEAD = EXEC_COMMIT, tree = EXEC_TREE
  - `status --porcelain=v1 --ignored --untracked-files=all`이 G0e 전과 같다.
  - `src/moneylab/backtest/explore_1m.py`의 SHA-256 = EXPLORE_1M_SHA256
- 이동 범위
  - 이동하는 것은 CONTRACT_WORKTREE뿐이다(C1 → Ce).
  - EXEC_WORKTREE의 HEAD·tree·상태, EXEC_COMMIT, EXEC_TREE는 바꾸지 않는다.
- STOP
  - guard 차단, 권한 거절, 승인 창 거절, hook 오류, 도구 실패, 위 확인의 불일치가 생기면 우회하지 않고 즉시 STOP한다.
  - 같은 gate 안에서 다른 방식으로 재시도하지 않는다.

## E7. Ce 이후 승인 식별 형식

- 최초 ERRATA_FREEZE(G0e) 승인은 아직 Ce가 없으므로 `WO@<C1>`만 쓴다(E6).
- Ce 이후의 모든 gate 승인
  - `GATE_AUTHORIZATION: EXPLORE-1M-01-RUN <GATE> WO@<C1> ERRATA-001@<Ce>`
  - 함께 적을 값: `WO_SHA256`, `WO_BYTES`, `ERRATA_SHA256`, `ERRATA_BYTES`
- 각 gate 진입 시 확인
  - CONTRACT_WORKTREE의 HEAD = Ce, `Ce^` = C1
  - `git diff --name-status C1 Ce`가 `A docs/tasks/EXPLORE-1M-01-RUN/ERRATA-001.md` 한 줄뿐이다.
  - WORK_ORDER.md의 SHA-256·바이트 수가 `WO_SHA256`·`WO_BYTES`와 같다.
  - ERRATA-001.md의 SHA-256·바이트 수가 `ERRATA_SHA256`·`ERRATA_BYTES`와 같다.
- `ERRATA-001@<Ce>`가 없는 승인문은 Ce 이후 어느 gate에도 유효하지 않다.

## E8. 예산

- 상한은 바꾸지 않는다.
  - IA: 상한 3, 소비 2, 남은 1
  - LC: 상한 4(G1과 G3 합계), 소비 2, 남은 2
- 다음 G1(D1·D2·F3 수정)과 G3(SCRIPT_FREEZE)에 LC가 각 1회 필요하다.
- 다음 G1의 LC가 실패하면 IA가 소진되고 LC는 1회 남는다. 그 경우 추가 수정과 그 검사, G3 검사를 모두 수행할 예산이 부족하다.
- G0e는 IA·LC를 쓰지 않는다. G0e의 Ce 커밋 1회는 E6의 별도 예산이다.
- 상한 확대나 소비 복구는 이 ERRATA에 포함하지 않는다.

## E9. 발행 규칙

- 1행은 제목 `# EXPLORE-1M-01-RUN ERRATA-001`이다. 2행은 빈 줄이다. 3행은 상태 줄이다.
- 상태 줄은 `STATUS: `로 시작하는 문서 안의 유일한 줄이다.
- 검토본의 3행은 `STATUS: PROPOSED`이다.
- 발행본은 3행만 `STATUS: ACCEPTED`로 바꾼다. 다른 본문 바이트는 바꾸지 않는다.
- `PROPOSED`와 `ACCEPTED`는 둘 다 8 B이므로 발행본의 바이트 수는 검토본과 같다. 발행 확인은 바이트 수가 같고, 3행 외 모든 바이트가 같고, 3행이 `STATUS: ACCEPTED`인지로 한다.
- 검토 표지나 검토 참고 사항은 이 파일에 넣지 않는다. 채팅 보고로 분리한다.
