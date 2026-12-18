# ERRATA-002: GUARD-PATHTOKEN-01 — CANONICAL_BASE 갱신(f081a11a)과 ERRATA-001 E2 해소

STATUS: ACCEPTED
TASK_ID: GUARD-PATHTOKEN-01
ERRATA_ID: ERRATA-002
APPLIES_TO: docs/tasks/GUARD-PATHTOKEN-01/WORK_ORDER.md (C1 92b226956f204fc3fc3fafb407e97720590d5f74, sha256 b07376329ee7a950093e9de93ffb759fe33ec9268773f9289e1d6c997ed0b3d7), ERRATA-001 (Ce 4499bd179a2ee45cedd1864b5355adbf1f33ed1e, sha256 4651ecfc2172d970533ddddd739f0b47c546d134377f5880e9a3d018fcd1fe6c)
ACCEPTED_BY: wookyu, 2026-12-18

이 파일은 불변이다. 발행(Ce2) 후 수정하지 않는다. Work Order·ERRATA-001과 충돌하면 이 ERRATA가 앞선다. 바꾸지 않은 조항은 그대로 유효하다.
이 ERRATA는 ALLOWED_FILES, PROTECTED_FILES, REQUIRED_CI_CHECKS, CI 요구 수준, B0·B1·E′·N1·N2의 정의와 바이트, 구현 커밋 3c907de7cf769f8686167b3f47fdc17fd8a63a99를 바꾸지 않는다.

## 사실 (GIT_VERIFIABLE)
- TEST-CLOCK-02는 COMPLETE다. PR #68이 merge commit f081a11a1d8518212f72a7ecd04691f23f07b8c8(parent dce0b8645800d3b287dca7950dae8c8fd2ad9a1c, 106ff7a7abebc52ba47ea3a3a3dfb62deeca0eb7, tree 6efd7edbbff410b9838578e6c36d8c472cf7b692)로 main에 들어갔고 POST_MERGE_AUDIT를 통과했다. 이 merge는 tests/test_cli_scan_fixture_offline의 시계를 conftest.NOW로 고정한다.
- dce0b864..f081a11a 변경 파일은 다음 5개뿐이다: docs/tasks/TEST-CLOCK-02/WORK_ORDER.md, docs/tasks/TEST-CLOCK-02/ERRATA-001.md, src/moneylab/cli.py, tests/test_redaction_and_cli.py, tests/test_econ_fwd_collection.py.
- 이 task의 ALLOWED_FILES 3개의 base blob은 dce0b864와 f081a11a에서 같다: .claude/hooks/guard.py 64730e02ed4e93cbbd3a19f28eb174ea84287a38, docs/agent_workflow.md e1e017dfa1ac5d16795c2a2022be8909263924e5, tests/test_agent_guard.py 8d601daf657903836155d07230ba868dd377f81d. 따라서 Work Order §1.2의 B0와 기준 시험·문서 blob은 바뀌지 않는다.
- `git merge-tree --write-tree f081a11a 3c907de7`는 충돌 없이 tree 50be73425f0664d1c436239653bc157156b0de38을 낸다. 그 tree에서 ALLOWED 3개는 3c907de의 blob(a74b62bf281ead687d779e71e73ebfbf2f2d92a0, bba3ab6126d0aae81031e34ec8adb842b2858991, 4357ef03766fdb47ed8f7008a3cc5fea9f2d685d)이고, TEST-CLOCK-02의 3개 파일은 f081a11a의 blob(9ceaaabb, 3d706121, 6d4020d6)이다.

## R1 CANONICAL_BASE 갱신
- CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c → f081a11a1d8518212f72a7ecd04691f23f07b8c8
- CANONICAL_BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959 → 6efd7edbbff410b9838578e6c36d8c472cf7b692
- 이 갱신 이후 "원격 main이 기대값"(README §3 PUSH 진입 조건)과 "원격 main = Work Order가 기대한 base"(README §13 merge 사전 검증 7)의 기대값은 f081a11a1d8518212f72a7ecd04691f23f07b8c8이다.
- B0는 계속 blob 64730e02…이다(f081a11a에서도 같은 blob). B1·E′·B2의 정의와 바이트는 그대로다. Work Order 143행의 "자동으로 바꾸지 않는다"는 이 ERRATA의 명시적 수락으로 충족한다.
- 작업 branch는 rebase·merge하지 않는다. 구현 커밋의 parent는 계속 dce0b864…이고, PR의 merge 결과는 위 merge-tree와 같은 내용이 된다.

## R2 ERRATA-001 E2 해소
- E2가 정한 해소 조건 두 가지, "시계 고정 수정을 main에 넣는 별도 task"(TEST-CLOCK-02 COMPLETE)와 "그 뒤의 기준 갱신 절차"(이 ERRATA의 R1)가 모두 충족되었다.
- PR_CI에서 REQUIRED_CI_CHECKS(pytest, windows-latest)는 그대로 필수다. test_cli_scan_fixture_offline을 포함해 어떤 실패도 E1로 허용하지 않는다. 실패하면 STOP한다.
- E1은 기존 로컬 시험 기록(FULL-003)의 분류로만 남는다. 이후 새로 하는 로컬 시험에는 적용하지 않는다.

## R3 기존 로컬 검증의 유효성 (다시 하지 않음)
- 판단: FULL-003, E2E-002를 다시 하지 않는다. 근거는 다음과 같다.
  - Work Order 147–148행 "활성화할 바이트는 시험한 B2와 같아야 한다 … 시험한 바이트, 커밋할 바이트, 활성화할 바이트 중 하나라도 다르면 STOP": B2(guard.py blob a74b62bf…)와 시험·문서 바이트는 바뀌지 않는다. 구현 커밋 3c907de도 바뀌지 않는다.
  - Work Order 143행: 기준 guard·시험·문서 blob이 문서 값과 같다(위 사실). 새 base에서 바뀐 것은 ALLOWED_FILES와 겹치지 않는 5개 파일뿐이다.
  - Work Order 528행: 기본 검사 계획(pytest 표적 3, 전체 1, ruff 1)은 수행했다. base 갱신 때 재검사하라는 조항은 없다.
  - README §3 CLEAN_COMMIT_E2E "HEAD = 구현 커밋": E2E-002가 구현 커밋 3c907de에서 이미 통과했다. Ce2는 이 ERRATA 파일 하나만 더하므로 구현 바이트를 바꾸지 않는다. CLEAN_COMMIT_E2E는 다시 하지 않는다.
- 새 base와 합친 내용(merge-tree 50be7342…)의 전체 시험은 로컬에서 하지 않는다. 그 확인은 PR_CI의 REQUIRED_CI_CHECKS가 한다. pull_request CI는 head를 main에 merge한 결과를 시험한다.
- 이 판단은 시험 실행의 면제가 아니라 기존 결과의 유효 범위 확인이다. PR CI가 실패하면 기존 규칙대로 STOP한다.

## R4 gate 순서
- Ce2(이 ERRATA 커밋, 파일 1개) → PUSH → PR_CI → MERGE → POST_MERGE_AUDIT → COMPLETE. 각 gate는 별도 승인이다.
- PUSH 진입 시 로컬 HEAD는 Ce2이고, Ce2의 parent는 3c907de7cf769f8686167b3f47fdc17fd8a63a99, Ce2의 변경 파일은 docs/tasks/GUARD-PATHTOKEN-01/ERRATA-002.md 1개(A)여야 한다.
- 운영 단계 ACTIVATION → ACTIVATION_CHECK(Work Order §9.2·§10)는 바뀌지 않는다. merge와 COMPLETE는 활성 guard를 바꾸지 않는다.
