# LT-FWD-01 준비 완료 기록 (R)

사전등록 `docs/research_lowturn_preregistration.md`(동결, sha256 `7d444efe1c1cc4e9768e5174f5678d124d884c453de7e4bc915b221fc1a500e4`)의
"판정 시작 조건과 판정 구간"이 정한 준비 완료 기록이다. 이 파일이 main에 merge된 UTC 날짜가 R이고, J0 = R + 1일
00:00 UTC다. 이 기록은 어떤 수집 권한도 만들지 않는다. 성과 수치는 적지 않는다.

- R: 2026-12-27 (이 파일의 merge 날짜, UTC). merge가 2026-12-27 23:59:59 UTC를 넘기면 R이 바뀌므로, merge 전에 새 R로
  준비 검사(조건 3)를 다시 하고 이 문서를 고친다.
- J0: 2026-12-28 00:00 UTC, 첫 판단일 D_0 = R = 2026-12-27

## 1. 구현 merge (조건 1)

- 구현 commit: `44a765ececd0199b10e81629f6798f3b10e44ec3` (PR #79 merge; PR #78 merge `92e5f9232ac4910f048d7f4306fa6712358f29e1`를 포함)
- CI: PR #79 head `7f8c97c5a4fa795f3142c73a9d6bece7aa14fc90`의 Windows `pytest` 성공
  (https://github.com/swk3169/MoneyLab/actions/runs/51519707693)
- 작성하지 않은 세션의 리뷰: Codex APPROVE, PR #79 댓글
  `CODEX-REVIEW v1 head=7f8c97c5a4fa795f3142c73a9d6bece7aa14fc90 sha256=f815146dc414cf87d6ba584c351847a3ef9b43a26531ef805f169dbe7e33589f verdict=APPROVE`
- 사전 결정: 이 commit의 `docs/lt_fwd_01_implementation_decisions.md`와 코드 동작("알려진 한계" 1)

## 2. 시범 운영 3일 (조건 2)

기록기 `C:\MoneyLab-lt-fwd-run` (commit 44a765e, clean), mode trial (DRY_RUN), study 폴더 `processed/lt_fwd_01-trial`.
경로는 데이터 폴더(`C:\MoneyLab\data`) 기준이다.

| UTC 날짜 | 호가 스냅샷 (`raw/upbit/lt_fwd_01_orderbook/<날짜>/`) | 캔들 수집본 (`raw/upbit/lt_fwd_01_candles/`) | 기록 (`records/<날짜>/`) |
|---|---|---|---|
| 2026-12-25 | `20261225T005902270206Z.body`, `.json` | `day_KRW-BTC_20261225T011002974845Z`, `hour_KRW-BTC_20261225T011008301904Z` | `run_20261225T011009626017Z.json`, `end_state_20261225T011009626017Z.json` |
| 2026-12-26 | `20261226T005906062864Z.body`, `.json` | `day_KRW-BTC_20261226T011003269021Z`, `hour_KRW-BTC_20261226T011003735311Z` | `run_20261226T011005218700Z.json`, `end_state_20261226T011005218700Z.json` |
| 2026-12-27 | `20261227T005902539183Z.body`, `.json` | `day_KRW-BTC_20261227T011003189294Z`, `hour_KRW-BTC_20261227T011003641336Z` | `run_20261227T011005073287Z.json`, `end_state_20261227T011005073287Z.json` |

| UTC 날짜 | 해시 파일 (`hashes/<날짜>/`, SHA-256) | 커밋 표식 (`hashes/<날짜>/`, SHA-256) | 나열 파일 수 / 불일치 |
|---|---|---|---|
| 2026-12-25 | `daily_hashes_20261225T011010961870Z.json` (`1f9e7c58ff5f42933253aa712b22a145dfb91098adc483e7193f711e0cfa5eb0`) | `published_20261225T011011077943Z.json` (`c326970ca60cdab832f2a9589c4adb8ded1af9fae5291344d3f24e047e272d28`) | 11 / 0 |
| 2026-12-26 | `daily_hashes_20261226T011010857311Z.json` (`b09cb9ed876b54d38fb420c512c0a52026de30b6a3d2e9f3f98dd7f82d041ef1`) | `published_20261226T011010974874Z.json` (`a1523b8c282530f23099210ffd2ee2abcfd6f1eda5c81df451dd88e3f8b46517`) | 11 / 0 |
| 2026-12-27 | `daily_hashes_20261227T011012801328Z.json` (`475d9a34dbfe833dadf750959a218ba796562b481ad2b6d466ea920406d67251`) | `published_20261227T011013247191Z.json` (`0f48e7046a9736eaa4257f9ed3bdb3c435c007ed19f474ea93849a8f19167da7`) | 11 / 0 |

- 각 날짜의 해시 파일은 그날의 호가 파일 2개, 일봉·1시간봉 수집본 파일 6개, 기록 2개, 앞 날짜의 커밋 표식 1개의
  경로와 SHA-256을 담는다(11개). 불일치 0은 2026-12-27 확인 시점에 나열된 모든 파일을 다시 해시한 결과다.
- 각 커밋 표식은 그날 해시 파일의 SHA-256을 담는다. 기록 실행은 세 날 모두 복구가 아닌 첫 실행이고(`recovered False`),
  코드 commit 44a765e, clean이다.
- 기록은 두 후보(A, B)와 기준선(B2, B3, VT)의 E0–E2 판단·가상 체결 15셀이며, 세 날 모두 15셀에 판단과 체결 상태가
  있다. B5는 사후 계산이라 일별 기록이 없다(사전등록).
- 해시 사본: `C:\MoneyLab-mirror\lt_fwd_01-trial\`에 세 날의 해시 파일·표식 사본(바이트 일치), 공개 의도 3개,
  증거 일지 사본(study 폴더와 일치)이 있다.

## 3. lookback 품질 (조건 3)

- 구간 [2026-06-10 00:00, 2026-12-27 00:00) UTC, 기대 일봉 200개·1시간봉 4,800개
- 검사 기록: `processed/lt_fwd_01/quality/2026-12-27/readiness_20261227T072613201712Z.json`
  (SHA-256 `c48e522f012131a215ce3fb5c66dbe2acb5484254525450fea7be9cbd87c2295`), commit 44a765e clean,
  2026-12-27 07:26 UTC 실행
- 결과: PASS (Q1, Q2, Q3, Q4, Q6, Q7 모두 PASS, 실패 없음). 같은 바이트의 일지 사본이
  `C:\MoneyLab-mirror\lt_fwd_01\journal\quality\2026-12-27\`에 있다. 이 파일은 첫 study 기록 실행의 해시 파일에 올라간다.

## 4. 수집 승인 (조건 4)

- 방식: `CLAUDE.md`의 상시 승인(2026-12-21 사용자 결정, PR #77 merge `e888ea3379950cf0470fefe6df4dfad4a1be3811`):
  Upbit 공개 시세만 읽고 API 키·주문·계좌 접근이 없는 기록기 실행. 44a765e의 dry-run은 2026-12-24에 보였다.
- 기록 위치: `C:\MoneyLab-state\lt_fwd_01\logs\snapshot.log`, `daily.log`

## 5. 기한 (조건 5)

시범 운영의 세 번째 성공일 2026-12-27, 이 기록의 merge 2026-12-27 (3 UTC일 안, 허용 구간 2026-12-27 ~ 2026-12-30).

## 편차: 해시 사본을 같은 디스크에 둔다 (D22)

- 기준: `docs/lt_fwd_01_implementation_decisions.md`(commit 44a765e) D22는 사본 폴더를 다른 디스크에 두기를 권하고,
  R 전에 사용자가 `MONEYLAB_LT_FWD_HASH_MIRROR`를 다른 디스크 경로로 설정한다고 적는다.
- 사실: 이 PC의 물리 디스크는 하나다(IPLEX NVMe 512GB, 디스크 0, 파티션 C:만). Windows `Get-PhysicalDisk`·`Get-Partition`
  읽기 전용 확인, 2026-12-26 13:28 KST(04:28 UTC)와 R일 2026-12-27 16:25 KST(07:25 UTC), 같은 결과.
- 결정: 사본 폴더는 `C:\MoneyLab-mirror`(study와 같은 디스크)에 그대로 둔다. 외장 디스크로 옮기지 않는다.
  결정자 사용자, 2026-12-26 13:27 KST(04:27 UTC). 같은 디스크 사용은 2026-12-24에도 사용자가 받아들였다.
- 이유: 옮기려면 사본 폴더 전체(일지, 공개 의도 포함)를 바이트 그대로 옮겨야 하고, 하나라도 어긋나면 기록 실행이
  거부된다. R 직전에 그 위험을 지지 않는다.
- 약점: 디스크가 손상되면 study 폴더와 사본이 함께 사라진다. D22대로 사본 폴더 자체의 삭제나 되돌림도 검사하지 못한다.
- 보완: R 뒤에 해시 파일, 커밋 표식, 공개 의도만 비공개 GitHub 저장소에 매일 올리는 백업을 따로 둔다(설계 초안,
  별도 승인 대상). 이 백업과 사본은 판정 입력이 아니며, 실패해도 기록, G1, 판정에 영향이 없다.
- 사전등록에는 사본에 대한 조건이 없어 이 편차는 사전등록 조건 1–5를 바꾸지 않는다.

## 참고

- 2026-12-23, 12-24의 시범 기록(commit 92e5f92)은 세지 않는다(사용자 결정 2026-12-24: 구현 commit으로 3일을 다시 돌림).
  이 두 날은 사본 폴더 설정 전이라 사본이 없고, `lt-fwd-status --mode trial`이 그 4개 파일을 "no mirror copy"로 알린다.
  시범 폴더에 그대로 남는다.
- 2026-12-25의 해시 파일이 나열하는 앞 날짜 표식은 12-24(92e5f92) 실행의 것이다.
- merge 뒤 같은 UTC 날짜에 `lt-fwd-init --mode study --r-day 2026-12-27`(사본 폴더 포함)로 시작 기록을 만들고, J0
  01:10 UTC 전에 예약 기록 작업을 `--mode study`로 바꾼다(사용자). 둘 다 이 PR 밖이다.
