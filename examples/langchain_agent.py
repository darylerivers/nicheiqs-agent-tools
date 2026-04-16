"""
LangChain agent example: autonomous niche research loop.

pip install langchain langchain-anthropic httpx
NICHEIQS_API_KEY=your-key ANTHROPIC_API_KEY=your-key python examples/langchain_agent.py

The agent will score a niche, decide whether to proceed, and if not, automatically
try related niches until it finds one that scores STRONG.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_anthropic import ChatAnthropic
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate

from langchain_tool import NicheScoreTool, TrendingNichesTool

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
NICHEIQS_API_KEY = os.environ.get("NICHEIQS_API_KEY", "")

if not ANTHROPIC_API_KEY or not NICHEIQS_API_KEY:
    print("Set ANTHROPIC_API_KEY and NICHEIQS_API_KEY environment variables.")
    sys.exit(1)

tools = [
    NicheScoreTool(api_key=NICHEIQS_API_KEY),
    TrendingNichesTool(api_key=NICHEIQS_API_KEY),
]

llm = ChatAnthropic(
    model="claude-opus-4-6",
    api_key=ANTHROPIC_API_KEY,
)

prompt = ChatPromptTemplate.from_messages([
    ("system", """You are a market research analyst helping a founder find the best niche to build in.

Your job:
1. Score the given niche using the score_niche tool.
2. If the verdict is STRONG or VIABLE, return a recommendation to proceed with details.
3. If the verdict is WEAK or CROWDED, score the related niches returned and find a better one.
4. Stop after finding a STRONG niche OR after scoring 5 niches total (avoid wasting quota).

Always include the score, verdict, ICP, biggest risk, and recommended first action in your final answer."""),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])

agent = create_tool_calling_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=8)

result = executor.invoke({
    "input": "Should I build 'AI invoice software for freelancers'? If not, what's a better adjacent niche?"
})

print("\n── Final Answer ─────────────────────────────────────────────")
print(result["output"])
