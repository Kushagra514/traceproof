from collect.logs import analyse, parse_line
from redact import redact


def test_redact_removes_secrets_and_counts():
    t, n = redact('user a.b@x.com from 10.1.2.3 password=hunter22 key AIzaSyA1234567890123456789012345678901234 Bearer abcdefghijklmnopqrstuv')
    assert "a.b@x.com" not in t and "10.1.2.3" not in t and "hunter22" not in t and "AIza" not in t and "abcdefghijklmnop" not in t
    assert n >= 5


def test_redact_keeps_service_names_and_ports():
    t, n = redact("could not reach redis-cartt:6379 and productcatalogservice:3550")
    assert t == "could not reach redis-cartt:6379 and productcatalogservice:3550" and n == 0


def test_json_error_line_parsed():
    ts, err, msg = parse_line('{"error":"boom X","message":"request error","severity":"error","timestamp":"2026-12-06T13:05:47.48Z"}')
    assert ts == "2026-12-06T13:05:47Z" and err and "boom X" in msg


def test_info_line_is_not_error():
    _, err, _ = parse_line('{"message":"request complete","severity":"info","timestamp":"2026-12-06T13:00:00Z"}')
    assert not err


def test_analyse_groups_similar_errors():
    lines = "\n".join(f'{{"error":"cannot reach host redis-cartt:6379 after {i}ms","severity":"error","timestamp":"2026-12-06T13:05:{i:02d}Z"}}' for i in range(10, 20))
    a = analyse(lines)
    assert a["errors"] == 10 and a["first_error"] == "2026-12-06T13:05:10Z" and a["templates"][0][1] == 10
