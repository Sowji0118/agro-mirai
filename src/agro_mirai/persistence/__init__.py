"""Storage layer.

Everything downstream talks to a database through :class:`DataStore`
(``store.py``) — never to SQLite or Supabase directly (repository conventions hard
rule #3). ``models.py`` holds the plain dataclasses mirroring
``the project specification``; ``sqlite_store.py`` and ``supabase_store.py``
are the two concrete implementations.
"""
