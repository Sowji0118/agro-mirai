"""AGRO MIRAI application package.

introduces the first application code: the data-acquisition
adapters under :mod:`agro_mirai.acquisition`. Everything here is built
against the shared domain schemas, enums, and conventions —
no module reaches an external HTTP/GEE client directly; it goes through
an adapter.
"""

__all__ = ["acquisition"]
