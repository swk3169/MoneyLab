# Agent workflow (Claude Code)

MoneyLab에서 Claude Code 에이전트가 작업하는 규칙이다. `.claude/hooks/guard.py`, `.claude/settings.json`,
`.claude/skills/*/SKILL.md`, `tests/test_skills.py`와 함께 유지한다. guard 규칙을 바꾸면 이 문서도 같이 바꾼다
(`tests/test_skills.py`가 규칙 이름을 대조한다).

## 1. 보호 계층

| 계층 | 위치 | 강제력 | 역할 |
|---|---|---|---|
| 권한 규칙 | `.claude/settings.json` `permissions` | Claude Code가 강제 | 경로·명령 접두어 단위 allow/ask/deny |
| Guard hook | `.claude/hooks/guard.py` (PreToolUse) | Claude Code가 강제, fail-closed | 명령 텍스트·경로를 보고 deny/ask/pass |
| 저장소 테스트 | `tests/test_repo_hygiene.py`, `tests/test_agent_guard.py`, `tests/test_skills.py` | pytest·CI | frozen 해시, 위생, guard 회귀, Skill 일관성 |
| Skill 절차 | `.claude/skills/*/SKILL.md` | 에이전트가 따름 (강제 아님) | 순서, 검증 기준, 실패·복구 절차 |

강제력이 있는 것은 위 두 줄(권한 규칙, guard)뿐이다. Skill 문서는 절차이고 보안 경계가 아니다.
Skill이 "승인 필요"라고 적어도 guard나 권한 규칙이 ask를 내지 않으면 승인 창은 뜨지 않는다.
그래서 Skill 명령에는 아래 등급 태그를 달고, `tests/test_skills.py`가 태그와 실제 guard 판정이 일치하는지 검사한다.

guard는 명령을 텍스트로 매칭하는 한 계층이다. 실행 중에 조립되는 경로와 디스크에 먼저 쓴 스크립트는 보지 못한다
(`tests/test_agent_guard.py`의 strict xfail 2건). 그 공백은 권한 규칙과 해시 고정 테스트가 메운다.

## 2. 권한 등급

| 태그 | 이름 | guard 판정 | 실행 방식 | 예 |
|---|---|---|---|---|
| `[A]` | 자동 | pass, 권한 규칙 ask/deny 없음 | guard 승인 없이 실행(settings allow 목록 밖의 명령은 Claude Code 권한 모드에 따라 확인 창이 뜰 수 있다) | `git status`, `git diff`, `pytest`, `record-verify`, `replay-check`, `research-build --dry-run`, `research-stats`, `w32tm /query`, `powercfg /a`, 운영 규칙 v3의 일상 단계(`git commit`, `git push origin agent/<name>`, `gh pr create/edit/comment/ready`, 아래 §3a), merge 게이트 `python -I -m moneylab.ops.agent_merge` |
| `[B]` | 승인 (강제) | ask, 또는 pass지만 권한 규칙 ask | 승인 창에서 사용자가 승인 | live `record`, fixture `record --provider upbit` (권한 규칙 ask), 정식 `research-build`, `research-final`, `agent/` 밖 branch로의 push, heredoc·명령 치환이 든 commit, `git reset --soft`, `git revert`, `pip install`, `.claude/`·`.github/`·`CLAUDE.md` 수정 |
| `[B-skill]` | 승인 (절차) | pass, 권한 규칙 ask/deny 없음 | 에이전트가 먼저 묻고 사용자가 대화로 승인 | `git add -- <경로>` (index만 바뀌고 되돌릴 수 있음) |
| C | 금지 | deny | 실행하지 않음. Skill에 넣지 않음 | force push, main 직접 push, `git add -A`/`.`, `--no-verify`, `git clean`, `reset --hard`, 직접 merge(`gh pr merge`, merge API), `C:/MoneyLab-state` 쓰기, 시계·레지스트리·전원 변경, raw·locked·frozen 파일 변경, 키·주문 관련 문자열 |

C 등급은 태그가 없다. Skill 코드 블록에 deny 명령이 하나라도 있으면 테스트가 실패한다.

## 3. 승인 절차

1. `[B]`·`[B-skill]` 단계 전에 한 줄로 알린다: 무엇을 실행하는지, 무엇이 바뀌는지, 되돌리는 방법.
2. 승인 창(`[B]`)이나 대화(`[B-skill]`)에서 사용자가 승인한 경우에만 진행한다.
3. 거절되면 멈추고 보고한다. 같은 결과를 내는 다른 명령으로 돌아가지 않는다.
4. 승인은 그 한 번의 실행에만 유효하다. 재시도, 다른 인자, 다음 run은 새로 승인받는다.
5. guard가 deny하면 우회하지 않는다 (변수로 경로 조립, 스크립트 파일 경유, 인코딩 등). 오탐이면 `incident`로 보고하고
   정책 변경은 사용자가 결정한다.
6. `research-final`은 run당 한 번이다. 실행 전에 manifest로 test가 열리지 않았는지 확인하고, 실패해도 자동 재시도하지 않는다.
7. 사전등록(`docs/research_v04_preregistration.md`, `configs/research_v04.toml`)을 바꾸면 새 study다. Skill은 이를 바꾸지 않는다.
8. 운영 규칙 v3부터 PR 생성·수정·댓글은 `[A]`이고, merge는 아래 §3a의 merge 게이트로만 한다. 에이전트의 직접
   merge(`gh pr merge`, `gh api …/pulls/<N>/merge`)는 `merge-direct` deny다. 이전 작업 기록의 v1.2 Work Order 절차
   (`docs/tasks/README.md` §13)는 그 기록에만 남는다. `[A]`는 guard가 pass하고 settings에 ask·deny가 없다는 뜻이다.
   settings의 allow 목록에 없는 명령이 실제로 확인 창 없이 실행되는지는 Claude Code의 권한 모드에 달렸다.
   `git diff`·`git fetch`·`git log`·`git show`는 출력 파일·외부 프로그램 옵션(`--output`, `--ext-diff`,
   `--upload-pack` 등)이 있어 allow 목록에 넣지 않는다(2026-12-22 사용자 결정). 이들의 특이한 표기를 guard가
   놓쳐도 권한 모드의 확인 창을 한 번 더 거친다.
9. v1.3 `BUNDLE_AUTHORIZATION`(docs/tasks/README.md §14) 안에서도 `[B]` 명령은 gate당 1회이고 승인 창에서 다시 승인받는다. BGA는 settings·guard 승인 창을 대신하지 않는다. 묶음 안에서 재실행할 수 있는 것은 `[A]` 명령뿐이다.

## 3a. 운영 규칙 v3: 일상 단계, merge 게이트, 동결, 판정 실행

일상 단계(guard pass). 다음 형태를 `&&`로만 이은 Bash 명령은 `git-commit`·`git-push`·`github` 승인 규칙을 건너뛴다.
다른 deny와 보호 경로 검사는 그대로 적용된다.

- `cd <dir>`, `git add [--] <경로>…`(글자 그대로의 경로만: 옵션, `:`로 시작하는 pathspec, `.`·`..`·빈 경로 성분, glob 없음),
  `git commit [-q|--quiet] [-m <msg>|-F <file>|--message=…|--file=…]…`
  (닫힌 문법: 그 밖의 옵션·결합 옵션·pathspec이 있으면 일상 단계가 아니다), `git push [-q] [-u] origin agent/<name>`
  (refspec·여러 branch 없음), `gh pr create|edit|comment|ready …`(bare `gh`만, 허용 목록 문법: create는 `--title`·`--body`·
  `--body-file`·`--base`·`--head`·`--label`(짧은 형태 포함)과 `--draft`, edit는 `--title`·`--body`·`--body-file`·
  `--add-label`·`--remove-label`, comment는 `--body`·`--body-file`, ready는 옵션 없음. 값은 다음 단어나 `--긴이름=값`으로만
  받고, PR 번호는 하나까지(create는 없음). `-Bmain`처럼 붙인 짧은 값, `--repo`, `--edit-last`·`--delete-last`, 그 밖의
  옵션이 있으면 일상 단계가 아니다)
- `&&`는 앞뒤가 공백인 독립 토큰만 연산자로 본다. `a&&b`처럼 붙은 `&&`, 따옴표 안의 `&&`, 그 밖의 `&`가 있으면 일상
  단계가 아니다.
- 따옴표 밖에 `;`·파이프·redirect·`$`·백틱·백슬래시·괄호·중괄호·`*`·`?`·`[`·`]`·`~`·줄바꿈이 있으면 일상 단계가 아니다. 즉 heredoc이나
  명령 치환이 든 commit은 계속 `git-commit` ask다. 예외는 마지막 단계가 `gh pr …`이고 그 인용 heredoc 본문 하나만 붙은
  경우다(아래 "GitHub CLI"의 게시 본문 분리 조건을 그대로 쓴다).
- PowerShell 도구 호출과 `gh.exe`·절대 경로 gh 표기는 일상 단계로 보지 않는다.

merge 게이트(`python -I -m moneylab.ops.agent_merge --pr <N> --head <40자 SHA> --codex-output <파일>`. `-I`로 현재
디렉터리와 `PYTHON*` 환경 변수가 import 경로에 끼지 않게 한다. 게이트는 `git`·`gh`를 PATH의 절대 경로로 실행하고 현재
디렉터리의 실행 파일은 쓰지 않는다):

1. G1: `python -I`(격리 모드)로만 실행된다(아니면 종료 코드 2). 인터프리터와 설치 환경은 신뢰 전제다. 깨끗한 checkout에서 실행한다(추적 변경·미추적 파일 없음, git 대체 ref `refs/replace/*` 없음. 게이트의 모든 git
   호출은 `--no-replace-objects`로 대체 객체를 끈다). `origin`은 GitHub 저장소의 정해진 형태
   (`https://github.com/swk3169/MoneyLab`, `git@github.com:swk3169/MoneyLab`, `ssh://git@github.com/swk3169/MoneyLab`,
   `.git` 생략 가능)여야 한다. main을 `refs/remotes/origin/main`으로 받아 그 SHA가 GitHub API의 main과 같아야 하고, HEAD가
   그 SHA여야 한다. 실행 중인 게이트 모듈 3개(`agent_merge.py`, `policy.py`, `freeze_check.py`)가 그 checkout의
   `src/moneylab/ops/` 파일이어야 하고, 그 모듈과 두 패키지 `__init__.py`의 디스크 내용이 HEAD의 blob과 같아야 하며
   (게이트가 디스크 바이트를 직접 해시한다. clean filter는 적용하지 않고 CRLF 줄끝만 허용한다), assume-unchanged·skip-worktree로 `git status`에서 숨긴 파일이 없어야 한다. 이 commit이 이후 검사의 base다. 이후의 git 호출은 하위 폴더에서 시작했더라도
   저장소 최상위에서 하고, diff는 `--no-relative`로 최상위 기준 경로를 받는다.
