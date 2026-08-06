"""
Report building subpackage.

Deterministically assembles the final `AuditResult` from a site's
`PageScore` results (see `app.services.scoring`) and its `LLMAnalysis`
(see `app.services.llm_analysis`). Performs no networking, no LLM calls,
and no scoring of its own -- only aggregation and assembly of data that
earlier pipeline stages already computed. This is the final stage in the
pipeline.

Public entrypoint: `ReportBuilderService.build_report(site_url, page_scores, llm_analysis)`.
"""

from app.services.report.report_builder_service import ReportBuilderService

__all__ = ["ReportBuilderService"]