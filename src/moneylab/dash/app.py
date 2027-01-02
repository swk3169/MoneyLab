"""DASH-APP: the DASH-01 operations view as a private local web page (127.0.0.1 only, read-only, never deployed).

It serves the same checks and the same display rules as the static page (`moneylab.dash.lt_fwd_dash`): recorder
status codes, dates and commit ids only. On the two study tabs, prices, weights, equity, returns, drawdowns and
any other performance value are never shown; the preregistrations report performance only in the interim reports
(J0 + 90 / 180 / 270) and the final report, which the Reports tab shows as written (`moneylab.dash.reports_tab`:
study mode only, an interim report only from its date on). Every page is built from the study outputs at request
time with the static page's reading functions, which open files for reading only; this module writes nothing.

- Binds only to 127.0.0.1 (no option to change it). The port is chosen by the system unless --port is given.
- At start it makes a random access key (`secrets`) and prints the page URL with the key. A request without the
  key, with another key, or for another host name is refused (403); the key is compared in constant time.
- Each study tab starts with the operations checks of `moneylab.dash.ops_checks` (scheduled task results, time since the
  last record, the last hash backup run, the next report date, deviations). Reading the task list runs
  `schtasks /query /tn` for each study task name (queries; --no-tasks skips them); the backup log under
  --state-dir is only read.
- Only GET is served (other methods: 405). Responses are not cached and send no referrer.
- Logs show only the method, the tab and the status code, never the key or other request text.
- `-B` keeps Python from writing bytecode files (tools/dash_app.cmd sets PYTHONDONTWRITEBYTECODE instead).

    python -B -m moneylab.dash.app [--data-dir C:/MoneyLab/data] [--mirror C:/MoneyLab-mirror]
                                   [--code-commit <sha>] [--lt2-mirror DIR] [--state-dir DIR] [--no-tasks]
                                   [--port N] [--open]
"""
from __future__ import annotations

import argparse
import hmac
import os
import secrets
import sys
import threading
import webbrowser
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops
from moneylab.dash import overview
from moneylab.dash import reports_tab

