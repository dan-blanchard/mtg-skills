"""The library behind ``xmage-kit`` (``docs/xmage-kit.md``, ADR-0076): the card files of
the XMage engine read as TEXT, beside our own records of the same cards.

It compares and drafts for a developer. Nothing in production imports it, no number
reads it, and it writes into no card data. XMage's files stay outside the repository:
nothing of their text is here, only the names of its classes and the order of their
arguments.
"""
