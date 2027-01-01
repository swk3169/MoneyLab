# LT-FWD-02 준비 완료 기록 (R)

사전등록 `docs/research_lowturn_ddc20_preregistration.md`(동결, PR #85 `37fdc61`, git blob sha256 `ce54e90ad89efdba2fd1c9a27382a67bb14299c89deb4130f33cf0400ea5eedb` = 코드 상수
`lt_fwd_ddc.PREREG_SHA256`)가
LT-FWD-01 사전등록 "판정 시작 조건과 판정 구간"의 조건 1–5를 이어받아 정한 준비 완료 기록이다(이어받기 표는
`docs/lt_fwd_02_study_start_prep.md` 0·1절). 이 파일이 main에 merge된 UTC 날짜가 R이고, J0 = R + 1일 00:00 UTC다.
이 기록은 어떤 수집 권한도 만들지 않는다. 성과 수치는 적지 않는다.

- R: 2027-01-01 (이 파일의 merge 날짜, UTC). merge가 2027-01-01 23:59:59 UTC(01-02 08:59:59 KST)를 넘기면 R이 바뀌므로,
  merge 전에 새 R로 준비 수집·검사(조건 3)를 다시 하고 이 문서를 고친다.
- J0: 2027-01-02 00:00 UTC, 첫 판단일 D_0 = R = 2027-01-01

## 1. 구현 merge (조건 1)

- study 코드: `b87234a4f16aea13cc75cdf8f13f461259c599f6` (시범과 같은 실행 폴더 `C:\MoneyLab-lt-fwd2-run`, 준비 문서 2.1 결정).
  아래 네 PR의 merge commit이 모두 `b87234a`의 조상이다(`git merge-base --is-ancestor` 확인).

| PR | 내용 | head | merge commit | Windows CI (ci-tests) | Codex 리뷰 댓글 |
|---|---|---|---|---|---|
| #86 | DDC-20 엔진 | `ac0847703dcbcf479c408044e4425582eaa75a26` | `c3b90f325df5c8f402850f778006c7cc372cc060` | 성공 https://github.com/swk3169/MoneyLab/actions/runs/52239189216 | `CODEX-REVIEW v1 head=ac0847703dcbcf479c408044e4425582eaa75a26 sha256=01b9b77464c087b2515cea568c02f517b6968b5a82a6b4f78dbe6712dde1a4f4 verdict=APPROVE` |
| #87 | 기록기 | `ef59446818d78393950de912b87e6143650e2478` | `8562721d69028db9bdc882d645b0617abe17c969` | 성공 https://github.com/swk3169/MoneyLab/actions/runs/52310413070 | `CODEX-REVIEW v1 head=ef59446818d78393950de912b87e6143650e2478 sha256=3274f5951f7f9d2c7bf4185d8c3e763c182f86a4d7d1b7a9f82feacd095e810f verdict=APPROVE` |
| #88 | 기록기 후속 | `b09fdf18f749f44cccf0b06408b07f66a6a8be11` | `a527abd5f2520171b85554572cb5cd99476c8e9e` | 성공 https://github.com/swk3169/MoneyLab/actions/runs/52317918077 | `CODEX-REVIEW v1 head=b09fdf18f749f44cccf0b06408b07f66a6a8be11 sha256=4e599aa4832dd3f06728f08463976daae891780acfe8448dac8e2b7055a77dfa verdict=APPROVE` |
| #89 | 기록기 후속 | `a1e17302bf301b1ef4ed096401cddb4ec6c0a5ee` | `83d99d1173f7cce0cc2bfadfcbeb362721b94ccd` | 성공 https://github.com/swk3169/MoneyLab/actions/runs/52323863537 | `CODEX-REVIEW v1 head=a1e17302bf301b1ef4ed096401cddb4ec6c0a5ee sha256=2194d2da64940d12cd5000bc48e3912fc36fd5aed41e4f754b8ba2e00b9b19c8 verdict=APPROVE` |

- 네 PR 모두 운영 규칙 v3 merge 게이트(정확한 head의 Codex APPROVE, Windows CI, agent_merge G1–G5)로 merge했다.
- 표시 수정 PR #92(`35477ca`)는 `b87234a`의 조상이 아니어서 study 코드에 없다. 상태 줄 표기만 바뀌고 기록·해시·잠금·요청
  로직 변화는 없다(준비 문서 2.1).
- 사전 결정: 이 commit의 `docs/lt_fwd_02_implementation_decisions.md`

## 2. 시범 운영 3일 (조건 2)

