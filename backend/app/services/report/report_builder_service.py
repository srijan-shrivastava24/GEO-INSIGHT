"""
Report building service.

Given a site's `PageScore` results (see `app.services.scoring`) and its
`LLMAnalysis` (see `app.services.llm_analysis`), deterministically
assembles the final `AuditResult`.

Explicitly out of scope for this module (by design):
- Calling any LLM -- `llm_analysis` is received as already-computed input,
  never generated here.
- Any networking of any kind.
- Any new scoring logic -- `average_score`/`pages_audited`/`pages_failed`
  are simple arithmetic over `page_scores`, not new judgments about page
  quality.

This is the final stage in the pipeline. Its output, `AuditResult`, is
what the audit endpoint ultimately returns.
"""

from __future__ import annotations

import uuid

from app.models.audit import AuditResult, AuditStatus
from app.models.llm_analysis import LLMAnalysis
from app.models.page_score import PageScore
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ReportBuilderService:
    """Deterministically assembles an AuditResult from PageScore + LLMAnalysis."""

    async def build_report(
        self,
        site_url: str,
        page_scores: list[PageScore],
        llm_analysis: LLMAnalysis,
        audit_id: uuid.UUID | None = None,
    ) -> AuditResult:
        """
        Build the final audit report.

        This method is `async` for pipeline-shape consistency with every
        other stage's public API, even though there is no I/O here --
        the same documented deviation already established for
        `ScoringService.score_pages`.

        Any unexpected internal error is caught and converted into a
        minimal, degraded `AuditResult` (`status=FAILED`) rather than
        raising an uncaught exception into the caller -- this stage never
        aborts the audit run, no matter what went wrong upstream.

        Args:
            site_url: The site this report covers.
            page_scores: Typically the output of `ScoringService.score_pages()`.
                May include pages with `error` set from any earlier
                pipeline stage -- these are preserved in the report, not
                dropped.
            llm_analysis: Typically the output of `LLMAnalysisService.analyze()`.
                May itself have `error` set; this does not prevent a
                report from being built.
            audit_id: The audit run's identifier, if one was already
                assigned upstream (e.g. by the orchestrator when the
                request was first received). If omitted, `AuditResult`
                generates a new one.

        Returns:
            A single `AuditResult`. Never `None`, never raises.
        """
        try:
            successful_pages = [
                page
                for page in page_scores
                if page.error is None and page.overall_score is not None
            ]
            pages_audited = len(successful_pages)
            pages_failed = len(page_scores) - pages_audited
            average_score = self._compute_average_score(successful_pages)

            status, message = self._determine_status_and_message(
                pages_audited=pages_audited,
                pages_failed=pages_failed,
                llm_analysis=llm_analysis,
            )

            result_kwargs = dict(
                url=site_url,
                status=status,
                message=message,
                page_scores=page_scores,
                llm_analysis=llm_analysis,
                average_score=average_score,
                pages_audited=pages_audited,
                pages_failed=pages_failed,
            )
            if audit_id is not None:
                result_kwargs["audit_id"] = audit_id

            report = AuditResult(**result_kwargs)
        except Exception as exc:
            logger.error(
                "Failed to build audit report",
                extra={"site_url": site_url, "error": str(exc)},
            )
            fallback_kwargs = dict(
                url=site_url,
                status=AuditStatus.FAILED,
                message=f"Failed to build audit report: {exc}",
            )
            if audit_id is not None:
                fallback_kwargs["audit_id"] = audit_id
            return AuditResult(**fallback_kwargs)

        logger.info(
            "Audit report built",
            extra={
                "site_url": site_url,
                "status": report.status.value,
                "pages_audited": report.pages_audited,
                "pages_failed": report.pages_failed,
                "average_score": report.average_score,
            },
        )
        return report

    # -- aggregation helpers ----------------------------------------------------

    @staticmethod
    def _compute_average_score(successful_pages: list[PageScore]) -> float | None:
        """Mean `overall_score` across successfully scored pages, or None if empty."""
        if not successful_pages:
            return None
        total = sum(page.overall_score for page in successful_pages)  # type: ignore[misc]
        return round(total / len(successful_pages), 1)

    @staticmethod
    def _determine_status_and_message(
        pages_audited: int, pages_failed: int, llm_analysis: LLMAnalysis
    ) -> tuple[AuditStatus, str]:
        """
        Decide the audit's final status and a human-readable summary message.

        - FAILED: no page produced a usable score -- there's nothing to report.
        - PARTIAL: at least one page scored, but the LLM analysis stage
          failed -- the deterministic data is solid, the narrative isn't.
        - COMPLETED: both the scoring and analysis stages succeeded.
        """
        if pages_audited == 0:
            return (
                AuditStatus.FAILED,
                "No pages could be audited. See individual page errors for details.",
            )

        if llm_analysis.error is not None:
            return (
                AuditStatus.PARTIAL,
                f"Audited {pages_audited} page(s) successfully "
                f"({pages_failed} failed), but LLM analysis could not be "
                f"completed: {llm_analysis.error}",
            )

        return (
            AuditStatus.COMPLETED,
            f"Audited {pages_audited} page(s) successfully "
            f"({pages_failed} failed) and generated a full analysis.",
        )