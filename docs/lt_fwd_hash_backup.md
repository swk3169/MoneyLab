# LT-FWD-01 해시 전용 외부 백업 (운영 문서)

상태: 도구와 오프라인 테스트만 있다. 저장소, 배포 키, 예약 작업은 아직 없다(사용자 단계, 아래 §5).
설계: `C:/mltmp/lt-fwd-hash-backup/design.md` 3판 수정본(sha256 `688bca4a…`, Codex 리뷰 5의 MAJOR 5개는 이 구현에서 처리, §6).
사용자 결정(2026-12-27): 비공개 저장소 `moneylab-lt-fwd-evidence`, SSH 배포 키, 제3자 시각 증명은 나중, 10:40·20:00 KST, git 네트워크 명령은 사용자 `.cmd`에서, 불일치는 알림만, 시범 폴더 포함.

## 1. 목적과 범위

- 해시 사본 폴더 `C:\MoneyLab-mirror`는 원본과 같은 C: 디스크에 있다(준비 완료 기록의 D22 편차). 이 백업은 커밋된 해시 증거를 디스크 밖에 둔다.
- 보내는 것: 기록기가 인정하는 커밋 표식(`hashes/<날짜>/published_*.json`), 그 표식이 가리키는 해시 파일, 공개 의도(`<사본>/<폴더>/intents/intent_*.json`). 폴더는 `lt_fwd_01-trial`, `lt_fwd_01` 둘.
- 보내지 않는 것: 해시 파일이 나열하는 파일(기록, 끝 상태, 품질 검사, 보고, 원자료, `start.json`). 그 경로와 SHA-256만 해시 파일 안의 문자열로 간다.
- 기록기 코드, 실행 폴더(44a765e), 기존 예약 작업과 무관하다. 백업이 실패해도 기록, G1, 판정에 영향이 없다. 판정 입력이 아니다.

## 2. 도구

`src/moneylab/evidence/lt_fwd_hash_backup.py`(표준 라이브러리만, 기록기 import 없음, 네트워크 없음, 로컬 git 하위 명령만).

```
python -m moneylab.evidence.lt_fwd_hash_backup init-root --clone <clone>
python -m moneylab.evidence.lt_fwd_hash_backup prepare --data-dir <data> --mirror <mirror> --clone <clone> --remote <ls-remote 출력 파일> --out <계획 파일>
python -m moneylab.evidence.lt_fwd_hash_backup confirm --clone <clone> --remote <push 뒤 ls-remote 출력 파일> --sha <계획한 commit>
```

