# AGENTS.md

이 저장소(MoneyLab)에서 작업하는 Codex를 위한 안내다. 저장소 문서 사이의 관계와 Codex가 알아야 할 차이점만 적는다. 이 문서는 새 권한을 만들지 않는다.

기준: 운영 규칙 v3을 반영한 `CLAUDE.md` blob 78abf55c79f6227db47954d76c9023aeec622cd8, `docs/tasks/README.md` blob be2a39acfd8faf3d68d94c1bef9061c32032d945. 두 파일의 blob이 이 값과 달라지면 아래 "안전 핵심 요약"을 원문과 다시 대조해야 한다.

## 0. 운영 규칙 v3: Codex는 독립 리뷰어다

새 작업은 `CLAUDE.md`의 "운영 규칙 v3"을 따른다. 아래 §3 가운데 Work Order, ERRATA, Gate Authorization, BUNDLE_AUTHORIZATION에 관한 항목과 §4는 이전 작업에만 적용한다. §5의 Claude Code 전용 장치에 관한 내용은 그대로다.

- 역할: Codex는 실행 세션이 만든 PR을 read-only로 검토하는 독립 리뷰어다. 저장소를 바꾸지 않고, commit·push·PR 댓글·merge를 하지 않는다. merge 게이트(`moneylab.ops.agent_merge`)를 실행하지 않는다.
- 리뷰 범위: 요청받은 PR head의 diff와 관련 파일을 읽고, 근거(파일·줄)를 붙인 지적과 마지막 줄의 판정을 낸다. 게이트로 merge할 PR은 `APPROVE` 또는 `CHANGES_REQUESTED`이고(게이트는 정확히 `APPROVE`만 받는다), 사용자가 merge할 PR은 요청받은 형식(예: `APPROVE_FOR_USER_REVIEW`)을 쓴다. 출력에 검토한 head SHA 40자를 `Reviewed head: <SHA>` 한 줄로 적고(이 형태의 줄은 하나만), 마지막 줄의 판정은 꾸밈 없이 쓴다.
- 규칙 파일 PR: 2026-12-21부터 규칙·guard·CI·ops 파일(`src/moneylab/ops/policy.py`의 RULES)을 바꾸는 PR도 게이트가 merge한다. 이런 PR의 `APPROVE`가 곧 merge 조건이므로, guard·게이트·CI 검사를 약하게 하는 변경(우회 경로, 검사 건너뛰기, 사용자만 하는 일의 축소)을 특히 찾아 지적한다.
- 독립성: 실행 세션의 보고나 PR 본문을 검증 없이 받아들이지 않는다. 판정 기준을 바꾸자고 하지 않고, 기준과 구현의 어긋남을 지적한다.
- 맞바꾼 것: 운영 규칙 v3에서 사전등록 보장은 Codex 리뷰의 독립성과 기록에 기댄다. merge 게이트는 Codex 출력 파일과 PR 댓글의 해시 일치만 확인하고, 위조된 리뷰는 감지하지 못한다. 그래서 리뷰 출력은 원문 그대로 보존되어야 하고 Codex는 자신이 실제로 검토하지 않은 head에 판정을 내지 않는다.

## 1. 지위와 우선순위

- 이 문서는 상위 시스템·개발자 지시나 사용자의 명시적 지시를 무효화하지 않는다.
- 저장소 문서 사이의 우선순위는 `docs/tasks/README.md` §2를 따른다. 이 문서는 그 순서에 새 층을 더하지 않는다.
- 이 문서와 원문(`CLAUDE.md`, `docs/tasks/README.md`, `docs/agent_workflow.md`)이 어긋나면 원문이 앞선다. 문서 사이의 충돌을 발견하면 해석으로 메우지 않고 멈춰서 보고한다.

## 2. 작업 시작 때 직접 읽을 문서

- `CLAUDE.md`
- `docs/tasks/README.md`
- `docs/agent_workflow.md`
- 해당 task의 `docs/tasks/<TASK_ID>/WORK_ORDER.md`와 `STATUS: ACCEPTED`인 `ERRATA-<NNN>.md`

보고에는 실제로 읽은 파일의 경로와 기준(commit 또는 blob)을 적는다. "참조한다"(이 문서가 가리킨다)와 "읽고 적용했음을 확인했다"(실제로 열어 읽었다)를 구분한다. 이 문서가 원문을 가리킨다는 사실만으로 원문의 규칙이 적용되었거나 확인되었다고 보지 않는다. 읽지 못한 문서가 있으면 그 사실을 보고한다.

## 3. 안전 핵심 요약

원문을 대체하지 않는 한 줄 요약이다. 판단은 원문으로 한다.

