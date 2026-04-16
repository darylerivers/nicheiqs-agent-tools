"""
NicheIQs CrewAI tools.

pip install crewai httpx

Usage:
    from crewai import Agent, Task, Crew
    from crewai_tool import NicheScoreTool, TrendingNichesTool

    scorer = NicheScoreTool(api_key="your-key")
    analyst = Agent(
        role="Market Research Analyst",
        goal="Identify the best market niche to build in",
        backstory="You evaluate market opportunities before any code is written.",
        tools=[scorer],
        verbose=True,
    )
    task = Task(
        description="Score 'AI invoice software for freelancers' and summarize the opportunity.",
        expected_output="A verdict with score, key risks, and whether to proceed.",
        agent=analyst,
    )
    crew = Crew(agents=[analyst], tasks=[task])
    result = crew.kickoff()
"""

from __future__ import annotations

import os
from typing import Optional

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from nicheiqs_client import NicheIQsClient


class NicheScoreTool(BaseTool):
    name: str = "NicheIQs Score"
    description: str = (
        "Score a market niche 0–100 for business winnability using real scraped signals "
        "(Reddit pain volume, Google Trends demand, ProductHunt competition density). "
        "Input: the niche name as a plain string. "
        "Output: structured report with score, verdict, go/no-go, and next step. "
        "Use before committing to any product or market idea."
    )
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, niche: str) -> str:
        with NicheIQsClient(self.api_key) as client:
            report = client.analyze(niche)

        score = report.get("score", 0)
        verdict = report.get("verdict", "unknown").upper()
        summary = report.get("summary", "")
        hints = report.get("agent_hints", {})
        breakdown = report.get("breakdown", {})
        related = report.get("related_niches", [])

        go_no_go = "PROCEED" if hints.get("should_proceed") else "DO NOT PROCEED"

        return (
            f"NICHE: {report.get('niche', niche)}\n"
            f"SCORE: {score}/100  |  VERDICT: {verdict}  |  RECOMMENDATION: {go_no_go}\n\n"
            f"SUMMARY:\n{summary}\n\n"
            f"SCORES:\n"
            f"  Pain signal:  {breakdown.get('pain_score', '?')}/100\n"
            f"  Demand:       {breakdown.get('demand_score', '?')}/100\n"
            f"  Competition:  {breakdown.get('competition_score', '?')}/100\n"
            f"  Monetization: {breakdown.get('monetization_score', '?')}/100\n\n"
            f"ICP: {hints.get('icp', 'n/a')}\n"
            f"BIGGEST RISK: {hints.get('biggest_risk', 'n/a')}\n"
            f"MONETIZATION: {hints.get('monetization', 'n/a')}\n"
            f"NEXT STEP: {hints.get('next_step', 'n/a')}\n\n"
            f"RELATED NICHES: {', '.join(related) if related else 'none'}"
        )


class TrendingNichesTool(BaseTool):
    name: str = "NicheIQs Trending"
    description: str = (
        "Fetch the 12 most-analyzed niches on NicheIQs with their winnability scores. "
        "No input required — call with an empty string. "
        "Useful for discovering hot markets or benchmarking a niche against real data."
    )
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, _: str = "") -> str:
        with NicheIQsClient(self.api_key) as client:
            niches = client.trending()
        if not niches:
            return "No trending niches available."
        lines = ["TRENDING NICHES (most analyzed):"]
        for n in niches:
            lines.append(
                f"  Score {n['score']:.0f}  [{n['verdict'].upper()}]  {n['niche']}"
            )
        return "\n".join(lines)


class UsageCheckTool(BaseTool):
    name: str = "NicheIQs Usage"
    description: str = (
        "Check remaining API quota for the current month. "
        "Call this before starting large batch scoring to confirm headroom. "
        "No input required — call with an empty string."
    )
    api_key: str = Field(default_factory=lambda: os.environ.get("NICHEIQS_API_KEY", ""))

    def _run(self, _: str = "") -> str:
        with NicheIQsClient(self.api_key) as client:
            u = client.usage()
        if u.get("is_payg"):
            return (
                f"Tier: {u['tier']} (pay-as-you-go, no monthly cap)\n"
                f"Used this month: {u['analyses_used_this_month']}"
            )
        return (
            f"Tier: {u['tier']}\n"
            f"Used: {u['analyses_used_this_month']} / {u['monthly_limit']}\n"
            f"Remaining: {u['analyses_remaining']}\n"
            f"Resets: {u['reset_date']}"
        )
