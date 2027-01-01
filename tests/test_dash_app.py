"""DASH-APP: the local operations page server (offline; a real server on 127.0.0.1 with synthetic study folders).

Checks: it binds to 127.0.0.1 only; a request without the key, with another key or for another host name is
refused; only GET is served; no performance value reaches a page; and serving writes nothing to the data folder
or the mirrors. The synthetic folders are the DASH-01 test builders (test_lt_fwd_dash, test_lt_fwd_dash_02)."""
from __future__ import annotations

import hashlib
import http.client
import json
import socket
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from test_lt_fwd_dash import SECRET, make_day
from test_lt_fwd_dash_02 import CODE2, make_day2

from moneylab.dash import app
from moneylab.dash import lt_fwd_dash as dash


def _w(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc), encoding="utf-8")


def _tree(*roots: Path) -> dict[str, tuple[int, int, str]]:
    """Every file and folder under the roots with its size, modification time and SHA-256 (folders: empty)."""
    out = {}
    for root in roots:
        for p in sorted(root.rglob("*")):
            st = p.stat()
            sha = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""
            out[p.as_posix()] = (st.st_size if p.is_file() else 0, st.st_mtime_ns, sha)
    return out


@pytest.fixture
def folders(tmp_path: Path) -> tuple[Path, Path, Path]:
    return make_folders(tmp_path)


def make_folders(tmp_path: Path) -> tuple[Path, Path, Path]:
    """LT-FWD-01 trial start and two days with a mirror, LT-FWD-02 trial start and one day, two request records."""
    data, mirror, mirror2 = tmp_path / "data", tmp_path / "mirror", tmp_path / "mirror-02"
    _w(data / "processed/lt_fwd_01-trial/start.json",
       {"label": "DRY_RUN", "r_day": "2026-12-22T00:00:00Z", "j0": "2026-12-23T00:00:00Z", "code_commit": "92e5f92",
        "created_utc": "2026-12-22T10:00:00Z"})
    for d in ("2026-12-25", "2026-12-26"):
        make_day(data, d, mirror=mirror)
    _w(data / "processed/lt_fwd_02-trial/start.json",
       {"label": "DRY_RUN", "r_day": "2026-12-29T00:00:00Z", "j0": "2026-12-30T00:00:00Z", "code_commit": CODE2,
        "mode": "trial", "study": "LT-FWD-02"})
    make_day2(data, "2026-12-30")
    for name in ("req_20261230T005912000000Z_snapshot.json", "req_20261230T022003000000Z_daily.json"):
        (data / "raw/upbit/lt_fwd_02_requests/2026-12-30").mkdir(parents=True, exist_ok=True)
        _w(data / "raw/upbit/lt_fwd_02_requests/2026-12-30" / name, {"url": "x"})
        _w(data / "raw/upbit/lt_fwd_02_requests/2026-12-30" / name.replace("req_", "res_"),
           {"status_code": 200, "parsed": {"best_ask": SECRET}})
    mirror2.mkdir()
    return data, mirror, mirror2


@pytest.fixture
def served(folders: tuple[Path, Path, Path]) -> Iterator[tuple[Any, str, int]]:
    data, mirror, mirror2 = folders
    server, key = app.make_server(app.Source(data, mirror, dash.DEFAULT_CODE, mirror2))
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        yield server, key, server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()
        t.join(5)


def _req(port: int, path: str, method: str = "GET", host: str | None = None) -> tuple[int, dict[str, str], str]:
    conn = http.client.HTTPConnection(app.HOST, port, timeout=10)
    try:
        conn.putrequest(method, path, skip_host=host is not None)
        if host is not None:
            conn.putheader("Host", host)
        conn.endheaders()
        r = conn.getresponse()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, r.read().decode("utf-8")
    finally:
        conn.close()


def test_the_server_binds_to_127_0_0_1_only(served):
    server, key, port = served
    assert server.server_address[0] == "127.0.0.1"
    assert app.url_of(server, key) == f"http://127.0.0.1:{port}/lt1?key={key}"
    assert len(key) >= 40  # secrets.token_urlsafe(32)
    # no host option: the module has no way to bind elsewhere
    with pytest.raises(SystemExit):
        app.main(["--host", "0.0.0.0"])


def test_two_servers_get_different_keys(folders):
    data, mirror, mirror2 = folders
    keys = []
    for _ in range(2):
        server, key = app.make_server(app.Source(data, mirror, dash.DEFAULT_CODE, mirror2))
        server.server_close()
        keys.append(key)
    assert keys[0] != keys[1]


@pytest.mark.parametrize("query", ["", "?key=", "?key=wrong", "?other=1", "?key={key}x", "?key={key}&key={key}",
                                   "?key={key}&key=", "?key=&key={key}"])
def test_a_request_without_the_right_key_is_refused(served, query):
    _server, key, port = served
    for tab in ("/", "/lt1", "/lt2", "/nope"):
        status, headers, body = _req(port, tab + query.format(key=key))
        assert status == 403, (tab, query)
        assert key not in body and "LT-FWD" not in body
        assert headers["cache-control"] == "no-store"


def test_another_host_name_is_refused_even_with_the_key(served):
    _server, key, port = served
    for host in ("evil.example:%d" % port, "127.0.0.1", f"127.0.0.1:{port + 1}", ""):
        assert _req(port, f"/lt1?key={key}", host=host)[0] == 403, host
    assert _req(port, f"/lt1?key={key}", host=f"localhost:{port}")[0] == 200


