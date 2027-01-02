# LT-FWD-02 본 study 시작 준비 (초안)

상태: 준비 문서 초안. 이 문서는 어떤 수집 권한도 만들지 않고, study 시작 기록·실행 폴더·미러·백업·예약 작업을
만들지 않는다. 아래 명령 중 쓰기가 있는 것은 모두 사용자가 따로 정한 뒤 실행한다. 성과 수치는 적지 않는다.

- 사전등록: `docs/research_lowturn_ddc20_preregistration.md` (동결, PR #85 `37fdc61`). 준비 완료 조건은 LT-FWD-01
  사전등록 "판정 시작 조건과 판정 구간"의 조건 1–5를 3절 이어받기 표대로 바꿔 쓴 것이다(조건 1 → 운영 규칙 v3 merge
  게이트, 2(c) → "DDC-20과 기준선", 3 → 9.3의 짧은 구간). 9.1과 11절이 준비 완료 기록에 확인 항목을 더한다.
- 시범 운영: 실행 폴더 `C:\MoneyLab-lt-fwd2-run` (commit `b87234a`, clean), mode trial (DRY_RUN), 시작 기록
  `processed/lt_fwd_02-trial/start.json` (sha256 `6fe2a240e817d82bb60a53ef60f3d2c2a84a810e96c2b2381dd2b6a1f926b4ec`),
  R_trial 2026-12-29, 첫 기록일 2026-12-30. 경로는 데이터 폴더 `C:\MoneyLab\data` 기준이다.
- 시간은 UTC(괄호 안 KST)로 적는다.

## 0. 날짜 정리 (중요)

- 시범 운영의 기록은 2026-12-30부터다(12-29는 R_trial 당일이라 기록이 없고 00:59 스냅샷도 돌리지 않았다).
  따라서 조건 2의 "연속 3 UTC일"은 **12-30, 12-31, 2027-01-01**이다. 세 번째 성공일은 01-01이다.
- 조건 5: 준비 완료 기록은 세 번째 성공일로부터 3 UTC일 안에 merge한다 → **R은 2027-01-01 ~ 01-04** 중 하나
  (merge한 UTC 날짜가 R). 세 날 중 하나라도 실패하면 연속 3일을 다시 센다.
- 가장 이른 R = 01-01: 01-01의 정규 실행이 끝난 뒤(정규 실행은 [02:20, 03:20) UTC 안에 시작하고 시작부터 1시간
  제한이므로, 정시 시작이면 몇 분 안에 끝나고 늦게 시작하면 04:20 UTC 직전까지 갈 수 있다. 로그의 `exit` 줄로 확인)
  세 번째 날을 확인한 뒤 같은 UTC
  날짜 안(23:59 UTC, 01-02 08:59 KST 전)에 merge해야 한다.

## 1. 시험 결과 검토표 (01-01 세 번째 날 뒤에 채운다)

모두 읽기 전용으로 확인한다(`lt-fwd2-status --mode trial`, 대시보드 `python -m moneylab.dash.lt_fwd_dash`, 파일
SHA-256 재계산). 표에는 날짜, 파일 이름, 해시, 상태 코드만 적는다.

### 조건 1: 구현 merge (운영 규칙 v3 merge 게이트)

| 확인 | 기대 | 결과 |
| --- | --- | --- |
| 기록기 구현 merge | 엔진 PR #86 `c3b90f3`, 기록기 #87 `8562721`, 후속 #88 `a527abd`, #89 `83d99d1` (모두 study 코드 `b87234a`의 조상). 표시 수정 #92 `35477ca`는 `b87234a` 뒤 main에만 있어 study 코드에 없다(2.1) | |
| 각 PR의 Windows CI | 성공(run 링크) | |
| 작성하지 않은 세션의 리뷰 | 정확한 head의 `CODEX-REVIEW v1 … verdict=APPROVE` 댓글, agent_merge G1–G5 | |
| study가 쓸 commit | `b87234a` (시범과 같은 실행 폴더, 2.1 결정) | |

### 조건 2: 시범 운영 연속 3 UTC일 (날짜마다)

| 항목 | 12-30 | 12-31 | 01-01 |
| --- | --- | --- | --- |
| (a) 00:59 호가 스냅샷 `raw/upbit/lt_fwd_02_orderbook/<날짜>/` `.body`·`.json`, `valid` true | 있음 (`20261230T005913030062Z`) | | |
| (b) 확정 일봉·1시간봉 수집본 `raw/upbit/lt_fwd_02_candles/` `status complete`, `candles-verify` 이상 0 | day·hour `20261230T0220…` | | |
| (c) DDC·B2·B3 × E0–E2 9셀의 판단·가상 체결 상태, G1 DDC recorded | 9셀, G1 recorded | | |
| (d) 해시 파일·커밋 표식 SHA-256, 나열 파일 수 / 불일치 | 1개, 63 / 0 (대시보드) | | |
| 기록 실행: 복구 아님(`recovered false`), 코드 commit, clean | `b87234a`, clean | | |
| 일별 실행 종료 코드(로그 `C:\MoneyLab-state\lt_fwd_02\logs\daily.log`) | 0 | | |
| `lt-fwd2-status --mode trial` 경보 | 0 | | |
| 그날 요청 수 / 40, 실패 응답, 응답 없는 요청 | 3 / 40, 0, 0 | | |

### 조건 3: 준비 수집 검사 (9.3, R일에 실행)

| 확인 | 기대 | 결과 |
| --- | --- | --- |
| 구간 | [R − 30일 00:00, R 00:00) UTC, 기대 일봉 30개·1시간봉 720개 | |
| 검사 기록 | `processed/lt_fwd_02/quality/<R>/readiness_*.json` 경로·SHA-256, 실행 commit clean | |
| 결과 | Q1–Q4, Q6, Q7 PASS (일봉 누락 0, 1시간봉 누락 7개 이하, Q7 불일치 0) | |
| 미러 일지 사본 | `<미러>\lt_fwd_02\journal\quality\<R>\` 같은 바이트 | |

### 조건 4: 수집 승인 방식

| 확인 | 기대 | 결과 |
| --- | --- | --- |
| 승인 방식 | `CLAUDE.md` 상시 승인(2026-12-21, 공개 시세만, 키·주문·계좌 없음) | |
| dry-run | 시범 계획 2026-12-29 표시(완료). study 모드는 수집 계획이 바뀌므로 첫 study 실행 전에 같은 인자로 다시 표시 | |
| 시범 수집 사용자 승인 | 2026-12-29 "추천대로 시작해줘"(시범, R_trial 12-29) | |
| 기록 위치 | `C:\MoneyLab-state\lt_fwd_02\logs\snapshot.log`, `daily.log`, `weekly.log` | |

### 조건 5: 기한

| 확인 | 기대 | 결과 |
| --- | --- | --- |
| 세 번째 성공일 | 2027-01-01 (예상) | |
| 준비 완료 기록 merge | 01-01 ~ 01-04 (UTC) | |

### 9.1·11절이 더하는 확인 항목

| 확인 | 방법 | 결과 |
| --- | --- | --- |
| 같은 IP에서 00:59 UTC, 01:10, 02:20 UTC에 Upbit 공개 API를 부르는 다른 예약 프로그램이 없다 | `schtasks /query /fo LIST /v` 읽기 확인(MoneyLab 작업 외 Upbit 호출 없음) + 사용자 확인 | |
| Upbit 요청 한도 문서 재확인(IP 단위, 그룹별 초당 10회, Origin 10초 1회) | https://docs.upbit.com/kr/reference/rate-limits 를 R 전에 다시 읽음. 바뀌었으면 9.1 합산을 다시 보이고, 맞지 않으면 준비 완료를 미룸 | |
| LT-FWD-01 candle 클라이언트 초당 4회 이하 가정 | 구현 결정 Y13(읽기 확인 완료) 인용 | |
| 하루 요청 계획 dry-run | 2026-12-29 `lt-fwd2-plan`: 하루 최대 11 / 40 (완료) | |
| 실제 요청 수 | 12-29 9건, 12-30 3건, 12-31·01-01 (대시보드 요청 표) | |

## 2. study 실행 폴더와 R일 절차 (초안)

### 2.1 실행 폴더: 안 A로 결정 (2026-12-30)

**결정(사용자, 2026-12-30): study는 시범 실행 폴더 `C:\MoneyLab-lt-fwd2-run`(`b87234a`)에서 그대로 돌린다.**
새 실행 폴더를 만들지 않는다.

- 이유: 시범 3일과 study가 같은 commit이어서 조건 1·2가 같은 commit을 가리킨다. LT-FWD-01도 시범과 study를 같은
  실행 폴더·commit으로 돌렸다.
- `b87234a` 뒤 main의 기록기 관련 차이는 PR #92의 상태 표시 변경뿐이다(`lt_fwd_02_commands.py` 상태 줄,
  `status_report`의 `next_record_due_utc` 필드 추가, 기록·해시·잠금·요청 로직 변화 없음). 대시보드(PR #93)는
  기록기 밖이다. 실행 폴더의 상태 줄은 옛 표기("expected record date")로 나온다. 새 표기가 필요하면 main 코드로
  읽기 전용 실행한다.
- 실행 폴더는 detached `b87234a`, clean이어야 한다(R일 확인: `git -C C:\MoneyLab-lt-fwd2-run status --short`는 빈
  출력, `rev-parse HEAD`는 `b87234a…`, `branch --show-current`는 빈 출력).

버린 안 B(기록용): 새 main으로 study 전용 폴더(`C:\MoneyLab-lt-fwd2-study`)를 만드는 안. 시범 commit과 study commit이
달라져 준비 완료 기록에 편차를 적어야 하고, LT-FWD-01 때의 기준(구현 commit으로 3일 다시 실행, 2026-12-24)을
따르면 R이 늦어진다. 그래서 고르지 않았다.

### 2.2 R 전에 끝낼 것

1. 사용자: LT-FWD-02 미러 폴더를 만든다(3절, study 모드의 준비 수집·준비 검사·시작 기록이 모두 미러를 요구한다).
2. 조건 2의 세 날(12-30, 12-31, 01-01) 확인: 1절 검토표를 채운다(읽기 전용).
3. 9.1·11절 확인 항목(같은 IP의 다른 예약 프로그램, 요청 한도 문서).

### 2.3 R일 순서 (예: R = 2027-01-01)

실행 폴더 `<RUN>`은 `C:\MoneyLab-lt-fwd2-run`(2.1), 미러는 `<M2>`로 쓴다.
모든 명령의 환경: `cd /d <RUN>`, `set PYTHONPATH=src`, `set PYTHONDONTWRITEBYTECODE=1`,
`set MONEYLAB_DATA_DIR=C:\MoneyLab\data`, `set MONEYLAB_LT_FWD2_HASH_MIRROR=<M2>`, 파이썬
`C:\MoneyLab\.venv\Scripts\python.exe -m moneylab …`.

| UTC (KST) | 단계 | 명령 / 확인 |
| --- | --- | --- |
| 00:58–03:20 (09:58–12:20) | 시범 셋째 날: 스냅샷·일별 실행(기존 예약 작업, trial). 03:20은 시작 허용 끝이다 | 건드리지 않음 |
| 그 실행이 끝난 뒤 (보통 03:20 뒤) | 셋째 날 읽기 전용 확인, 검토표 완성. 먼저 4절의 "전환 직전 확인"과 같은 세 가지(로그 `exit` 줄, 작업이 실행 중 아님, 공용 잠금 파일 없음)를 본다 | `set MONEYLAB_LT_FWD2_HASH_MIRROR=` 로 미러 변수를 비운 창에서 `lt-fwd2-status --mode trial`(시범은 미러가 없어, 변수가 있으면 `HASH_MIRROR` 경보가 난다), 대시보드 |
| 그다음 (매 정시 첫 3분은 피함) | 준비 수집 dry-run | `lt-fwd2-collect --mode study --readiness 2027-01-01 --max-pages 5 --dry-run` (일봉 ≤2, 시간봉 ≤5, 합계 ≤7) |
| 이어서 | 준비 수집(실데이터, 사용자 승인) | `lt-fwd2-collect --mode study --readiness 2027-01-01 --max-pages 5` (`CLAUDE.md`: 캔들 수집은 `--max-pages`를 지정) |
| 이어서 | 준비 검사(오프라인, 생성 1회) | `lt-fwd2-quality --mode study --kind readiness --r-day 2027-01-01` → 경로·SHA-256·결과 |
| 이어서 | 준비 완료 기록 문서 작성 → PR → Codex → Windows CI → merge (merge는 사용자 결정) | `docs/lt_fwd_02_readiness_record.md` (LT-FWD-01 기록 형식) |
| merge 뒤 같은 UTC 날짜 | study 시작 기록(사용자 결정) | `lt-fwd2-init --mode study --r-day 2027-01-01` (미러 필요, J0 = 01-02) |
| 15:20 뒤이고 재시도 실행이 끝난 뒤 ~ J0 00:58 전 (00:20–09:58 KST) | 예약 작업을 study로 바꿈(4절, 전환 직전 확인 포함) | 사용자 |
| J0 00:59 (09:59) | 첫 study 스냅샷 | 예약 작업 |
| J0 02:20 (11:20) | 첫 study 일별 실행(첫 판단 확인 포함) | 예약 작업, 그 뒤 읽기 전용 점검 |

- merge가 그 UTC 날짜를 넘기면 R이 바뀌므로, 새 R로 준비 수집·검사를 다시 하고 문서를 고친다(LT-FWD-01과 같다).
- R일 요청: 시범 스냅샷 ≤3 + 시범 일별 ≤4 + (정규 실행이 실패하면) 재시도 ≤4 + 준비 수집 ≤7 = ≤18 / 40.
  R = 01-01 표의 이른 시간표는 그날 시범 정규 실행의 성공을 전제한다. 정규 실행이 실패해도 14:20 재시도가 성공하면
  셋째 날로 인정된다(조건 2는 그날 기록의 존재를 본다). 그때는 셋째 날 확인을 15:20 UTC 뒤로 미루고, 나머지 R일
  단계(준비 수집·검사·문서 merge·시작 기록)를 그 뒤 같은 UTC 날짜 안에 하거나, R을 01-02 이후로 옮긴다. R이 01-02 ~ 01-04이면 R일 시범 실행이 실패해도
  준비 조건(이미 지난 세 날)에는 영향이 없다.
- 시범과 study는 잠금 하나와 요청 예산 하나를 같이 쓴다(구현 결정 Y1, Y16). 준비 수집·준비 검사·시작 기록은 예약
  실행과 겹치지 않게 돌린다: 00:58–01:00(스냅샷), 02:20–03:20(정규), 14:20–15:20(재시도), 월요일 03:35(주간 검사)
  를 피한다. 이 시각은 예약 시작 기준이고, 늦게 시작한 실행은 시작부터 1시간까지 이어질 수 있으므로, 각 단계 전에
  4절의 완료 확인(로그 `exit` 줄, 작업 상태, 공용 잠금 파일)을 한다. 겹치면 뒤에 온 명령이 잠금 때문에 거부된다.
- study 시작 기록이 생기면 그 뒤의 시범 수집은 거부된다(기록기: study가 시작되면 trial 수집을 받지 않는다). R일
  시범 정규 실행이 실패해 14:20 재시도가 필요한 경우에는 시작 기록을 재시도 실행이 끝난 뒤(15:20 뒤, 완료 확인)에
  만든다.

## 3. LT-FWD-02 미러와 해시 백업 (설정 완료, 2026-12-30)

### 3.1 미러 (study 전 필수)

- 폴더: **`C:\MoneyLab-mirror-02`** (새 빈 폴더). 사전등록 9.2 "별도 미러 하위 폴더", 구현 결정 Y1
  (`MONEYLAB_LT_FWD2_HASH_MIRROR`, LT-FWD-01 미러가 아닌 자기 폴더). 기록기가 그 안에 `lt_fwd_02\`(journal, intents,
  hashes)를 만든다.
- 이 PC의 디스크는 하나라 study 폴더와 같은 디스크다. LT-FWD-01의 D22 편차와 같은 내용을 준비 완료 기록에 적는다.
- 사용자 명령: `mkdir C:\MoneyLab-mirror-02` (그 밖에 아무것도 넣지 않는다).
- 상태(2026-12-31 읽기 전용 확인): 폴더가 있고 비어 있다(study 시작 기록 전이라 기록기가 아직 쓰지 않았다).
- 시범 폴더(`lt_fwd_02-trial`)는 미러 없이 돌았다. 미러를 study에만 쓰면 시범 기록은 그대로 "미러 없음"으로 남는다
  (조건에 영향 없음).

### 3.2 해시 백업 (study 시작 뒤 가능, 조건 아님)

- 사전등록에는 백업 조건이 없다. 백업은 판정 입력이 아니며 실패해도 기록·G1·판정에 영향이 없다(LT-FWD-01과 같다).
- **현재 상태(설정 완료).** 아래 설정안은 기록으로 남긴다. 실제 절차와 설치 기록의 원문은 `docs/lt_fwd_hash_backup.md`
  §8(도구)·§8.2(사용자 단계)다.
  - 도구: PR #97(merge `7de7002`)이 `--study LT-FWD-02`를 더했다. 프로필은 시범 폴더 `lt_fwd_02-trial`과 study 폴더
    `lt_fwd_02`를 모두 고르므로 study 전환 뒤에도 같은 도구·`.cmd`·작업을 쓴다(LT-FWD-01 백업 동작은 그대로).
  - 사용자 단계: §8.2를 2026-12-30에 마쳤다(저장소, 배포 키, ssh 별칭, 도구 폴더, clone, `.cmd`, 예약 작업).
  - `.cmd`: `C:\MoneyLab-state\lt_fwd_02\lt_fwd2_hash_backup.cmd`, 줄 끝 CRLF, SHA-256 `9c57485f…`(§8.2-7의 설치본과
    같다. 2026-12-31 읽기 전용 확인).
  - 예약 작업 `MoneyLab LT-FWD-02 hash backup`(2026-12-31 읽기 전용 확인): 트리거 00:40·13:10 KST, "로그온한 경우에만
    실행"(`InteractiveToken`, §5-10·§8.2-9의 실제 등록 메모), 이미 실행 중이면 새 인스턴스 없음, 실행 제한 1시간,
    깨우기 없음. 로그오프 중인 시각의 백업은 돌지 않고 다음 실행이 새 것을 함께 올린다.
  - 실행 기록: 2026-12-31 00:40 `plan: none`(새 것 없음), 13:10 시범 파일 2개 push 뒤 `confirmed`, 작업 결과 0.
- 설정안(당시 계획, LT-FWD-01 `docs/lt_fwd_hash_backup.md` §5와 같은 순서, 모두 사용자 단계):
  1. GitHub 비공개 저장소 `moneylab-lt-fwd2-evidence`를 빈 상태로 만든다(사전등록 9.2: 별도 저장소 또는 하위 경로;
     별도 저장소 추천).
  2. 새 배포 키: GitHub 배포 키는 저장소 하나에만 붙으므로 LT-FWD-01 키를 다시 쓸 수 없다.
     `ssh-keygen -t ed25519 -N "" -f %USERPROFILE%\.ssh\moneylab_evidence2_ed25519`
  3. 저장소 Deploy keys에 `.pub`를 쓰기 허용으로 등록.
  4. `%USERPROFILE%\.ssh\config`에 별칭 추가:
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
  5. 도구 PR merge 뒤: `git -C C:\MoneyLab worktree add --detach C:\MoneyLab-hash-backup-tool-02 <merge commit>`
     (LT-FWD-01 백업 도구 폴더 `C:\MoneyLab-hash-backup-tool`은 건드리지 않는다).
  6. `git clone git@github-evidence2:<계정>/moneylab-lt-fwd2-evidence.git C:\MoneyLab-evidence-02`, 이어서 LT-FWD-01과
     같은 `symbolic-ref`, `core.autocrlf false`, `init-root`.
  7. `.cmd`: LT-FWD-01 `.cmd`(문서 §3)를 복사해 `TOOL`, `CLONE`, `URL`(github-evidence2), `WORK`·`LOGDIR`
     (`C:\MoneyLab-state\lt_fwd_02\…`), `--mirror C:\MoneyLab-mirror-02`, study 선택 인자를 바꾼 것
     (`C:\MoneyLab-state\lt_fwd_02\lt_fwd2_hash_backup.cmd`). 도구 PR에서 본문을 확정한다.
  8. 손으로 한 번 실행해 로그 확인.
  9. 예약 작업 하나, 트리거 둘: 매일 **13:10, 00:40 KST** (04:10, 15:40 UTC, 구현 결정 Y12). LT-FWD-01 백업
     (10:40, 20:00 KST), 스냅샷, 02:20–03:20 일별, 03:30 주간 검사, 14:20–15:20 재시도의 예약 시각과 겹치지 않는다
     (시작 구간 기준. 늦게 시작한 실행은 정규 04:20, 재시도 16:20 직전까지 이어질 수 있어 04:10·15:40
     백업과 겹칠 수 있다. 그때 아직 게시되지 않은 그날 해시 파일은 다음 백업에 들어간다. 겹침이 백업 도구에서 문제가
     되는지는 도구 PR에서 확인한다).

## 4. 시범 → study 예약 작업 전환 (사용자 명령)

기존 작업 4개(`MoneyLab LT-FWD-02 snapshot / daily / daily retry / weekly`)의 실행 파일 경로는 그대로 두고, daily와
weekly 두 `.cmd` 파일의 내용만 study용으로 바꾼다(snapshot `.cmd`는 그대로). 그러면 `schtasks`를 다시 등록하지 않아도 된다. 초안 파일:
`C:\mltmp\lt-fwd2-tasks\study\` (실행 폴더는 2.1의 결정대로 `C:\MoneyLab-lt-fwd2-run`).

- 바뀌는 점: `lt_fwd2_daily.cmd`·`lt_fwd2_weekly.cmd`는 `--mode study`와
  `set MONEYLAB_LT_FWD2_HASH_MIRROR=C:\MoneyLab-mirror-02`. `lt_fwd2_snapshot.cmd`는 모드가 없고 실행 폴더도
  같아 그대로 둔다. 전환 뒤 시범 기록은 멈춘다(LT-FWD-01과 같다). 시범 폴더는 그대로 남는다.
- 시점: R일의 study 시작 기록 뒤, **R일 15:20 UTC(00:20 KST) 뒤 ~ J0 00:58 UTC(09:58 KST) 전**. 14:20 재시도
  작업이 돌기 전에 바꾸면 R일 재시도 칸이 study 모드로 돌아 요청을 최대 4건 쓰고 "nothing to record"로 끝난다(해는
  없지만 피한다). 15:20 뒤면 그날 칸이 모두 끝나 어느 쪽 모드도 새로 시작하지 않는다.
- 전환 직전 확인: 15:20은 실행 시작 허용 구간의 끝이고, 실행 제한은 시작부터 1시간이다. 예약 작업이 늦게
  시작했으면 15:20 뒤에도 돌고 있을 수 있다. 바꾸기 전에 `daily.log`의 마지막 줄이 `exit <코드>`인지,
  `schtasks /query /tn "MoneyLab LT-FWD-02 daily retry" /v /fo LIST`의 상태가 실행 중이 아닌지 보고,
  시범·study 공용 잠금 파일(요청 기록 폴더 `lt_fwd_02_requests` 바로 아래 `lt_fwd_02.lock`)이 없는지 확인한다. 하나라도 아니면 끝날 때까지 기다린다.
- study `.cmd` 초안은 캔들 수집에 `--max-pages 2`를 적는다(`CLAUDE.md`).
- 주간 검사 입력 마감(PR #95 전부터 있던 기록기 동작, 2026-12-30 사용자 결정: 아래 운영 절차로 대응): 사전등록 9.2·9.3은 월요일 03:30 UTC와 "그 전에
  끝난 수집본"을 정한다. 기록기(`b87234a`)는 03:30 뒤 실행을 받고 실행 시각(`now`)을 입력 마감
  (`input_cutoff_utc`)으로 쓴다. 정규 실행은 [02:20, 03:20) 안에서 시작하면 되고 제한은 시작부터 1시간이므로, 늦게
  시작한 실행(예: 02:40 시작)은 03:30 뒤에 수집을 끝낼 수 있다. 그런 수집본은 03:35 주간 검사(또는 기록 실행 안에서
  도는 주간 검사)에 들어가 사전등록 마감과 달라질 수 있다. 정시에 시작한 실행(02:20, 수집은 몇 분)에서는 생기지 않는다.
  - 운영 절차(코드 변경 없이): 월요일마다 주간 검사 기록이 생긴 뒤 읽기 전용으로 확인한다 — 그 검사의
    `input_cutoff_utc`가 03:30 뒤이면, 캔들 수집본 중 끝난 시각이 [03:30, `input_cutoff_utc`)인 것이 없어야 한다.
    있으면 편차로 적고 사용자에게 알린다. 그 5분 동안 손으로 수집하지 않는다.
  - 결정(사용자, 2026-12-30): study는 `b87234a`에 그대로 두고(2.1) 위 월요일 읽기 전용 확인으로 대응한다. 기록기는
    고치지 않는다. 주간 검사의 입력 마감을 월요일 03:30으로 고정하는 기록기 수정은 다음 study로 넘긴다. 편차가
    생기면 그 주의 주간 보고와 사용자 보고에 적는다.
  - 예약 시각을 03:30에 붙이려면 사용자가 `schtasks /change /tn "MoneyLab LT-FWD-02 weekly" /st 12:30`을 실행할 수
    있다(로그로 03:30:00 전에 시작하지 않았는지 확인). 늦은 정규 실행 문제는 이것으로 없어지지 않는다.
- 사용자 명령(cmd):
  ```
  copy /-Y C:\MoneyLab-state\lt_fwd_02\lt_fwd2_daily.cmd C:\MoneyLab-state\lt_fwd_02\lt_fwd2_daily.trial.cmd
  copy /-Y C:\MoneyLab-state\lt_fwd_02\lt_fwd2_weekly.cmd C:\MoneyLab-state\lt_fwd_02\lt_fwd2_weekly.trial.cmd
  copy /Y C:\mltmp\lt-fwd2-tasks\study\lt_fwd2_daily.cmd C:\MoneyLab-state\lt_fwd_02\lt_fwd2_daily.cmd
  copy /Y C:\mltmp\lt-fwd2-tasks\study\lt_fwd2_weekly.cmd C:\MoneyLab-state\lt_fwd_02\lt_fwd2_weekly.cmd
  schtasks /query /tn "MoneyLab LT-FWD-02 daily"
  schtasks /query /tn "MoneyLab LT-FWD-02 daily retry"
  schtasks /query /tn "MoneyLab LT-FWD-02 weekly"
  ```
  (앞 두 줄은 시범 파일을 남겨 두는 사본이다. snapshot `.cmd`는 바꾸지 않는다.)
- 첫 study 실행 전에 study 일별 계획을 dry-run으로 한 번 보인다(조건 4, `CLAUDE.md` 상시 승인):
  `lt-fwd2-daily --mode study --max-pages 2 --dry-run` (R일, 시작 기록 뒤).
- 시범 `.cmd`의 `--max-pages`: 사용자가 2026-12-30에 고친 초안 `C:\mltmp\lt-fwd2-tasks\lt_fwd2_daily.cmd`를
  `C:\MoneyLab-state\lt_fwd_02\lt_fwd2_daily.cmd`로 복사했다. 두 파일의 SHA-256이 같고(`0032978b…`) 실행 줄에
  `--mode trial --max-pages 2`가 있다(읽기 전용 확인). 12-30 14:20 UTC 재시도 칸부터 이 파일로 돈다.
- 해시 백업 작업(3.2)은 이미 등록돼 있다(2026-12-30). 전환 때 바꾸지 않는다.
- 추기(2027-01-02): 예약 작업 전환이 계획(R일 15:20 UTC ~ J0 00:58 UTC, 곧 J0 00:20–09:58 KST)보다 늦은 J0 12:29 KST에 이루어졌다. 그래서 J0 02:20 UTC
  정규 칸은 trial `.cmd`로 돌아 "study has started … nothing recorded or requested"로 끝났다(exit 1, 요청 0건).
  J0 00:59 UTC 스냅샷은 정상이었다(모드 없는 `.cmd`, HTTP 200, 유효). 전환 뒤 해시는 daily `3f308e2d…`, weekly
  `3b89e631…`이고, trial 사본 `.trial.cmd`는 `0032978b…`·`dc99f0e8…`이다(2027-01-02 14:30 UTC 읽기 전용 재확인).
  사전등록 9.2의 재시도 칸(14:20 UTC, 그날 해시 파일이 없을 때만)이 J0의 첫 study 일별 기록을 만들었다.
  결과: 2027-01-02 23:20 KST(14:20 UTC) study 실행 exit 0. 일봉 8개·시간봉 192개 수집, 기록
  `records/2027-01-02/run_20270102T142043128676Z.json`, 해시 파일 `hashes/2027-01-02/daily_hashes_20270102T142044248869Z.json`
  (SHA-256 `84e06a64…`)과 `published_20270102T142044517433Z.json`(`9d0559e6…`). 두 파일 모두 미러
  (`C:\MoneyLab-mirror-02\lt_fwd_02\hashes\2027-01-02\`)의 사본과 SHA-256이 같다. D_0 첫 판단 점검은 실패 0건,
  입력 충돌 0건, G1(DDC) 문제 0건이고, 신호일은 2027-01-01, 시작 기록 SHA-256은 `1ad7fbfb…`로 일치한다. 실행 뒤 잠금
  파일은 남지 않았고 LT-FWD-02 예약 작업은 모두 "준비" 상태다. 사전등록 조건은 바뀌지 않는다.

## 5. 남은 결정 (사용자)

1. ~~실행 폴더~~: 안 A로 결정(2026-12-30, 2.1).
2. R 날짜(01-01 ~ 01-04)와 준비 수집 실행 승인.
3. ~~미러 폴더 `C:\MoneyLab-mirror-02` 생성~~: 만들었다(2026-12-30, 3.1).
4. 준비 완료 기록 merge, study 시작 기록, 예약 작업 전환.
5. ~~해시 백업~~: 도구 PR #97 merge, 저장소·배포 키·예약 작업 설정 완료(2026-12-30, 3.2).
6. ~~주간 검사 입력 마감~~: 기록기는 `b87234a` 그대로, 월요일 읽기 전용 확인으로 대응(2026-12-30 결정, 4절).
   기록기 수정은 다음 study.
