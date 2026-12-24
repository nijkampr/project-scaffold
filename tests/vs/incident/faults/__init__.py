"""One module per real fault. An incident composes them.

  COMMITS, SETTINGS, RATES  as in incidents/__init__.py
  tickets_of(context)       tickets about this fault
  stuck(context)            the prod payments it left waiting at NOW, oldest first
  key(context, found)       where it is, which commit and deploy brought it, and whether main has a fix
"""
