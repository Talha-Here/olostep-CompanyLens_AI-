"""Olostep Answers / Scrape API client and research orchestration."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

import requests
from dotenv import load_dotenv

from utils.prompts import ANSWER_JSON_SCHEMA, build_gap_fill_task, build_research_task
from utils.report import merge_reports, normalize_report

load_dotenv()

API_BASE = "https://api.olostep.com/v1"
DEFAULT_TIMEOUT = 120
CRITICAL_GAPS = {"overview", "products", "pricing", "leadership", "news"}


class OlostepError(Exception):
    """Raised when the Olostep API returns an error or unexpected payload."""

    def __init__(self, message: str, *, status_code: int | None = None, details: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.details = details


def _resolve_api_key(explicit: str | None = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    env_key = (os.getenv("OLOSTEP_API_KEY") or "").strip()
    if env_key:
        return env_key
    try:
        import streamlit as st

        secrets = getattr(st, "secrets", None)
        if secrets is not None and "OLOSTEP_API_KEY" in secrets:
            return str(secrets["OLOSTEP_API_KEY"]).strip()
    except Exception:
        pass
    return ""


class OlostepClient:
    def __init__(self, api_key: str | None = None, *, timeout: int = DEFAULT_TIMEOUT):
        self.api_key = _resolve_api_key(api_key)
        if not self.api_key:
            raise OlostepError(
                "OLOSTEP_API_KEY is missing. Set it in .env locally or in Streamlit Cloud Secrets."
            )
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

    def create_answer(self, task: str, json_format: dict[str, Any] | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"task": task}
        if json_format is not None:
            payload["json_format"] = json_format

        try:
            response = self.session.post(
                f"{API_BASE}/answers",
                json=payload,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise OlostepError(
                "Olostep Answers request timed out. Try again in a moment."
            ) from exc
        except requests.RequestException as exc:
            raise OlostepError(f"Could not reach Olostep API: {exc}") from exc

        return self._parse_response(response, endpoint="answers")

    def create_scrape(
        self,
        url: str,
        *,
        formats: list[str] | None = None,
    ) -> dict[str, Any]:
        payload = {
            "url_to_scrape": url,
            "formats": formats or ["markdown"],
        }
        try:
            response = self.session.post(
                f"{API_BASE}/scrapes",
                json=payload,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise OlostepError("Olostep Scrape request timed out.") from exc
        except requests.RequestException as exc:
            raise OlostepError(f"Could not reach Olostep API: {exc}") from exc

        return self._parse_response(response, endpoint="scrapes")

    def _parse_response(self, response: requests.Response, *, endpoint: str) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError as exc:
            raise OlostepError(
                f"Olostep returned a non-JSON {endpoint} response (HTTP {response.status_code}).",
                status_code=response.status_code,
                details=response.text[:500],
            ) from exc

        if response.status_code >= 400:
            detail = (
                data.get("detail")
                or data.get("message")
                or data.get("error")
                or f"HTTP {response.status_code}"
            )
            raise OlostepError(
                f"Olostep {endpoint} failed: {detail}",
                status_code=response.status_code,
                details=data,
            )
        return data


def _parse_json_content(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return {}
    text = raw.strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        # Sometimes models wrap JSON in fences
        if "```" in text:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    parsed = json.loads(text[start : end + 1])
                    return parsed if isinstance(parsed, dict) else {}
                except json.JSONDecodeError:
                    return {}
        return {}


def _answer_to_report(
    answer: dict[str, Any],
    *,
    company_query: str,
) -> dict[str, Any]:
    result = answer.get("result") or {}
    raw_content = result.get("json_content")
    if raw_content is None and isinstance(result.get("result"), (dict, str)):
        raw_content = result.get("result")

    parsed = _parse_json_content(raw_content)
    created = answer.get("created")
    if isinstance(created, (int, float)):
        researched_at = datetime.fromtimestamp(created, tz=timezone.utc).isoformat()
    else:
        researched_at = datetime.now(timezone.utc).isoformat()

    return normalize_report(
        parsed,
        company_query=company_query,
        api_sources=result.get("sources") or [],
        researched_at=researched_at,
    )


def research_company(
    company_query: str,
    *,
    client: OlostepClient | None = None,
    allow_gap_fill: bool = True,
) -> dict[str, Any]:
    """Run the MVP research workflow against Olostep Answers."""
    query = (company_query or "").strip()
    if not query:
        raise OlostepError("Enter a company name or website URL to research.")

    client = client or OlostepClient()
    primary = client.create_answer(
        build_research_task(query),
        json_format=ANSWER_JSON_SCHEMA,
    )
    report = _answer_to_report(primary, company_query=query)
    report["answer_id"] = primary.get("id")
    report["gap_filled"] = False

    missing = set(report.get("missing_information") or [])
    critical_missing = sorted(missing & CRITICAL_GAPS)
    if allow_gap_fill and critical_missing:
        try:
            follow_up = client.create_answer(
                build_gap_fill_task(
                    report.get("company_name") or query,
                    report.get("website") or "",
                    critical_missing,
                ),
                json_format=ANSWER_JSON_SCHEMA,
            )
            filled = _answer_to_report(follow_up, company_query=query)
            report = merge_reports(report, filled)
            report["gap_filled"] = True
            report["follow_up_answer_id"] = follow_up.get("id")
        except OlostepError:
            # Keep the primary report if the budget/network blocks gap filling.
            report["gap_fill_error"] = True

    return report
