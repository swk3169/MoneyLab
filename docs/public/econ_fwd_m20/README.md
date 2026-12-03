# ECON-FWD-M20: public status record

> **Status: preregistered, implemented, verified offline and started (start record 2026-12-03).**
> **There are no study results and no profitability evidence.** No market data for this study has been
> collected yet. Collection may begin only after 2027-12-06T00:05:00Z, under separate approval.

This page describes what exists for ECON-FWD-M20, how it was checked, what failed, which exceptions were
approved and what is still unverified. It is a summary written for publication. The authoritative texts are the
frozen files and the Git commits listed below.

Contents: [1. Study and design](#1-study-and-design) · [2. Identifiers](#2-identifiers) ·
[3. Start record](#3-start-record) · [4. Synthetic reproduction](#4-synthetic-reproduction) ·
[5. Verification record](#5-verification-record) · [6. Published material and data rights](#6-published-material-and-data-rights)

## 1. Study and design

- ECON-FWD-M20 is a forward, descriptive study on Upbit KRW-BTC public REST candles (day and hour). Its output label
  is `FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY`.
- Design: [`docs/research_econ_fwd_m20_preregistration.md`](../../research_econ_fwd_m20_preregistration.md)
  (frozen; its revision history is in its own §16).
- Contracts (immutable):
  [`docs/tasks/ECON-FWD-M20/WORK_ORDER.md`](../../tasks/ECON-FWD-M20/WORK_ORDER.md),
  [`docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md`](../../tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md),
  [`docs/tasks/ECON-FWD-M20-IMPL/ERRATA-001.md`](../../tasks/ECON-FWD-M20-IMPL/ERRATA-001.md).
- Code: `src/moneylab/backtest/econ_fwd.py`, `src/moneylab/providers/upbit/fwd_pulls.py` and the `econ-fwd-*`
  commands in `src/moneylab/cli.py`. Tests: `tests/test_econ_fwd.py`, `tests/test_econ_fwd_collection.py`.

| Step (preregistration §14) | State |
|---|---|
| 1–4 Preregistration, contracts, implementation, verification | Done |
| 5 Execution identifiers fixed | Done |
| 6 Start record | Done, 2026-12-03 |
| 7 Collection | Waiting. Not before 2027-12-06T00:05:00Z; separate approval for each live call |
| 8 onward: prepare, run, close | Not started |

### Earlier studies in the same history

Publishing the commit below also publishes the commits before it: the ECON-SCREEN-V06-02 RUN Work Order and the
ECON-SCREEN-V06-03 preregistration, Work Orders and implementation. This page does not report or discuss results of
those studies. Their RUN Work Orders contain metadata of earlier Upbit pulls (directory names, file counts,
SHA-256 values), not market data.

| Commit | Content |
|---|---|
| `6959070ee66e48cc9052bcc3edcec4d4439b38f5` | ECON-SCREEN-V06-02-RUN Work Order |
| `e5a668c4e33ed6fa65fa4ed52588db1c6f10c621` | ECON-SCREEN-V06-03 Work Order |
| `81caf03c62e2f7ce7eefd21f093774b4fae86775` | ECON-SCREEN-V06-03 preregistration |
| `10eb664512864aa1dfb5a144449cd362b438d678` | ECON-SCREEN-V06-03-IMPL Work Order |
| `cf93e7431341700325cca93c06d36988326f7f72` | ECON-SCREEN-V06-03 implementation |
| `bc1d102d0e5b5d038cbb4199603c6a1c047349e5` | ECON-SCREEN-V06-03-RUN Work Order |
| `5cd9f09e855e68e1d110c15e57fdfd5d87b4c612` | ECON-FWD-M20 Work Order |
| `6f5cb16351f7cef6e8dc559ea080ddc5897c9bac` | ECON-FWD-M20 preregistration |
| `e72d5f68859a8d2d3fcf5dd3e655d601593df55a` | ECON-FWD-M20-IMPL Work Order |
| `d12d1589c7f039bf03bccb12c295f7be5112342c` | ECON-FWD-M20-IMPL ERRATA-001 |
| `adf3f7ad2043c5186c1754fa7be4a2e884408c51` | ECON-FWD-M20 implementation (the fixed code commit) |

The history is published with its original SHAs and is not rewritten. It therefore includes, unchanged, two
contract lines that hold local paths of the author's machine (generic Windows user name), and the author name and
e-mail address recorded in every commit. These are not credentials.

## 2. Identifiers

| Item | Value |
|---|---|
| Fixed code commit | `adf3f7ad2043c5186c1754fa7be4a2e884408c51` |
| Tree of that commit | `13b669c658bab327014a00981a2183d3b085d043` |
| Preregistration SHA-256 (LF-normalized file = Git blob bytes) | `383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1` |
| `constants_sha256` | `29f1cddf19627de42bfd256ceac7aaf9678b1c5c16fbe54cbbcdb85cc82b1af9` |
| Market | `KRW-BTC` |

## 3. Start record

- Public copy: [`start.json`](start.json) in this folder: 1143 bytes, SHA-256
  `673660515d29aca7aa4b49bbae988e415c6341bfdaa0190084e0cac3f9860cbf`. It is a byte copy of the original record,
  not re-serialized. The original stays in the run environment under `data/processed/econ_fwd_m20/`, which Git
  ignores. Check the copy with [`SHA256SUMS`](SHA256SUMS).
- `SHA256SUMS` lists `start.json`, `README.md` and `LICENSE_SCOPE.md` of this folder, not itself. Each hash is
  over the file bytes with LF line endings, which are the bytes Git stores. A Windows checkout with
  `core.autocrlf=true` may write CRLF instead; check such a copy against the stored bytes, for example
  `git cat-file blob HEAD:docs/public/econ_fwd_m20/start.json`, or use a checkout with `core.autocrlf=false`.
- `econ-fwd-start` created the record once, in `real` mode, from a clean checkout of the fixed commit. It exited
  with 0 and wrote no other file.

| Field | Value |
|---|---|
| `t_go` | 2026-12-03T03:25:48.750000Z |
| `f` (first day) | 2026-12-04 |
| `l` (last day) | 2027-12-03 |
| `day_range` | [2026-08-06T00:00:00Z, 2027-12-06T00:00:00Z) |
| `hour_range` | [2026-12-05T00:00:00Z, 2027-12-06T00:00:00Z) |
| `created_utc` | 2026-12-03T03:31:46.111987Z |

Both ranges are half-open (`start <= t < end`). The author recomputed F, L and the ranges from T_go with
`date -u -d`, and they matched the record and the command output.

Derived times for step 7 (not fields of the record):

| Item | Time (UTC) |
|---|---|
| Collection window | [2027-12-06T00:00:00Z, 2027-12-13T00:00:00Z) |
| Last required candle confirmable | 2027-12-06T00:02:00Z (candle end + 120 s) |
| Earliest live call outside the blocked windows | 2027-12-06T00:05:00Z |

### Basis and limits of T_go

- T_go is the timestamp that the author's chat client recorded on the author's start message
  (`CLIENT_RECORDED_TIMESTAMP`). The author chose to use it as the operational start time.
- It is not proven to be the send or the receipt time, and the client clock was not checked.
- The session log it comes from mixes unrelated content and is not published. The internal message identifier
  and line hash are kept privately. **Readers therefore cannot verify T_go independently.**

## 4. Synthetic reproduction

The supported reproduction path is the offline test suite on synthetic data. It uses no network, no market data
and no real start record. Synthetic outputs are `NOT_EVIDENCE`.

### Environment used for the recorded runs

Windows 11 Pro 10.0.26300, Python 3.14.8, pytest 9.1.1, dependencies pinned in `requirements-dev.txt`.
Other operating systems and Python versions were not checked for this study.

### Steps

> **Not run in this form.** The commands below were written for this page and were not executed as written. The
> recorded runs in §5 used the same test files with the contract's own paths and arguments.

1. Clone the repository and check out the fixed commit (available once its branch is published). These steps
   reproduce the tests **as they are in the fixed commit**, not the later public-documentation branch (§5.1):

   ```powershell
   git clone https://github.com/swk3169/MoneyLab.git MoneyLab-fwd
   git -C MoneyLab-fwd checkout --detach adf3f7ad2043c5186c1754fa7be4a2e884408c51
   ```

2. Create a virtual environment in that folder and use only its interpreter for every Python and pip command:

   ```powershell
   py -3.14 -m venv MoneyLab-fwd\.venv
   MoneyLab-fwd\.venv\Scripts\python.exe -m pip install -r MoneyLab-fwd\requirements-dev.txt
   MoneyLab-fwd\.venv\Scripts\python.exe -m pip install -e MoneyLab-fwd --no-deps
   ```

3. Change into the checkout (`Set-Location MoneyLab-fwd`); steps 3–5 run there. Check the preregistration hash
   against §2:

   ```powershell
   .\.venv\Scripts\python.exe -c "import hashlib,subprocess; b=subprocess.run(['git','cat-file','blob','HEAD:docs/research_econ_fwd_m20_preregistration.md'],capture_output=True,check=True).stdout; print(hashlib.sha256(b).hexdigest())"
   ```

4. Create a **new, short** working root outside the repository for test temporary files and bytecode, here
   `$root = $env:TEMP\mlfwd`, before running pytest. If `$root` already exists, stop: do not delete or reuse
   anything in it; choose another new path and set `$root` to it. pytest clears its `--basetemp` folder, so never
   point `--basetemp` at a folder that holds existing results or anything you want to keep. Keep the path short:
   one recorded failure (§5) happened under a long temporary path. Steps 4 and 5 use two different `--basetemp`
   folders under `$root`: `$root\bt` and `$root\bt-e2e`. pytest creates them; `$root` must exist first.

   ```powershell
   $root = "$env:TEMP\mlfwd"
   if (Test-Path -LiteralPath $root) { throw "$root already exists; choose a new path" }
   New-Item -ItemType Directory -Path $root | Out-Null
   $env:PYTHONPYCACHEPREFIX = "$root\pycache"
   .\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp "$root\bt" -q tests/test_econ_fwd.py tests/test_econ_fwd_collection.py
   ```

   `-B`, `PYTHONPYCACHEPREFIX` and `-p no:cacheprovider` keep bytecode and pytest cache out of the checkout.

5. In the same PowerShell session (so `$root` is still set), run only the end-to-end synthetic flow:

   ```powershell
   .\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --basetemp "$root\bt-e2e" -vv tests/test_econ_fwd_collection.py::test_e2e_fixture_full_flow
   ```

### What the end-to-end test does

`test_e2e_fixture_full_flow` uses the `world` fixture in `tests/test_econ_fwd_collection.py`:

- Every path is inside pytest's temporary folder. An autouse fixture points `MONEYLAB_DATA_DIR` there, so the
  real `data/` folder is not touched.
- T_go is set in 2090, so no real date is used. The approved commit and tree are dummy values.
- `world` runs `econ-fwd-start --source fixture` through the CLI entry point (`main`).
- For each interval, `world.fix` reserves an attempt with `econ-fwd-attempt-reserve`, creates a synthetic pull
  with the in-test helper `make_pull`, and records it with `econ-fwd-attempt-result`. `make_pull` serves
  `econ_screen.synthetic_bars` (seeded) through an in-test fake candle client and stores it with `pull_to_store`.
- The test then runs `econ-fwd-collect-status`, `econ-fwd-prepare`, `econ-fwd-run` (a second run is refused) and
  `econ-fwd-integrity`, all with `--source fixture`. It checks that the run output is `NOT_EVIDENCE` and that the
  command output prints no result values.

### Limits of the synthetic path

- **No standalone command-line walkthrough is provided.** The synthetic pulls for the study ranges exist only
  inside the tests (`make_pull`). `candles-pull --source fixture` uses a different synthetic file whose dates do
  not cover the study ranges, and `econ-fwd-attempt-reserve` only prints a collection command without running it.
- The `econ-fwd-*` commands default to `--source real`. Do not run them without `--source fixture` and a
  dedicated `--out` folder whose name ends in `-fixture`. Real mode is meant only for the approved study steps.
- The tests check that the software is wired correctly. They are not market evidence.

## 5. Verification record

All values below come from runs on the author's machine (`CLAUDE_REPORTED`: an AI coding assistant ran them under
the author's approval). They are not CI or third-party checks, and they were not re-run for this page.

| Run | Result | Notes |
|---|---|---|
| Implementation K3 (before ERRATA-001) | 1 failed, 3380 passed | `test_repo_hygiene.py::test_no_secrets_or_personal_data_in_addable_files` flagged the two contract path lines. ERRATA-001 E5 added an exception for exactly those two lines. |
| K5 ruff, 6 files | exit 0, "All checks passed!" | Clean-commit check |
| K6 mypy, 2 new source modules | exit 0, "Success: no issues found in 2 source files" | Clean-commit check |
| K3 full suite, clean commit | exit 0: 3458 passed, 48 skipped, 1 deselected, 3 xfailed, **3881.11 s** | Over the contract's 3600 s limit. The author approved a time exception for this run only. |
| Required group run, 51 tests | **50 passed, 1 failed**, 387.61 s | Failure: `tests/test_econ_screen.py::test_r1_to_r4_real_path_connection_with_b1_reduced_to_3_draws`, `ENOENT` reading `bars_manifest.json` under a 260-character temporary path |
| R1 alone, short temporary path | 1 passed, 235.79 s | The path length (260 vs 243 characters in a passing run) is a hypothesis for the failure, not a proven cause. The failed run stays on record and its partial output was kept. |
| Preservation checks after these runs | Matched the baselines, with only the approved differences | Branches, worktrees and protected files of other work were compared before and after |
| **Overall clean-commit E2E judgment** | **Conditional PASS** | Based on the time exception, the 50/1 group result, the R1 single pass and the preservation checks, kept separate |

### Start-record run (2026-12-03)

- Before the run: branch, HEAD, tree and clean state matched the approved values. The six checked environment
  variables (`MONEYLAB_DATA_DIR`, `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY`,
  `PYTHON_DOTENV_DISABLED`) were unset. Both output roots were absent. The checkout folder, `data` and
  `data/processed` are not reparse points.
- After the run: only `econ_fwd_m20/` and `start.json` were new. The output hash matched the printed hash.
  Branch, HEAD, tree and status were unchanged. The baseline size and hash lists of the checked data files each
  gained exactly one line (the record), and the other worktrees and protected references were unchanged.

### Approved exceptions and corrections (summary)

This list is a **summary**. The source texts are the frozen contract files and the author's approval messages,
which are part of a private chat record and are not published. A summary is not source evidence.

- **ERRATA-001 E2, CONSTANTS key count.** The frozen ERRATA-001 text says the CONSTANTS key count is 42. In a
  separate approval in the task chat, the author corrected it to **41**: the 40 constants of Work Order D1 plus
  `NOT_EVIDENCE`. The frozen file keeps the original 42 unchanged. This is a count of CONSTANTS keys, not a test
  count. This page restates that approval and does not re-verify it independently.
- **ERRATA-001 E5.** Two contract lines with local paths pass the hygiene test as approved single-line
  exceptions. **This is not a judgment that publishing them is appropriate.** Publishing them was decided
  separately (§1).
- **ERRATA-001 E8.** Five ignored items appeared after an earlier K3 run. Their cause was not determined.
- The contract's STATUS notation, item A8, a CRLF correction and an end-of-file fix were handled as approved
  exceptions during the task.
- The status-check command used differed from the contract's form (folder-level `--ignored`). The author accepted
  this for this task only.
- The K3 time exception and the conditional E2E judgment are described above.

### Other incidents on record

- Before the start run, a tool guard blocked an existence check for `.env` files. The author then checked the four
  paths and reported them absent. That result is reported by the author, not checked by the assistant.
- Three commands were rejected by accident and recorded as interrupted, then re-run after approval. Two commands
  failed because of the assistant's own mistakes (exit 129 and exit 2). Both are recorded.
- While this page was being prepared, a tool guard blocked a read-only view of a protected contract file. Two
  read-only calls sent in parallel with it still ran. The blocked view was not retried. Later in the same work,
  one read-only command used a pipe and two read-only calls were sent in parallel, against the task's rules.
  During the hygiene fix (§5.1), two edits to this page and two read-only line-count checks were also sent in
  parallel against the same rule. All of these calls succeeded; none was denied.

### 5.1 Public-documentation branch: hygiene-test fix (separate from the fixed commit)

This page and its files are on a separate branch, `codex/econ-fwd-m20-public`, that starts at the fixed commit.
The study's runs (§5 above, the start record) used the fixed commit `adf3f7a…` only. The public branch does not
change the study code, the ECON-FWD-M20 tests, the preregistration or the contracts. Its one code-side change is
the repository hygiene test `tests/test_repo_hygiene.py`, described here. The runs in this subsection were made
for the public branch (`CLAUDE_REPORTED`) and are not part of the study's verification.

- **First run on the public branch (failed, kept on record):** `tests/test_repo_hygiene.py` in a new worktree of
  the fixed commit gave **1 failed, 61 passed, 3 skipped, 2 errors**.
  - The 2 errors were the assistant's setup mistake: the chosen `--basetemp` had no parent folder (`WinError 3`).
  - The failure was `test_no_secrets_or_personal_data_in_addable_files`: the two approved contract lines were
    reported as `user home path` and "approved line exception not matched exactly once".
- **Cause, as checked by a second reviewer without printing the lines:** in that worktree both Work Orders are
  LF in Git but CRLF in the working files. Each file has exactly one approved line. With its final CR the line
  hash differs; without that one CR byte it equals the approved hash. The helper hashed the line including the CR.
- **Fix on the public branch only:** the helper now drops a line's last CR only when that line ended with CRLF. It
  strips nothing else. The approved paths, prefixes, hashes and detector, the exactly-once rule and all other
  detectors are unchanged, and no exception was added. New unit tests check that the LF and CRLF forms of the
  approved line pass, and that an extra CR, a CR inside the line, a CR at end of file without LF, a changed byte,
  another prefix, a duplicate, a missing line, an unlisted file and other detectors still fail.
- **Run after the fix (public branch, once):** `tests/test_repo_hygiene.py` gave 68 passed, 3 skipped, 0 failed.
  The 3 skips need local research runs, which this worktree does not have (`data/` is git-ignored). Only this
  file was run; the full test suite was not run on the public branch.
- **Not claimed:** this does not show that a fresh checkout of the fixed commit reproduces. On a Windows checkout
  with `core.autocrlf=true`, the fixed commit's own hygiene test may fail the same way. The §4 steps run only the
  ECON-FWD-M20 tests, not the hygiene test.

### Observation limits

- The runs used an existing worktree and virtual environment. A fresh checkout was not tested.
- File-change checks after the start run were based on modification times and did not cover `.venv`.
- The reparse-point check covered the checkout folder, `data` and `data/processed`. It did not cover volume-level
  path handling such as 8.3 names.
- The listed ignored-file output groups items by folder, so new files were also checked against file lists.

## 6. Published material and data rights

See [`LICENSE_SCOPE.md`](LICENSE_SCOPE.md) for which license terms apply to what.

| Material | Published here | Rights |
|---|---|---|
| Code, tests, synthetic fixtures | Yes | MIT ([`LICENSE`](../../../LICENSE)) |
| Preregistration, contracts, this page, `start.json`, `SHA256SUMS` | Yes | MIT, as self-authored documents and metadata |
| Upbit raw or processed market data | **No** | Redistribution rights not yet confirmed (follow-up task) |
| Results of earlier studies | No (out of scope for this page) | Not decided |
| Chat and session logs, local environment secrets | No | Not applicable |

### Future data and results

- Market data collected in step 7 will **not** be published until Upbit's redistribution terms have been
  confirmed. Until then, the planned disclosure is the collection method, request ranges, pull directory names,
  file counts and SHA-256 values. That disclosure lets readers collect and compare their own data; it is not a
  publication of the data.
- Study results will be produced only by the preregistered procedure, after step 7. How they are published will
  be decided after the data-rights review. Nothing on this page promises a result or a publication date.
