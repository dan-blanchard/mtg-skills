"""The proof kit and the precon scoring runs: developer commands, never run in CI
(ADR-0072).

``proof-kit`` dumps every per-card value the tuner reads for the whole card pool of ONE
source tree, keeps one full dump per merged main (a baseline), and compares two dumps;
``precon-score`` runs the tuner on the 55 precon decks against a base run. Both run a
target tree's code over private data under a private cache, so nothing here is imported
by production code, and nothing in production imports this package. See
``docs/proof-kit.md``.

Layout: ``roots`` (the two work roots), ``lock`` (one dump / one scoring run at a time),
``cache`` (the private cache the workers run under), ``dump`` (stamps, the worker
runner, the full / quick / baseline dumps), ``verdict`` / ``quick_verdict`` / ``cmp``
(comparing dumps), ``adopt`` (an old kit's baselines taken over), ``cleanup``, ``score``
(the scoring runs). ``workers/`` holds the plain scripts handed to a Python started with
the TARGET tree first on its path (they import nothing of this package); ``duck/`` holds
the DuckDB scripts, run by ``uv run --script`` with their own inline dependencies.
"""
