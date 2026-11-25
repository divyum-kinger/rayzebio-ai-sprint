"""Persistence: SQLAlchemy 2.0 on SQLite.

models.py     - tables
database.py   - engine, schema creation, immutability triggers
ids.py        - registration IDs (RZ-NNNNNN) and form IDs
repository.py - the only code that reads/writes these tables
"""
