"""
NicheIQs LangChain tools.

pip install langchain-core httpx

Usage:
    from langchain_tool import NicheScoreTool, TrendingNichesTool
    from langchain.agents import AgentExecutor, create_tool_calling_agent
    from langchain_anthropic import ChatAnthropic

    tools = [NicheScoreTool(api_key="your-key")]
    llm = ChatAnthropic(model="claude-opus-4-6")
    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(agent=agent, tools=tools)
    result = executor.invoke({"input": "Is 'AI invoice software for freelancers' worth building?"})
"""

from __future__ import annotations

import os
from typing import Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from nicheiqs_client import NicheIQsClient


# ── Input schemas ─────────────────────────────────────────────────────────────

class NicheScoreInput(BaseModel):
    niche: str = Field(
        ...,
        description=(
            "The market niche or business idea to evaluate. Be specific — "
            "'AI invoice software for freelance designers' scores better than 'invoicing'."
        ),
    )


class CompetitorsInput(BaseModel):
    niche: str = Field(..., description="The market niche to analyze for competitors.")


class ICPInput(BaseModel):
    niche: str = Field(..., description="The market niche to identify the ideal customer profile for.")


# ── Tools ─────────────────────────────────────────────────────────────────────

class NicheScoreTool(BaseTool):
    """
    Score a market niche 0–100 for winnability.
    Returns a full WinnabilityReport including score, verdict, breakdown, and agent_hints.
    """

    name: str = "score_niche"
    description: str = (
        "Score a business niche 0–100 for market winnability. "
        "Returns a verdict (STRONG/VIABLE/WEAK/CROWDED), four sub-scores "
        "(pain, demand, competition, monetization), and a go/no-go recommendation. "
        "Use this before committing to a market idea."
    )
    args_schema: Type[BaseModel] = NicheScoreInput
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, niche: str) -> str:
        with NicheIQsClient(self.api_key) as client:
            report = client.analyze(niche)

        score = report.get("score", 0)
        verdict = report.get("verdict", "unknown").upper()
        summary = report.get("summary", "")
        breakdown = report.get("breakdown", {})
        hints = report.get("agent_hints", {})
        related = report.get("related_niches", [])

        lines = [
            f"NICHE: {report.get('niche', niche)}",
            f"SCORE: {score}/100  VERDICT: {verdict}",
            f"SUMMARY: {summary}",
            "",
            "BREAKDOWN:",
            f"  Pain signal:    {breakdown.get('pain_score', '?')}/100",
            f"  Demand:         {breakdown.get('demand_score', '?')}/100",
            f"  Competition:    {breakdown.get('competition_score', '?')}/100  (higher = less crowded)",
            f"  Monetization:   {breakdown.get('monetization_score', '?')}/100",
            "",
            f"GO/NO-GO: {'PROCEED' if hints.get('should_proceed') else 'SKIP'}",
            f"ICP: {hints.get('icp', '')}",
            f"BIGGEST RISK: {hints.get('biggest_risk', '')}",
            f"MONETIZATION: {hints.get('monetization', '')}",
            f"NEXT STEP: {hints.get('next_step', '')}",
        ]

        if related:
            lines += ["", "RELATED NICHES TO SCORE NEXT:", *[f"  - {n}" for n in related]]

        recs = report.get("recommendations", [])
        if recs:
            lines += ["", "RECOMMENDATIONS:", *[f"  {i+1}. {r}" for i, r in enumerate(recs)]]

        return "\n".join(lines)

    async def _arun(self, niche: str) -> str:
        return self._run(niche)


class TrendingNichesTool(BaseTool):
    """Return the top 12 most-analyzed niches on NicheIQs with their scores."""

    name: str = "trending_niches"
    description: str = (
        "Get the 12 most-analyzed market niches on NicheIQs with their winnability scores. "
        "Useful for benchmarking or discovering what other founders are evaluating."
    )
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, _: str = "") -> str:
        with NicheIQsClient(self.api_key) as client:
            niches = client.trending()
        if not niches:
            return "No trending niches available."
        lines = ["TOP TRENDING NICHES:"]
        for n in niches:
            lines.append(
                f"  {n['score']:>5.1f}  {n['verdict'].upper():<8}  {n['niche']}"
            )
        return "\n".join(lines)

    async def _arun(self, _: str = "") -> str:
        return self._run()


class CompetitorsTool(BaseTool):
    """Identify competitors and market gaps for a niche. Starter plan required."""

    name: str = "niche_competitors"
    description: str = (
        "Scrape ProductHunt and Reddit to identify existing competitors, "
        "tool mentions, and market gaps for a niche. "
        "Returns a competitor list with pricing and traction, plus differentiation opportunities. "
        "Requires Starter plan."
    )
    args_schema: Type[BaseModel] = CompetitorsInput
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, niche: str) -> str:
        with NicheIQsClient(self.api_key) as client:
            result = client.competitors(niche)
        return str(result)

    async def _arun(self, niche: str) -> str:
        return self._run(niche)


class ICPTool(BaseTool):
    """Identify Ideal Customer Profile signals for a niche. Starter plan required."""

    name: str = "niche_icp"
    description: str = (
        "Scrape Reddit for Ideal Customer Profile signals: job titles, company sizes, "
        "co-mentioned tools, and verbatim pain quotes. "
        "Requires Starter plan."
    )
    args_schema: Type[BaseModel] = ICPInput
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, niche: str) -> str:
        with NicheIQsClient(self.api_key) as client:
            result = client.icp(niche)
        return str(result)

    async def _arun(self, niche: str) -> str:
        return self._run(niche)