2. G2: PR이 OPEN, main 대상, draft 아님, `mergeable == MERGEABLE`, head SHA가 `--head`와 같다.
3. G3: 그 head에 대해 이 PR이 main을 대상으로 할 때(run의 `pull_requests[].base.ref == main`) `pull_request` 이벤트로
   실행된 `.github/workflows/ci-tests.yml` run 중 가장 최근 것(생성 시각, 재시도 번호 순)이 완료되었고, 그 run의 `pytest`
   job이 정확히 하나이며 `success`이고, 그 job의 `Freeze check`로 시작하는 단계가 정확히 하나이며 `success`다. 진행 중이면
   실패다. 그 run이 이 PR에 대해 적은 base SHA가 하나의 40자 SHA가 아니면(없음, 잘림, 서로 다름) 실패다. run이나 job
   목록이 한 페이지(100개)를 넘으면 다 볼 수 없으므로 실패다. 대상을 다른 branch에서 main으로 바꾼 PR은
   main 대상 run이 새로 있어야 한다. 한계: 그 run은 base보다 오래된 main commit에 대해 돌았을 수 있다(run의 base SHA는
   ops log의 `ci_base`에 남긴다). G5는 현재 base와의 merge 결과를 보지만, 그 결과에 대해 CI를 다시 돌리지는 않는다.
4. G4: `--codex-output` 파일에 `Reviewed head: <40자 SHA>` 줄이 정확히 하나 있고(Markdown `*`·백틱은 무시) 그 SHA가
   head이며, 마지막 비어 있지 않은 줄이 앞뒤 공백을 뺀 그대로 `APPROVE`다(`**APPROVE**` 같은 꾸밈은 실패). 본문의 다른 곳에
   나온 SHA(비교 대상 commit 등)는 검토한 head로 보지 않는다. PR 댓글 중 본문이 `CODEX-REVIEW`로 시작하는 것을 생성 시각 순으로 보아 가장 최근 것이 정확히
   `CODEX-REVIEW v1 head=<SHA> sha256=<파일 SHA-256> verdict=APPROVE` 한 줄이어야 한다. 형식이 어긋난 최신 기록, 다른 head,
   다른 해시, `APPROVE` 아닌 판정(`APPROVE_FOR_USER_REVIEW` 포함)은 실패다. 그래서 게이트로 merge할 PR의 Codex 리뷰는
   `Reviewed head: <SHA>` 줄을 쓰고 마지막 줄을 꾸밈 없는 `APPROVE` 또는 `CHANGES_REQUESTED`로 내도록 요청한다.
5. G5: base에 head를 합친 결과(`git merge-tree --write-tree`)와 base의 차이가 raw·locked·`.env*` 경로, 링크·submodule,
   리뷰가 읽을 수 없는 바이너리·컴파일 파일(`.exe`·`.com`·`.dll`·`.pyd`·`.pyc`·`.pyo`·`.so`·`.so.N`, `__pycache__` 경로.
   삭제는 허용. 판정은 이 이름 목록으로 하며 내용을 보지 않는다. 다른 이름의 바이너리(예: `assets/model.bin`)는 G5가
   거르지 않고, 리뷰가 읽을 수 없다는 점을 Codex 리뷰가 지적해야 한다), base에 이미 있는 사전등록을 건드리지 않는다. 아래 규칙 파일(`policy.RULES`)은 사용자 결정(2026-12-21)에
   따라 다른 파일과 같은 검사(CI 필수 job, 그 head에 대한 새 독립 Codex `APPROVE`, G1–G5)로 게이트가 merge하고, 기록과
   `AGENT-MERGE v1` 댓글의 `rule_files`에 이름을 남긴다. 규칙 파일 목록(`.claude`, `.github`, `CLAUDE.md`,
   `AGENTS.md`, `docs/agent_workflow.md`, `docs/tasks`, `src/moneylab/ops`, 게이트보다 먼저 실행되는
   `src/moneylab/__init__.py`, guard·skills·hygiene·게이트 테스트, `pyproject.toml`, 루트의 `requirements*.txt`, `.gitignore`,
   pytest가 `pyproject.toml`보다 먼저 읽는 루트 설정 파일(`pytest.ini`, `.pytest.ini`, `pytest.toml`, `.pytest.toml`,
   `tox.ini`, `setup.cfg`. 필수 CI가 고르는 테스트를 줄일 수 있다), 다른 CI 도구의 대체 설정(`mypy.ini`, `.mypy.ini`,
   `ruff.toml`, `.ruff.toml`, `.coveragerc`. 하위 디렉터리의 ruff 설정은 필수 lint가 `--config pyproject.toml`로
   무시한다), CI가 루트에서 `python -m`으로 시작하는 도구를 가릴 수 있는 루트의 `.py`
   모듈(`coverage.py`, `conftest.py` 등)과 루트 바로 아래 패키지의 `__init__.py`,
   `.gitattributes`(어느 깊이의 `.gitattributes`·`.gitignore`도), 위치와 관계없이 `.exe`·`.com`·`.bat`·`.cmd`·`.dll`·`.pth` 파일과 import가 `.py` 대신 읽을 수 있는
   컴파일 파일(`.pyd`·`.pyc`·`.pyo`·`.so`, `__pycache__` 경로), Python이 시작할 때 스스로 읽는
   `sitecustomize`·`usercustomize`(파일·패키지), import 경로인 `src/` 바로 아래의 `moneylab` 밖 항목)이다. raw는 `data/raw`·`locked` 경로 성분·
   어느 경로 성분이든 `.env*`(`.env.example` 제외)인 경로이고, 링크·submodule은 새 쪽이든 원래 쪽이든 본다(diff는 `--no-relative`와 `--ignore-submodules=none`으로 설정과 무관하게 전부 본다). 사전등록 이름은
   대소문자를 무시한다. 보호
   디렉터리는 그 이름의 항목 자체도 보호된다. 새 사전등록 추가(상태 `A`, 일반 파일, base에 없음)는 허용된다. 깨끗하게
   합쳐지지 않으면 실패다. 목록은 `src/moneylab/ops/policy.py`가 정한다.
6. 모두 통과하면 main을 다시 받아 로컬 `refs/remotes/origin/main`과 GitHub의 main이 모두 base와 같은지 확인하고, `gh pr merge <N> --merge --match-head-commit <SHA>`로
   merge한 뒤 MERGED 상태와 merge commit을 확인하고 `C:/MoneyLab-state/ops_log.jsonl`에 한 줄을 더하고 PR에
   `AGENT-MERGE v1` 댓글을 단다. ops log 위치는 명령줄로 바꿀 수 없다. MERGED인데 merge commit SHA가 없으면 기록하지 않고
   종료 코드 3이다. `--dry-run`은 검사만 한다. 종료 코드: 0 merge(또는 dry run 통과), 1 merge 안 함(검사 실패·
   판단 불가), 2 merge 안 함(merge 시도 전 내부 오류), 3 merge를 시도했으나 결과나 기록이 확인되지 않음(PR을 직접 확인하고
   게이트를 그대로 다시 돌리지 않는다).

동결: 새 사전등록을 추가한 PR을 게이트가 merge하면 그 파일은 동결된다(기록의 `freeze` 필드). 이후 guard는
origin/main에 있는 사전등록 파일 쓰기를 `prereg-protected` deny로 막고, CI 필수 job `pytest`의 freeze check 단계는 base에
있던 사전등록의 수정·삭제·이름 변경(대소문자만 바꾼 추가 포함)과 링크·submodule인 새 사전등록을 실패로 만든다. 이 단계는
PR의 코드가 아니라 base commit의 `src/moneylab/ops`를 임시 폴더에 꺼내, 그 폴더에서 격리 실행한다(`python -I`, PR 설치 전,
git은 checkout 밖 PATH의 절대 경로, 저장소는 `--repo`로 지정). base에 검사 코드가 아직 없을 때(이를 도입하는 PR)만 PR의
사본을 쓴다. 한계: 이 단계를 정의하는 workflow 파일 자체는 PR이 바꿀 수 있는 파일이고, 규칙 파일 PR도 게이트가
merge한다(2026-12-21). 그래서 게이트는 CI 단계를 믿지 않고 G5에서 동결 판정(base에 있는 사전등록의 변경·삭제 거부)을
origin/main의 게이트 코드로 직접 다시 하며, 이 단계가 실제로 실행되어 성공했는지도 확인한다(G3). workflow를 PR과 무관하게 강제하는
것은 서버 쪽 설정(보호된 필수 workflow)만 할 수 있다. 규칙 파일 PR의 안전은 CI, 독립 Codex 리뷰, 기록에 기댄다.
guard·게이트를 약하게 하는 PR도 리뷰가 `APPROVE`하면 merge된다는 점이 이 결정의 남은 위험이다. 게이트의 사전등록 이름 범위(`policy.py`의
`docs/research_*_preregistration*.md`, `configs/research_*.toml`, `configs/bt4_*.toml`)는 guard의 `prereg-protected`보다
넓다(초안 등 접미사 포함). 게이트가 더 엄격한 쪽이다.

판정 실행: 사전등록이 정한 구간만 `--dry-run`으로 먼저 보이고 `--max-pages`를 지정해 수집한다. 판정은
`C:/MoneyLab-state/<study>/`의 run-once 표식 아래 한 번만 실행하고, 산출물을 봉인(읽기 전용, SHA256SUMS)한 뒤 읽어
보고하며, PR에 `JUDGMENT-RUN v1` 댓글을 단다. 실패한 판정은 재실행하지 않고 사용자에게 넘긴다. `C:/MoneyLab-state`는
러너와 게이트만 쓴다(파일 도구 쓰기는 `run-state` deny, 명령은 `protected-path` 대상).

