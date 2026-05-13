"""Platform runtime package.

Named ``platform_core`` (not ``platform``) so it does not shadow Python's
standard-library :mod:`platform` module, which is imported by several
third-party dependencies (LiteLLM, Langfuse, etc.).
"""

__all__ = []