def test_two_host_headers_are_refused(served):
    _server, key, port = served
    conn = http.client.HTTPConnection(app.HOST, port, timeout=10)
    try:
        conn.putrequest("GET", f"/lt1?key={key}", skip_host=True)
        conn.putheader("Host", f"127.0.0.1:{port}")
        conn.putheader("Host", "evil.example")
        conn.endheaders()
        assert conn.getresponse().status == 403
    finally:
        conn.close()


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "TRACE"])
def test_only_get_is_served(served, method):
    _server, key, port = served
    status, headers, _body = _req(port, f"/lt1?key={key}", method)
    assert status == 405 and headers["allow"] == "GET"


def test_the_two_tabs_show_status_codes_dates_and_commits_but_no_performance_value(served, folders):
    _server, key, port = served
    status, headers, lt1 = _req(port, f"/lt1?key={key}")
    assert status == 200 and headers["content-type"].startswith("text/html")
    assert headers["referrer-policy"] == "no-referrer" and "default-src 'none'" in headers["content-security-policy"]
    status2, _h, lt2 = _req(port, f"/lt2?key={key}")
    assert status2 == 200
    assert _req(port, f"/?key={key}")[2].count("LT-FWD-01 operations") == 1  # "/" is the first tab
    for body in (lt1, lt2):
        assert f"/lt1?key={key}" in body and f"/lt2?key={key}" in body  # the tabs keep the key
        text = body.split("</head>", 1)[1].replace(key, "")  # the page, not its style sheet or the random key
        assert SECRET not in text and "98765432" not in text
        for word in ("equity", "weight", "return", "drawdown", "MDD", "price", "0.123", "0.3<"):
            assert word not in text, word
    assert "LT-FWD-01 operations" in lt1 and "LT-FWD-02" not in lt1.split("<nav>")[1].split("</nav>")[1]
    assert "2026-12-25" in lt1 and "ACTIVE" in lt1 and "TARGET" in lt1 and dash.DEFAULT_CODE[:12] in lt1
    assert "LT-FWD-02 operations" in lt2 and "2026-12-30" in lt2 and "2 of 40" in lt2 and CODE2[:8] in lt2
    assert "lt_fwd_01" not in lt2.split("</nav>")[1]
    assert _req(port, f"/nope?key={key}")[0] == 404


def test_the_tabs_show_what_the_static_page_shows(served, folders):
    """Same checks, same display rules: each study section is the static page's section for that study."""
    data, mirror, mirror2 = folders
    _server, key, port = served
    lt1, lt2 = _req(port, f"/lt1?key={key}")[2], _req(port, f"/lt2?key={key}")[2]
    for s in [dash.collect(data, m, mirror, dash.DEFAULT_CODE) for m in ("trial", "study")]:
        assert "\n".join(dash._study_html(s, dash.DEFAULT_CODE, dash.LT1)) in lt1
    for s in [dash.collect(data, m, mirror2, None, dash.LT2) for m in ("trial", "study")]:
        assert "\n".join(dash._study_html(s, s.get("code_commit") or "", dash.LT2)) in lt2
    assert "\n".join(dash._requests_html(dash.lt2_requests(data))) in lt2


def test_serving_writes_nothing(served, folders):
    data, mirror, mirror2 = folders
    _server, key, port = served
    before = _tree(data, mirror, mirror2)
    for path in (f"/lt1?key={key}", f"/lt2?key={key}", "/lt1", f"/?key={key}"):
        _req(port, path)
    _req(port, f"/lt1?key={key}", "POST")
    assert _tree(data, mirror, mirror2) == before


def test_the_key_is_not_logged(served, capsys):
    _server, key, port = served
    _req(port, f"/lt1?key={key}")
    _req(port, f"/lt2?key={key}x")
    err = capsys.readouterr().err
    assert "/lt1" in err and key not in err


def _raw(port: int, data: bytes) -> bytes:
    with socket.create_connection((app.HOST, port), timeout=10) as sock:
        sock.sendall(data)
        chunks = []
        while chunk := sock.recv(65536):
            chunks.append(chunk)
    return b"".join(chunks)


def test_logs_show_no_request_text(served, capsys):
    """DASH-APP review 1: a key put in the path, an unknown method or a malformed request line is not logged."""
    _server, key, port = served
    assert key not in _req(port, f"/{key}?key={key}")[2]
    answers = [_raw(port, f"FOO{key} /lt1 HTTP/1.1\r\nHost: x\r\n\r\n".encode()),
               _raw(port, f"GET /lt1?key={key} HTTP/9{key}\r\n\r\n".encode()),
               _raw(port, f"{key}\r\n\r\n".encode()),
               _raw(port, f"GET http://[{key} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n\r\n".encode())]
    _req(port, f"/lt2?key={key}")
    err = capsys.readouterr().err
    assert key not in err and "FOO" not in err and "Traceback" not in err
    for answer in answers:  # generic error pages with the same headers, no request text
        assert answer.startswith(b"HTTP/1."), answer[:40]
        assert key.encode() not in answer and b"FOO" not in answer and b"Cache-Control: no-store" in answer
    assert "GET /lt2 200" in err and "GET - 404" in err
