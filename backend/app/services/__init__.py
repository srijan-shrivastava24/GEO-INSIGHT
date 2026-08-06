"""
Service layer: business logic, decoupled from HTTP concerns.

Routes call into services; services never import from `routes`. This keeps
the dependency direction one-way (routes -> services -> models/utils) so
business logic stays testable and reusable outside of FastAPI.
"""
