"""Private internal implementation of the ``manifest`` module.

Nothing here is public contract: the public surface is the eight names
re-exported by the facade ``tools/gen_manifest.py`` (see that module for the
contract). Private layout per the 2026-12-28 module re-layout; dependencies
are stdlib + PyYAML only.
"""