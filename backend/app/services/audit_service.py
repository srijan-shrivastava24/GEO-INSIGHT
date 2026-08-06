"""
Audit orchestration service.

Runs the full GEO audit pipeline for a single site, end to end:

    DiscoveryService -> FetchService -> ExtractionService -> ScoringService
        -> LLMAnalysisService -> ReportBuilderService -> AuditResult

Every stage already isolates its own per-item failures internally (a
single bad page never aborts a batch -- see each stage's own docstring).
This orchestrator adds one more layer on top of that: if a stage-level
call fails in some genuinely unexpected way (not a per-page failure, but
the stage itself raising), the whole audit still resolves to a `FAILED`
`AuditResult` rather than propagating an exception up into the route
layer.
"""

from __future__ import annotations

import uuid

from app.config import Settings, get_settings
from app.models.audit import AuditRequest, AuditResult, AuditStatus
from app.models.llm_analysis import LLMAnalysis
from app.services.discovery import DiscoveryService
from app.services.extract import ExtractionService
from app.services.fetch import FetchService
from app.services.llm_analysis import LLMAnalysisService
from app.services.report import ReportBuilderService
from app.services.scoring import ScoringService
from app.utils.logger import get_logger

logger = get_logger(__name__)


class AuditOrchestratorService:
    """Orchestrates the full GEO audit pipeline for a single site."""

    def __init__(
        self,
        settings: Settings | None = None,
        discovery_service: DiscoveryService | None = None,
        fetch_service: FetchService | None = None,
        extraction_service: ExtractionService | None = None,
        scoring_service: ScoringService | None = None,
        llm_analysis_service: LLMAnalysisService | None = None,
        report_builder_service: ReportBuilderService | None = None,
    ) -> None:
        """
        Every stage can be injected explicitly (e.g. for tests, to supply
        fakes/mocks); anything not provided is constructed from
        application settings, so production call sites can simply do
        `AuditOrchestratorService()`.

        Args:
            settings: Application settings. Defaults to `get_settings()`.
            discovery_service: Defaults to `DiscoveryService()`.
            fetch_service: Defaults to `FetchService()`.
            extraction_service: Defaults to `ExtractionService()`.
            scoring_service: Defaults to `ScoringService()`.
            llm_analysis_service: Defaults to a `LLMAnalysisService`
                constructed from `settings.gemini_api_key`, if configured.
                If no API key is configured and none is injected, this
                stage is skipped entirely at audit time (see `run_audit`)
                rather than failing to construct.
            report_builder_service: Defaults to `ReportBuilderService()`.
        """
        self._settings = settings or get_settings()

        self._discovery_service = discovery_service or DiscoveryService()
        self._fetch_service = fetch_service or FetchService()
        self._extraction_service = extraction_service or ExtractionService()
        self._scoring_service = scoring_service or ScoringService()
        self._report_builder_service = report_builder_service or ReportBuilderService()

        if llm_analysis_service is not None:
            self._llm_analysis_service = llm_analysis_service
        elif self._settings.gemini_api_key:
            self._llm_analysis_service = LLMAnalysisService(
                api_key=self._settings.gemini_api_key,
                model_name=self._settings.gemini_model,
                timeout_seconds=self._settings.gemini_timeout_seconds,
            )
        else:
            self._llm_analysis_service = None

    async def run_audit(self, request: AuditRequest) -> AuditResult:
        """
        Run the full audit pipeline for one site.

        Never raises. Any unexpected failure anywhere in the pipeline
        resolves to a `FAILED` `AuditResult` carrying a description of
        what went wrong, rather than propagating an exception.

        Args:
            request: The incoming audit request, carrying the site URL.

        Returns:
            A complete `AuditResult`. Its `status` reflects how much of
            the pipeline actually succeeded -- see `AuditStatus` and
            `ReportBuilderService` for the exact rules.
        """
        audit_id = uuid.uuid4()
        site_url = str(request.url)

        logger.info("Starting audit", extra={"audit_id": str(audit_id), "url": site_url})

        try:
            page_candidates = await self._discovery_service.discover(site_url)
            fetched_pages = await self._fetch_service.fetch_pages(page_candidates)
            extracted_pages = await self._extraction_service.extract_pages(fetched_pages)
            page_scores = await self._scoring_service.score_pages(extracted_pages)

            if self._llm_analysis_service is not None:
                llm_analysis = await self._llm_analysis_service.analyze(site_url, page_scores)
            else:
                logger.warning(
                    "LLM analysis skipped: no Gemini API key configured",
                    extra={"audit_id": str(audit_id), "url": site_url},
                )
                llm_analysis = LLMAnalysis(
                    site_url=site_url,
                    error="LLM analysis is not configured (missing Gemini API key).",
                )

            report = await self._report_builder_service.build_report(
                site_url=site_url,
                page_scores=page_scores,
                llm_analysis=llm_analysis,
                audit_id=audit_id,
            )
        except Exception as exc:
            # Defensive backstop: every stage above already isolates its
            # own per-item failures and is documented not to raise for
            # ordinary failure modes (unreachable site, failed fetch,
            # unparsable HTML, etc.). This branch exists for genuinely
            # unexpected failures -- e.g. a stage's own internal bug --
            # so the audit endpoint always gets a valid AuditResult back.
            logger.error(
                "Audit pipeline failed unexpectedly",
                extra={"audit_id": str(audit_id), "url": site_url, "error": str(exc)},
            )
            return AuditResult(
                audit_id=audit_id,
                url=site_url,
                status=AuditStatus.FAILED,
                message=f"Audit failed: {exc}",
            )

        logger.info(
            "Audit complete",
            extra={
                "audit_id": str(audit_id),
                "url": site_url,
                "status": report.status.value,
                "pages_audited": report.pages_audited,
            },
        )
        return report