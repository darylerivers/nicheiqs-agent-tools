"""
Basic example: score a niche and print the result.

pip install httpx
NICHEIQS_API_KEY=your-key python examples/basic_score.py
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nicheiqs_client import NicheIQsClient

api_key = os.environ.get("NICHEIQS_API_KEY", "")
if not api_key:
    print("Set NICHEIQS_API_KEY environment variable.")
    sys.exit(1)

niche = "AI invoice software for freelancers"
print(f"Scoring: {niche!r} ...")

with NicheIQsClient(api_key) as client:
    report = client.analyze(niche)

score = report["score"]
verdict = report["verdict"].upper()
hints = report.get("agent_hints", {})

print(f"\nScore:   {score}/100")
print(f"Verdict: {verdict}")
print(f"Go/no-go: {'PROCEED' if hints.get('should_proceed') else 'SKIP'}")
print(f"Summary: {report.get('summary', '')}")
print(f"\nNext step: {hints.get('next_step', '')}")

related = report.get("related_niches", [])
if related:
    print(f"\nRelated niches to try:")
    for n in related:
        print(f"  - {n}")
