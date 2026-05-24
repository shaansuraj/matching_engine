# Contributing

Thanks for taking the time to contribute.

## Development Setup

1. Fork the repository and clone your fork.
2. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   ```

   - Windows PowerShell:
     ```bash
     .\.venv\Scripts\Activate.ps1
     ```
   - Linux/macOS:
     ```bash
     source .venv/bin/activate
     ```

   ```bash
   pip install -r requirements.txt
   ```

3. Run tests:

   ```bash
   pytest
   ```

## Branching and Commits

- Create a dedicated branch for each change.
- Keep commits focused and atomic.
- Use clear commit messages that explain why the change exists.

## Pull Requests

Please include:

- A short summary of the change
- Why the change is needed
- Any behavior or API impact
- Tests added or updated (if relevant)

Before opening a PR, verify:

- `pytest` passes locally
- New behavior is documented in `README.md` or `docs/API.md` when applicable
- No generated runtime files (`logs/`, `data/`) are included

## Reporting Bugs

When filing an issue, include:

- Python version
- OS version
- Exact steps to reproduce
- Expected behavior
- Actual behavior
- Relevant logs or request/response payloads

## Code Style

- Follow existing project conventions
- Prefer small, composable functions
- Add tests for behavior changes
- Keep public-facing docs up to date with code changes