사용자만 하는 일: 데이터 삭제, test split 열기(`research-final` 밖), 판정 재실행, 동결된 사전등록 변경, 페이퍼·실거래
전환, 그리고 활성 guard 파일을 세션 루트 worktree에 복사하는 일(권한 창이 Claude의 복사를 막는다). 규칙·guard·CI·ops
파일을 바꾸는 PR의 merge는 2026-12-21부터 게이트가 한다. 실제 주문, API 키, 실거래 자금, 지갑 연결은 어떤 승인으로도 하지 않는다.

맞바꾼 것(trade-off): 사전등록 보장은 이제 사용자의 merge가 아니라 Codex 리뷰의 독립성과 기록(PR 댓글, ops log, CI)에
기댄다. 게이트는 Codex 출력 파일과 PR 댓글의 일치만 확인하며, 위조된 Codex 리뷰(파일과 댓글을 함께 꾸민 경우)는 감지하지
못한다. G1–G5는 merge 시점의 상태 검사다. merge 직전 base 재확인과 `--match-head-commit`이 그 사이의 변경을 좁히지만,
마지막 확인과 GitHub의 merge 사이의 짧은 구간은 서버 쪽 branch 보호만 덮는다.

guard의 직접 merge 차단(`merge-direct`)은 문자열 규칙이다. `gh … pr merge`(전역 옵션 포함), REST `…/pulls/<번호>/merge`·
`…/merges`, GraphQL `mergePullRequest`·`enablePullRequestAutoMerge`·`mergeBranch` 문자열을 `gh api`와 HTTP 클라이언트
(`curl`, `wget`, `http`, `Invoke-WebRequest`·`iwr`, `Invoke-RestMethod`·`irm`) 모두에서 막는다. main ref 쓰기
(`…/git/refs/heads/main`), GraphQL `enqueuePullRequest`·`updateRef`·`updateRefs`·`deleteRef`·`createRef`·`createCommitOnBranch`도
같다. `gh … pr merge`는 `gh`와 `pr merge` 사이에 저장소 옵션(`-R x`·`-Rx`·`--repo`)만 있을 때로 보고, 따옴표로 감싼 한 단어
(`gh pr "merge"`)도 명령이다. 따옴표 안의 문장(공백이 있는 제목·본문·커밋 메시지)은 명령으로 읽지 않지만, `$(…)`·백틱·변수가
있는 문자열과 `bash -c`·`pwsh -Command`·`eval`·`xargs`·`find -exec` 등이 실행할 문자열은 명령으로 읽는다. 질의를 파일로 넘기는
`gh api graphql -F query=@file`처럼 명령 텍스트에 mutation 이름이 없는 형태는 `github` ask로만 남는다.

## 4. Guard 규칙 목록

이름은 guard 거부·승인 메시지의 `[rule]`에 나온다.

- 명령 deny 규칙 (`DENY_RULES`): `clock`, `registry`, `power`, `git`, `trading`, `env`, `exec`, `hooks`, `merge-direct`
- 명령 ask 규칙 (`ASK_RULES`): `git-commit`, `git-push`, `git-history`, `git-config`, `git-add-broad`, `git-write`,
  `github`, `deps`, `schedule`, `recursive-delete`, `basetemp`
  - `git-add-broad`: `git add`에 옵션(`-u`, `-p`, `--update` 등), `.`·`..` 경로 성분(`./`, `././`, `x/..`), `:`로 시작하는
    pathspec, glob이 있는 경우. `git add .`·`-A`·`--all`은 그대로 `git` deny다.
  - `git-write`: 읽기처럼 보이지만 쓰거나 프로그램을 실행하는 git 명령. `git -c <설정>`, `--upload-pack`·`--receive-pack`·
    `--exec`·`--ext-diff`·`--textconv`·`--prune`·`--prune-tags`, 로컬 ref로 받는 `git fetch <원격> <a>:<b>`(URL 제외),
    `git fetch`의 짧은 옵션 `-p`·`-P`·`-f`·`-u`(묶음 포함)와 `--force`·`--update-head-ok`·`--refmap`·`--recurse-submodules`.
    옵션 바로 뒤의 셸 연산자(`;`·`&&`·`|`)도 공백처럼 옵션의 끝이다. `git … --output`(git이 파일을 직접 씀)과 원격 ref를
    직접 쓰는 `git send-pack`·`git http-push`는 `git` deny다. `git commit`의 `-m`·`--message` 메시지는 명령으로 읽지 않지만,
    `-`로 시작하는 메시지는 옵션일 수 있어(`-m -m "--no-verify"`) 그대로 검사한다.
  - 문자열 규칙 옆에 git 인자 검사가 하나 더 있다. 셸 줄을 따옴표를 지키며 단순 명령으로 나누고(연산자·리다이렉트·괄호·
    백틱 경계), git 전역 옵션을 건너뛰어 실제 하위 명령과 인자를 본다. 모르는 전역 옵션, `-c`·`--config-env`,
    `git update-index`·`git bundle`은 `git-write` ask다. main·`master`로의 push, force·`--mirror`·`--all`·`--prune` push,
    `send-pack`·`http-push`, `--output`(git이 받는 줄임 `--out` 포함. `-m` 메시지와 `--` 뒤 경로는 제외), `git archive -o`,
    `git format-patch -o`, commit의 `-n`·`--no-verify`·`--amend`(줄임 포함)는 `git` deny다.
  - `git-history`에 `git replace`가 들어간다.
  - `env`(명령): 경로 구분자·`=`·`:`(예: `HEAD:.env`)·따옴표 뒤의 `.env*` 이름. 정확히 `.env.example`만 제외한다. 파일
    도구의 `env`는 경로의 어느 성분이든 `.env*`이면(정확히 `.env.example` 제외) deny다.
