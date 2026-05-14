"""Side-effect imports so the platform tool registry sees workflow-private tools
and so the scraper adapter registry is populated.

No skill registry is loaded (none exists in this workflow). DSPy modules are
plain classes; they register nothing at import time.
"""
from workflows.dsa_question_generation.tools import custom_tools as _ct  # noqa: F401
from workflows.dsa_question_generation.scrapers import registry as _adapters  # noqa: F401
