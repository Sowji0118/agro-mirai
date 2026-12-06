"""Flask API layer — exposes ``DecisionEngine`` and the
``DataStore`` behind HTTP endpoints matching ``the project specification``.

Nothing outside ``src/`` imports the model classes directly after this
module; everything goes through ``create_app``.
"""
from agro_mirai.api.app import create_app

__all__ = ["create_app"]