기록기 `C:\MoneyLab-lt-fwd2-run` (commit b87234a, clean), mode trial (DRY_RUN), study 폴더 `processed/lt_fwd_02-trial`,
시작 기록 `processed/lt_fwd_02-trial/start.json`(sha256 `6fe2a240e817d82bb60a53ef60f3d2c2a84a810e96c2b2381dd2b6a1f926b4ec`),
R_trial 2026-12-29. 경로는 데이터 폴더(`C:\MoneyLab\data`) 기준이다.

| UTC 날짜 | 호가 스냅샷 (`raw/upbit/lt_fwd_02_orderbook/<날짜>/`) | 캔들 수집본 (`raw/upbit/lt_fwd_02_candles/`) | 기록 (`records/<날짜>/`) |
|---|---|---|---|
| 2026-12-30 | `20261230T005913030062Z.body`, `.json` | `day_KRW-BTC_20261230T022003737528Z`, `hour_KRW-BTC_20261230T022004187604Z` | `run_20261230T022004807345Z.json`, `end_state_20261230T022004807345Z.json` |
| 2026-12-31 | `20261231T005915821583Z.body`, `.json` | `day_KRW-BTC_20261231T022009337660Z`, `hour_KRW-BTC_20261231T022009795560Z` | `run_20261231T022010420443Z.json`, `end_state_20261231T022010420443Z.json` |
| 2027-01-01 | `20270101T005910276021Z.body`, `.json` | `day_KRW-BTC_20270101T022003496871Z`, `hour_KRW-BTC_20270101T022003963281Z` | `run_20270101T022004877718Z.json`, `end_state_20270101T022004877718Z.json` |

| UTC 날짜 | 해시 파일 (`hashes/<날짜>/`, SHA-256) | 커밋 표식 (`hashes/<날짜>/`, SHA-256) | 나열 파일 수 / 불일치 |
|---|---|---|---|
| 2026-12-30 | `daily_hashes_20261230T022005177161Z.json` (`f3b4fc0562af0604152d9b1787bc55dab118bd7afb9c3aabb0665a56118ce045`) | `published_20261230T022005255631Z.json` (`cf2fe7d6de448f921fd8b8595e4a6055bb6a2e98dd78522c63790ed1f15db7ca`) | 63 / 0 |
| 2026-12-31 | `daily_hashes_20261231T022010905831Z.json` (`c255ba5be4c37a46c30a745d731d1e732d22e985f0b69222441a11c159508983`) | `published_20261231T022011026541Z.json` (`e84fc27f8e57c5af6f6cf9d89308790d5997a072ef0eb4051fb9d00fa7d35487`) | 19 / 0 |
| 2027-01-01 | `daily_hashes_20270101T022005686267Z.json` (`96f67221343ffe84123b6d47b06a62e5741a24e54583d3832085d97041307ae3`) | `published_20270101T022005803354Z.json` (`4fa27bc49dc361c80ab78edbde801e3b7b5d21c6346746b56d57be72ad483775`) | 19 / 0 |

- 12-31·01-01의 해시 파일(19개)은 그날의 호가 파일 2개, 일봉·1시간봉 수집본 파일 6개, 요청 기록 8개, 기록 2개,
  앞 날짜의 커밋 표식 1개를 담는다. 12-30(63개)은 첫 기록일이라 시작 기록 1개와 12-29(R_trial)의 수집본 파일·요청 기록(20개)이
  더 들어 있다. 불일치 0은 2027-01-01 02:30 UTC경 확인 시점에 나열된 모든 파일을 다시 해시한 결과다(빠진 파일 0).
- 각 커밋 표식은 그날 해시 파일의 SHA-256을 담는다(세 날 모두 일치). 기록 실행은 세 날 모두 복구가 아닌 첫
  실행이고(`recovered False`), 코드 commit b87234a, clean, 입력 충돌 0이다.
- 호가 스냅샷은 세 날 모두 HTTP 200, `valid` true, 본문 SHA-256이 `.json`의 값과 일치한다.
- 캔들 수집본 6개는 모두 `status complete`, `candles-verify` 결과 중복 충돌·누락 구간·잘못된 값 0, `quality ok`다.
- 기록은 DDC와 기준선(B2, B3)의 E0–E2 판단·가상 체결 9셀이며, 세 날 모두 9셀에 판단과 체결 상태가 있다.
  G1은 세 날 모두 DDC `recorded true`, 문제 0이다.