- 사용자가 명시적으로 승인하기 전에는 실제 주문, 지갑 연결, 개인키·seed phrase 사용, 자동매매, 실거래 자금 사용을 구현하지 않는다. (`CLAUDE.md` "절대 규칙" 1)
- 비밀정보를 코드·로그·fixture·커밋에 넣지 않는다. 비밀값은 환경변수로만 받고, 출력은 `src/moneylab/core/redaction.py`를 거친다. (`CLAUDE.md` "절대 규칙" 2)
- `.env`는 커밋하지 않고 `.env.example`만 커밋한다. (`CLAUDE.md` "절대 규칙" 3)
- VPN·프록시·지역 제한 우회 기능을 구현하지 않는다. HTTP 451·403의 원인을 단정하지 않고 사실과 가설을 구분해 보고한다. (`CLAUDE.md` "절대 규칙" 4)
- API 응답 구조를 추측하지 않는다. 실제 응답(`data/raw/`)을 확인한 뒤 파서를 바꾸고, 확인하지 못한 필드는 주석에 미검증이라고 표시한다. (`CLAUDE.md` "절대 규칙" 5)
- 모든 네트워크 호출은 `src/moneylab/core/http.py`의 `HttpClient`를 통해 한다. (`CLAUDE.md` "절대 규칙" 6)
- git commit과 push는 main이 아닌 `agent/<작업명>` branch에서만 한다. main은 PR로만 바꾸고, PR merge는 `CLAUDE.md` "운영 규칙 v3"의 merge 게이트로만 한다. Codex는 merge하지 않는다. settings·guard 승인 창은 그대로다. (`CLAUDE.md` "절대 규칙" 7)
- 사전등록(`docs/research_v04_preregistration.md`, `configs/research_v04.toml`)을 바꾸면 새 study다. test split은 `research-final`로만, run당 한 번 연다. (`CLAUDE.md` "아키텍처 규칙")
- Work Order와 ERRATA는 수정하지 않는다. 계약 문제는 파일을 고치지 않고 `PROPOSED_ERRATA`로 채팅에 보고하며, 계약은 ACCEPTED ERRATA로만 바뀐다. (`docs/tasks/README.md` §5)
- `ALLOWED_FILES`는 allowlist이고, 경로의 `A`/`M` 표기가 base의 실제 상태와 다르면 멈춘다. `PROTECTED_FILES`가 allowlist보다 강하다. `docs/tasks/<TASK_ID>/**`는 항상 보호되고, 두 목록에 교집합이 있으면 Work Order는 INVALID다. 보호 해제는 새 Work Order나 ACCEPTED ERRATA로만 한다. (`docs/tasks/README.md` §7)
- 변경에는 Work Order의 gate 범위, 사용자의 Gate Authorization, 도구 권한·guard 승인이 모두 있어야 한다. 재시도도 새 승인이다. guard·hook·settings를 바꾸거나 우회하지 않는다. `git add .`, `git add -A`, `--no-verify`, amend, force push, reset, restore, stash, clean, rebase, cherry-pick을 쓰지 않는다. (`docs/tasks/README.md` §8)
- base·HEAD·tree 불일치, Work Order sha256 불일치, 범위 밖·보호 파일 변경, `ALLOWED_FILES`와 `PROTECTED_FILES`의 교집합, guard deny·권한 창 거절, 테스트 실패·에러, hard gate 불일치, 계약 모순, 상위 규칙과의 충돌, 예상하지 못한 untracked 파일이 생기면 멈추고, 고치지 않고 보고한 뒤 다음 승인을 기다린다. (`docs/tasks/README.md` §9)
- 다른 branch·worktree(미커밋·untracked 파일 포함), ignored 파일, 기존 실행 출력과 reference 산출물을 정리·삭제·덮어쓰지 않는다. 새 출력은 새 ignored 경로에 만든다. (`docs/tasks/README.md` §10)

## 4. Codex가 변경 작업을 맡을 때

그 작업의 Work Order나 사용자의 명시적 지시에 다음 세 가지가 모두 적혀 있어야 저장소를 바꾼다.

1. 실행 주체가 Codex라는 것
2. 승인 형식
3. 도구 권한 조건: `docs/tasks/README.md` §8의 세 번째 층(도구 권한·guard)을 무엇으로 충족하는지

하나라도 없으면 변경하지 않고 멈춰서 보고한다. 이 조건은 Codex의 작업을 읽기 전용으로 고정하는 규칙이 아니다.

## 5. Claude Code 전용 장치를 가정하지 않는다

- `.claude/`의 guard·hook·settings와 그 승인 창은 Claude Code용 장치다. Codex 세션에서 이것들이 실행된다고 가정하지 않는다. Codex에서의 동작은 확인되지 않았다(미확인).
- guard가 막아 주리라 기대하지 않고, 위의 규칙을 직접 지킨다.
- `docs/agent_workflow.md`는 제목대로 Claude Code 기준으로 쓰였다. 그 문서의 "권한 등급", "승인 절차", "Guard 규칙 목록"이 말하는 장치가 Codex에 적용된다고 가정하지 않는다.
- `.claude/`는 고치거나 우회하지 않는다.

## 6. 증거 표기

- 보고 값마다 실제 실행 주체(Codex, Claude Code, 사용자, CI)와 확인 방법(실행한 명령, 조회 대상)을 적는다.
- Codex가 실행한 결과는 독립 검증이 아니다. Claude가 실행했다고 쓰지 않는다.
- `docs/tasks/README.md` §11의 증거 등급과 대응시킬 필요가 있으면 그 작업의 Work Order가 정한다. 이 문서는 새 등급을 만들지 않는다.

## 7. 이 문서에 없는 것

- 프로젝트의 현재 단계와 구성: `README.md`
- CLI 명령: `src/moneylab/cli.py`의 argparse 정의
- 실행 환경: `CLAUDE.md`의 "환경" 절

이 문서는 위 내용을 옮겨 쓰지 않는다.
