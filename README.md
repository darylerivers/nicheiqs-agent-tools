# nicheiqs-agent-tools

Python integrations for the [NicheIQs API](https://nicheiqs.com) — score any market niche 0–100 for winnability using real scraped signals (Reddit, Google Trends, ProductHunt).

Built for use inside LangChain agents, CrewAI crews, Claude MCP, and custom pipelines.

## Quick Start

```bash
pip install httpx
export NICHEIQS_API_KEY=your-key  # get one at nicheiqs.com (free: 3 analyses/month)
```

```python
from nicheiqs_client import NicheIQsClient

with NicheIQsClient("your-key") as client:
    report = client.analyze("AI invoice software for freelancers")
    print(report["score"], report["verdict"])
    print(report["agent_hints"]["should_proceed"])
```

## Files

| File | Description |
|---|---|
| `nicheiqs_client.py` | Thin Python client wrapping the REST API |
| `langchain_tool.py` | LangChain `BaseTool` wrappers: `NicheScoreTool`, `TrendingNichesTool`, `CompetitorsTool`, `ICPTool` |
| `crewai_tool.py` | CrewAI `BaseTool` wrappers: `NicheScoreTool`, `TrendingNichesTool`, `UsageCheckTool` |
| `mcp/server.py` | MCP server exposing `analyze_niche`, `get_trending`, `check_usage` tools |
| `examples/basic_score.py` | Score a single niche and print the report |
| `examples/batch_screener.py` | Score 5 niches, rank by score, filter to actionable ones |
| `examples/langchain_agent.py` | Autonomous niche research loop with Claude |
| `examples/crewai_research_crew.py` | Multi-agent research crew (Scout → Analyst → Strategist) |

## NicheIQsClient API

```python
client = NicheIQsClient(api_key, base_url="https://nicheiqs.com", timeout=90.0)

# Core
client.analyze(niche, client_id="my-agent")         # sync, blocks 20–60s
client.analyze_async(niche, callback_url="...")     # returns job_id
client.poll(job_id, interval=3.0, timeout=120.0)  # wait for async job
client.usage()                                    # quota stats
client.trending()                                 # top 12 niches

# Intelligence (Starter+)
client.competitors(niche)    # ProductHunt + Reddit competitors
client.icp(niche)            # Ideal Customer Profile signals
client.keywords(niche)       # Google Trends keyword seeds
client.monetization(niche)   # Monetization model scoring
```

## LangChain

```python
from langchain_tool import NicheScoreTool, TrendingNichesTool

tools = [NicheScoreTool(api_key="your-key")]
# Use with any LangChain agent (create_tool_calling_agent, etc.)
```

Run the full example:
```bash
pip install langchain langchain-anthropic httpx
NICHEIQS_API_KEY=... ANTHROPIC_API_KEY=... python examples/langchain_agent.py
```

## CrewAI

```python
from crewai_tool import NicheScoreTool, TrendingNichesTool, UsageCheckTool

analyst = Agent(role="Market Analyst", tools=[NicheScoreTool(api_key="your-key")])
```

Run the multi-agent crew:
```bash
pip install crewai httpx
NICHEIQS_API_KEY=... ANTHROPIC_API_KEY=... python examples/crewai_research_crew.py
```

## MCP (Claude Desktop / Cursor / Claude Code)

Add to your MCP config:

```json
{
  "mcpServers": {
    "nicheiqs": {
      "command": "python",
      "args": ["/path/to/nicheiqs-agent-tools/mcp/server.py"],
      "env": { "NICHEIQS_API_KEY": "your-key" }
    }
  }
}
```

```bash
pip install mcp httpx
NICHEIQS_API_KEY=your-key python mcp/server.py
```

Available MCP tools: `analyze_niche`, `get_trending`, `check_usage`.

## Pricing

| Tier | Price | Analyses/month |
|---|---|---|
| Free | $0 | 3 |
| Starter | $19/mo | 30 |
| Pro | $49/mo | 150 |
| Agent Flat | $99/mo | 1,500 |
| PAYG | $0.10/analysis | No cap |

Get a key at [nicheiqs.com](https://nicheiqs.com).
