# LT-FWD-01 해시 전용 외부 백업 (운영 문서)

상태: LT-FWD-01 백업은 2026-12-28에 설치되어 돈다(§5, 도구 폴더 `da58710`). LT-FWD-02 백업은 2026-12-30에
설치되었다(§8.2, 도구 폴더 `7de7002`, 첫 push `abecd5be`). 이 문서의 이전 상태 줄("저장소… 아직 없다")은 설치 전 것이다.
LT-FWD-02: 같은 도구를 `--study LT-FWD-02`로 쓴다(§8). 기본값은 LT-FWD-01이고 그 동작·출력은 바뀌지 않는다.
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
python -m moneylab.evidence.lt_fwd_hash_backup prepare --data-dir <data> --mirror <mirror> --clone <clone> --remote <ls-remote 출력 파일> --run-dir <이 실행의 새 폴더>
python -m moneylab.evidence.lt_fwd_hash_backup confirm --clone <clone> --remote <push 뒤 ls-remote 출력 파일> --sha <계획한 commit>
```

- 앞에 `--expect-module-root <도구 checkout>\src`를 붙이면 다른 위치의 모듈이 실행될 때 멈춘다.
- 계획 파일: `push <sha>`(보낼 것 있음), `none`(원격이 이미 최신), `stop`(멈춤).
- 종료 코드: 0 완료, 3 완료했으나 일부 파일을 뺐음(로그에 이유; 설계 §4.2는 2였으나 파일 하나 때문에 다른 날의 증거까지 막지 않도록 3), 2 멈춤(계획 파일은 `stop`이라 push 없음. 원격이 이미 가진 commit으로 V를 복구한 것은 남는다. 검증을 마친 후보를 P로 쓴 뒤 계획 파일 쓰기가 실패한 경우에만 새 P가 남는다(코드 리뷰 4 N10): 그 P는 검증을 마쳤고 다음 실행이 다시 계획하거나 복구한다), 4 다른 명령이 도구 잠금을 가짐.
- 상태 파일(clone의 `.git\` 아래, 추적 안 함): `lt_fwd_backup_verified`(원격에서 확인한 마지막 commit V), `lt_fwd_backup_pending`(push하려는 commit P).
- 잠금은 두 겹이고, 둘 다 운영체제가 쥐는 잠금이라 프로세스가 끝나면(강제 종료 포함) 저절로 풀린다. 넘겨받기나 오래된 잠금 정리가 없다. (git 자신의 잠금 파일은 다르다: 아래 §2.1-2a.)
  - 도구 잠금: 명령(init-root, prepare, confirm) 하나가 도는 동안 `.git\lt_fwd_backup.lock`의 열린 핸들에 바이트 범위 잠금을 건다. 다른 핸들이 쥐고 있을 때만 종료 코드 4이고, 그 밖의 잠금 실패는 멈춤(2)이다.
  - 실행 잠금: `.cmd`가 실행 내내(ls-remote → prepare → push → ls-remote → confirm) `%WORK%\run.lock`을 쓰기로 열어 둔다. 다른 `.cmd` 실행은 이 파일을 열지 못해 아무것도 하지 않고 끝난다(0). 열지 못한 이유가 `run.lock`이 폴더이거나 읽기 전용이거나 `%WORK%`에 쓸 수 없어서면 `STOP:`을 적고 2로 끝난다(코드 리뷰 4 N8).
- 손으로 prepare를 돌려 다른 실행의 prepare와 push 사이에 P가 바뀌어도 그 push는 버려지지 않는다: 원격 tip이 V와 P 사이(같은 사슬)의 commit이면 V ← 원격 tip으로 받아들인다(§2.1-3).
- 복사는 hard link를 쓰므로 clone은 NTFS 같은 로컬 파일 시스템에 둔다.

### 2.1 prepare가 하는 일

1. 도구 잠금(위).
2. clone 검사: `.git`이 일반 폴더, branch `main`, replacement ref·grafts·shallow·alternates·`info/attributes`·활성 hook 없음, clone 설정은 허용 목록(`core.repositoryformatversion`·`bare`·`filemode`·`logallrefupdates`·`symlinks`·`ignorecase`·`precomposeunicode`, `core.autocrlf=false`, `remote.origin.url`·`fetch`, `branch.main.*`)만. 모든 git 호출은 `GIT_*` 환경 변수를 지우고 시스템·전역 설정을 끄고(`GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL`을 빈 장치로), `GIT_NO_LAZY_FETCH=1`, `-c protocol.allow=never`, `GIT_NO_REPLACE_OBJECTS=1`과 `--no-replace-objects`, 고정 신원(`MoneyLab evidence <evidence@localhost.invalid>`)으로 한다.
2a. git 잠금 파일(코드 리뷰 4 M14): git이 `add`·`commit` 도중 강제 종료되면 `.git\index.lock`이나 `.git\refs\heads\main.lock` 같은 잠금 파일이 남고, git은 이것을 스스로 지우지 않아 이후 모든 실행의 `git add`가 실패한다. 도구 잠금을 쥔 동안에만, 정해진 이름(`index.lock`, `HEAD.lock`, `refs/heads/main.lock`, `packed-refs.lock`)의 일반 파일이고 30분보다 오래된 것만 지우고 로그에 적는다. 30분보다 새것은 손으로 돌린 git이 아직 쓰는 중일 수 있어 지우지 않고 멈춘다(다음 실행이 다시 본다). Windows에서는 다른 프로세스가 연 파일을 지울 수 없어, 지우기가 실패하면 멈춘다. 링크·폴더면 멈춘다. 도구의 git 호출은 `gc.auto=0`, `maintenance.auto=false`로 자동 정리(repack·pack-refs)를 하지 않아 그 잠금도 생기지 않는다.
3. 원격 연속성: 원격 tip R이 확인 commit V와 같으면 진행한다. 이때 P는 지우지 않는다(코드 리뷰 3 M13): P는 9단계에서 검증을 마친 새 후보(P의 자손)로만 바뀌고, 보낼 것이 없을 때(R = C = V)만 지운다. 그래서 중간에 멈춘 prepare가 다른 실행의 계획된 push를 버리지 않는다. R이 V와 P 사이(V ≤ R ≤ P, P의 조상)의 commit이면 V ← R로 복구하고 R = P면 P를 지운다. 원격이 사라졌거나 뒤로 갔거나 모르는 commit이면 멈춘다.
4. clone 정리 상태: 증거 경로의 미추적 파일이나 추가만 staged된 파일만 허용(앞 실행이 복사 뒤나 `git add` 뒤 멈춘 경우). 그 밖의 변경은 멈춤.
5. 선택과 내용 검사(필드별 JSON 타입과 고정값, 실제 달력 날짜·시각, 중복 키·NaN 거부). 문제 있는 파일만 빼고 알린다(종료 코드 3).
6. HEAD tree에 없는 파일만 복사: `.git\lt_fwd_backup_tmp\`에 다 쓴 뒤 hard link로 제자리에 나타나게 한다(반쯤 쓴 파일이 증거 경로에 생기지 않는다). 이미 있으면 바이트가 같아야 한다.
7. 새 파일이 있을 때만 `git add`(경로는 stdin으로)와 `commit`. 새 파일이 없으면 commit하지 않는다. 메시지는 `lt-fwd-hash-backup: <n> files`, 이번 commit에 표식이 아직 없는 공개 의도가 있으면 `, <k> intents without a marker yet`이 붙는다.
8. 보낼 commit C를 한 번 고정하고 검증: V가 C의 조상, V..C의 모든 commit이 부모 하나(첫 실행만 루트 하나), 고정 신원, 고정 메시지, 추가(A)만, mode `100644`만, 증거 경로만, V..C가 새로 더하는 모든 증거 파일이 이번 실행의 선택에 있고 바이트가 같음. C의 tree 전체가 일반 파일이고 내용 검사를 통과하며 원본과 바이트가 같다. 원본은 읽기 직전마다 드라이브 루트부터 모든 상위 폴더를 다시 검사한다(링크·junction 거부).
9. R = C면 `none`(남은 P를 지운다), 아니면 P ← C를 쓰고 `push C`.

confirm은 push 뒤 원격 tip이 `--sha`와 같고 그 commit이 V와 P 사이에 있을 때만 V ← sha로 쓴다(sha = P면 P를 지운다). 원격 tip = V = `--sha`면(손으로 돌린 prepare가 이미 그 push를 확인한 경우) 성공(0, `already confirmed`)이다(코드 리뷰 4 N11). 아니면 멈추고(2) 다음 실행이 다시 본다.

## 3. 사용자 `.cmd` (본문 예시, 에이전트는 이 파일을 만들지 않는다)

`C:\MoneyLab-state\lt_fwd_01\lt_fwd_hash_backup.cmd`. `<계정>`은 GitHub 계정 이름.

- **줄 끝은 CRLF로 저장한다.** 본문의 한국어 `rem` 줄은 UTF-8이다. cmd는 이 파일을 시스템 코드 페이지(한국어
  Windows는 949)로 읽는데, 줄 끝이 LF뿐이면 여러 바이트 글자가 줄바꿈과 섞여 줄이 잘못 나뉘고, 조각이 명령으로
  실행된다(`'s"'은(는) 내부 또는 외부 명령…` 같은 오류, 2026-12-30 LT-FWD-02 첫 실행에서 실제로 났다. 그 실행은
  ssh·파이썬 전에 멈춰 아무것도 보내거나 만들지 않았다). 지금 도는 LT-FWD-01 `.cmd`는 UTF-8 + CRLF다. 저장한 뒤
  확인: 파이썬으로 `b.count(b"\r\n") == b.count(b"\n")`(맨 끝 줄 포함), 또는 메모장 상태 표시줄의 `Windows (CRLF)`.
- 두 파이썬 줄에 `--push-url "%URL%"`를 더하면 도구가 `%URL%`이 clone의 origin과 같은지 보고, 다르면 push 전에
  멈춘다(종료 2, PR #97 리뷰 8). 이 인자는 이 변경(§8.4)이 든 도구에만 있다. 그보다 오래된 도구 폴더(지금의
  `da58710`, `7de7002`)에 주면 인자 오류로 종료 2가 되어 push하지 않는다. 도구 폴더를 옮길 때만 함께 더한다.

```bat
@echo off
setlocal EnableExtensions
rem 바깥에서 물려받은 GIT_* 변수를 모두 지운다(다른 저장소, 설정, ssh 명령)
for /f "delims==" %%v in ('set GIT_ 2^>nul') do set "%%v="
set "TOOL=C:\MoneyLab-hash-backup-tool"
set "CLONE=C:\MoneyLab-evidence"
set "URL=git@github-evidence:<계정>/moneylab-lt-fwd-evidence.git"
set "WORK=C:\MoneyLab-state\lt_fwd_01\hash_backup"
set "LOGDIR=C:\MoneyLab-state\lt_fwd_01\logs"
set "LOG=%LOGDIR%\hash_backup.log"
set "PY=C:\MoneyLab\.venv\Scripts\python.exe"
set "PYTHONPATH=%TOOL%\src"
set "GIT_CONFIG_NOSYSTEM=1"
rem 대문자 NUL은 Git for Windows가 거부한다(로컬 확인, git 2.56). /dev/null은 git이 빈 설정으로 다룬다
set "GIT_CONFIG_GLOBAL=/dev/null"
set "GIT_NO_REPLACE_OBJECTS=1"
set "GIT_NO_LAZY_FETCH=1"
set "GIT_TERMINAL_PROMPT=0"
rem 원격 조회는 저장소 밖(이 실행의 새 폴더)에서 한다. 그 위 폴더로 올라가 저장소를 찾지 않는다
set "GIT_CEILING_DIRECTORIES=%WORK%"
set "GITNET=-c core.hooksPath=NUL -c protocol.allow=never -c protocol.ssh.allow=always -c push.followTags=false"
if not exist "%WORK%\" mkdir "%WORK%" || exit /b 2
if not exist "%LOGDIR%\" mkdir "%LOGDIR%" || exit /b 2
rem 실행 잠금: run.lock을 쓰기로 연 채 :run 전체를 실행한다. 다른 실행이 열고 있으면 :run을 건너뛴다.
rem 이 cmd가 끝나면(강제 종료 포함) 운영체제가 파일을 닫아 잠금이 풀린다
set "RC=4"
call :run 9>"%WORK%\run.lock" 2>nul
if "%RC%"=="4" call :locked
exit /b %RC%

