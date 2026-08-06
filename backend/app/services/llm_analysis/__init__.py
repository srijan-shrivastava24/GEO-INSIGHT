"""
LLM analysis subpackage.

Synthesizes a single, site-wide `LLMAnalysis` from the deterministic
`PageScore` results of every successfully scored page on a site (see
`app.services.scoring`). Sends only structured score/finding data to the
LLM -- never raw HTML or extracted page content. This is the first stage
in the pipeline that performs networking beyond `app.services.discovery`
and `app.services.fetch`, and the only stage that calls an LLM.

Public entrypoint: `LLMAnalysisService.analyze(site_url, page_scores)`.
"""

from app.services.llm_analysis.llm_analysis_service import LLMAnalysisService

__all__ = ["LLMAnalysisService"]