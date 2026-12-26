import pytest

from ple_runtime.paths import PathDenied, safe_resolve


def test_inside_workspace_ok(tmp_path):
    (tmp_path / "a.txt").write_text("hi")
    assert safe_resolve(tmp_path, "a.txt") == (tmp_path / "a.txt").resolve()


def test_dot_resolves_to_root(tmp_path):
    assert safe_resolve(tmp_path, ".") == tmp_path.resolve()


@pytest.mark.parametrize("bad", ["../x", "a/../../x", "/etc/passwd", "bad\0name"])
def test_traversal_and_absolute_denied(tmp_path, bad):
    with pytest.raises(PathDenied):
        safe_resolve(tmp_path, bad)


def test_symlink_escape_denied(tmp_path):
    outside = tmp_path.parent / "outside_secret.txt"
    outside.write_text("secret")
    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "link").symlink_to(outside)
    with pytest.raises(PathDenied):
        safe_resolve(ws, "link")
