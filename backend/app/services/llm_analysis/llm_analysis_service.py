"""
LLM analysis service.

Given a site URL and the list of `PageScore` results for its pages (see
`app.services.scoring`), synthesizes a single, site-wide `LLMAnalysis` by
calling Google's Gemini API.

Explicitly out of scope for this module (by design):
- Sending raw HTML or `ExtractedPage` content to the LLM -- only
  already-computed `PageScore` fields (scores + findings) ever leave this
  process as part of the prompt.
- Building the final audit report (that's `ReportBuilderService`'s job).
- Any deterministic scoring logic -- this stage only narrates and
  synthesizes what `ScoringService` already computed.

Unlike every earlier pipeline stage, this service operates at *audit-run*
granularity rather than *per-page* granularity: it produces exactly one
`LLMAnalysis` per call, because the required report sections (executive
summary, business impact, overall conclusion) describe the site as a
whole. The "one failed unit must never fail the batch" rule from earlier
stages is preserved at this new granularity as "this call never raises --
any failure (no scorable pages, network error, timeout, safety block, or
an unvalidatable response) is captured on `LLMAnalysis.error` instead."
"""

from __future__ import annotations

import json

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.models.llm_analysis import LLMAnalysis
from app.models.page_score import PageScore
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Model name as of this SDK/API generation. Gemini model availability and
# naming change over time -- verify this against current Google AI Studio /
# Gemini API documentation before relying on it in production, and prefer
# overriding it via the `model_name` constructor argument rather than
# editing this default in place.
_DEFAULT_MODEL_NAME = "gemini-2.0-flash"

# LLM calls take meaningfully longer than the structural HTTP fetches
# elsewhere in this pipeline, so this default is higher than
# FetchService's.
_DEFAULT_TIMEOUT_SECONDS = 30.0

# Defensive cap on how many pages' scores are included in the prompt. The
# discovery stage already bounds a site to ~10 pages, so this should never
# bind in practice -- it exists purely so a pathological input list can't
# produce an unbounded prompt.
_MAX_PAGES_IN_PROMPT = 30

_SYSTEM_INSTRUCTION = """\
You are a GEO (Generative Engine Optimization) auditor. GEO measures how \
well a website is structured to be read, understood, and cited by AI \
systems such as ChatGPT, Perplexity, and Google AI Overviews -- distinct \
from traditional SEO ranking.

You will be given deterministic, rule-based structural scores (0-100) for \
a set of pages on one website, along with the specific findings that \
produced each score. Base your analysis strictly on this data. Do not \
invent facts, statistics, or claims about the site that aren't supported \
by the provided scores and findings.

Respond with the requested structured fields:
- executive_summary: a short, high-level summary of the site's overall \
GEO posture.
- strengths: what the site is already doing well, grounded in the data.
- weaknesses: where the site is structurally weak, grounded in the data.
- priority_fixes: the highest-impact changes to make first, ordered by \
priority.
- geo_recommendations: broader recommendations for improving generative-\
engine visibility.
- business_impact: what these findings mean for the business in \
practical terms.
- overall_conclusion: a closing assessment tying the analysis together.
"""


class _LLMAnalysisContent(BaseModel):
    executive_summary: str
    strengths: list[str]
    weaknesses: list[str]
    priority_fixes: list[str]
    geo_recommendations: list[str]
    business_impact: str
    overall_conclusion: str




class _LLMAnalysisContent(BaseModel):
    """
    Internal schema for exactly what the LLM is asked to produce.

    Deliberately narrower than `LLMAnalysis`: fields the service itself is
    responsible for (`site_url`, `model_name`, `generated_at`, `error`)
    are not requested from the model at all, so there's no risk of the LLM
    fabricating or contradicting values that should come from the caller.
    """

    executive_summary: str
    strengths: list[str]
    weaknesses: list[str]
    priority_fixes: list[str]
    geo_recommendations: list[str]
    business_impact: str
    overall_conclusion: str