:locked
rem run.lock을 열지 못했다. 다른 실행이 쥔 경우만 건너뛰기(0)다. 폴더이거나 읽기 전용이거나 WORK에 쓸 수 없으면 멈춤(2)
set "RC=2"
if exist "%WORK%\run.lock\" ( (echo ==== %DATE% %TIME% STOP: run.lock is a folder) >> "%LOG%" & exit /b )
set "ATTR=--"
for %%f in ("%WORK%\run.lock") do if exist "%%~f" set "ATTR=%%~af"
if /i "%ATTR:~1,1%"=="r" ( (echo ==== %DATE% %TIME% STOP: run.lock is read-only) >> "%LOG%" & exit /b )
set "PROBE=%WORK%\probe_%RANDOM%%RANDOM%.tmp"
(type nul > "%PROBE%") 2>nul || ( (echo ==== %DATE% %TIME% STOP: cannot write in %WORK%) >> "%LOG%" & exit /b )
del "%PROBE%" 2>nul
(echo ==== %DATE% %TIME% another backup run is active; skipped) >> "%LOG%"
set "RC=0"
exit /b

:run
set "RC=2"
rem 실행마다 새 폴더: 다른 실행의 remote.txt·plan.txt를 읽지 않는다
set "RUN=%WORK%\run_%RANDOM%%RANDOM%%RANDOM%"
mkdir "%RUN%" || exit /b
cd /d "%RUN%" || goto end
(echo ==== %DATE% %TIME%) >> "%LOG%" || goto end
git %GITNET% ls-remote "%URL%" refs/heads/main > "%RUN%\remote.txt" 2>nul
if errorlevel 1 ( (echo ls-remote failed) >> "%LOG%" & goto end )
"%PY%" -B -s -P -m moneylab.evidence.lt_fwd_hash_backup --expect-module-root "%TOOL%\src" prepare --data-dir C:\MoneyLab\data --mirror C:\MoneyLab-mirror --clone "%CLONE%" --remote "%RUN%\remote.txt" --run-dir "%RUN%" >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
if "%RC%"=="4" ( set "RC=0" & goto end )
rem 0과 3만 계획을 쓴다. 그 밖의 종료(파이썬 시작 실패 포함)는 push하지 않는다
if not "%RC%"=="0" if not "%RC%"=="3" goto end
set "ACT=" & set "SHA="
for /f "usebackq tokens=1,2" %%a in ("%RUN%\plan.txt") do ( set "ACT=%%a" & set "SHA=%%b" )
if "%ACT%"=="none" goto end
if not "%ACT%"=="push" ( set "RC=2" & goto end )
rem SHA는 소문자 16진수만, 정확히 40자
set "BAD="
if not defined SHA set "BAD=1"
echo(%SHA%| findstr /r /x /c:"[0123456789abcdef]*" >nul || set "BAD=1"
if "%SHA:~39,1%"=="" set "BAD=1"
if not "%SHA:~40,1%"=="" set "BAD=1"
if defined BAD ( (echo bad plan) >> "%LOG%" & set "RC=2" & goto end )
rem push만 clone에서 한다(보낼 객체가 거기 있다). clone 설정은 바로 앞의 prepare가 허용 목록으로 검사했다
git %GITNET% -C "%CLONE%" push --no-follow-tags "%URL%" %SHA%:refs/heads/main >nul 2>&1
(echo push exit %ERRORLEVEL%) >> "%LOG%"
git %GITNET% ls-remote "%URL%" refs/heads/main > "%RUN%\remote2.txt" 2>nul
if errorlevel 1 ( (echo ls-remote failed) >> "%LOG%" & set "RC=2" & goto end )
"%PY%" -B -s -P -m moneylab.evidence.lt_fwd_hash_backup --expect-module-root "%TOOL%\src" confirm --clone "%CLONE%" --remote "%RUN%\remote2.txt" --sha %SHA% >> "%LOG%" 2>&1
if errorlevel 1 set "RC=2"
:end
cd /d "%WORK%"
if exist "%RUN%\" rmdir /s /q "%RUN%"
exit /b
```

- git 네트워크 출력은 로그에 남기지 않는다(`>nul`, 종료 코드만). URL에는 토큰이 없다(SSH 별칭).
- 두 `ls-remote`는 저장소 밖(이 실행의 새 폴더, `GIT_CEILING_DIRECTORIES`로 위쪽 탐색 금지)에서 돌아 clone 설정을 읽지 않는다. 물려받은 `GIT_*` 변수, 시스템·전역 설정(URL 바꿔 쓰기, ssh 명령, 태그 따라 보내기)도 쓰지 않는다.
- push만 clone에서 돌고, 그 clone 설정은 같은 실행의 prepare가 방금 허용 목록으로 검사했다. push는 계획한 SHA 하나만 보내고 태그를 따라 보내지 않는다. force 옵션이 없다.
- `-P`는 현재 폴더를 import 경로에 넣지 않는다. `--expect-module-root`가 다른 위치의 모듈이면 멈춘다.
- 계획은 이 실행의 새 폴더에서, prepare가 0이나 3으로 끝났을 때만, 행동이 `push`이고 SHA가 소문자 16진 40자일 때만 쓴다.
- push가 실패하거나 확인되지 않으면 P가 남고, 다음 실행이 원격을 보고 다시 계획하거나(R = V) 복구한다(R이 V와 P 사이).

## 4. 한계

- 원격 조회와 push 사이(수 초)에 쓰기 권한이 있는 누군가가 원격 branch를 지우거나 되돌리면 force 없는 push도 성공할 수 있다. 서버 쪽 branch 보호(force push·삭제 금지)로 막고, 쓸 수 없으면 한계로 남는다.
- R = V는 push가 닿지 않은 경우와 닿은 뒤 서버에서 되돌린 경우를 구분하지 못한다.
- commit 시각은 PC가 적는다. `ls-remote`는 받은 시각을 알려 주지 않는다. "그날 있었다"는 주장은 GitHub 쪽 수신 시각을 따로 조회·보존할 수 있을 때만 한다.
- 저장소 소유자의 저장소 삭제는 막지 못한다. 원본 데이터 복구, G1 증명은 하지 않는다. 도입 전 날짜의 당일 증거는 소급되지 않는다.
- 경로 문자열 안에 값을 적어 넣는 원본 조작까지는 막지 못한다(정상 기록기 출력에는 성과 값이 없다).
- 경로 검사와 열기 사이에 같은 PC에서 상위 폴더를 바꿔치기하는 동시 조작은 위협 범위 밖이다(최종 파일은 열린 핸들과 `lstat`이 같은 파일인지 확인한다). prepare의 clone 설정 검사와 같은 실행의 push 사이(수 초)에 같은 PC에서 clone 설정을 바꾸는 조작도 같다.
- `.cmd`는 `run.lock`을 열지 못했을 때 폴더·읽기 전용·`%WORK%`에 쓸 수 없음은 멈춤(2)으로 가려내지만, 그 파일 하나에만 걸린 접근 권한(ACL) 거부는 다른 실행이 쥔 것과 구분하지 못해 "another backup run is active; skipped"로 적는다. 이 줄이 실행마다 이어지면 다른 실행이 없는지 확인하고 `%WORK%\run.lock`의 권한을 본다.
- git 잠금 파일은 30분보다 오래되었을 때만 지운다. 손으로 돌린 git이 30분 넘게 같은 잠금을 쥐고 있으면(현실적이지 않음) 지워질 수 있으나, Windows에서는 열린 파일이 지워지지 않아 멈춘다. 강제 종료 직후 30분 안의 실행은 멈추고 그다음 실행이 정리한다.
- 실행 잠금 파일은 `.cmd`의 자식 프로세스(git, ssh)에도 이어져 열려 있을 수 있다. cmd가 죽고 ssh가 남으면 ssh가 끝날 때(`ConnectTimeout`) 풀린다.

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
   처음 한 번은 `ssh -o BatchMode=no -o StrictHostKeyChecking=ask -T github-evidence`로 접속해 호스트 키 지문을 GitHub 문서의 값과 대조한 뒤 받아들인다.
5. 쓸 수 있으면 `main`에 force push·삭제 금지 규칙을 건다(요금제에 따라 다름, 미검증).
6. 이 PR이 merge된 뒤: `git -C C:\MoneyLab worktree add --detach C:\MoneyLab-hash-backup-tool <merge commit>`.
7. `git clone git@github-evidence:<계정>/moneylab-lt-fwd-evidence.git C:\MoneyLab-evidence`, `git -C C:\MoneyLab-evidence symbolic-ref HEAD refs/heads/main`, `git -C C:\MoneyLab-evidence config core.autocrlf false`, 그다음 `set PYTHONPATH=C:\MoneyLab-hash-backup-tool\src` 상태에서 `C:\MoneyLab\.venv\Scripts\python.exe -B -s -P -m moneylab.evidence.lt_fwd_hash_backup init-root --clone C:\MoneyLab-evidence`(신원은 도구가 고정값으로 넣는다). clone에 다른 설정(`user.name` 등)을 넣지 않는다. 허용 목록 밖의 설정이 있으면 도구가 멈춘다(§2.1-2).
8. §3의 `.cmd`를 `C:\MoneyLab-state\lt_fwd_01\`에 만든다.
9. `.cmd`를 한 번 손으로 실행해 로그(`selected … plan: push …`, `push exit 0`, `confirmed …`)와 GitHub의 파일 목록을 확인한다.
10. 예약 작업 하나에 트리거 두 개(매일 10:40, 20:00 KST)로 등록한다: 2번과 같은 계정, "사용자의 로그온 여부에 관계없이 실행", "이미 실행 중이면 새 인스턴스를 시작하지 않음", 실행 시간 제한 1시간. 등록 뒤 즉시 한 번 실행해 결과 코드와 로그를 확인한다. 전원·깨우기 설정은 바꾸지 않는다.
    **실제 등록(2026-12-28):** 로그온 방식은 계획과 달리 "로그온한 경우에만 실행"(작업 XML의 `InteractiveToken`)으로 등록됐다.
    나머지(트리거 둘, 이미 실행 중이면 새 인스턴스 없음, 실행 시간 제한 1시간, 깨우기 없음)는 위와 같다. 이 방식에서는
    로그오프 중인 시각의 백업이 돌지 않고 다음 예정 시각에 새 것을 함께 올린다. "로그온 여부에 관계없이 실행"으로
    바꾸려면 사용자가 작업 설정에서 따로 바꾼다(계정 암호 입력이 필요하다).
11. 최종 재수집·재검사·최종 보고와 마지막 백업 확인이 끝나면 GitHub에서 배포 키를 지우고 PC의 키 파일을 지운다(그때 따로 확인).

## 6. Codex 설계 리뷰 5의 MAJOR 처리

| 리뷰 5 MAJOR | 구현 | 테스트 |
|---|---|---|
| M1 시각 필드의 소속 | 표식 `published_utc`, 해시 파일 `created_utc`, 의도 `intent_utc`를 각 검사 함수에 따로 둔다 | `test_marker_time_field_belongs_to_the_marker` |
| M2 새 파일 없는 실행 | HEAD tree에 없는 선택 파일이 있을 때만 add·commit | `test_run_with_nothing_new_makes_no_commit_and_no_push` |
| M3 `git add` 뒤 중단 | 증거 경로의 추가만 staged된 상태는 이어서 처리, 그 밖의 index 변경은 멈춤 | `test_add_before_commit_is_resumed`, `test_other_change_in_the_clone_stops` |
| M4 복사 중 중단 | `.git` 안 임시 파일에 다 쓴 뒤 hard link로 공개, 남은 임시 파일은 다음 실행이 지움 | `test_temporary_copy_is_cleaned_and_never_at_the_final_path`, `test_copy_before_add_is_resumed` |
| M5 replacement ref | `refs/replace/`·grafts 거부, 모든 git 호출에 `GIT_NO_REPLACE_OBJECTS=1`·`--no-replace-objects` | `test_replacement_ref_stops`, `test_git_runs_only_local_subcommands_without_replace_objects` |

리뷰 5 MINOR: 잠금(§2, 코드 리뷰 2에서 운영체제 잠금으로 바뀜), `ls-remote` 출력 파싱, 후보 SHA를 commit 직후 고정하고 그 tree로 검사, R = V의 한계(§4), 대상 폴더와 clone 경로의 reparse point 거부, 동시 경로 조작은 범위 밖(§4), SSH `BatchMode`·`StrictHostKeyChecking`(§5-4), `-P`와 `--expect-module-root`(§3), commit 신원·메시지 검사(환경 변수 제거와 고정 신원), 시험 항목 추가.

## 7. Codex 코드 리뷰 1–4의 MAJOR 처리

| 항목 | 구현 | 테스트 |
|---|---|---|
| M6 다른 날짜 폴더의 해시 파일을 junction 너머로 읽음 | 원본을 읽기 직전마다 `read_source`가 드라이브 루트부터 모든 경로 요소를 검사(선택과 검증 모두) | `test_hash_file_reached_through_a_linked_date_folder_is_left_out` |
| M7 확인 안 된 commit에 선택 밖 파일 | V..C가 새로 더한 모든 증거 경로가 이번 선택에 있고 바이트가 같아야 함 | `test_unconfirmed_commit_with_an_unselected_file_stops` |
| M8 git 설정·필터·지연 fetch | 시스템·전역 설정 끔, clone 설정 허용 목록, `info/attributes` 거부, `GIT_NO_LAZY_FETCH=1`, `protocol.allow=never`, `git config`는 읽기 한 형태만 | `test_clone_config_outside_the_allowlist_stops`, `test_attributes_outside_the_tree_stop`, `test_git_config_runs_only_as_a_read`, spy 테스트 |
| M9 파이썬 실패 뒤 옛 계획 push | 실행마다 새 폴더, 종료 0·3일 때만 계획 사용, 행동과 SHA 형식 검사 | §3 `.cmd`, 오프라인 `.cmd` 시험 |
| M10 네트워크 git의 환경·설정, 첫 `ls-remote`가 clone 설정 검사보다 먼저 | `.cmd`가 `GIT_*`를 지우고 시스템·전역 설정을 끔, `protocol` 제한, `--no-follow-tags`. 두 `ls-remote`는 저장소 밖에서(`GIT_CEILING_DIRECTORIES`), push만 prepare의 검사 뒤 clone에서 | 오프라인 `.cmd` 시험(clone에 URL 바꿔 쓰기를 넣어도 첫 조회는 영향 없고 prepare가 멈춤) |
| M11 잠금 주인이 venv 실행기로 잡힘 | PID 주인 판단을 없앰. `.cmd`가 실행 내내 `run.lock`을 열어 두는 운영체제 잠금. 손 실행이 끼어도 원격 tip이 V와 P 사이면 받아들임 | `test_prepare_between_an_older_prepare_and_its_push_is_recovered_by_confirm`, `..._by_the_next_run`, 오프라인 `.cmd` 동시 실행 시험 |
| M12 오래된 잠금을 두 실행이 함께 넘겨받음 | 넘겨받기 자체를 없앰. 도구 잠금은 열린 핸들의 바이트 범위 잠금(한 번의 시스템 호출, 프로세스가 끝나면 해제) | `test_lock_held_by_another_handle_skips_the_run`, `test_lock_of_an_ended_process_is_free`, `test_lock_is_released_after_every_command` |
| M13 (리뷰 3) R = V일 때 P를 지워, 중간에 멈춘 prepare가 다른 실행의 push를 버림 | R = V면 P를 그대로 둔다. P는 검증을 마친 새 후보로만 바뀌고, 보낼 것이 없을 때만 지운다(M11의 남은 부분도 이것으로 닫힘) | `test_prepare_stopping_after_continuity_keeps_the_pending_commit_for_confirm`, `..._for_the_next_run` |
| M14 (리뷰 4) git이 쓰기 도중 강제 종료되면 남은 `index.lock`·ref 잠금이 이후 모든 실행을 막음 | 도구 잠금을 쥔 동안, 정해진 이름의 일반 파일이고 30분보다 오래된 git 잠금만 지움. 새것은 멈춤. 자동 gc·maintenance 끔(§2.1-2a) | `test_index_lock_left_by_a_killed_git_add_is_removed`, `test_ref_and_index_locks_left_by_a_killed_git_commit_are_removed`, `test_every_known_git_lock_is_removed_once_stale`, `test_recent_git_lock_stops_and_is_kept`, `test_git_lock_is_not_removed_without_the_tool_lock`, `test_git_lock_that_is_not_a_plain_file_stops`, `test_git_runs_without_automatic_gc` |

리뷰 4 MINOR: N8 `.cmd`가 `run.lock`을 열지 못하면 폴더·읽기 전용·`%WORK%` 쓰기 불가를 멈춤(2)으로 가려냄(오프라인 `.cmd` 시험), 파일 하나의 ACL 거부는 한계(§4). N10 종료 코드 2에서 새 P가 남는 경우를 설명에 적음(§2, 모듈 설명). N11 원격 tip = V = sha면 confirm 성공(`test_confirm_after_another_run_recorded_the_push_succeeds`).

리뷰 3 MINOR: N8 도구 잠금은 "다른 핸들이 쥠"만 4, 그 밖의 실패는 2(`test_lock_failure_other_than_contention_stops`). `.cmd`의 `run.lock`은 구분하지 못해 한계로 적었다(§4). N9 `continuity` 설명을 새 규칙으로.

MINOR: N1 실제 달력 날짜·시각만(`test_impossible_times_are_refused`), N2 `git add` 경로를 stdin으로, N3 첫 접속 `BatchMode=no`, N4 종료 코드 설명(§2)과 `Stop` 설명, N5 표식 없는 의도 수를 commit 메시지에(`test_intent_without_a_marker_is_named_in_the_commit_message`), N6 잠금 전에 clone·`.git` 링크 검사, N7 로그 폴더 생성과 실패 처리.

## 8. LT-FWD-02 (`--study LT-FWD-02`)

준비 문서 `docs/lt_fwd_02_study_start_prep.md` 3.2의 도구 변경이다. 저장소·키·clone·`.cmd`·예약 작업은 사용자
단계(아래 §8.2)로 2026-12-30에 만들어졌다. 해시 백업은 사전등록 조건이 아니며 판정 입력이 아니다.

### 8.1 도구

- `--study`(맨 앞 옵션, 하위 명령 앞)가 스터디 프로필을 고른다: 스키마, 스터디 ID, 스터디 폴더(이름 → 해시 파일
  `mode`), 증거 저장소의 README. 받는 값은 `LT-FWD-01`과 `LT-FWD-02`다. 코드 안의 프로필 이름은 각각 `LT1`
  (`moneylab.lt_fwd_01.recorder/1`, `lt_fwd_01-trial`·`lt_fwd_01`, README `# moneylab-lt-fwd-evidence`)과 `LT2`
  (`moneylab.lt_fwd_02.recorder/1`, `lt_fwd_02-trial`·`lt_fwd_02`, README `# moneylab-lt-fwd2-evidence`)다. 두 기록기는 표식·해시 파일·의도를 같은 키·형식으로 쓴다(검사 규칙은 같다).
- 기본값은 LT-FWD-01이다. LT-FWD-01의 상수·정규식·README 바이트는 그대로이고, 같은 입력에서 같은 증거 트리
  (git tree id)와 같은 출력 줄을 낸다(`tests/test_lt_fwd_hash_backup_02.py`, main `bdaf29c`의 코드로 계산한 값과
  비교). 지금의 LT-FWD-01 백업은 고정한 도구 폴더 `C:\MoneyLab-hash-backup-tool`(detached `da58710`)과
  `--expect-module-root`로 돌기 때문에 main의 이 변경과 상관없이 그대로 돈다. 바꿀 것이 없다(§8.3은 나중에 도구를
  옮길 때만).
- 계획 파일(PR #97 재설계, 리뷰 4): `prepare`는 파일 경로(`--out`) 대신 실행 폴더(`--run-dir`)를 받고, 그 안에
  `plan.txt`를 스스로 새로 만든다(생성 전용). 실행 폴더는 있어야 하고, 드라이브 루트부터 경로에 링크·junction이
  없어야 하고, 어떤 git 저장소 안에도 없어야 하고(그 폴더나 위 폴더에 `.git`이 없고, 그 폴더나 위 폴더가 저장소
  폴더가 아님), 아직 `plan.txt`가 없어야 한다(실행마다 새 폴더, §3의 `.cmd`가 그렇게 만든다). 그래서 어떤 경로를
  주어도 어느 스터디의 clone 파일도 계획 때문에 열리거나 바뀌지 않는다. 마지막 계획은 같은 폴더의 새 임시
  파일(`plan.txt.<16진 16자>.tmp`, 생성 전용)에 써서 `plan.txt`로 이름을 바꾼다. 거부되면 종료 2이고 계획 파일을
  만들지 않는다(`.cmd`는 0과 3에서만 계획을 읽는다).
- `prepare`·`confirm`은 도구 잠금 파일을 만들기 전, 오래된 git 잠금을 지우기 전, 상태 파일을 바꾸기 전에 clone의
  루트 파일이 그 스터디의 것인지 읽기만으로 본다(`check_study`). 다른 스터디의 clone이면 멈춘다(종료 2, `prepare`의
  계획 `stop`). 그 clone의 파일은 `.git` 안까지 한 바이트도 바뀌지 않는다(도구 잠금 파일·git 잠금·`pending`/
  `verified` 상태·객체). `init-root`도 commit이 있는 clone이면 잠금과 정리 전에 멈춘다. 그래서 한 clone에는 한
  스터디의 증거만 들어간다.
- 정상 clone에서 LT-FWD-01의 동작·출력·종료 코드·commit 메시지는 같다(golden 시험: 처음 push, 새것 없음, 파일
  하나 제외(3), 잠금 중(4), 원격 파일 오류(2)). 달라지는 것은 아래 실패 경로뿐이고, 모두 더 일찍, 아무것도 바꾸지
  않고 멈춘다.
  - clone의 루트 파일이 고정 내용과 다르다: 전에는 잠금을 잡고 git 잠금을 정리하고 (새 증거가 있으면) 로컬 commit을
    만든 뒤 push 전 검사(`verify`)에서 멈췄다. 이제는 잠금 전에 멈춘다(종료 2는 같다).
  - clone에 main의 commit이 없다(루트 commit 전이거나 main ref를 잃음): `prepare`는 전에도 같은 문구로 멈췄지만
    잠금과 git 잠금 정리 뒤였다. 이제는 그 전에 멈춘다. `confirm`은 전에는 main 없이도 대기 commit을 확인할 수
    있었다. 이제는 멈춘다(어느 스터디의 clone인지 알 수 없다, 리뷰 2).
  - 무엇이든 든 clone에 `init-root`(commit, 작업 폴더 파일, ref, `pending`/`verified` 상태 중 하나라도 있음. main
    ref를 잃은 clone 포함, 리뷰 3): 전에는 잠금을 잡고(다른 실행이 쥐었으면 종료 4) 오래된 git 잠금을 지운 뒤(로그 한
    줄) 멈췄다. 이제는 잠금과 정리 전에 종료 2로 멈춘다. 처음 설정(빈 저장소의 새 clone)은 그대로 된다.
  - clone이 다른 git 저장소 안에 있다(위 폴더에 `.git`이 있거나 위 폴더가 저장소 폴더. 다른 스터디 clone의 작업
    폴더·`.git`·bare 저장소 안에 둔 clone 포함, 리뷰 5): 세 명령 모두 잠금과 쓰기 전에 종료 2로 멈춘다. §8.2의
    clone 위치(`C:\MoneyLab-evidence`, `C:\MoneyLab-evidence-02`)는 해당하지 않는다.
  - clone의 origin URL 끝 이름(`….git` 앞)이 그 스터디의 증거 저장소(LT-FWD-01 `moneylab-lt-fwd-evidence`,
    LT-FWD-02 `moneylab-lt-fwd2-evidence`)가 아니면 세 명령 모두 쓰기 전에 종료 2로 멈춘다(리뷰 7). 빈 clone에
    `init-root`를 `--study` 없이(또는 다른 스터디로) 실행하는 실수도 여기서 막힌다. 실제 `C:\MoneyLab-evidence`의
    origin은 `moneylab-lt-fwd-evidence`로 통과한다(읽기 전용 확인, 2026-12-30). §8.2의 URL
    (`git@github-evidence2:<owner>/moneylab-lt-fwd2-evidence.git`)은 LT-FWD-02로 통과한다.
  - `.git` 안 어디에든 링크·junction이 있거나, `objects\`·`lt_fwd_backup_tmp\` 밖의 파일에 이름이 둘 이상(hard
    link)이면 멈춘다(종료 2, git이 쓰기 전. 리뷰 6: git의 reflog 덧붙이기가 다른 clone에 닿지 않게). 실제
    `C:\MoneyLab-evidence\.git`은 이 검사를 통과한다(읽기 전용으로 확인, 2026-12-30).
  - `.git\lt_fwd_backup_tmp`의 정리는 이 도구가 만드는 꼴의 이름(`<숫자>_<영소문자·숫자>`의 일반 파일)만 지우고, 다른 것이
    하나라도 있으면 아무것도 지우지 않고 멈춘다(리뷰 6).
  - `--remote` 파일도 경로에 링크가 없고 어떤 git 저장소 안에도 없어야 하며, 아니면 열기 전에 멈춘다(리뷰 6).
    §3의 `.cmd`는 `%WORK%`(저장소 밖)에 쓰므로 해당하지 않는다.
  - 상태 파일(`.git\lt_fwd_backup_pending`·`verified`)도 새 이름의 새 임시 파일(생성 전용)에 써서 이름을 바꾼다.
    전에는 고정 이름 `…​.tmp`를 열어 덮어썼다(리뷰 5). 상태 파일의 내용은 같다.
  - LT-FWD-02 문서(표시·hash 파일·intent)의 `runs`와 `files[].path`는 LT-FWD-02 기록기가 쓰는 경로
    (`processed/lt_fwd_02-trial/`·`processed/lt_fwd_02/`·`raw/upbit/lt_fwd_02_{orderbook,candles,requests}/`)만
    받는다. 다른 경로가 있으면 그 문서를 건너뛴다(종료 3). LT-FWD-01의 경로 검사는 그대로다(리뷰 5).
  - 명령줄: `prepare --out <파일>`이 `prepare --run-dir <폴더>`로 바뀐다(위). 계획 파일의 이름(`<폴더>\plan.txt`)과
    내용은 같다. 새 도구로 옮기는 LT-FWD-01 `.cmd`는 한 줄을 바꾼다(§8.3).
- LT-FWD-02 실행은 로그에 `study LT-FWD-02` 줄을 더 쓴다(LT-FWD-01 출력은 그대로).

### 8.2 사용자 단계 (순서대로, 각 단계 별도 결정. 에이전트는 하지 않는다)

LT-FWD-02 미러 `C:\MoneyLab-mirror-02`가 있어야 study 의도를 보낸다(시범은 미러가 없어 표식·해시 파일만 간다).

1. GitHub에 빈 비공개 저장소 `moneylab-lt-fwd2-evidence`를 만든다(README·라이선스 없이).
2. 예약 작업을 돌릴 같은 Windows 계정으로 새 배포 키를 만든다(배포 키는 저장소 하나에만 붙어 LT-FWD-01 키를 다시 쓸
   수 없다): `ssh-keygen -t ed25519 -N "" -f %USERPROFILE%\.ssh\moneylab_evidence2_ed25519`. 개인 키는 그 계정
   프로필에만 두고 대화·저장소·로그에 넣지 않는다.
3. 저장소 Settings → Deploy keys에 `moneylab_evidence2_ed25519.pub`를 "Allow write access"로 등록한다.
4. `%USERPROFILE%\.ssh\config`에 추가한다(LT-FWD-01의 `github-evidence` 항목은 그대로):
   ```
   Host github-evidence2
     HostName github.com
     User git
     IdentityFile ~/.ssh/moneylab_evidence2_ed25519
     IdentitiesOnly yes
     BatchMode yes
     StrictHostKeyChecking yes
     ConnectTimeout 30
   ```
   처음 한 번은 `ssh -o BatchMode=no -o StrictHostKeyChecking=ask -T github-evidence2`로 접속해 호스트 키 지문을
   GitHub 문서의 값과 대조한다(LT-FWD-01 때 이미 받아들였으면 묻지 않는다). 쓸 수 있으면 `main`에 force push·삭제
   금지 규칙을 건다(§5-5와 같음, 요금제에 따라 다름).
5. 이 PR merge 뒤, 도구 폴더(LT-FWD-01 도구 폴더와 따로):
   `git -C C:\MoneyLab worktree add --detach C:\MoneyLab-hash-backup-tool-02 <merge commit 전체 SHA>`
6. clone과 루트 commit(LT-FWD-01 §5와 같은 순서):
   ```
   git clone git@github-evidence2:<계정>/moneylab-lt-fwd2-evidence.git C:\MoneyLab-evidence-02
   git -C C:\MoneyLab-evidence-02 symbolic-ref HEAD refs/heads/main
   git -C C:\MoneyLab-evidence-02 config core.autocrlf false
   set PYTHONPATH=C:\MoneyLab-hash-backup-tool-02\src
   C:\MoneyLab\.venv\Scripts\python.exe -B -s -P -m moneylab.evidence.lt_fwd_hash_backup --study LT-FWD-02 init-root --clone C:\MoneyLab-evidence-02
   ```
7. `.cmd`: §3의 본문을 `C:\MoneyLab-state\lt_fwd_02\lt_fwd2_hash_backup.cmd`로 복사하고 아래 줄만 바꾼다.
   ```
   set "TOOL=C:\MoneyLab-hash-backup-tool-02"
   set "CLONE=C:\MoneyLab-evidence-02"
   set "URL=git@github-evidence2:<계정>/moneylab-lt-fwd2-evidence.git"
   set "WORK=C:\MoneyLab-state\lt_fwd_02\hash_backup"
   set "LOGDIR=C:\MoneyLab-state\lt_fwd_02\logs"
   ```
   그리고 두 파이썬 줄의 `--expect-module-root "%TOOL%\src"` 바로 뒤에 `--study LT-FWD-02`를 넣고, prepare 줄의
   `--mirror C:\MoneyLab-mirror`를 `--mirror C:\MoneyLab-mirror-02`로 바꾼다. 그 밖의 줄은 그대로다.
   **CRLF로 저장한다**(§3 첫 항목). 붙여 넣기 전에 `URL`과 clone의 origin(`git -C C:\MoneyLab-evidence-02 remote
   get-url origin`)을 눈으로 한 번 대조한다(도구 폴더가 §8.4 이후면 `--push-url "%URL%"`로 도구가 대조한다).
   2026-12-30 설치본: 에이전트가 `C:\mltmp\lt-fwd2-backup\`에 초안(줄 끝 CRLF)을 만들고 사용자가 `copy`로 넣은 뒤
   `certutil -hashfile … SHA256`으로 초안과 같은지 확인했다(sha256 `9c57485f…f411`).
8. 손으로 한 번 실행해 `C:\MoneyLab-state\lt_fwd_02\logs\hash_backup.log`에 `study LT-FWD-02`,
   `selected … plan: push …`, `push exit 0`, `confirmed …`이 있는지, GitHub의 파일 목록이 맞는지 본다.
9. 예약 작업 하나, 트리거 둘(13:10, 00:40 KST = 04:10, 15:40 UTC, 구현 결정 Y12). §5-10의 계획과 같은 설정이다(두 작업
   모두 실제로는 "로그온한 경우에만 실행"으로 등록됐다. §5-10의 실제 등록 메모와 아래 "실제로 쓴 방식" 참조): 2번과
   같은 계정, "사용자의 로그온 여부에 관계없이 실행", 이미 실행 중이면 새 인스턴스를 시작하지 않음, 실행 시간 제한
   1시간, 깨우기 없음. 예:
   `schtasks /create /tn "MoneyLab LT-FWD-02 hash backup" /tr "C:\MoneyLab-state\lt_fwd_02\lt_fwd2_hash_backup.cmd" /sc daily /st 13:10 /ru <계정> /rp`
   (`/rp` 뒤를 비우면 암호를 묻는다. 암호를 명령줄·대화에 적지 않는다.) 그 뒤 작업 스케줄러 화면에서 00:40 트리거와
   위 설정을 더한다. LT-FWD-01 백업 작업을 "로그온한 경우에만 실행"으로 등록해 두었다면 같은 방식을 골라도 되지만,
   그때는 로그오프 중의 백업이 빠진다. 등록 뒤 한 번 실행해 결과 코드와 로그를 본다.
   **실제로 쓴 방식(2026-12-30, 트리거 둘을 한 번에):** 지금 도는 LT-FWD-01 백업 작업의 XML을 본으로 삼는다.
   `schtasks /query /tn "MoneyLab LT-FWD-01 hash backup" /xml`로 읽은 XML에서 네 줄만 바꾼다: `<URI>`(작업 이름),
   두 `<StartBoundary>`(`…T00:40:00+09:00`, `…T13:10:00+09:00`), `<Command>`(LT-FWD-02 `.cmd`). 계정
   (`<UserId>`), 로그온 방식(LT-FWD-01과 같은 "로그온한 경우에만 실행", `InteractiveToken`), `IgnoreNew`, `PT1H`,
   배터리 설정은 그대로 둔다. 파일은 UTF-16(BOM) + CRLF로 저장한다(`schtasks /create /xml`이 읽는 형식). 그다음
   `schtasks /create /tn "MoneyLab LT-FWD-02 hash backup" /xml <파일>`, `schtasks /run /tn …`으로 한 번 돌려 로그
   끝이 `plan: none`(새 것 없음)인지, 작업의 마지막 결과가 0인지 본다. 등록된 XML을 다시 읽어 LT-FWD-01 작업과
   네 줄만 다른지 대조한다.
10. LT-FWD-02 최종 보고와 마지막 백업 확인이 끝나면 GitHub에서 배포 키를 지우고 PC의 키 파일을 지운다(그때 따로
    확인).

### 8.3 LT-FWD-01 도구를 나중에 새 코드로 옮길 때 (선택, 사용자 명령)

지금은 할 필요가 없다. 옮기면 같은 실행에서 도구 폴더와 `.cmd` 한 줄을 함께 바꿔야 한다(새 도구는 `--out`을 받지
않아 종료 2로 멈추고 push하지 않는다. 옛 도구는 `--run-dir`을 받지 않는다).

1. 백업 실행 사이(10:40·20:00 KST를 피해서)에, 지금 상태를 기록한다:
   `git -C C:\MoneyLab-hash-backup-tool rev-parse HEAD` (지금 `da58710…`)
2. 도구 폴더를 merge commit으로 옮긴다(detached, 변경 없음 확인):
   ```
   git -C C:\MoneyLab-hash-backup-tool fetch origin
   git -C C:\MoneyLab-hash-backup-tool checkout --detach <merge commit 전체 SHA>
   git -C C:\MoneyLab-hash-backup-tool status --short
   ```
3. `C:\MoneyLab-state\lt_fwd_01\lt_fwd_hash_backup.cmd`의 prepare 줄에서 `--out "%RUN%\plan.txt"`를
   `--run-dir "%RUN%"`로 바꾼다. 그 밖의 줄은 그대로다.
4. 손으로 한 번 실행해 로그에 `selected … plan: …`가 나오는지 본다.
5. 되돌리기: `git -C C:\MoneyLab-hash-backup-tool checkout --detach da587105fc2397efdd413f195f6c13ef3d7fa0ce`와
   3번 줄을 원래대로.

### 8.4 PR #97 리뷰 8의 후속 (2026-12-30)

- `--push-url <URL>` (prepare·confirm, 선택): `.cmd`가 읽고 push하는 `%URL%`을 받아 clone의 origin URL과 글자 그대로
  같은지 clone의 잠금과 clone·저장소 쓰기 전에 본다(실행 폴더에는 그 전에 `stop` 한 줄의 `plan.txt`가 먼저
  만들어진다. push를 계획하지 않는 안전한 값이다). 다르면 종료 2(`--push-url is not the clone's origin URL`). 빠지면 전과 같다. 두
  증거 저장소가 모두 비어 있을 때 `%URL%`을 잘못 적어 다른 스터디 저장소에 첫 push가 가는 경우를 막는다. 지금
  설치된 두 `.cmd`(LT-FWD-01 `44b7833c…`, LT-FWD-02 `9c57485f…`)와 도구 폴더(`da58710`, `7de7002`)는 그대로 둔다.
  둘 다 이미 첫 push를 했고, 확인된 이력(V)이 다른 저장소로의 push를 이어 막는다. 도구 폴더를 이 변경 뒤로 옮길
  때 두 파이썬 줄에 `--push-url "%URL%"`를 함께 더한다.
- origin이 다를 때의 메시지는 기대하는 저장소 이름만 쓰고, 찾은 URL은 쓰지 않는다(URL에 자격 정보가 들어 있어도
  로그에 남지 않게).
- LT-FWD-02 기록기의 쓰기 함수(`write_daily_hashes`, `write_publication_intent`, `commit_run`)로 만든 증거를 도구가
  문제없이 고르고 그대로 백업하는지 시험으로 본다(시범·study 두 모드). 기록기의 형식이 바뀌면 이 시험이 깨진다.
- Profile 설명의 함수 이름을 고쳤다(`write_hash_file` → `write_daily_hashes`).
- §3·§8.2: `.cmd`는 CRLF로 저장한다. §8.2-9: 실제로 쓴 XML 복사 방식의 작업 등록.
