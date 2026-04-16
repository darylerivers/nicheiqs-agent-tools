"""
NicheIQs MCP Server.

Exposes NicheIQs as MCP tools so any MCP-compatible agent
(Claude Desktop, Cursor, Claude Code, etc.) can call it natively.

pip install mcp httpx

Run:
    NICHEIQS_API_KEY=your-key python mcp/server.py

Or add to your MCP config (e.g. claude_desktop_config.json):
    {
      "mcpServers": {
        "nicheiqs": {
          "command": "python",
          "args": ["/path/to/nicheiqs-agent-tools/mcp/server.py"],
          "env": { "NICHEIQS_API_KEY": "your-key" }
        }
      }
    }
"""

import os
import sys
import json

# Add parent dir so we can import nicheiqs_client
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from nicheiqs_client import NicheIQsClient, NicheIQsError

API_KEY = os.environ.get("NICHEIQS_API_KEY", "")
server = Server("nicheiqs")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="analyze_niche",
            description=(
                "Score a market niche 0–100 for business winnability. "
                "Uses real scraped signals: Reddit pain volume, Google Trends demand, "
                "ProductHunt competition density. Returns verdict (STRONG/VIABLE/WEAK/CROWDED), "
                "four sub-scores, a go/no-go recommendation, ICP, biggest risk, and next step. "
                "Use before committing to any product or market idea."
            ),
            inputSchema={
                "type": "object",
                "required": ["niche"],
                "properties": {
                    "niche": {
                        "type": "string",
                        "description": (
                            "The market niche or business idea to evaluate. "
                            "Be specific — 'AI invoice software for freelance designers' "
                            "scores better than 'invoicing'."
                        ),
                    }
                },
            },
        ),
        types.Tool(
            name="get_trending",
            description=(
                "Get the 12 most-analyzed niches on NicheIQs with their winnability scores. "
                "Useful for benchmarking or discovering what markets other founders are evaluating."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
        types.Tool(
            name="check_usage",
            description=(
                "Check remaining API quota for the current month. "
                "Returns tier, analyses used, remaining, and reset date."
            ),
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if not API_KEY:
        return [types.TextContent(
            type="text",
            text="Error: NICHEIQS_API_KEY environment variable is not set.",
        )]

    try:
        with NicheIQsClient(API_KEY) as client:
            if name == "analyze_niche":
                niche = arguments.get("niche", "").strip()
                if not niche:
                    return [types.TextContent(type="text", text="Error: niche is required.")]

                report = client.analyze(niche, client="mcp-server")
                score = report.get("score", 0)
                verdict = report.get("verdict", "unknown").upper()
                summary = report.get("summary", "")
                hints = report.get("agent_hints", {})
                breakdown = report.get("breakdown", {})
                recs = report.get("recommendations", [])
                related = report.get("related_niches", [])
                subreddits = report.get("key_subreddits", [])

                go_no_go = "PROCEED" if hints.get("should_proceed") else "DO NOT PROCEED"

                text = "\n".join([
                    f"# NicheIQs Report: {report.get('niche', niche)}",
                    "",
                    f"**Score: {score}/100** | **Verdict: {verdict}** | **{go_no_go}**",
                    "",
                    f"## Summary",
                    summary,
                    "",
                    f"## Score Breakdown",
                    f"- Pain signal:  {breakdown.get('pain_score', '?')}/100",
                    f"- Demand:       {breakdown.get('demand_score', '?')}/100",
                    f"- Competition:  {breakdown.get('competition_score', '?')}/100  (higher = less crowded)",
                    f"- Monetization: {breakdown.get('monetization_score', '?')}/100",
                    "",
                    f"## Agent Decision Block",
                    f"- **ICP**: {hints.get('icp', 'n/a')}",
                    f"- **Biggest risk**: {hints.get('biggest_risk', 'n/a')}",
                    f"- **Monetization**: {hints.get('monetization', 'n/a')}",
                    f"- **Next step**: {hints.get('next_step', 'n/a')}",
                ])

                if recs:
                    text += "\n\n## Recommendations\n" + "\n".join(f"{i+1}. {r}" for i, r in enumerate(recs))
                if related:
                    text += "\n\n## Related Niches\n" + "\n".join(f"- {n}" for n in related)
                if subreddits:
                    text += "\n\n## Key Subreddits\n" + ", ".join(f"r/{s}" for s in subreddits)

            elif name == "get_trending":
                niches = client.trending()
                if not niches:
                    text = "No trending niches available."
                else:
                    lines = ["# Trending Niches on NicheIQs", ""]
                    for n in niches:
                        lines.append(f"- **{n['score']:.0f}** [{n['verdict'].upper()}] {n['niche']}")
                    text = "\n".join(lines)

            elif name == "check_usage":
                u = client.usage()
                if u.get("is_payg"):
                    text = (
                        f"**Tier**: {u['tier']} (pay-as-you-go)\n"
                        f"**Used this month**: {u['analyses_used_this_month']}\n"
                        f"**Cap**: None (billed $0.10/analysis)"
                    )
                else:
                    text = (
                        f"**Tier**: {u['tier']}\n"
                        f"**Used**: {u['analyses_used_this_month']} / {u['monthly_limit']}\n"
                        f"**Remaining**: {u['analyses_remaining']}\n"
                        f"**Resets**: {u['reset_date']}"
                    )
            else:
                text = f"Unknown tool: {name}"

    except NicheIQsError as e:
        text = f"NicheIQs API error ({e.status_code}): {e.message}"
    except Exception as e:
        text = f"Unexpected error: {e}"

    return [types.TextContent(type="text", text=text)]


async def main():
    async with stdio_server() as streams:
        await server.run(streams[0], streams[1], server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
