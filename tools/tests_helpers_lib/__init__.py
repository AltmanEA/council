"""Internal implementation modules behind the ``tests_helpers`` facade.

Private layout owned by the ``tests_helpers`` module (facade
``tools/tests_helpers.py``); nothing here is a public contract — only the
facade's ``__all__`` is. Stdlib-only: the implementation modules below
import ``re`` and ``from __future__ import annotations`` and nothing else,
so ``check_all`` and ``classify_bump`` share the same rules without drift.
"""