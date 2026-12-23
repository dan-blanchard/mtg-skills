"""The guards: programs that refuse a wrong step and say what is missing.

``docs/dev/guards.md`` says what each one refuses. Claude Code's hooks, git's commit
hook, ``slice-kit merge`` and the test suite run them; nobody has to remember to.
Standard library only: a hook runs before every shell command of every agent, so
nothing here may import the rest of ``mtg_utils``.
"""