HOST = "127.0.0.1"
TABS = (("lt1", "LT-FWD-01"), ("lt2", "LT-FWD-02"), ("reports", "판정 리포트"))
KEY_PARAM = "key"
_METHODS = frozenset({"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "TRACE", "CONNECT"})
_HEADERS = (("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
            ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
            ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; "
                                        "frame-ancestors 'none'"))
_STYLE = ("<style>body{font-family:system-ui,sans-serif;margin:24px;color:#1f2328}table{border-collapse:collapse;"
          "margin:8px 0 20px}td,th{border:1px solid #d0d7de;padding:4px 8px;font-size:13px;text-align:left}"
          "th{background:#f6f8fa}.muted{color:#57606a}"
          # status only: each status is a symbol and a word; its color only repeats it
          ".ok{color:#1a7f37}.bad{color:#cf222e;font-weight:600}.caution{color:#9a6700;font-weight:600}"
          ".warn{color:#8250df;font-weight:600}.info{color:#57606a}.summary{font-size:16px}"
          ".strip{display:flex;flex-wrap:wrap;gap:2px;margin:6px 0}.day{display:inline-block;min-width:16px;"
          "height:18px;padding:0 2px;border:1px solid #d0d7de;font-size:11px;text-align:center;line-height:18px}"
          ".day.mark{border:2px solid #1f2328;font-weight:600}details{margin:12px 0}summary{cursor:pointer}"
          "nav a{display:inline-block;padding:6px 14px;margin-right:4px;border:1px solid #d0d7de;"
          "border-bottom:none;border-radius:6px 6px 0 0;text-decoration:none;color:#0969da}"
          "nav a.on{background:#f6f8fa;color:#1f2328;font-weight:600}nav{border-bottom:1px solid #d0d7de;"
          "margin-bottom:16px}</style>")


class Source:
    """Where the pages read from (the same defaults as the static page)."""

    def __init__(self, data: Path, mirror: Path | None, code_commit: str, lt2_mirror: Path | None, *,
                 state: Path | None = None, tasks: ops.TaskReader | None = None):
        """state: the folder of the studies' task files and logs (read only, for the hash backup log); tasks: reads
        the scheduled task list (ops.run_schtasks); None = not read."""
        self.data, self.mirror, self.code_commit, self.lt2_mirror = data, mirror, code_commit, lt2_mirror
        self.state, self.tasks = state, tasks

    def tasks_text(self) -> str | None:
        return self.tasks() if self.tasks is not None else None

    def _dir(self, p: Path | None) -> Path | None:
        return p if p is not None and p.is_dir() else None

    def lt1(self) -> list[dict[str, Any]]:
        return [dash.collect(self.data, m, self._dir(self.mirror), self.code_commit) for m in ("trial", "study")]

    def lt2(self) -> list[dict[str, Any]]:
        return [dash.collect(self.data, m, self._dir(self.lt2_mirror), None, dash.LT2) for m in ("trial", "study")]


def page(tab: str, src: Source, key: str, *, now: datetime) -> str:
    """One tab of the page: the static page's sections for that study (same checks, same display rules)."""
    nav = "".join(f"<a class='{'on' if t == tab else ''}' href='/{t}?{KEY_PARAM}={dash._e(key)}'>{dash._e(n)}</a>"
                  for t, n in TABS)
    parts = ["<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><meta name='referrer' content='no-referrer'>",
             f"<title>{dash._e(dict(TABS)[tab])} 운영 (비공개)</title>{_STYLE}</head><body>", f"<nav>{nav}</nav>",
             f"<p class='muted'>읽은 시각 {dash._e(ops.kst(now))} (새로 고침하면 다시 읽습니다). 이 PC에서만 열리는 "
             "읽기 전용 화면입니다. "
             + ("성과 값은 이 탭에만, 각 study의 리포트 파일에 적힌 그대로 나옵니다(J0 + 90부터)."
                if tab == "reports" else
                "성과 값은 보이지 않습니다(사전등록: 중간·최종 보고에서만, 판정 리포트 탭). 준비 기록은 파일과 "
                "해시를 직접 인용합니다.") + "</p>"]
    if tab == "reports":
        parts += reports_tab.reports_html(src.data, now)
    elif tab == "lt1":
        lt1 = src.lt1()
        c = ops.collect_checks("LT-FWD-01", dash.LT1, lt1, src.data, src.tasks_text(), src.state, now)
        parts += _study_top("LT-FWD-01", c, lt1, now,
                            f"인용한 구현 커밋 {dash._e(src.code_commit[:12])}.")
        parts += _details([p for s in lt1 for p in dash._study_html(s, src.code_commit, dash.LT1)])
    else:
        # every request date for the deviations; the request table keeps its window of the latest dates
        lt2, reqs = src.lt2(), dash.lt2_requests(src.data, last=ops.ALL_DATES)
        c = ops.collect_checks("LT-FWD-02", dash.LT2, lt2, src.data, src.tasks_text(), src.state, now, reqs)
        parts += _study_top("LT-FWD-02", c, lt2, now,
                            "실행은 시작 기록이 적은 커밋으로 해야 합니다. 이 화면에서는 준비 일수를 세지 않습니다.")
        parts += _details([p for s in lt2 for p in dash._study_html(s, s.get("code_commit") or "", dash.LT2)]
                          + dash._requests_html(reqs[-dash.LT2_REQUEST_DAYS:]))
    parts.append("</body></html>")
    return "\n".join(parts)


def _study_top(study_id: str, c: ops.Checks, summaries: list[dict[str, Any]], now: datetime, note: str) -> list[str]:
    """The top of a study tab: summary line, problem table, record-date strip, then the checks."""
    fs = overview.findings(c, now)
    return ([f"<h1>{dash._e(study_id)} 운영</h1><p class='muted'>{note}</p>"] + overview.summary_html(c, fs)
            + overview.problems_html(fs) + overview.strip_html(c, summaries, c.today) + ops.checks_html(c, now))


def _details(parts: list[str]) -> list[str]:
    """The DASH-01 sections (the same tables as the static page, in English), folded."""
    return ["<details><summary>상세 기록 (DASH-01 정적 페이지와 같은 표, 영어)</summary>", *parts, "</details>"]


def make_handler(src: Source, key: str, port_of: Callable[[], int],
                 now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "moneylab-dash"
        sys_version = ""

        def _send(self, status: HTTPStatus, body: str, extra: Sequence[tuple[str, str]] = ()) -> None:
            raw = body.encode("utf-8")
            self.send_response(status)
            for k, v in (*_HEADERS, *extra, ("Content-Type", "text/html; charset=utf-8"),
                         ("Content-Length", str(len(raw)))):
                self.send_header(k, v)
            self.end_headers()
            if getattr(self, "command", None) != "HEAD":
                self.wfile.write(raw)

        def _refuse(self, status: HTTPStatus, extra: Sequence[tuple[str, str]] = ()) -> None:
            self._send(status, f"<!DOCTYPE html><title>{status.value}</title><p>{status.value} {status.phrase}</p>",
                       extra)

        def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
            # http.server's own error page repeats request text (a malformed line, an unknown method, a key put
            # where it does not belong): answer with the generic page and the same headers instead
            try:
                status = HTTPStatus(code)
            except ValueError:
                status = HTTPStatus.BAD_REQUEST
            self.log_error("")
            self.close_connection = True
            self._refuse(status)

        def do_GET(self) -> None:  # noqa: N802 (http.server's name)
            try:
                url = urlsplit(self.path)
            except ValueError:  # a malformed request target
                self._refuse(HTTPStatus.BAD_REQUEST)
                return
            given = parse_qs(url.query, keep_blank_values=True).get(KEY_PARAM, [""])
            # a page for this server's own address only (a page from another site that points a host name at
            # 127.0.0.1 sends that name), and only with the key printed at start; exactly one Host header and
            # exactly one key parameter (blank ones count)
            hosts = self.headers.get_all("Host") or []
            host_ok = len(hosts) == 1 and hosts[0] in (f"{HOST}:{port_of()}", f"localhost:{port_of()}")
            if not host_ok or len(given) != 1 or not hmac.compare_digest(given[0].encode(), key.encode()):
                self._refuse(HTTPStatus.FORBIDDEN)
                return
            tab = url.path.strip("/") or TABS[0][0]
            if tab not in dict(TABS):
                self._refuse(HTTPStatus.NOT_FOUND)
                return
            try:
                body = page(tab, src, key, now=now())
            except Exception as exc:  # a read error shows as an error page, never as data
                self._refuse(HTTPStatus.INTERNAL_SERVER_ERROR)
                sys.stderr.write(f"dash app: reading failed: {type(exc).__name__}\n")
                return
            self._send(HTTPStatus.OK, body)

        def _not_get(self) -> None:
            self._refuse(HTTPStatus.METHOD_NOT_ALLOWED, (("Allow", "GET"),))

        do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = do_TRACE = do_CONNECT = _not_get  # noqa: N815

        # Logs name only a known method, a known tab and the numeric status: never request text (the path, the
        # query with the key, a key put in the path, or the text of a malformed request).
        def _route(self) -> str:
            try:
                path = urlsplit(getattr(self, "path", "") or "").path.strip("/") or TABS[0][0]
            except ValueError:
                return "-"
            return "/" + path if path in dict(TABS) else "-"

        def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
            method = getattr(self, "command", None)
            status = int(code) if isinstance(code, int) else "-"  # HTTPStatus is an int
            sys.stderr.write(f"{self.log_date_time_string()} {method if method in _METHODS else '-'} "
                             f"{self._route()} {status}\n")

        def log_error(self, format: str, *args: Any) -> None:  # noqa: A002 (http.server's signature)
            sys.stderr.write(f"{self.log_date_time_string()} request refused\n")

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 (http.server's signature)
            sys.stderr.write(f"{self.log_date_time_string()} -\n")

    return Handler


def make_server(src: Source, port: int = 0, key: str | None = None) -> tuple[ThreadingHTTPServer, str]:
    """A server bound to 127.0.0.1 only, and its access key."""
    key = key or secrets.token_urlsafe(32)
    holder: dict[str, int] = {}
    server = ThreadingHTTPServer((HOST, port), make_handler(src, key, lambda: holder["port"]))
    holder["port"] = server.server_address[1]
    server.daemon_threads = True
    return server, key


def url_of(server: ThreadingHTTPServer, key: str, tab: str = TABS[0][0]) -> str:
    return f"http://{HOST}:{server.server_address[1]}/{tab}?{KEY_PARAM}={key}"


def add_source_args(p: argparse.ArgumentParser) -> None:
    """The options that say where the page reads from (shared with moneylab.dash.page_check)."""
    p.add_argument("--data-dir", type=Path, default=Path(os.environ.get("MONEYLAB_DATA_DIR", "C:/MoneyLab/data")))
    p.add_argument("--mirror", type=Path, default=Path(os.environ.get("MONEYLAB_LT_FWD_HASH_MIRROR",
                                                                      "C:/MoneyLab-mirror")))
    p.add_argument("--code-commit", default=dash.DEFAULT_CODE)
    lt2_env = os.environ.get("MONEYLAB_LT_FWD2_HASH_MIRROR")
    p.add_argument("--lt2-mirror", type=Path, default=Path(lt2_env) if lt2_env else None,
                   help="the LT-FWD-02 hash mirror (default: $MONEYLAB_LT_FWD2_HASH_MIRROR; none = not set)")
    p.add_argument("--state-dir", type=Path, default=Path(os.environ.get("MONEYLAB_STATE_DIR", "C:/MoneyLab-state")),
                   help="where the hash backup logs are (read only; default: $MONEYLAB_STATE_DIR or C:/MoneyLab-state)")
    p.add_argument("--no-tasks", action="store_true", help="do not read the scheduled task list")


def source_of(args: argparse.Namespace) -> Source:
    return Source(args.data_dir, args.mirror, args.code_commit, args.lt2_mirror, state=args.state_dir,
                  tasks=None if args.no_tasks else ops.run_schtasks)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m moneylab.dash.app", description=__doc__.splitlines()[0])
    add_source_args(p)
    p.add_argument("--port", type=int, default=0, help="port on 127.0.0.1 (default: chosen by the system)")
    p.add_argument("--open", action="store_true", help="open the page in the default browser")
    args = p.parse_args(argv)
    server, key = make_server(source_of(args), args.port)
    url = url_of(server, key)
    print(f"MoneyLab operations page (read-only, 127.0.0.1 only): {url}\nStop with Ctrl+C.", flush=True)
    if args.open:
        threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
