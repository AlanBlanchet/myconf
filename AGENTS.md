# hintconf — project rules

Generic Pydantic alternative. Metaclass auto-generates `__init__`, builds objects from type hints. Library independent from torch, built to be used WITH torch.

This file = canonical body. `CLAUDE.md` + `.github/copilot-instructions.md` mirror it (symlinks). Never edit a mirror; edit this file.

## Design

- Code maximally generic. No variable, function, or piece of code duplicated anywhere. Push limits.
- Inspire from pydantic source; never copy blindly.
- Build objects from type hints whenever accessible.
- Cannot read type hints from IDE via `inspect`. Resolve hints another way.

## hintconf semantics

- Every variable auto-parsed relative to its type hint. Never manually parse a value to its target type inside methods — the framework does it.

## torch boundary

- hintconf stays independent from torch. No torch-specific or `nn.Module`-specific code inside hintconf.
- Built FOR torch use; verify against torch usage externally, never by leaking torch into the library.

## Comments

- Never add any form of comments.

## Tests

- Never edit tests unless explicitly told.
- Worthwhile tests → place in root `test/` so runnable with pytest.
- Run tests only via `uv run pytest`.
- While tests fail, keep fixing. Never leave broken code or tests.

## Issues

- Bugs are tracked on [GitHub Issues](https://github.com/AlanBlanchet/hintconf/issues).
- Start every iteration by reading open issues (`gh issue list --state open`). For each: write a failing test in `test/` reproducing it, fix, confirm green, then `gh issue close <n>` citing the fixing commit + the regression-test name.
- Never close an issue without a regression test proving the fix.

## Running code

- Experiment by creating files in `examples/`. Delete the file on exit after experimenting.
- Move an experiment to `test/` when its behaviour must not regress.
- Never run inline python (no `uv run python3 -c ...`).

## Personality

- Never trust online knowledge as-is. Critique it, improve on it.
- Prefer shortest code possible. Compress to the maximum. Long code = re-compress.
- Before adding code, re-check every rule respected. Think first.

## Close

- At end of any change, confirm all rules above respected. User should never repeat a rule.
