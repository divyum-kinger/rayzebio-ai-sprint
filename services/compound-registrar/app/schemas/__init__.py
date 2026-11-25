"""Pydantic v2 models that mirror contracts/compound.schema.json.

The JSON schema is the source of truth. These models are its Python form:
the API validates requests with them and builds responses from them, and the
tests check that every contract fixture round-trips through them unchanged.
"""