- 경로 규칙: `locked`, `protected-path`, `protected-word` (deny), `inline-code`, `untracked-script`, `rule-file` (ask)
  - `protected-path`에는 보호 경로를 대상으로 한 pytest 보고서 옵션(`--junitxml`, `--log-file`, `--report-log`, `--html`,
    `--debug` 등)과 pytest 설정 덮어쓰기(`-o`·`--override-ini` `key=<보호 경로>`, 예: `log_file=`)도 들어간다.
  - `rule-file`: 쓰는 대상이 G5 규칙 경로이면 ask다. 쓰는 대상은 셸 리다이렉트(`>`, `>>`, `2>`, `tee`, `Out-File`,
    `Set-Content`, `Add-Content`)의 대상, pytest 보고서 옵션과 `-o`·`--override-ini`의 값, 그리고 파일 변경 명령(`cp`,
    `sed`, 명령 자리에 온 `install`(옵션 형태와 관계없이, `VAR=값`이나 `env`·`sudo`·`doas`·`command`·`exec`·`nohup`·
    `nice`·`ionice`·`time`·`timeout`·`stdbuf` 뒤도 그 옵션과 값(`env -u FOO`, `nice -n 5`)에 관계없이 명령 자리. 값을
    받는 옵션(`-u`·`-n`·`-s` 등)의 값은 실행 파일로 보지 않는다(`env -u PYTHON install`). 그
    사이에 `npm`·`pip`·`make`·`apt` 같은 패키지 관리자 실행 파일이 먼저 오면 아니다. `/usr/bin/install`처럼 경로가
    붙은 `install`도 같다) 등)과 `git checkout`·`git checkout-index`·`git read-tree`가
    있는 단순 명령의 인자다(패키지 관리자의 `pip install`·`npm install`·`make install`은 아니다). `>|`와 bash의 `>& 파일`
    (`>&파일`)도 리다이렉트다. `>&2`·`2>&1`·`>&-`처럼 숫자나 `-`만 오는 것은 파일 쓰기가 아니다. 판정은 `>&` 뒤 대상만 본다
    (`HEAD~1>&파일`의 `1`은 bash에서 앞 단어의 일부이므로 파일 쓰기다). 리다이렉트 대상에 glob 문자(`*`·`?`·`[`)가
    있으면(`> CLAUDE.*`) guard가 펼치지 않으므로 규칙 파일일 수 있다고 보고 ask다. Bash 명령에 백슬래시가 있으면
    Bash가 푸는 대로(따옴표 밖의 `\X`는 `X`, 큰따옴표 안은 `\$`·`` \` ``·`\"`·`\\`만) 한 번 더 검사하고 더 엄격한
    판정을 쓴다(`> CLAUDE\.md`는 `CLAUDE.md`에 쓴다). `$'…'`·`$"…"`도 따옴표로 읽는다(`> $'CLAUDE.md'`). guard가 풀지
    않는 `$'…'` 안의 escape(`$'CLAUDE\x2emd'`)가 있는 명령이 파일을 쓰면 ask다. 작은따옴표 밖의 줄 이어짐
    (백슬래시 + 줄바꿈)도 Bash처럼 지운다(`> \⏎CLAUDE.md`). Windows 대체 스트림 접미사(`CLAUDE.md::$DATA`,
    `x.md:s`)는 그 앞 파일 이름으로도 판정한다. 이 다시 읽기는 쓰는 경로 규칙에만
    쓰고, 스크립트 추적은 입력한 그대로 읽는다. 따옴표 안의 공백(과 `\ `)과 셸 연산자
    문자(`&`·`;`·`|`·`(`·`)`·`<`·`>`)는 대상을 나누지 않는다. 상대 경로는 명령이 돌 수 있는 모든 디렉터리에서 풀어
    저장소 안으로 돌아오면(`../<이 worktree>/coverage.py`) 그 저장소 경로로 판정한다. 그 디렉터리는 작업 디렉터리에서
    시작해 쓰기 앞에 있는 `cd`·`pushd`·`popd`(와 PowerShell `Set-Location`·`Push-Location`·`Pop-Location`)를 차례로 풀어
    얻는다(상대 `cd`는 바로 앞 디렉터리 기준, `popd`는 짝이 되는 `pushd` 앞 디렉터리로, 짝이 없으면 위치를 알 수 없음).
    Git Bash 표기 `/c/x`는 `C:/x`로 읽는다(모든 드라이브. `cd /d/a/x`는 `D:/a/x`이고, 따로 떨어진 `/d`만 cmd.exe의
    드라이브 전환 옵션이다). `env -C DIR`·`env --chdir[=]DIR`(묶음 `-iC`, 줄임 `--chd=`) 뒤의 명령은 DIR에서도 돈다고
    본다. `builtin cd`·`command cd`도 `cd`이고, 따옴표 밖 줄바꿈은 `;`처럼 명령을 나눈다. 같은 단어가 여러 번 나오면
    나온 자리마다 디렉터리를 구해 모두 본다. `~+`는 현재 디렉터리, `~-`·`~N`(디렉터리 스택)은 위치를 알 수 없는
    디렉터리로 읽는다. 다른 등록 worktree 안의 경로(`C:/MoneyLab/coverage.py`)는 그 worktree 루트 기준으로도 판정해
    루트 전용 규칙(루트 `.py`, 루트 패키지)을 적용한다(`git worktree list`가 실패하면 뒤쪽 경로 규칙만).
    중괄호 확장(`{a,b}`)은 각 대안을 판정하고, 파일 변경 명령의 인자에 있는 glob은 실제 있는 파일과 맞춰 본다(디렉터리를
    알 수 없으면 ask. 대소문자를 구분하는 파일 시스템(Linux)에서도 대소문자 무시로 맞추고, 거기서 대괄호 범위(`[a-f]`)는 ask다). guard가 다 세지 않는 확장은 ask다: 대안 64개 초과, glob 일치 200개 초과, 중첩·16개 넘는 중괄호,
    순열(`{a..z}`), POSIX 문자 클래스(`[[:alpha:]]`), 아주 긴 단어. glob·중괄호가 든 `cd`·`env -C` 대상(`cd doc*`)은 위치를
    알 수 없는 디렉터리다. `patch`(명령 자리)의 파일 인자, `curl -o`·`--output`, `wget -O`·`--output-document`의 대상도
    쓰는 대상이다. `cd X &&` 뒤 명령은 X에서만
    돌므로 X만 본다. `cd X;`·`||`·`|` 뒤는 `cd`가 실패하거나 다른 프로세스에서 돌 수 있어 이전 디렉터리와 X를 모두 본다.
    쓰기 앞에 괄호·중괄호가 있으면 줄에 나온 모든 디렉터리를 본다. 어느 하나에서라도 규칙 파일이면 ask다. 위치를 알 수
    없는 `cd`(`$VAR`, `~`, `-`) 뒤의 상대 경로 쓰기는 ask다. 성분 이름이 `.`이나 공백으로 끝나면
    (Windows는 `CLAUDE.md.`를 `CLAUDE.md`로 연다) 무엇이든 `rule-file` ask다. 파일 도구의 쓰기도 같다. 대상의 `.`·`..` 성분을 먼저 풀고, 그 경로가
    보호 경로이면 `protected-path`, `.git` 성분이 있으면 `raw-or-git` deny다. 아니면 게이트의 G5 분류
    (`src/moneylab/ops/policy.py`)를 guard에 옮긴 `g5_rule_path`로 판정한다. 절대 경로나 다른 worktree 경로는 뒤쪽 경로
    성분으로 판정하고, 루트에서만 성립하는 규칙(루트 `.py`, 루트 패키지)은 명령의 `cd`·작업 디렉터리로 저장소 안
    위치를 알 때나 절대 경로가 이 저장소 루트 아래일 때만 쓴다. 두 분류가 같은지는 `tests/test_agent_guard.py`가 검사한다. 파일 도구의 편집은 PR 작업이라 막지
    않는다. 그 PR은 게이트의 같은 검사(CI, Codex `APPROVE`)를 거쳐 merge된다.
  - `git checkout`이 경로를 되돌릴 수 있는 형태(패턴, `.`, `:` pathspec, 있는 경로, 브랜치처럼 보이지 않는 단어,
    `<tree-ish> <경로>`처럼 인자가 둘 이상인 경우)와 로컬 변경을 버리거나 섞는 옵션(`-p`·`-f`·`-m`, `-qp`·`-qf` 같은
    묶음, `--patch`·`--force`·`--merge`)은 ask다. 규칙 이름은 대부분 `git-write`이고, 긴 옵션 `--force`·`--merge`는
    그보다 앞선 문자열 규칙 `git-history`(`merge`·`reset` 등)가 먼저 잡아 `git-history`로 나온다. 결과는 같은 ask다.
    브랜치 전환은 `git switch`를 쓴다(`git checkout main`,
    `git checkout agent/x`, `git checkout -`, `-b`·`-qb`는 그대로 pass). `git switch`도 로컬 변경을 버리거나 섞는 형태
    (`-f`·`--force`·`--discard-changes`·`-m`·`--merge`, `-qf` 같은 묶음)는 `git-write` ask다.
    `git pull`은 옵션(`--rebase`·`--ff-only`·`--squash` 등)과 관계없이 작업 트리에 merge·rebase하므로 `git-history`
    ask다. 원격 상태는 `git fetch` 뒤 `git log`·`git diff`로 본다.
  - git은 긴 옵션의 모호하지 않은 앞부분을 받는다(`--upload-p`는 `--upload-pack`). 프로그램을 실행하거나 ref를 지우는
    옵션(`--upload-pack`, `--receive-pack`, `--exec`, `--ext-diff`, `--textconv`, `--prune`), `git fetch`의 강제·갱신 옵션,
    `git switch`의 위 옵션은 그 앞부분(대시 뒤 2자 이상, switch는 1자 이상)도 같은 ask다. 실제 옵션 이름인
    `--text`·`--exit-code`는 제외한다. `git checkout-index`·`git read-tree`·`git sparse-checkout`은 작업 트리 파일을
    덮어쓰거나 지울 수 있으므로 `git-write` ask이고, 보호 경로가 인자이면 `protected-path` deny다.
  - 짧은 옵션 묶음은 값을 받는 글자(`fetch`의 `-j`·`-o`, `push`의 `-o`, `switch`의 `-c`·`-C`) 앞까지의 글자를 모두
    플래그로 본다. 숫자도 플래그다. 그래서 `git fetch -fj4`, `git fetch -4f`의 `f`(강제), `git push -4f`도 잡는다.
  - `pytest-config` (ask): pytest의 `-o`·`--override-ini`, `-c`·`--config-file`·`--inifile`·`--rootdir`(짧은 옵션 묶음
    `-qo`·`-qc` 포함), 환경 변수 `PYTEST_ADDOPTS`. 다른 설정이 보고서·캐시 파일을 어디든 쓰게 할 수 있다.
  - `pytest-args` (ask): pytest는 정해진 일상 형태에서만 확인 없이 돈다. 허용되는 인자는 `-q`·`-x`·`-v`·`-s`(묶음 포함),
    `-r<문자>`, `--tb=<short|no|line|long|native>`, `-p no:cacheprovider`, `-k <단어 하나>`, `--basetemp <경로>`
    (경로는 `basetemp` 규칙이 판정), 그리고 시험 경로(`tests/x.py::name`, 절대 경로 포함)다. 그 밖의 인자(보고서 파일,
    `-p <플러그인>`, `--lf`, `-W`, `--cov` 등)는 ask다. `.claude/settings.json`의 pytest allow 항목도
    `.venv/Scripts/python.exe -m pytest -q --basetemp=C:/mltmp/pytest-bt/*` 형태로 좁혔다. 항목은 `*`로 끝나
    뒤 인자를 고정하지 못하므로, 인자 목록 전체는 guard가 검사한다. 리다이렉트(`2>&1`, `> f`, `&> f`, `< f`)는 대상과
    함께 빼고 그 뒤 인자도 검사한다(대상은 쓰는 대상 규칙이 판정). 읽지 못한 리다이렉트 표기는 ask다. pytest 옵션은
    대소문자를 구분하므로(`-V`는 버전만 출력하고 시험을 돌리지 않음) 대문자가 든 옵션은 ask다(`-rA` 같은 보고 글자는 제외). 이 검사도 리다이렉트를 먼저 빼고 따옴표를 셸처럼 벗기므로 붙여 쓴 `-VV>out`, 따옴표로 감싼 `"-VV"`도 ask다.
  - git 전역 옵션이 붙은 git 명령은 전역 옵션을 뺀 형태로 한 번 더 전체 검사를 받는다. main을 갱신할 수 있는 matching(`:`)·
    wildcard(`*`) push refspec(`--repo`나 그 줄임 `--rep`로 저장소를 준 경우 첫 인자부터), 묶음 안의 `git archive -o`(`-vo`)도 `git` deny다.
  - 한계: 설정 파일 안의 값, 변수·명령 치환으로 만든 경로, 스크립트가 고르는 경로는 문자열 검사가 알 수 없다. 숨긴
    명령과 마찬가지로 남은 위험으로 둔다.
- MoneyLab CLI (ask): `research-final`, `research-build` (`--dry-run` 제외), `record-live` (`--source fixture` 제외),
  `controlled-read` (정확한 형태만. 그 밖의 형태는 `controlled-read-form` deny)
- 파일 도구: `locked`, `env`, `frozen`, `raw-or-git`, `claude-settings`, `run-state` (deny), `protected-edit` (ask),
  `task-contract`, `prereg-protected`, `worktree-detect` (deny 또는 ask)
- 입력 오류: `malformed` (deny)

계약·사전등록·다른 worktree (파일 도구):

- `task-contract`: `docs/tasks/<id>/WORK_ORDER.md`, `docs/tasks/<id>/ERRATA-*.md`는 작업 트리에 있으면 deny, 없으면 ask다. 그 밖의
  `docs/tasks/**`는 ask다. guard는 승인 여부를 판단하지 않고 파일 존재만 본다. 승인은 Gate Authorization과 승인 창이 맡는다.
- `prereg-protected`: `docs/research_*_preregistration*.md`(`_draft.md` 제외. 게이트 `policy.PREREG_PATTERN`과 같은
  문법, 예: `_preregistration_v2.md`), `configs/research_*.toml`, `configs/bt4_*.toml`은 그 worktree의
  origin/main에 있으면 deny(동결), origin/main에 없으면 pass다(작업 branch의 초안; 게이트 merge가 동결이다). git으로
  origin/main을 확인할 수 없으면(ref 없음, 저장소 아님, git 실패) 이전 규칙대로 작업 트리에 있으면 deny, 없으면 ask다.
  `docs/research_*_preregistration_draft.md`는 ask다. `*`는 경로 구분자를 넘지 않는다. `frozen`과 `protected-edit`로 이미
  판정되는 v04·v05 파일은 그 판정과 규칙명을 유지한다. `configs/backtest_costs.toml`은 대상이 아니다.
  origin/main 확인은 `git ls-tree -r --name-only origin/main` 전체 목록을 대소문자 무시로 비교한다. 목록을 얻지 못하면
  (명령 실패, 읽을 수 없는 객체, 빈 출력) "없음"이 아니라 "확인 불가"로 보고 이전 규칙을 적용한다.
- `run-state`: `C:/MoneyLab-state` 아래 파일(run-once 표식, ops log)에 대한 쓰기 도구 호출은 deny다. 읽기는 pass다.
- `protected-edit` 추가 대상: `tests/test_agent_guard.py`, `tests/test_skills.py`, `tests/test_repo_hygiene.py`,
  `docs/agent_workflow.md`.
- 다른 worktree: 세션 루트 밖 경로는 `git worktree list`와 실제 경로 해석으로 같은 저장소의 worktree인지 판별한다. worktree면 그
  worktree 기준 상대 경로에 같은 경로 판정을 적용한다. 저장소 밖 경로와 다른 저장소 경로는 pass다.
- `worktree-detect`: 판별 자체가 실패한 경우다. 경로 끝부분이 보호 대상 이름이면 deny, 그 외는 ask다.
  `locked`, `env`, `claude-settings`가 먼저 적용된다.

계약·사전등록·자기 보호 (명령):

- `protected-path` 경로 텍스트에 계약 파일, 사전등록 패턴(v05 초안 포함), `tests/test_agent_guard.py`, `tests/test_skills.py`,
  `tests/test_repo_hygiene.py`, `docs/agent_workflow.md`, `.claude/skills`, `moneylab-state`를 포함한다. 변경 동사나 그 경로로의 redirect가 함께 있으면
  deny다. `cat`, `grep`, `sha256sum`, `git show`, `git diff`, `git add -- <경로>`, pytest 실행은 pass다.
- 단일 Bash 명령의 읽기 예외는 `sha256sum [--] PATH`, `wc -c [--] PATH`, `cmp [--] PATH PATH`,
  `git [-C PATH] status`, `git [-C PATH] diff|log -- PATH`, `git [-C PATH] show REV:PATH`,
  `git [-C PATH] cat-file -p REV:PATH`, `git [-C PATH] ls-tree REV -- PATH`에 한정한다. 지원되는 경로 자리만
  변경 동사 대조에서 제외하고, 원문으로 나머지 규칙을 다시 판정해 pass일 때만 허용한다. `cd PATH &&` 뒤로 넓히지 않는다.
- G4는 보호 피연산자를 바꾸는 단일 명령(`git rm|mv|checkout|restore`, `rm`, `cp` 등)을 `protected-path` deny로
  판정한다. `git checkout <ref> -- <경로>`와 `git restore`는 보호 경로이면 deny, 비보호 경로이면 기존 `git-history` ask다.
  N2로 해석되는 결합 명령에도 구간별 G4를 적용한다. `cd C:/Repo && git checkout -- $(echo tests/test_agent_guard.py)`처럼
  해석하지 못하는 결합 명령은 기존 ask로 남는다. 이 공백은 안전하다는 뜻이 아니다.
- `git commit --amend`는 `git` deny다. `git worktree remove|move|prune`, `git branch -f`, `git update-ref`,
  `git symbolic-ref`는 `git-history` ask다. ask 승인은 Work Order의 금지를 해제하지 않는다.
- N1은 기존 판정이 `protected-path` deny이고 기존 읽기 예외로 pass되지 않을 때만 적용하는 닫힌 Bash 검사 문법이다.
  원문을 실행하거나 바꾸지 않으며, 경로 자리만 가린 별도 표현을 변경 동사 대조에 쓰고 나머지 판정은 원문으로 유지한다.
  전체 문자열에 따옴표, 백슬래시, `$`, 백틱, `;`, 파이프, redirect, 괄호, glob, `~`, `!`, `#`, CR·LF를 허용하지 않는다.
  공백·탭으로 나눈 독립 토큰 `&&`는 최대 하나이고, 앞 구간은 정확히 `cd PATH`여야 한다. 단독 `&`는 허용하지 않는다.
  PATH는 ASCII 드라이브 절대 경로 또는 영숫자·밑줄·점으로 시작하는 상대 경로이며, 구성 문자는 영숫자·밑줄·점·슬래시·
  하이픈뿐이다. `..` 구성요소와 드라이브 밖 `:`는 허용하지 않는다. cd 경로는 보호 단어가 아니어야 한다.
  basetemp는 정규화 기준 `c:/mltmp/pytest-bt/<성분>(/<성분>)*` 하위 폴더만 허용하며 끝 `/` 하나를 허용한다.
  각 성분은 `[a-z0-9._-]+`이고 `.`, `..`, `.claude`, `.git`, `.venv`가 아니어야 하며 보호 경로도 아니어야 한다.
  허용 루트 자체·다른 폴더·상대 경로·다른 드라이브·`/c/mltmp/…`·따옴표·변수·glob 값은 허용하지 않는다.
  환경 할당은 이름마다 한 번씩 `COLUMNS`(1–9999), `PYTHONDONTWRITEBYTECODE=1`만 받는다.
  `PYTHONPATH`·`MYPYPATH` 할당이 있으면 N1 변환을 하지 않고 기존 판정을 유지한다.
  PY는 정확히 `python` 또는 `/python.exe`로 끝나는 드라이브 절대 경로(대소문자 무시)다. 허용 명령은 다음 셋뿐이다.
  - `PY [-P] [-B] -m pytest OPT* NODE*`: OPT는 각 한 번의 `-p no:cacheprovider`, `--basetemp=PATH`, `-q`, `-rA`뿐이며
    NODE 앞에서만 쓴다. NODE는 `.py` 경로에 식별자 선택자 `::SEL`을 붙인 형태이고 매개변수 id `[x]`는 받지 않는다.
  - `PY -m ruff check --no-cache PYFILE+`: 이 순서와 옵션만 받는다.
  - `git [-C PATH] hash-object --no-filters PATH`: 대상은 하나이며 환경 할당·`-w`·`--stdin`을 받지 않는다.
  실행 파일·프로그램명·옵션명·선택자는 가리지 않는다. 재판정이 pass일 때만 N2를 거쳐 pass로 바꾼다.
- N2는 기존 단일 명령 G4가 해석하지 못한 명령을 따옴표 밖의 `&&`·`;`로 나눈 뒤, 모든 구간이 기존 단어 해석에 성공한
  경우에만 구간별 G4를 적용한다. 따옴표 밖의 파이프·redirect·괄호·`$`·백틱·백슬래시·CR·LF·단독 `&`는 해석하지 않는다.
  기존의 다른 deny는 유지하고, `protected-path` deny에서는 N1 재판정이 pass일 때만 N2로 진행한다.
  N1·N2는 명령 형태만 판정한다. 검사 코드의 실행 중 효과를 보장하지 않으며 해석 불가는 기존 판정을 유지한다.
  끝 세미콜론 뒤 마지막 구간만 공백이면 그 구간 하나를 버린다. 가운데 빈 구간은 계속 해석 실패로 둔다.
- 실행 파일명 축약과 git 옵션 처리 전에 `--basetemp=값`과 `--basetemp 값`을 모두 읽는다. 따옴표 안의 공백을 보존하고
  앞뒤에 붙은 비인용 부분까지 한 단어로 검사한다. 따옴표 밖의 공백이나 `;`, `&`, `|`, `<`, `>`, `(`, `)`에서 단어가 끝난다.
  명령이 `git commit`으로 시작하면 기존 정규화에서 제거하는 인용 메시지(`-m`, `--message`)는 검사에서 뺀다.
  `-F` 파일 이름과 `&&`, `;`, `|` 뒤의 명령은 계속 검사한다.
  보호 이름을 대조할 때는 파일 시스템 조회 없이 `.` 성분과 빈 성분을 제거한다. `..`가 있으면 그대로 둔 경로와
  앞 성분을 접은 경로를 모두 검사한다. 어느 쪽이든 보호 대상이면 deny하고, 다른 deny 사유가 없으면 ask한다.
  기존 DENY_RULES 뒤, ASK_RULES 앞에서 보호 경로와 그 상위 성분
  (`.claude`, `docs/tasks/<ID>` 등), guard 루트와 그 상위, 자신 또는 직속 하위 폴더에 `.git` 파일이나 폴더가
  있는 경로는 변경 동사가 없어도 `protected-path` deny다. 더 깊은 폴더는 탐색하지 않는다.
  원문 값에 역슬래시나 연속한 `/`가 있으면 N1 안팎 모두 허용하지 않는다. 허용 루트부터 대상까지 기존 성분을 링크를 따라가지 않고
  검사한다. reparse point, 조회 오류, 따옴표(짝 없는 경우 포함), 변수·치환, 옵션 수 불일치 등 비허용·불확정 값은
  deny가 우선하며 그 밖에는 `basetemp` ask다. N1에서도 같은 검사를 통과해야 기존 deny를 해제할 수 있다.

제한 읽기 CLI `moneylab.controlled_read` (AUTO-08-CONTROLLED-READ D3, D13, ERRATA-001 E3·E5·E6):

- 검사 대상: 정규화된 명령에 모듈 실행 표기(`(?<![\w./-])-[a-z]*m\s*moneylab\.controlled_read(?!\w)`: 분리형 `-m`, 붙임형
  `-mmoneylab.controlled_read`, 결합 옵션 `-Bm`, 하위 모듈 `moneylab.controlled_read.__main__`)가 있거나, 인라인 코드
  (`python -c`, `python -`)이면서 `moneylab.controlled_read`를 포함하는 명령. `DENY_RULES` 다음, `protected-path` 검사 앞에서
  판정한다.
- Bash 도구 호출이고 정규화 전 원문 명령 전체가 아래 여섯 형태 중 하나와 정확히(fullmatch) 같으면 `controlled-read` ask다.
  토큰 구분자는 ASCII 공백 1개다. 따옴표, 탭, `=` 형태, 축약, 순서 변경, 중복, 추가 토큰, `;`·`&&`·`|`·redirect, 다른 실행 파일
  경로, 등록되지 않은 PROFILE은 모두 `controlled-read-form` deny다. PowerShell 도구 호출은 형태와 관계없이 deny다.
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read run --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --selector <SELECTOR> --profile <PROFILE> --attempt <ATTEMPT>`
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read status --task <TASK_ID> --attempt <ATTEMPT>`
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read precheck --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --profile <PROFILE>`
    (AUTO-09-CONTROLLED-READ-PRECHECK D1, D11)
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read diagnose --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA>`
    (AUTO-10-CONTROLLED-READ-DIAGNOSE D1, D11)
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read candidates --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA>`
    (AUTO-15-CONTROLLED-READ-CANDIDATES)
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read export --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --selector <SELECTOR> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA> --expect-body-sha256 <BSHA> --expect-body-bytes <B> --expect-body-lf <L> --attempt <NNN>`
    (AUTO-18-CONTROLLED-READ-EXPORT; SELECTOR는 `:text:<1-99>` 필수, BSHA는 소문자 hex 64자, B는 `[1-9][0-9]{0,6}`(정수
    1048576 이하), L은 `[1-9][0-9]{0,6}`(정수 B 이하))
  - 값 문법(ASCII fullmatch): TASK_ID `[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*`(64자 이하), PROJECT_KEY `[A-Za-z0-9-]{1,200}`,
    SESSION 소문자 UUID, SELECTOR `assistant:<SESSION>` 또는 `tool_result:[A-Za-z0-9_]{1,128}`에 선택적 `:text:<1-99>`,
    PROFILE `ECON-FWD-M20-WO/1`, `ECON-FWD-M20-PREREG/1` 또는 `ECON-FWD-M20-WO/2`, ATTEMPT `001`-`999`, N `[1-9][0-9]{0,7}`(정수 67108864 이하),
    SHA 소문자 hex 64자.
- 검사 대상이 아닌 명령은 기존 판정 그대로다(`git diff -- src/moneylab/controlled_read/`, 파일 경로를 언급하는 grep, pytest 등).
- 붙임형 `-m`, 결합 옵션, 하위 모듈, 다른 인터프리터와 실행 파일 경로, 옵션 추가·누락은 `controlled-read-form` deny다.
- 한계: 이 규칙은 알려진 실행 표기를 식별하는 문자열 규칙이다. 모든 Python 실행, 동적 import, 간접 호출(변수, 스크립트 파일,
  다른 모듈 경유)을 막는 보안 격리를 보장하지 않는다. 이를 보완하려고 범용 Python 허용이나 광범위한 명령 차단을 추가하지 않는다.
- 알려진 오탐(안전 쪽): 실행 프로그램과 관계없이 `-<영문자들>m moneylab.controlled_read` 토큰 열이 있으면 deny다.
- guard는 호출 형태만 판정한다. 승인 존재, 대상 실재, 경로 안전, 형식 유효성은 도구 내부 검증이 맡는다. guard도 도구도 채팅
  승인을 인증하지 않는다.
- 승인은 채팅 메시지 한 줄이고, 메시지 1건이 시도 1회를 승인한다:
  `CONTROLLED_READ_AUTHORIZATION: AUTO-08-CONTROLLED-READ TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> SELECTOR=<SELECTOR> PROFILE=<PROFILE> ATTEMPT=<ATTEMPT> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
  - 호출 전에 에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지 확인한다. 고정 토큰 `AUTO-08-CONTROLLED-READ`를 확인하고,
    승인 필드 6개를 run 인자와 1:1 문자열 완전 일치로 대조한다(TASK와 `--task`, PROJECT_KEY와 `--project-key`, SESSION과
    `--session`, SELECTOR와 `--selector`, PROFILE과 `--profile`, ATTEMPT와 `--attempt`). EXPIRES_UTC는 호출 직전 UTC와 비교한다.
    원문을 확인할 수 없으면 멈춘다.
  - `status`는 이 승인을 소비하지 않는다. 사용자의 명시적 요청이 있고 guard ask 승인 창을 거친 경우에만 실행한다.
  - 한계: 프로그램은 승인을 보지 못하고 인증하지도 못한다. 정규식에 맞는 입력은 승인 증거가 아니다. 그래서 기록에는
    `approval: "NOT_VERIFIED_BY_PROGRAM"`이 고정 값으로 들어간다. 실패하거나 결과 불명이면 다음 ATTEMPT 번호로 새 승인을 받는다.
  - 감사 기록(`data/processed/controlled_read/<TASK_ID>/<NNN>/`)은 비권위 기록이다. 실행 진위, 작성자, 승인, 재실행 권한을
    증명하지 않는다. `status`의 `OUTCOME_UNKNOWN`을 성공이나 미실행으로, `NOT_FOUND`를 미실행으로 바꾸지 않는다.
  - `RESULT_FOUND`는 두 기록 파일이 형식과 식별값 면에서 유효하다는 뜻일 뿐이다. 그 호출의 stdout, 호출 전체의 성공, 임시 파일
    정리를 증명하지 않는다. result.json 생성 시도가 파일을 완성한 뒤 실패하면 stdout은 `STORE_FAILED`이고 result.json에는 처리
    결과 문서가 남는다. 저장 실패는 `final_created`와 관계없이 성공이 아니며, 프로그램은 남은 파일을 지우거나 고치지 않는다.
  - 최초 실사용 전에 실제 세션 형식과의 호환성 확인, 실제 세션의 활성 hook 경로와 적용 guard 코드 확인, 별도 승인이 필요하다.
- `precheck` (AUTO-09-CONTROLLED-READ-PRECHECK D1–D12): 지정 세션 하나의 prefix 전체에서 PROFILE의 BEGIN 또는 END 표식 줄을
  가진 text block을 후보로 찾고, 후보가 정확히 하나이고 run의 선택 경로를 통과할 때만 그 후보를 run SELECTOR 문법으로
  돌려준다. 본문·텍스트는 출력하거나 저장하지 않는다.
  - `precheck`는 기록을 만들지 않으며(`data/processed/controlled_read/`에 쓰지 않는다) `status` 대상이 아니다.
  - 의미 한계: `checks.scan`은 run이 요구하지 않는 추가 탐색 검사를 포함한다. `PRECHECK_OK`는 이후 RUN의 성공, prefix 동일성,
    정본 여부를 보장하지 않는다. `prefix_sha256`은 관측값이고 run 인자가 아니다. precheck 결과는 정본 수락이나 RUN 승인을
    대신하지 않는다.
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_PRECHECK_AUTHORIZATION: AUTO-09-CONTROLLED-READ-PRECHECK TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=<PROFILE> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 4개(TASK, PROJECT_KEY, SESSION, PROFILE)가 precheck 인자와
    문자열로 완전히 같은지, 만료되지 않았는지 확인하고, 하나라도 확인하지 못하면 멈춘다. 이 승인은
    `CONTROLLED_READ_AUTHORIZATION`을 대신하지 않는다.
- `diagnose` (AUTO-10-CONTROLLED-READ-DIAGNOSE D1–D12): 승인 입력으로 고정한 prefix `[0, N)`의 길이·SHA-256·LF 정렬을
  확인한 뒤 precheck scan과 같은 검사를 같은 순서로 적용하고, 최초 FORMAT_UNSUPPORTED 위반의 줄·검사 ID·적용 등급·고정 필드
  경로·기대 타입·실제 JSON 타입·block/item 위치만 보고한다. 문자열 값, 키 이름, uuid·tool_use_id, 본문은 출력하지 않는다.
  - `diagnose`는 기록을 만들지 않으며(`data/processed/controlled_read/`에 쓰지 않는다) `status` 대상이 아니다.
  - 의미 한계: `DIAGNOSE_NO_VIOLATION`은 고정 prefix에서 scan 검사가 위반을 찾지 못했다는 뜻일 뿐이며, `PRECHECK_OK`,
    selector 존재, RUN 성공을 뜻하지 않는다. 재해시 결과가 처리 결과를 대체하면 violation은 버린다.
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_DIAGNOSE_AUTHORIZATION: AUTO-10-CONTROLLED-READ-DIAGNOSE TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 6개(TASK, PROJECT_KEY, SESSION, PROFILE,
    EXPECT_PREFIX_BYTES, EXPECT_PREFIX_SHA256)가 diagnose 인자와 문자열로 완전히 같은지, 만료되지 않았는지 확인하고, 하나라도
    확인하지 못하면 멈춘다. 이 승인은 다른 controlled_read 승인(`CONTROLLED_READ_AUTHORIZATION`,
    `CONTROLLED_READ_PRECHECK_AUTHORIZATION`)을 대신하지 않는다.
- `candidates` (AUTO-15-CONTROLLED-READ-CANDIDATES N1–N7): 승인 입력으로 고정한 prefix `[0, N)`의 길이·SHA-256·LF 정렬을
  diagnose와 같은 방법으로 확인한 뒤, PROFILE의 후보 text 문자열을 prefix 순서로 최대 8개까지 열거한다. 후보마다 위치(줄,
  block 위치, text 순번), run selector 표현 가능 여부, 기존 run 선택·추출 경로의 판정, 본문의 SHA-256·바이트 수·LF 수만
  출력한다. 본문, 주변 문맥, 표식 줄, 키 이름, type 이름, 표현할 수 없는 식별자는 출력하지 않는다.
  - `candidates`는 기록을 만들지 않으며(`data/processed/controlled_read/`에 쓰지 않는다) `status` 대상이 아니다.
  - 상한: 아홉 번째 후보를 적재하기 전에 탐색을 멈추고 `CANDIDATES_LIMIT_EXCEEDED`와 하한 `candidate_count_at_least: 9`를
    보고한다. 이 값은 관측한 하한이며 정확한 전체 수가 아니다. 부분 목록은 출력하지 않는다.
  - 전체 실패나 재해시 불일치가 나면 후보 목록과 계산값을 모두 버린다(`candidates`, `candidate_count`,
    `candidate_count_at_least`가 null).
  - 의미 한계: 표식이 있다는 것이나 `OK` 판정은 유효한 지시문이라는 판단이 아니다. 프로그램은 후보를 자동으로 고르지 않고
    추천·최신·정본 표시를 하지 않는다. values가 같아도 정본 확정이 아니며, 내용 digest 일치는 위치 동일성의 증거가 아니다.
    유일성은 지원되는 개별 text 문자열 범위로 한정된다. 후보 0개의 `CANDIDATES_LISTED`는 후보 발견이나 추출 성공이 아니다.
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_CANDIDATES_AUTHORIZATION: AUTO-15-CONTROLLED-READ-CANDIDATES TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 6개(TASK, PROJECT_KEY, SESSION, PROFILE,
    EXPECT_PREFIX_BYTES, EXPECT_PREFIX_SHA256)가 candidates 인자와 문자열로 완전히 같은지, 만료되지 않았는지 확인하고, 하나라도
    확인하지 못하면 멈춘다. 이 승인은 다른 controlled_read 승인을 대신하지 않는다.
- `export` (AUTO-18-CONTROLLED-READ-EXPORT N1–N8): 승인 입력으로 고정한 prefix `[0, N)`의 길이·SHA-256·LF 정렬을 diagnose와
  같은 방법으로 확인하고, run의 선택·추출 경로로 SELECTOR의 본문을 얻은 뒤 prefix를 재해시하고, 본문의 SHA-256·바이트 수·LF
  수가 기대값(BSHA, B, L)과 모두 같을 때만 `data/processed/controlled_read_export/<TASK_ID>/<NNN>/body.txt`를 새 파일로 한 번
  만들고 생성 후 다시 검증한다. 출력 문서(`export/1`)에는 본문, 주변 문맥, 예외 메시지, 절대 경로를 넣지 않는다.
  - 경로 분리: export 경로는 run 기록(`data/processed/controlled_read/`)과 분리되어 있고 `status` 대상이 아니다. 기록을 만들지
    않는다.
  - 기대값 검증: 기대 본문 값은 프로그램이 직접 대조한다. 다르면 `BODY_VALUES_MISMATCH`이고 파일을 만들지 않는다.
  - 실패 구분: 쓰기 전 실패(`write: null`, 디렉터리·파일 생성 없음), 쓰기 중 실패(`EXPORT_FAILED` 등, `write`에 실제로 만든
    디렉터리·생성 시도·임시 파일 여부), 쓰기 후 실패(`EXPORT_VERIFY_FAILED`, 쓰기 뒤 마감 초과, 파일이 남을 수 있음)를
    구분해 보고한다. 확정할 수 없는 부작용은 `false`가 아니라 `null`이다. 어느 실패도 성공이 아니다.
  - 보존: `body.txt`와 생성된 디렉터리는 ignored 로컬 산출물이다. Git, PR, 공개 백업 대상이 아니고 비공개로 둔다. 자동 삭제,
    복원, 재시도는 없으며 같은 ATTEMPT로 다시 부르면 `EXPORT_EXISTS`다.
  - 열람: 내보낸 파일을 읽는 일은 이 명령의 범위가 아니며 별도 계약과 승인으로 한다.
  - 의미 한계: `EXPORTED`는 고정 prefix 안에서 그 SELECTOR의 선택·추출 본문이 기대값과 같았고 새 파일로 생성·검증됐다는
    뜻일 뿐이다. 내보냄은 지시 수락, 실행 승인, 정본 확정, 후보 선택이 아니다. 경로 검사는 원자적이지 않다(TOCTOU).
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_EXPORT_AUTHORIZATION: AUTO-18-CONTROLLED-READ-EXPORT TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> SELECTOR=<SELECTOR> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPECT_BODY_SHA256=<BSHA> EXPECT_BODY_BYTES=<B> EXPECT_BODY_LF=<L> ATTEMPT=<NNN> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 11개(TASK부터 ATTEMPT까지)가 export 인자와 문자열로 완전히
    같은지, 실행 직전 UTC가 EXPIRES_UTC보다 엄격히 이른지 확인하고, 하나라도 확인하지 못하면 멈춘다. 이 승인은 다른
    controlled_read 승인을 대신하지 않는다.
- PROFILE `ECON-FWD-M20-WO/2` (AUTO-12-CONTROLLED-READ-NONTEXT, version 2): tool_result content 배열에서 type이 `text`가
  아닌 문자열인 객체 항목(비텍스트 항목)은 S4d 대신 제한된 탐색을 거친다. 그 아래 객체 키나 문자열 값에 BEGIN 또는 END 표식
  문자열 전체가 들어 있으면 S4e, 탐색 한도(깊이 64, 항목당 노드 100000, 호출당 노드 합 2000000)를 넘으면 S4f(run·precheck에서는
  `FORMAT_UNSUPPORTED`), 그 밖에는 텍스트 목록에서 뺀다. `ECON-FWD-M20-WO/1`과 `ECON-FWD-M20-PREREG/1`의 동작은 바뀌지 않는다.
  - (가) 후보는 지원되는 개별 text 문자열(assistant text block, tool_result 문자열 content, content 배열의 `type == "text"`
    항목)에 기존 규칙(줄 단위 완전 일치)으로 BEGIN 또는 END 표식 줄이 있는 것뿐이다.
  - (나) 항목 결합, 첨부 해석, 추가 디코딩은 없다.
  - (다) /2의 유일성은 (가)의 범위 안에서만 의미가 있으며 비텍스트 내용 전체의 유일성을 뜻하지 않는다.
  - (라) 비텍스트 검사는 건너뛰기를 거부할 조건의 확인이며, 비텍스트의 지원이나 검증이 아니다.
  - 한계: 문자열은 JSON 파싱 뒤의 값으로만 검사한다. 추가 인코딩(base64, 퍼센트 인코딩, 이중 이스케이프 등), 외부 참조, 여러
    문자열로 나뉜 표식은 감지하지 못한다.
  - /2의 PRECHECK_OK는 /1과 의미가 다르다. 표식 없는 비텍스트 항목을 건너뛴 결과이며, 그 항목의 내용을 확인했다는 뜻이 아니다.

GitHub CLI:

- `gh`, `gh.exe`, 절대 경로 표기(`"/c/Program Files/GitHub CLI/gh.exe"`, `"C:\Program Files\GitHub CLI\gh.exe"`,
  `C:/tools/gh.exe`, PowerShell `& "…\gh.exe"`)는 모두 `gh`로 정규화된다. `github` ask 규칙과 읽기 전용 allowlist
  (`--version`, `auth status`, `pr view/list/status/diff/checks`, `run view/list`)가 모든 표기에 같이 적용된다.
- gh `pr`/`issue` `create`/`edit`/`comment`에 `--body-file -` 또는 `-F -`로 넘기는 인용 heredoc(`<<'WORD'`, `<<"WORD"`,
  `<<-`) 본문은 명령이 아니라 게시 텍스트로 취급한다. 조건: Bash 도구, 명령 전체에 heredoc이 하나, gh 앞에는 `cd DIR &&`만,
  gh부터 `<<`까지 `;` `&` `|` `(` `)` backtick `$(` 줄바꿈 없음, 따옴표·주석·줄 이어짐이 모호하지 않음, `WORD`와 정확히 같은
  닫는 줄(CRLF `\r`이면 닫힘으로 보지 않음)이 있음. 하나라도 어긋나면 분리하지 않고 명령 전체를 검사한다.
- 게시 본문도 `env`와 `trading`으로 검사한다. 본문은 텍스트를 지우는 정규화(`git commit` 메시지 제거, 실행 파일 축약 등)를
  거치지 않는다. 본문 밖의 모든 텍스트(체인, redirect, 닫는 줄 이후)는 명령으로 검사된다. `gh pr create|edit|comment|ready`가
  §3a 일상 단계 조건을 만족하면 pass이고, 그 밖의 gh mutation(`issue`, `release`, 다른 gh 표기 등)은 여전히 `github` ask다.
- 비인용·부분 인용 heredoc(`<<EOF`, `<<\EOF`, `<<E"O"F`), gh 이외 명령(bash, python, cat, 읽기 전용 gh 등)의 heredoc,
  PowerShell here-string(`@'…'@`), `--body-file=-`는 전체를 검사한다.

알려진 오탐 (안전 쪽, 정책 미수정):

- `git stash list` 같은 읽기 전용 stash 명령도 `git-history`로 ask된다. Skill에서는 stash를 쓰지 않는다.
- 한 명령에 `sed` 등 변경 동사와 frozen 파일 경로가 함께 있으면 deny된다. 명령을 나눈다.
  계약·사전등록·자기 보호 경로도 같다. `sed -n`처럼 읽기 목적이어도 deny되고, 그 경로를 인자로 준 pytest 명령에 `-k` 등으로
  변경 동사 단어가 들어가도 deny된다. 커밋 메시지는 명령이 `git commit`으로 시작할 때만 검사에서 빠진다.
- 경로 구성요소의 하이픈 붙은 `dd` 등 변경 동사 오탐은 위 N1 문법 안에서만 해소한다. 문법 밖의 `sed -n`, pytest `-k`
  옵션과 선택자 안의 변경 동사 단어는 계속 deny로 남는다. 기존 읽기 예외의 단일 명령 제한도 그대로다.
- `.env` 문자열이 들어간 명령은 `ls`라도 deny된다.
- `locked/` 경로는 단독 `sha256sum`·`ls`만 허용된다. `&&`로 다른 명령과 묶거나 `<run>` 같은 꺾쇠 자리표시자를 쓰면
  deny된다. Skill에서는 `data/processed/research/*/locked/test.jsonl.gz`처럼 glob을 쓴다.
- 인라인 `--title`/`-t`, `--body`/`-b` 텍스트는 여전히 명령 텍스트로 검사된다. 긴 본문은 인용 heredoc(`--body-file -`)으로 넘긴다.
- 게시 본문의 `place_order`·`/v1/orders`·`.env.local`·`UPBIT_ACCESS_KEY`처럼 `trading`·`env`에 매치되는 표현은 deny된다.

알려진 한계:

- `.claude/settings.json`의 `Bash(gh pr merge *)` deny 규칙은 전체 경로 gh 표기와 매치되지 않는다(defense in depth 한계).
  전체 경로 표기의 merge는 guard의 `merge-direct` 규칙으로만 deny된다. 일상 단계 pass는 guard 판정이며, 권한 규칙에는
  commit·push·`gh pr` ask 항목이 없다.
- `git commit`의 비인용 heredoc 본문은 검사 전에 제거되어, 본문의 `$(…)`가 deny 대신 `git-commit` ask로 내려간다.
  후속 작업으로 미뤘다(`tests/test_agent_guard.py`의 strict xfail).
- 다른 worktree를 대상으로 한 명령은 문자열 규칙으로만 판정하며, 파일 도구와 동등한 보호를 보장하지 않는다. 상대 경로, `cd` 이후
  실행, 변수·문자열·스크립트 내부에서 조립한 경로는 보호 경로로 인식되지 않을 수 있다. 반대로 문자열 규칙은 저장소를 구분하지 않아서 다른 저장소의 같은 경로 문자열도 같은 판정을 받을 수 있다.
- 명령 판정 함수는 PowerShell 명령도 같은 문자열 규칙으로 처리하지만, PowerShell 도구 호출에 hook이 실제로 적용되는지는 직접 관측하지
  않았다.
- `prereg-protected`의 동결 판정은 로컬 `origin/main` ref를 본다. fetch하지 않아 ref가 오래되었으면 최근 동결된 파일이
  pass로 판정될 수 있다. 그 변경은 CI 필수 job의 freeze check(PR base 기준)가 막는다.
- `configs/backtest_costs.toml`은 guard가 보호하지 않는다. 변경 제한은 Work Order와 gate가 맡는다.
- 쓰는 대상의 판정은 문자열 검사다. 변수·명령 치환(`$X/coverage.py`, `$(…)`), 셸 확장(`{a,b}`, `~`), 짧은 8.3 이름
  (`CLAUDE~1.MD`), NTFS 대체 데이터 스트림(`x:stream`), 대소문자만 다른 드라이브 표기 같은 특이한 셸 표기는 대상을
  알아보지 못할 수 있다. 이런 표기 대부분은 다른 규칙(`inline-code`, `git-write`, `pytest-args`, 권한 확인 창)에서
  확인 창을 만나지만, 모두 그렇다는 보장은 없다. 보호 경로(`protected-path`)의 deny는 이와 별도로 원래 문자열 규칙도 적용된다.
- `pytest-args`는 인자 목록만 본다. 시험 경로가 고르는 `conftest.py`와 시험 코드 자체는 실행된다(그 코드의 변경은 PR과
  리뷰가 다룬다).
- 쓰는 대상은 그 위치에서 가능한 디렉터리 후보 모두로 판정하므로, `cd X;`나 괄호 뒤의 상대 쓰기는 시작 디렉터리에서
  규칙 파일 이름이면(`cd C:/mltmp/x; git diff > coverage.py`) 불필요한 ask가 난다. 셸 변수로 옮긴 디렉터리(`cd $HOME`)
  뒤의 상대 쓰기도 ask다. 같은 단어가 줄에 두 번 나오면 첫 위치로 판정한다.
- 긴 옵션 앞부분 규칙은 위에 적은 옵션에만 적용한다. git 별칭(`alias.*` 설정)이나 다른 명령의 옵션 줄임은 문자열 규칙이
  모두 알 수 없다(별칭을 정의하는 `git -c`·`git config`는 따로 ask다).

## 5. Skill 작성 규칙

- 위치: `.claude/skills/<name>/SKILL.md`. 스크립트 파일은 두지 않는다 (미추적 스크립트는 ask, 기존 CLI와 중복).
- frontmatter: `name`(폴더 이름과 같음), `description`. 데이터를 만들거나 외부로 나가는 Skill
  (`collect-session`, `research-run`, `git-ship`)은 `disable-model-invocation: true`로 사용자만 호출한다.
- `allowed-tools`는 읽기 도구(`Read`, `Grep`, `Glob`)만 쓸 수 있다. Bash나 쓰기 도구를 넣어 승인을 미리 주지 않는다.
- 필수 절: `## 입력`, `## 절차`, `## 검증 기준`, `## 실패 처리`, `## 승인 조건`, `## 복구 절차`.
  `git-ship`의 복구 절차는 `### commit 전`, `### commit 후`, `### push 후`로 나눈다.
- 실행 명령은 ` ```bash ` 블록에 한 줄에 하나씩 쓰고 줄 끝에 `# [A]`, `# [B]`, `# [B-skill]` 중 하나를 단다.
  자리표시자는 `<session>`처럼 꺾쇠로 쓴다.
- MoneyLab 명령은 `./.venv/Scripts/python.exe -m moneylab <subcommand>` 형태로 쓰고, 존재하는 하위 명령만 쓴다.
- `/`로 시작하는 인자를 받는 Windows 명령(`w32tm`, `powercfg`, `wevtutil` 등)에는 `MSYS_NO_PATHCONV=1`을 붙인다.
  Git Bash가 `/query`를 `C:/Program Files/Git/query`로 바꿔 넘기기 때문이다. 접두어가 없으면 `w32tm /query /status`는 exit 87,
  `powercfg /a`는 인자 오류(exit 1)로 끝난다 (2026-10-10 관측). guard 판정은 접두어가 있든 없든 pass다.
- 이 명령들은 콘솔 코드 페이지(이 PC는 949, CP949)로 출력해서 한글이 깨진다. `chcp.com`으로 코드 페이지를 확인하고
  `| iconv --from-code=CP949 --to-code=UTF-8`로 바꾼다. `-f`는 `tests/test_skills.py`의 `force` 패턴에 걸리므로 긴 옵션을 쓴다.
  `iconv`가 실패하면(`cannot convert`, 0이 아닌 종료) 변환 없이 다시 실행해 원본을 보존하고 오류를 보고한다.
- 금지: `--no-verify`, `$(...)`·백틱, 변수로 만든 경로, `bash -c`·`python -c`, `eval`, 인코딩된 명령,
  `disableAllHooks`, `--dangerously-skip-permissions`, `core.hooksPath`.
- 비밀정보, 사용자 홈 경로, 개인 이메일을 쓰지 않는다 (`tests/test_repo_hygiene.py`가 검사).

## 6. 장애 대응과 복구

공통: 사실(관측한 출력, 경로, 종료 사유)과 가설을 나눠 적는다. HTTP 451/401/403의 원인을 단정하지 않는다.
보고서는 `incident` Skill이 `docs/incidents/YYYYMMDD-<slug>.md`로 쓴다. 복구 실행은 해당 Skill의 승인 절차를 따른다.

| 상황 | 즉시 조치 | 복구 |
|---|---|---|
| guard deny | 멈추고 규칙 이름과 명령 보고 | 오탐이면 정책 변경 제안 (사용자 결정, `.claude/` 수정은 `[B]`) |
| 모든 도구 호출이 막힘 (guard fail-closed) | 에이전트는 고칠 수 없음 | 사용자가 `!` 명령으로 venv, `CLAUDE_PROJECT_DIR`, `timeout` 확인 |
| guard·settings 수정 중 모든 도구 호출이 막힘 | 에이전트는 멈추고 다른 경로를 시도하지 않음 | 사용자가 Claude Code 밖 터미널에서 해당 파일을 Work Order 커밋(C1) 상태로 복원하고 보고한다. `!` 명령의 hook 적용 여부는 미검증이라 여기에 의존하지 않는다 |
| 커밋 전 잘못 쓴 Work Order·ERRATA 초안 (`task-contract` deny) | 에이전트는 고치지 않고 멈춤 | 사용자가 처리한다 |
| 수집 중단 (`disk_low`, `connection_failure`, `clock_unstable`, 451/401/403) | raw 데이터 보존, 종료 사유·로그 수집 | 원인 해소 후 같은 `--out`으로 이어서 수집 (`[B]`), 품질 판정은 사용자 |
| research-build 실패 | 실패한 run 디렉터리 보존 | 새 run 생성 (`[B]`). 삭제는 사용자 결정 |
| research-final 실패 | 재시도하지 않음 | test가 열렸는지 manifest로 확인 후 보고. 열린 run은 재사용 불가 |
| 무결성 불일치 (frozen·manifest·locked 해시) | 모든 작업 중지 | 사용자 보고. 에이전트는 파일을 되돌리지 않음 |
| 잘못된 stage·commit·push | `git-ship` 복구 절차 | commit 전/후/push 후를 구분해 되돌림 |

재시도 정책: `[A]`는 원인을 확인한 뒤 1회까지. `[B]`·`[B-skill]`은 재시도도 새 승인이다.
네트워크 재시도는 `core/http.HttpClient`가 맡고, recorder는 451/401/403을 재시도하지 않는다.

## 7. CI 범위

`data/`는 git에 없으므로 CI에서는 `tests/test_repo_hygiene.py`의 `@needs_runs` 3건이 skip된다
(run manifest 대조, locked split 해시·미개봉, raw manifest 대조). 이 3건은 로컬에서만 검증된다.
frozen blob 해시, CRLF checkout, 위생·비밀정보 검사, guard 테스트, Skill 테스트는 CI에서도 돈다.
Windows나 Git Bash가 필요한 일부 guard 테스트는 러너 환경에 따라 skip될 수 있다.

## 8. 범위 밖 (향후 과제)

이번 단계에서 구현하지 않는다: 무인 실행 루프, 작업 큐, 스케줄러(`schtasks`, 클라우드 routine), headless 실행의 비용 한도,
실행 로그 hook, recorder 중복 실행 lock, 실거래·지갑·주문 기능. 무인화 전에는 headless 모드에서 ask 판정이 어떻게
처리되는지 실측해야 한다. 실거래는 `CLAUDE.md` 절대 규칙 1과 `docs/live_execution_design.md`를 따른다.
