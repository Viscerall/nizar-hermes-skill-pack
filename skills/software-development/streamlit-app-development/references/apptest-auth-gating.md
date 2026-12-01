# Testing a Streamlit auth gate with AppTest

`streamlit.testing.v1.AppTest` runs the real script, so it catches a gate that fails
to stop — the failure mode unit-testing an `is_authenticated()` helper never sees.

## Skeleton

```python
from pathlib import Path
from streamlit.testing.v1 import AppTest

DASHBOARD = Path(__file__).resolve().parent.parent / "dashboard.py"
PASSWORD = "test-password-local-only"


def _run(monkeypatch, password=PASSWORD):
    import app.auth as auth_mod

    def _fake_secret(name: str) -> str | None:
        return password if name == "APP_PASSWORD" else None

    # Patch the ACCESSOR, not os.environ — see "Secrets" below.
    monkeypatch.setattr(auth_mod, "_secret", _fake_secret)
    at = AppTest.from_file(DASHBOARD, default_timeout=60)
    at.run()
    return at


def test_fail_closed(monkeypatch):
    at = _run(monkeypatch, password=None)
    assert not at.exception
    assert not at.session_state.get("_auth_ok")
    assert not at.title, "dashboard rendered while APP_PASSWORD is unset"
    assert any("APP_PASSWORD" in str(e.value) for e in at.error)


def test_login(monkeypatch):
    at = _run(monkeypatch)
    at.text_input[0].set_value("Tester")     # name field, if the form has one
    at.text_input[1].set_value(PASSWORD)     # password
    at.button[0].click().run()
    assert at.session_state["_auth_ok"] is True
    assert at.session_state["_auth_user"] == "Tester"
```

## Rules that save a debugging loop

- **Patch the module-level secret accessor (`_secret`), not `os.environ`.** AppTest
  loads the project's `.streamlit/secrets.toml`, so a `monkeypatch.delenv` "fail-closed"
  test still sees the local dev password and passes/fails for the wrong reason.
- **Index-based selectors are positional.** Inserting a field anywhere above an existing
  one shifts every later index; update all of them in the same edit as the form change.
- **Assert absence of dashboard content, not presence of the form.** `assert not at.title`
  and `assert not at.metric` is what proves the gate closed; the login form can be present
  while the data pages leak.
- **`type="PASSWORD" in str(at.text_input[i].proto)`** verifies the field really masks input,
  and the enum naming varies across Streamlit versions so string-match the proto.
- Keep the test password a literal constant — never the real dev/prod password.
