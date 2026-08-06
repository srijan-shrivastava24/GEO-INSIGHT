"""
Website discovery subpackage.

Discovers a small, prioritized set of important pages on a business
website (home, about, services, pricing, etc.) without fetching or
extracting page content, scoring anything, or involving AI. This is a
structural discovery step intended to run *before* any content-extraction
or GEO-scoring pipeline.

Public entrypoint: `DiscoveryService.discover(url)`.
"""

from app.services.discovery.discovery_service import DiscoveryService

__all__ = ["DiscoveryService"]