- 일별 실행 종료 코드(`C:\MoneyLab-state\lt_fwd_02\logs\daily.log`): 세 날 모두 02:20 UTC(11:20 KST) 정규 실행 `exit 0`.
- 재시도 작업(14:20 UTC, 23:20 KST): 12-30, 12-31 모두 로그에 `RecorderError: the retry slot runs only when the day has
  no daily hash file; this day has one`와 `exit 1`이 남았다(그날 해시 파일이 있어 설계대로 거부, 요청 0건). 작업
  스케줄러의 "LT-FWD-02 daily retry" 마지막 결과는 `0`이다(마지막 실행 12-31 23:20 KST, 2027-01-01 읽기 확인). 01-01의
  재시도 작업(23:20 KST)은 이 기록 작성 시점에 아직 돌지 않았다.
- 요청 수: 시범 실행은 세 날 모두 3 / 40 (스냅샷 1, 일별 2), 실패 응답 0, 응답 없는 요청 0. 01-01에는 준비 수집
  5건이 더해져 그날 합계 8 / 40이다(3절).
- `lt-fwd2-status --mode trial`(미러 변수를 비운 창, 2027-01-01 02:30 UTC): 경보 0, DDC 마지막 기록일 2027-01-01, ACTIVE, 위험 NONE.
- 시범 폴더는 미러 없이 돌았다(준비 문서 3.1). 미러는 study에만 쓴다.

## 3. 준비 수집 검사 (조건 3, 사전등록 9.3)

- 구간 [2026-12-02 00:00, 2027-01-01 00:00) UTC, 기대 일봉 30개·1시간봉 720개
  (수집은 앞쪽으로 2일 여유 `READINESS_MARGIN_DAYS = 2`를 더해 [2026-11-30, 2027-01-01)을 받는다)
- dry-run(2027-01-01 02:34 UTC, 요청·파일 없음): `lt-fwd2-collect --mode study --readiness 2027-01-01 --max-pages 5 --dry-run`,
  일봉 최대 2쪽, 1시간봉 최대 5쪽, 요청 최대 7 / 40, 종료 코드 0
- 승인: 사용자 "수집 실행해"(2027-01-01 11:38 KST, 02:38 UTC), 공개 시세 요청 최대 7건, `--max-pages 5`.
- 준비 수집(2027-01-01 02:39:49–02:39:52 UTC, 실행 폴더 b87234a clean, 미러 `C:\MoneyLab-mirror-02`):
  `lt-fwd2-collect --mode study --readiness 2027-01-01 --max-pages 5`, 종료 코드 0. 요청 5건(일봉 1쪽, 1시간봉 4쪽,
  모두 HTTP 200, 예산 종류 other).
  - `raw/upbit/lt_fwd_02_candles/day_KRW-BTC_20270101T023949378462Z`: `status complete`, 일봉 32개, 누락 구간 0
  - `raw/upbit/lt_fwd_02_candles/hour_KRW-BTC_20270101T023949982528Z`: `status complete`, 1시간봉 768개, 누락 구간 0
  - 두 수집본 모두 `candles-verify` 결과 중복 충돌·누락 구간·잘못된 값 0, `quality ok`
- 검사 기록: `processed/lt_fwd_02/quality/2027-01-01/readiness_20270101T024012591542Z.json`
  (SHA-256 `f208dcad1a35c59a6060c3c1b6200c15818445aa9053c910bb70c7705eaf1be7`), commit b87234a clean,
  2027-01-01 02:40 UTC 실행(`lt-fwd2-quality --mode study --kind readiness --r-day 2027-01-01`, 종료 코드 0)
- 결과: PASS (failed 없음, refillable false). Q1 PASS(수집본 14개), Q2 PASS(일봉 기대 30, 누락 0),
  Q3 PASS(1시간봉 기대 720, 누락 0), Q4 PASS(간격 사건 0), Q6 PASS, Q7 PASS(비교 30일, 불일치 0).
- 미러 일지 사본: `C:\MoneyLab-mirror-02\lt_fwd_02\journal\quality\2027-01-01\readiness_20270101T024012591542Z.json`,
  같은 SHA-256, 바이트 일치(`cmp`). 이 파일은 첫 study 기록 실행의 해시 파일에 올라간다.

## 4. 수집 승인 (조건 4)

- 방식: `CLAUDE.md`의 상시 승인(2026-12-21 사용자 결정): Upbit 공개 시세만 읽고 API 키·주문·계좌 접근이 없는 기록기 실행.
- 시범 수집 사용자 승인: 2026-12-29 "추천대로 시작해줘"(시범, R_trial 12-29). 시범 계획 dry-run 2026-12-29.
- study 모드 준비 수집: dry-run 2027-01-01 02:34 UTC, 실행은 사용자 승인("수집 실행해", 2027-01-01 11:38 KST) 뒤 02:39 UTC(3절).
- 기록 위치: `C:\MoneyLab-state\lt_fwd_02\logs\snapshot.log`, `daily.log`, `weekly.log`

