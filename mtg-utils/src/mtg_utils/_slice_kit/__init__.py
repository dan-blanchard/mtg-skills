"""``slice-kit``: the everyday tools of a slice's builder, reviewer and coordinator.

A developer command (ADR-0074) beside ``proof-kit`` (ADR-0072), which stays the merge
proof and nothing else. It reads private data (the played pool, the replay fact tables,
the scoring root), writes only under its own work root, and never runs in CI on real
data. Nothing in production imports it, ``proof_kit`` / ``_proof_kit`` do not import it,
and none of its files is among the ones the proof kit's hash stamps. See
``docs/slice-kit.md``.
"""