- 앞에 `--expect-module-root <도구 checkout>\src`를 붙이면 다른 위치의 모듈이 실행될 때 멈춘다.
- 계획 파일: `push <sha>`(보낼 것 있음), `none`(원격이 이미 최신), `stop`(멈춤).
- 종료 코드: 0 완료, 3 완료했으나 일부 파일을 뺐음(로그에 이유), 2 멈춤(push 없음, 상태 파일 그대로), 4 다른 실행이 잠금을 가짐.
- 상태 파일(clone의 `.git\` 아래, 추적 안 함): `lt_fwd_backup_verified`(원격에서 확인한 마지막 commit), `lt_fwd_backup_pending`(push하려는 commit).

### 2.1 prepare가 하는 일

1. 잠금(`.git\lt_fwd_backup.lock`, 1시간보다 오래되면 지우고 알림).
2. clone 검사: `.git`이 일반 폴더, branch `main`, replacement ref·grafts·shallow·alternates·활성 hook 없음. 모든 git 호출은 `GIT_*` 환경 변수를 지우고 `GIT_NO_REPLACE_OBJECTS=1`과 `--no-replace-objects`, 고정 신원(`MoneyLab evidence <evidence@localhost.invalid>`)으로 한다.
3. 원격 연속성: 원격 tip R이 확인 commit V와 같거나, push가 닿았으나 확인 못 한 pending commit P와 같을 때만 진행(R = P면 V ← P로 복구). 원격이 사라졌거나 뒤로 갔거나 모르는 commit이면 멈춘다.
4. clone 정리 상태: 증거 경로의 미추적 파일이나 추가만 staged된 파일만 허용(앞 실행이 복사 뒤나 `git add` 뒤 멈춘 경우). 그 밖의 변경은 멈춤.
5. 선택과 내용 검사(필드별 JSON 타입과 고정값, 중복 키·NaN 거부). 문제 있는 파일만 빼고 알린다(종료 코드 3).
6. HEAD tree에 없는 파일만 복사: `.git\lt_fwd_backup_tmp\`에 다 쓴 뒤 hard link로 제자리에 나타나게 한다(반쯤 쓴 파일이 증거 경로에 생기지 않는다). 이미 있으면 바이트가 같아야 한다.
7. 새 파일이 있을 때만 `git add`와 `commit`. 새 파일이 없으면 commit하지 않는다.
8. 보낼 commit C를 한 번 고정하고 검증: V가 C의 조상, V..C의 모든 commit이 부모 하나(첫 실행만 루트 하나), 고정 신원, 고정 메시지, 추가(A)만, mode `100644`만, 증거 경로만. C의 tree 전체가 일반 파일이고 내용 검사를 통과하며 원본과 바이트가 같다.
9. R = C면 `none`, 아니면 P ← C를 쓰고 `push C`.

## 3. 사용자 `.cmd` (본문 예시, 에이전트는 이 파일을 만들지 않는다)

`C:\MoneyLab-state\lt_fwd_01\lt_fwd_hash_backup.cmd`. `<계정>`은 GitHub 계정 이름.

```bat
@echo off
setlocal
set TOOL=C:\MoneyLab-hash-backup-tool
set CLONE=C:\MoneyLab-evidence
set URL=git@github-evidence:<계정>/moneylab-lt-fwd-evidence.git
set WORK=C:\MoneyLab-state\lt_fwd_01\hash_backup
set LOG=C:\MoneyLab-state\lt_fwd_01\logs\hash_backup.log
set PY=C:\MoneyLab\.venv\Scripts\python.exe
set PYTHONPATH=%TOOL%\src
set GIT_NO_REPLACE_OBJECTS=1
set GIT_TERMINAL_PROMPT=0
if not exist "%WORK%" mkdir "%WORK%"
cd /d "%WORK%"
echo ==== %DATE% %TIME% >> "%LOG%"
git -C "%CLONE%" ls-remote "%URL%" refs/heads/main > "%WORK%\remote.txt" 2>nul
if errorlevel 1 ( echo ls-remote exit %ERRORLEVEL% >> "%LOG%" & exit /b 2 )
"%PY%" -B -s -P -m moneylab.evidence.lt_fwd_hash_backup --expect-module-root "%TOOL%\src" prepare --data-dir C:\MoneyLab\data --mirror C:\MoneyLab-mirror --clone "%CLONE%" --remote "%WORK%\remote.txt" --out "%WORK%\plan.txt" >> "%LOG%" 2>&1
set RC=%ERRORLEVEL%
if "%RC%"=="2" exit /b 2
if "%RC%"=="4" exit /b 0
set ACT=
set SHA=
for /f "usebackq tokens=1,2" %%a in ("%WORK%\plan.txt") do ( set ACT=%%a& set SHA=%%b )
if not "%ACT%"=="push" exit /b %RC%
git -C "%CLONE%" -c core.hooksPath=NUL push "%URL%" %SHA%:refs/heads/main >nul 2>&1
echo push exit %ERRORLEVEL% >> "%LOG%"
git -C "%CLONE%" ls-remote "%URL%" refs/heads/main > "%WORK%\remote.txt" 2>nul
if errorlevel 1 ( echo ls-remote exit %ERRORLEVEL% >> "%LOG%" & exit /b 2 )
"%PY%" -B -s -P -m moneylab.evidence.lt_fwd_hash_backup --expect-module-root "%TOOL%\src" confirm --clone "%CLONE%" --remote "%WORK%\remote.txt" --sha %SHA% >> "%LOG%" 2>&1
if errorlevel 1 exit /b 2
exit /b %RC%
```

- git 네트워크 출력은 로그에 남기지 않는다(`>nul`, 종료 코드만). URL에는 토큰이 없다(SSH 별칭).
- push에는 force 옵션이 없다. `-P`는 현재 폴더를 import 경로에 넣지 않는다. `--expect-module-root`가 다른 위치의 모듈이면 멈춘다.

## 4. 한계

- 원격 조회와 push 사이(수 초)에 쓰기 권한이 있는 누군가가 원격 branch를 지우거나 되돌리면 force 없는 push도 성공할 수 있다. 서버 쪽 branch 보호(force push·삭제 금지)로 막고, 쓸 수 없으면 한계로 남는다.
- R = V는 push가 닿지 않은 경우와 닿은 뒤 서버에서 되돌린 경우를 구분하지 못한다.
- commit 시각은 PC가 적는다. `ls-remote`는 받은 시각을 알려 주지 않는다. "그날 있었다"는 주장은 GitHub 쪽 수신 시각을 따로 조회·보존할 수 있을 때만 한다.
- 저장소 소유자의 저장소 삭제는 막지 못한다. 원본 데이터 복구, G1 증명은 하지 않는다. 도입 전 날짜의 당일 증거는 소급되지 않는다.
- 경로 문자열 안에 값을 적어 넣는 원본 조작까지는 막지 못한다(정상 기록기 출력에는 성과 값이 없다).
- 경로 검사와 열기 사이에 같은 PC에서 상위 폴더를 바꿔치기하는 동시 조작은 위협 범위 밖이다(최종 파일은 열린 핸들과 `lstat`이 같은 파일인지 확인한다).

## 5. 사용자만 할 일 (순서대로, 각 단계 별도 승인)

1. GitHub에서 비공개 저장소 `moneylab-lt-fwd-evidence`를 빈 상태로 만든다(README·.gitignore·라이선스 자동 생성 끔).
2. 예약 작업을 돌릴 같은 Windows 계정으로 전용 키를 만든다: `ssh-keygen -t ed25519 -N "" -f %USERPROFILE%\.ssh\moneylab_evidence_ed25519`. 개인 키는 그 계정 프로필에만 두고 대화·저장소·로그에 넣지 않는다.
3. 저장소 Settings → Deploy keys에 공개 키(`.pub`)를 "Allow write access"로 등록한다.
4. `%USERPROFILE%\.ssh\config`:
   ```
   Host github-evidence
     HostName github.com
     User git
     IdentityFile ~/.ssh/moneylab_evidence_ed25519
     IdentitiesOnly yes
     BatchMode yes
     StrictHostKeyChecking yes
     ConnectTimeout 30
   ```
   처음 한 번은 `ssh -o StrictHostKeyChecking=ask -T github-evidence`로 접속해 호스트 키 지문을 GitHub 문서의 값과 대조한 뒤 받아들인다.
5. 쓸 수 있으면 `main`에 force push·삭제 금지 규칙을 건다(요금제에 따라 다름, 미검증).
6. 이 PR이 merge된 뒤: `git -C C:\MoneyLab worktree add --detach C:\MoneyLab-hash-backup-tool <merge commit>`.
7. `git clone git@github-evidence:<계정>/moneylab-lt-fwd-evidence.git C:\MoneyLab-evidence`, `git -C C:\MoneyLab-evidence symbolic-ref HEAD refs/heads/main`, `git -C C:\MoneyLab-evidence config core.autocrlf false`, 그다음 `set PYTHONPATH=C:\MoneyLab-hash-backup-tool\src` 상태에서 `C:\MoneyLab\.venv\Scripts\python.exe -B -s -P -m moneylab.evidence.lt_fwd_hash_backup init-root --clone C:\MoneyLab-evidence`(신원은 도구가 고정값으로 넣는다).
8. §3의 `.cmd`를 `C:\MoneyLab-state\lt_fwd_01\`에 만든다.
9. `.cmd`를 한 번 손으로 실행해 로그(`selected … plan: push …`, `push exit 0`, `confirmed …`)와 GitHub의 파일 목록을 확인한다.
10. 예약 작업 하나에 트리거 두 개(매일 10:40, 20:00 KST)로 등록한다: 2번과 같은 계정, "사용자의 로그온 여부에 관계없이 실행", "이미 실행 중이면 새 인스턴스를 시작하지 않음", 실행 시간 제한 1시간. 등록 뒤 즉시 한 번 실행해 결과 코드와 로그를 확인한다. 전원·깨우기 설정은 바꾸지 않는다.
11. 최종 재수집·재검사·최종 보고와 마지막 백업 확인이 끝나면 GitHub에서 배포 키를 지우고 PC의 키 파일을 지운다(그때 따로 확인).

## 6. Codex 설계 리뷰 5의 MAJOR 처리

| 리뷰 5 MAJOR | 구현 | 테스트 |
|---|---|---|
| M1 시각 필드의 소속 | 표식 `published_utc`, 해시 파일 `created_utc`, 의도 `intent_utc`를 각 검사 함수에 따로 둔다 | `test_marker_time_field_belongs_to_the_marker` |
| M2 새 파일 없는 실행 | HEAD tree에 없는 선택 파일이 있을 때만 add·commit | `test_run_with_nothing_new_makes_no_commit_and_no_push` |
| M3 `git add` 뒤 중단 | 증거 경로의 추가만 staged된 상태는 이어서 처리, 그 밖의 index 변경은 멈춤 | `test_add_before_commit_is_resumed`, `test_other_change_in_the_clone_stops` |
| M4 복사 중 중단 | `.git` 안 임시 파일에 다 쓴 뒤 hard link로 공개, 남은 임시 파일은 다음 실행이 지움 | `test_temporary_copy_is_cleaned_and_never_at_the_final_path`, `test_copy_before_add_is_resumed` |
| M5 replacement ref | `refs/replace/`·grafts 거부, 모든 git 호출에 `GIT_NO_REPLACE_OBJECTS=1`·`--no-replace-objects` | `test_replacement_ref_stops`, `test_git_runs_only_local_subcommands_without_replace_objects` |

리뷰 5 MINOR: 잠금(1시간, 예약 작업 실행 제한 1시간), `ls-remote` 출력 파싱, 후보 SHA를 commit 직후 고정하고 그 tree로 검사, R = V의 한계(§4), 대상 폴더와 clone 경로의 reparse point 거부, 동시 경로 조작은 범위 밖(§4), SSH `BatchMode`·`StrictHostKeyChecking`(§5-4), `-P`와 `--expect-module-root`(§3), commit 신원·메시지 검사(환경 변수 제거와 고정 신원), 시험 항목 추가.
