"""
CrewAI example: multi-agent market research crew.

pip install crewai httpx
NICHEIQS_API_KEY=your-key ANTHROPIC_API_KEY=your-key python examples/crewai_research_crew.py

Crew:
  1. Scout agent — finds trending niches and picks 3 to evaluate
  2. Analyst agent — scores each niche with NicheIQs
  3. Strategist agent — synthesizes results into a go-to-market recommendation
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crewai import Agent, Task, Crew, Process
from crewai_tool import NicheScoreTool, TrendingNichesTool, UsageCheckTool

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
NICHEIQS_API_KEY = os.environ.get("NICHEIQS_API_KEY", "")

if not ANTHROPIC_API_KEY or not NICHEIQS_API_KEY:
    print("Set ANTHROPIC_API_KEY and NICHEIQS_API_KEY environment variables.")
    sys.exit(1)

score_tool = NicheScoreTool(api_key=NICHEIQS_API_KEY)
trending_tool = TrendingNichesTool(api_key=NICHEIQS_API_KEY)
usage_tool = UsageCheckTool(api_key=NICHEIQS_API_KEY)

# ── Agents ─────────────────────────────────────────────────────────────────────

scout = Agent(
    role="Market Scout",
    goal="Identify the 3 most promising niche categories from trending data",
    backstory=(
        "You monitor market trends and surface underexplored opportunities. "
        "You look for niches with real buyer urgency and weak incumbents."
    ),
    tools=[trending_tool, usage_tool],
    llm="claude-opus-4-6",
    verbose=True,
)

analyst = Agent(
    role="Quantitative Analyst",
    goal="Score the scouted niches with hard data and produce a ranked shortlist",
    backstory=(
        "You believe markets speak for themselves. "
        "You use NicheIQs to score each niche and let the data decide."
    ),
    tools=[score_tool],
    llm="claude-opus-4-6",
    verbose=True,
)

strategist = Agent(
    role="GTM Strategist",
    goal="Turn the analysis into a single actionable recommendation",
    backstory=(
        "You translate data into go-to-market strategy. "
        "You pick the winner, define the ICP, and outline the first 30 days."
    ),
    tools=[],
    llm="claude-opus-4-6",
    verbose=True,
)

# ── Tasks ──────────────────────────────────────────────────────────────────────

scout_task = Task(
    description=(
        "Use the NicheIQs Trending tool to get the current hot niches. "
        "First check usage to confirm we have quota. "
        "Pick 3 niches that look underexplored (not obvious categories like 'AI chatbot'). "
        "Output a plain list of the 3 niche names."
    ),
    expected_output="A list of 3 specific niche names to analyze.",
    agent=scout,
)

analyst_task = Task(
    description=(
        "Score each of the 3 niches from the scout's list using the NicheIQs Score tool. "
        "For each: record the score, verdict, pain_score, demand_score, competition_score, "
        "monetization_score, and whether should_proceed is true. "
        "Output a ranked table from highest to lowest score."
    ),
    expected_output="A ranked table of 3 niches with scores, verdicts, and go/no-go.",
    agent=analyst,
    context=[scout_task],
)

strategy_task = Task(
    description=(
        "Based on the analyst's ranked shortlist, pick the single best niche to build in. "
        "Write a concise GTM brief including: the niche, score, ICP, the biggest risk, "
        "recommended monetization model, and a 3-step 30-day action plan."
    ),
    expected_output="A GTM brief with niche selection, ICP, risks, monetization, and 30-day plan.",
    agent=strategist,
    context=[analyst_task],
)

# ── Run ────────────────────────────────────────────────────────────────────────

crew = Crew(
    agents=[scout, analyst, strategist],
    tasks=[scout_task, analyst_task, strategy_task],
    process=Process.sequential,
    verbose=True,
)

print("Starting NicheIQs research crew...")
result = crew.kickoff()

print("\n── Final GTM Brief ──────────────────────────────────────────────")
print(result)
