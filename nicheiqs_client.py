"""
NicheIQs Python client.

pip install httpx

Usage:
    from nicheiqs_client import NicheIQsClient

    client = NicheIQsClient(api_key="your-key")
    report = client.analyze("dog anxiety supplements")
    print(report["score"], report["verdict"])
"""

import time
import httpx

BASE_URL = "https://nicheiqs.com"


class NicheIQsError(Exception):
    """Raised when the API returns a non-2xx response."""
    def __init__(self, status_code: int, error: str, message: str):
        super().__init__(f"[{status_code}] {error}: {message}")
        self.status_code = status_code
        self.error = error
        self.message = message


class NicheIQsClient:
    """
    Thin wrapper around the NicheIQs REST API.

    Args:
        api_key: Your NicheIQs API key.
                 Get one at https://nicheiqs.com (free tier: 3 analyses/month).
        base_url: Override the API base URL (useful for testing).
        timeout:  HTTP timeout in seconds (default 90 — sync analyses can take ~60s).
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = BASE_URL,
        timeout: float = 90.0,
    ):
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )

    # ── Core ──────────────────────────────────────────────────────────────────

    def analyze(self, niche: str, client_id: str = "nicheiqs-python") -> dict:
        """
        Synchronous analysis. Blocks until the report is ready (20–60s).

        Returns the full WinnabilityReport dict.
        Raises NicheIQsError on API errors.
        """
        resp = self._http.post("/analyze/sync", json={"niche": niche, "client": client_id})
        return self._unwrap(resp)

    def analyze_async(
        self,
        niche: str,
        callback_url: str | None = None,
        client_id: str = "nicheiqs-python",
    ) -> str:
        """
        Async analysis. Returns a job_id immediately.
        Optionally provide a callback_url — the full report will be POSTed there
        when analysis completes (3 retries, exponential backoff).

        Use poll(job_id) to wait for the result programmatically.
        """
        body: dict = {"niche": niche, "client": client_id}
        if callback_url:
            body["callback_url"] = callback_url
        resp = self._http.post("/analyze", json=body)
        data = self._unwrap(resp)
        return data["job_id"]

    def poll(self, job_id: str, interval: float = 3.0, timeout: float = 120.0) -> dict:
        """
        Poll until job_id completes (status: success | failure).

        Args:
            job_id:   Returned by analyze_async().
            interval: Seconds between polls.
            timeout:  Max wait time before raising TimeoutError.

        Returns:
            The full report dict.
        """
        deadline = time.time() + timeout
        while time.time() < deadline:
            resp = self._http.get(f"/results/{job_id}")
            data = self._unwrap(resp)
            if data["status"] == "success":
                return data["report"]
            if data["status"] == "failure":
                raise NicheIQsError(500, "analysis_failed", str(data.get("report")))
            time.sleep(interval)
        raise TimeoutError(f"Job {job_id} did not complete within {timeout}s")

    def usage(self) -> dict:
        """
        Return current-month usage stats for this API key.

        Keys: tier, analyses_used_this_month, analyses_remaining,
              monthly_limit, reset_date, is_payg
        """
        resp = self._http.get("/usage")
        return self._unwrap(resp)

    def trending(self) -> list[dict]:
        """Return the top 12 most-queried niches with their scores."""
        resp = self._http.get("/trending")
        data = self._unwrap(resp)
        return data.get("niches", [])

    # ── Intelligence endpoints (Starter+) ────────────────────────────────────

    def competitors(self, niche: str, client_id: str = "nicheiqs-python") -> dict:
        """Enqueue + wait for competitor snapshot analysis."""
        return self._submit_and_poll("/competitors", niche, client_id)

    def icp(self, niche: str, client_id: str = "nicheiqs-python") -> dict:
        """Enqueue + wait for Ideal Customer Profile analysis."""
        return self._submit_and_poll("/icp", niche, client_id)

    def keywords(self, niche: str, client_id: str = "nicheiqs-python") -> dict:
        """Enqueue + wait for keyword seed analysis."""
        return self._submit_and_poll("/keywords", niche, client_id)

    def monetization(self, niche: str, client_id: str = "nicheiqs-python") -> dict:
        """Enqueue + wait for monetization model scoring."""
        return self._submit_and_poll("/monetization", niche, client_id)

    def _submit_and_poll(self, endpoint: str, niche: str, client_id: str = "nicheiqs-python") -> dict:
        resp = self._http.post(endpoint, json={"niche": niche, "client": client_id})
        job = self._unwrap(resp)
        return self.poll(job["job_id"])

    # ── Utilities ────────────────────────────────────────────────────────────

    def close(self):
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    @staticmethod
    def _unwrap(resp: httpx.Response) -> dict:
        try:
            data = resp.json()
        except Exception:
            resp.raise_for_status()
            return {}
        if not resp.is_success:
            raise NicheIQsError(
                resp.status_code,
                data.get("error", "error"),
                data.get("message", resp.text),
            )
        return data
