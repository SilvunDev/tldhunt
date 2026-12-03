# Contributing to tldhunt

Thanks for helping. Bug reports, ideas and pull requests are welcome.

## Before you start

- Check the [existing issues](https://github.com/SilvunDev/tldhunt/issues).
- For a large change, open an issue first so we can agree on the approach.
- Be kind: see the [Code of Conduct](CODE_OF_CONDUCT.md).

## Development setup

```powershell
git clone https://github.com/SilvunDev/tldhunt
cd tldhunt
python -m venv .venv
.venv\Scripts\Activate.ps1        # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## Checks

Run all three before opening a pull request:

```bash
ruff check .
ruff format --check .
pytest
```

## Rules

- **Runtime is standard library only.** Do not add runtime dependencies.
- **Tests never use the real network.** Mock `tldhunt.net.get`, `socket.create_connection`
  or the opener. `tests/conftest.py` blocks real access and fails the test if it is attempted.
- Keep modules small and focused (`sources`, `dns`, `rdap`, `whois`, `http`, `cli`).
- Code, comments, docs and CLI messages are written in English.
- Add a line to `CHANGELOG.md` under `Unreleased`.
- Use realistic but invented data in tests and examples. Never include real personal data.

## Pull requests

- One topic per pull request.
- Describe what changed and why, and how you tested it.
- Keep the diff free of unrelated formatting changes.
