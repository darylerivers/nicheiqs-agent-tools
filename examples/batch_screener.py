"""
Batch screener: score multiple niches and rank by winnability.

pip install httpx
NICHEIQS_API_KEY=your-key python examples/batch_screener.py

Scores 5 niches in sequence, filters to STRONG/VIABLE, ranks by score.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nicheiqs_client import NicheIQsClient, NicheIQsError

NICHES = [
    "AI invoice software for freelancers",
    "dog anxiety supplements",
    "remote bookkeeping for Shopify stores",
    "B2B cold email personalization SaaS",
    "meal planning app for diabetics",
]

api_key = os.environ.get("NICHEIQS_API_KEY", "")
if not api_key:
    print("Set NICHEIQS_API_KEY environment variable.")
    sys.exit(1)

with NicheIQsClient(api_key) as client:
    usage = client.usage()
    remaining = usage.get("analyses_remaining")
    if remaining is not None and remaining < len(NICHES):
        print(f"Warning: only {remaining} analyses remaining this month (need {len(NICHES)})")

    results = []
    for niche in NICHES:
        print(f"Scoring: {niche!r} ...", end=" ", flush=True)
        try:
            report = client.analyze(niche)
            results.append(report)
            print(f"{report['score']:.0f} [{report['verdict'].upper()}]")
        except NicheIQsError as e:
            print(f"ERROR: {e.message}")

# Rank by score
results.sort(key=lambda r: r["score"], reverse=True)

print("\n── Ranked Results ──────────────────────────────")
print(f"{'Score':>6}  {'Verdict':<10}  {'Proceed':<8}  Niche")
print(f"{'─'*6}  {'─'*10}  {'─'*8}  {'─'*40}")
for r in results:
    hints = r.get("agent_hints", {})
    proceed = "YES" if hints.get("should_proceed") else "NO"
    print(f"{r['score']:>6.0f}  {r['verdict'].upper():<10}  {proceed:<8}  {r['niche']}")

# Filter to actionable niches
actionable = [r for r in results if r.get("agent_hints", {}).get("should_proceed")]
print(f"\n{len(actionable)}/{len(results)} niches passed Riley's go/no-go filter.")
if actionable:
    top = actionable[0]
    print(f"\nTop pick: {top['niche']!r} ({top['score']:.0f}/100)")
    hints = top.get("agent_hints", {})
    print(f"  ICP: {hints.get('icp', '')}")
    print(f"  Next step: {hints.get('next_step', '')}")