## 5. 기한 (조건 5)

시범 운영의 세 번째 성공일 2027-01-01, 이 기록의 merge 2027-01-01 (3 UTC일 안, 허용 구간 2027-01-01 ~ 2027-01-04).

## 6. 9.1·11절 확인 항목

| 확인 | 결과 |
|---|---|
| 같은 IP에서 00:59·01:10·02:20 UTC에 Upbit 공개 API를 부르는 다른 예약 프로그램 | 없음. `schtasks /query /fo LIST /v` 읽기 확인(2027-01-01 02:32 UTC경): 작업 207개 중 Upbit를 부르는 것은 MoneyLab LT-FWD-01 3개·LT-FWD-02 5개 작업뿐(나머지는 OneDrive·Edge·Chrome 도우미·오디오·전원 관리 등). 사용자 확인: 이 PC와 같은 공인 IP에서 그 시각에 Upbit를 부르는 다른 프로그램(다른 봇, 거래 앱, 시세 위젯, 다른 PC의 스크립트 등)은 "없음"(2027-01-01 11:48 KST, 02:48 UTC) |
| Upbit 요청 한도 문서 재확인 | https://docs.upbit.com/kr/reference/rate-limits. Chrome으로는 확인하지 못했다(이 세션에 브라우저 도구 없음). 2027-01-01 02:33 UTC경 웹 조회 도구로 같은 페이지를 읽어 같은 숫자를 확인했다: 시세 조회는 IP 단위, candle·orderbook 그룹 각 초당 최대 10회, Origin 헤더 요청은 10초당 1회(이 사본에는 판 표시 없음, 페이지 갱신 2026-11-25). 다른 사본(2026-12-31 16:14 UTC)은 v1.7.1 "2027년 1월 14일 적용(예정)"을 표시했고 숫자는 같다. 전제와 같아 9.1 합산을 다시 하지 않는다 |
| LT-FWD-01 candle 클라이언트 초당 4회 이하 가정 | 구현 결정 Y13(읽기 확인 완료) |
| 하루 요청 계획 dry-run | 2026-12-29 `lt-fwd2-plan`: 하루 최대 11 / 40 |
| 실제 요청 수 | 12-29 9건, 12-30 3건, 12-31 3건, 01-01 8건(시범 3 + 준비 수집 5) |

## 편차: 해시 사본(미러)을 같은 디스크에 둔다

- 기준: LT-FWD-01의 D22와 같이, 사본 폴더는 study 폴더와 다른 디스크에 두기를 권한다.
- 사실: 이 PC의 물리 디스크는 하나다(NVMe SSD 512GB, 디스크 0, 드라이브 문자는 C:만). Windows `Get-PhysicalDisk`·`Get-Partition`
  읽기 전용 확인, 2027-01-01 02:33 UTC(11:33 KST). LT-FWD-01 R 확인(2026-12-26, 12-27)과 같은 결과.
- 결정: LT-FWD-02 미러는 `C:\MoneyLab-mirror-02`(study와 같은 디스크, LT-FWD-01 미러와 다른 폴더, 구현 결정 Y1)에 둔다.
  사용자가 2026-12-30 이 폴더를 만들었다(준비 문서 3.1).
- 약점: 디스크가 손상되면 study 폴더와 사본이 함께 사라진다. 사본 폴더 자체의 삭제나 되돌림도 검사하지 못한다.
- 보완: 해시 파일, 커밋 표식, 공개 의도를 비공개 GitHub 저장소에 올리는 LT-FWD-02 해시 백업이 있다(PR #97,
  예약 작업 00:40·13:10 KST, 준비 문서 3절). 이 백업과 사본은 판정 입력이 아니며, 실패해도 기록, G1, 판정에 영향이 없다.
- 사전등록에는 사본 디스크에 대한 조건이 없어 이 편차는 조건 1–5를 바꾸지 않는다.

## 참고

- 12-29는 R_trial 당일이라 기록이 없고 00:59 스냅샷도 돌리지 않았다. 12-29의 수집본·요청 기록은 12-30 해시 파일에 나열된다.
- 남은 세 단계는 각각 따로 사용자가 결정한다(준비 문서 2.3):
  1. 이 기록의 merge (2027-01-01 23:59 UTC 전이어야 R이 유지된다)
  2. merge 뒤 같은 UTC 날짜에 `lt-fwd2-init --mode study --r-day 2027-01-01`(미러 포함)로 시작 기록 만들기
  3. 15:20 UTC 뒤·재시도 실행이 끝난 뒤 J0 00:58 UTC 전에 예약 작업을 study로 바꾸기
  2와 3은 이 PR 밖이다.
