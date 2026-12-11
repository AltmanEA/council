"""Registry constants and helper predicates for scenario roles."""

CORE_ROLES = ("architect", "security", "designer")
EXTENDED_ROLES = ("operations",)
ALL_REGISTRY = frozenset(CORE_ROLES) | frozenset(EXTENDED_ROLES)
ROLE_DISPLAY = {
    "architect": "Architect",
    "security": "Reliability & Security Specialist",
    "designer": "Human-Centric Designer",
    "operations": "Operations Engineer",
}
MAX_ROLES = 5
# DEFAULT_FULL_CORE is THE SAME object as CORE_ROLES, not a copy.
DEFAULT_FULL_CORE = CORE_ROLES


def is_core(slug):
    """Return True if *slug* is one of the core role slugs."""
    return slug in CORE_ROLES


def is_registered(slug):
    """Return True if *slug* is registered anywhere in ALL_REGISTRY."""
    return slug in ALL_REGISTRY


__all__ = [
    "CORE_ROLES",
    "EXTENDED_ROLES",
    "ALL_REGISTRY",
    "ROLE_DISPLAY",
    "MAX_ROLES",
    "DEFAULT_FULL_CORE",
    "is_core",
    "is_registered",
]