class LLMAnalysisService:
    """Synthesizes a site-wide LLMAnalysis from PageScore data via Gemini."""

    def __init__(
        self,
        api_key: str,
        model_name: str = _DEFAULT_MODEL_NAME,
        timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        """
        Args:
            api_key: Gemini API key. Required -- there is no safe default
                for a secret. Callers are expected to source this from
                configuration (e.g. `Settings.gemini_api_key`), not
                hardcode it.
            model_name: Which Gemini model to call.
            timeout_seconds: Per-request timeout for the Gemini API call.
        """
        self._model_name = model_name
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
        )

    async def analyze(self, site_url: str, page_scores: list[PageScore]) -> LLMAnalysis:
        """
        Synthesize a site-wide LLMAnalysis from a batch of PageScore results.

        Pages with `error` set (i.e. they never made it through scoring)
        are excluded from what's sent to the LLM -- there's nothing useful
        to say about a page with no score. The original `page_scores` list
        passed in is never mutated.

        This call never raises. Any failure -- no scorable pages, a
        network error, a timeout, a safety block, or a response that
        doesn't validate against the expected schema -- is captured on the
        returned `LLMAnalysis.error` instead.

        Args:
            site_url: The site these page scores belong to.
            page_scores: Typically the output of `ScoringService.score_pages()`.

        Returns:
            A single `LLMAnalysis`. Never `None`, never raises.
        """
        scorable_pages = [p for p in page_scores if p.error is None][:_MAX_PAGES_IN_PROMPT]

        if not scorable_pages:
            logger.info(
                "No successfully scored pages to analyze",
                extra={"site_url": site_url, "input_page_count": len(page_scores)},
            )
            return LLMAnalysis(
                site_url=site_url,
                error="No successfully scored pages available for analysis.",
            )

        logger.info(
            "Starting LLM analysis",
            extra={"site_url": site_url, "scorable_page_count": len(scorable_pages)},
        )

        try:
            prompt = self._build_prompt(site_url, scorable_pages)
            response = await self._client.aio.models.generate_content(
                model=self._model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=_SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=_LLMAnalysisContent,
                ),
            )
            # Re-validate through Pydantic explicitly rather than trusting
            # the SDK's own `.parsed` convenience attribute -- keeps the
            # validation boundary consistent with how every other stage in
            # this pipeline treats external/untyped data.
            content = _LLMAnalysisContent.model_validate_json(response.text)
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            logger.warning(
                "LLM response failed schema validation",
                extra={"site_url": site_url, "error": str(exc)},
            )
            return LLMAnalysis(site_url=site_url, model_name=self._model_name, error=str(exc))
        except Exception as exc:
            # Broad by design: covers network errors, timeouts, safety
            # blocks, and any other Gemini SDK failure mode. This is what
            # lets analyze() honor "never raises" regardless of what goes
            # wrong inside the SDK call.
            logger.warning(
                "LLM analysis call failed",
                extra={"site_url": site_url, "error": str(exc)},
            )
            return LLMAnalysis(site_url=site_url, model_name=self._model_name, error=str(exc))

        analysis = LLMAnalysis(
            site_url=site_url,
            executive_summary=content.executive_summary,
            strengths=content.strengths,
            weaknesses=content.weaknesses,
            priority_fixes=content.priority_fixes,
            geo_recommendations=content.geo_recommendations,
            business_impact=content.business_impact,
            overall_conclusion=content.overall_conclusion,
            model_name=self._model_name,
            error=None,
        )

        logger.info(
            "LLM analysis complete",
            extra={"site_url": site_url, "model_name": self._model_name},
        )
        return analysis

    # -- prompt construction --------------------------------------------------

    @staticmethod
    def _build_prompt(site_url: str, scorable_pages: list[PageScore]) -> str:
        """
        Build the prompt text sent to the LLM.

        Contains only `site_url` and each page's `PageScore` fields
        (scores + findings) -- structurally, there is nothing else in
        scope to include, since this method's input type is `list[PageScore]`.
        """
        payload = {
            "site_url": site_url,
            "pages": [page.model_dump(mode="json") for page in scorable_pages],
        }
        return (
            "Analyze the following website's GEO audit data and respond with "
            "the requested structured fields.\n\n"
            f"SITE DATA (JSON):\n{json.dumps(payload, indent=2)}"
        )