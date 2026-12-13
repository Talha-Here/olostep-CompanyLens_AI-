"""Normalize Olostep Answers payloads and render Markdown reports."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse


NULLISH = {None, "", "null", "None", "N/A", "n/a", "NOT_FOUND", "not_found", "unknown", "Unknown"}

REQUIRED_CATEGORIES = ("overview", "products", "pricing", "leadership", "news")


def empty_report(company_query: str = "") -> dict[str, Any]:
    return {
        "company_name": company_query or "",
        "website": "",
        "overview": {
            "description": "",
            "industry": "",
            "founded": None,
            "headquarters": "",
            "business_model": "",
            "target_customers": [],
            "sources": [],
        },
        "products": [],
        "pricing": [],
        "leadership": [],
        "news": [],
        "competitors": [],
        "missing_information": list(REQUIRED_CATEGORIES),
        "sources": [],
        "researched_at": None,
        "coverage": 0.0,
    }


def _clean_str(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text in NULLISH:
        return ""
    return text


def _clean_nullable(value: Any) -> Any:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value
    text = _clean_str(value)
    return text or None


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _clean_url(value: Any) -> str:
    url = _clean_str(value)
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return url
    return ""


def _clean_sources(value: Any) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()
    for item in _as_list(value):
        if isinstance(item, dict):
            url = _clean_url(item.get("url") or item.get("source") or item.get("href"))
        else:
            url = _clean_url(item)
        if url and url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def _overview_usable(overview: dict[str, Any]) -> bool:
    return any(
        [
            _clean_str(overview.get("description")),
            _clean_str(overview.get("industry")),
            overview.get("founded") not in NULLISH,
            _clean_str(overview.get("headquarters")),
            _clean_str(overview.get("business_model")),
            bool(overview.get("target_customers")),
        ]
    )


def _category_usable(report: dict[str, Any], category: str) -> bool:
    if category == "overview":
        return _overview_usable(report.get("overview") or {})
    items = report.get(category) or []
    if not isinstance(items, list) or not items:
        return False
    if category == "products":
        return any(_clean_str(p.get("name")) for p in items if isinstance(p, dict))
    if category == "pricing":
        return any(_clean_str(p.get("plan")) for p in items if isinstance(p, dict))
    if category == "leadership":
        return any(_clean_str(p.get("name")) for p in items if isinstance(p, dict))
    if category == "news":
        return any(_clean_str(p.get("title")) for p in items if isinstance(p, dict))
    return False


def coverage_score(report: dict[str, Any]) -> float:
    filled = sum(1 for cat in REQUIRED_CATEGORIES if _category_usable(report, cat))
    return round((filled / len(REQUIRED_CATEGORIES)) * 100, 1)


def _normalize_overview(raw: Any) -> dict[str, Any]:
    data = raw if isinstance(raw, dict) else {}
    customers = [
        _clean_str(c) for c in _as_list(data.get("target_customers")) if _clean_str(c)
    ]
    return {
        "description": _clean_str(data.get("description")),
        "industry": _clean_str(data.get("industry")),
        "founded": _clean_nullable(data.get("founded")),
        "headquarters": _clean_str(data.get("headquarters")),
        "business_model": _clean_str(data.get("business_model")),
        "target_customers": customers,
        "sources": _clean_sources(data.get("sources")),
    }


def _normalize_products(raw: Any) -> list[dict[str, Any]]:
    products = []
    for item in _as_list(raw):
        if not isinstance(item, dict):
            continue
        name = _clean_str(item.get("name"))
        if not name:
            continue
        features = [_clean_str(f) for f in _as_list(item.get("features")) if _clean_str(f)]
        products.append(
            {
                "name": name,
                "description": _clean_str(item.get("description")),
                "features": features,
                "source": _clean_url(item.get("source")),
            }
        )
    return products


def _normalize_pricing(raw: Any) -> list[dict[str, Any]]:
    plans = []
    for item in _as_list(raw):
        if not isinstance(item, dict):
            continue
        plan = _clean_str(item.get("plan") or item.get("name"))
        if not plan:
            continue
        features = [_clean_str(f) for f in _as_list(item.get("features")) if _clean_str(f)]
        plans.append(
            {
                "plan": plan,
                "price": _clean_nullable(item.get("price")),
                "currency": _clean_str(item.get("currency")),
                "billing_period": _clean_str(item.get("billing_period")),
                "features": features,
                "source": _clean_url(item.get("source")),
            }
        )
    return plans


def _normalize_leadership(raw: Any) -> list[dict[str, Any]]:
    people = []
    for item in _as_list(raw):
        if not isinstance(item, dict):
            continue
        name = _clean_str(item.get("name"))
        if not name:
            continue
        people.append(
            {
                "name": name,
                "role": _clean_str(item.get("role")),
                "source": _clean_url(item.get("source")),
            }
        )
    return people


def _normalize_news(raw: Any) -> list[dict[str, Any]]:
    articles = []
    for item in _as_list(raw):
        if not isinstance(item, dict):
            continue
        title = _clean_str(item.get("title"))
        if not title:
            continue
        articles.append(
            {
                "title": title,
                "date": _clean_str(item.get("date")),
                "summary": _clean_str(item.get("summary")),
                "source": _clean_url(item.get("source")),
            }
        )
    return articles


def _normalize_competitors(raw: Any) -> list[dict[str, Any]]:
    competitors = []
    for item in _as_list(raw):
        if not isinstance(item, dict):
            continue
        name = _clean_str(item.get("name"))
        if not name:
            continue
        competitors.append(
            {
                "name": name,
                "website": _clean_url(item.get("website")),
                "difference": _clean_str(item.get("difference")),
                "source": _clean_url(item.get("source")),
            }
        )
    return competitors[:3]


def normalize_report(
    raw: Any,
    *,
    company_query: str = "",
    api_sources: list[str] | None = None,
    researched_at: str | None = None,
) -> dict[str, Any]:
    data = raw if isinstance(raw, dict) else {}
    report = empty_report(company_query)
    report["company_name"] = _clean_str(data.get("company_name")) or company_query
    report["website"] = _clean_url(data.get("website"))
    report["overview"] = _normalize_overview(data.get("overview"))
    report["products"] = _normalize_products(data.get("products"))
    report["pricing"] = _normalize_pricing(data.get("pricing"))
    report["leadership"] = _normalize_leadership(data.get("leadership"))
    report["news"] = _normalize_news(data.get("news"))
    report["competitors"] = _normalize_competitors(data.get("competitors"))

    computed_missing = [
        cat for cat in REQUIRED_CATEGORIES if not _category_usable(report, cat)
    ]
    # Category-level gaps drive coverage; keep API notes only when a category is empty.
    report["missing_information"] = computed_missing

    sources = _clean_sources(data.get("sources"))
    sources.extend(_clean_sources(api_sources or []))
    sources.extend(report["overview"].get("sources") or [])
    for collection in (
        report["products"],
        report["pricing"],
        report["leadership"],
        report["news"],
        report["competitors"],
    ):
        for item in collection:
            src = item.get("source")
            if src:
                sources.append(src)
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique_sources: list[str] = []
    for url in sources:
        if url and url not in seen:
            seen.add(url)
            unique_sources.append(url)
    report["sources"] = unique_sources
    report["researched_at"] = researched_at or datetime.now(timezone.utc).isoformat()
    report["coverage"] = coverage_score(report)
    return report


def merge_reports(primary: dict[str, Any], secondary: dict[str, Any]) -> dict[str, Any]:
    """Fill gaps in primary using secondary without inventing new claims."""
    merged = dict(primary)
    if not _clean_str(merged.get("website")) and _clean_str(secondary.get("website")):
        merged["website"] = secondary["website"]
    if not _clean_str(merged.get("company_name")) and _clean_str(secondary.get("company_name")):
        merged["company_name"] = secondary["company_name"]

    overview = dict(merged.get("overview") or {})
    sec_overview = secondary.get("overview") or {}
    for key in ("description", "industry", "founded", "headquarters", "business_model"):
        if not overview.get(key) and sec_overview.get(key) not in NULLISH:
            overview[key] = sec_overview.get(key)
    if not overview.get("target_customers") and sec_overview.get("target_customers"):
        overview["target_customers"] = sec_overview["target_customers"]
    overview["sources"] = _clean_sources(
        list(overview.get("sources") or []) + list(sec_overview.get("sources") or [])
    )
    merged["overview"] = overview

    for key in ("products", "pricing", "leadership", "news", "competitors"):
        if not merged.get(key) and secondary.get(key):
            merged[key] = secondary[key]

    merged["sources"] = _clean_sources(
        list(merged.get("sources") or []) + list(secondary.get("sources") or [])
    )
    merged["missing_information"] = [
        cat for cat in REQUIRED_CATEGORIES if not _category_usable(merged, cat)
    ]
    merged["coverage"] = coverage_score(merged)
    merged["researched_at"] = primary.get("researched_at") or secondary.get("researched_at")
    return merged


def _md_or_na(value: Any) -> str:
    if value is None or value == []:
        return "_Unavailable_"
    if isinstance(value, list):
        cleaned = [_clean_str(v) for v in value if _clean_str(v)]
        return ", ".join(cleaned) if cleaned else "_Unavailable_"
    if isinstance(value, str) and value.strip() in NULLISH:
        return "_Unavailable_"
    if value in NULLISH:
        return "_Unavailable_"
    return str(value)


def report_to_markdown(report: dict[str, Any]) -> str:
    name = report.get("company_name") or "Unknown company"
    website = report.get("website") or ""
    researched_at = report.get("researched_at") or ""
    coverage = report.get("coverage", 0)
    overview = report.get("overview") or {}

    lines = [
        f"# CompanyLens Report — {name}",
        "",
        f"- **Website:** {website or '_Unavailable_'}",
        f"- **Industry:** {_md_or_na(overview.get('industry'))}",
        f"- **Research coverage:** {coverage}%",
        f"- **Researched at (UTC):** {researched_at or '_Unavailable_'}",
        "",
        "## Overview",
        "",
        f"**Description:** {_md_or_na(overview.get('description'))}",
        "",
        f"- Founded: {_md_or_na(overview.get('founded'))}",
        f"- Headquarters: {_md_or_na(overview.get('headquarters'))}",
        f"- Business model: {_md_or_na(overview.get('business_model'))}",
        f"- Target customers: {_md_or_na(overview.get('target_customers'))}",
        "",
        "## Products & Services",
        "",
    ]

    products = report.get("products") or []
    if not products:
        lines.append("_Unavailable_")
    else:
        for product in products:
            lines.append(f"### {product.get('name')}")
            lines.append("")
            lines.append(_md_or_na(product.get("description")))
            features = product.get("features") or []
            if features:
                lines.append("")
                lines.append("**Features:**")
                for feature in features:
                    lines.append(f"- {feature}")
            if product.get("source"):
                lines.append("")
                lines.append(f"Source: {product['source']}")
            lines.append("")

    lines.extend(["## Pricing", ""])
    pricing = report.get("pricing") or []
    if not pricing:
        lines.append("_Unavailable_")
    else:
        lines.append("| Plan | Price | Currency | Billing | Source |")
        lines.append("|---|---|---|---|---|")
        for plan in pricing:
            price = plan.get("price")
            price_s = "_Unavailable_" if price in NULLISH else str(price)
            lines.append(
                "| {plan} | {price} | {currency} | {billing} | {source} |".format(
                    plan=plan.get("plan") or "",
                    price=price_s,
                    currency=plan.get("currency") or "",
                    billing=plan.get("billing_period") or "",
                    source=plan.get("source") or "",
                )
            )
    lines.append("")

    lines.extend(["## Leadership", ""])
    leadership = report.get("leadership") or []
    if not leadership:
        lines.append("_Unavailable_")
    else:
        for person in leadership:
            role = person.get("role") or "Role unavailable"
            src = f" — {person['source']}" if person.get("source") else ""
            lines.append(f"- **{person.get('name')}** — {role}{src}")
    lines.append("")

    lines.extend(["## Recent News", ""])
    news = report.get("news") or []
    if not news:
        lines.append("_Unavailable_")
    else:
        for article in news:
            lines.append(f"### {article.get('title')}")
            if article.get("date"):
                lines.append(f"*{article['date']}*")
            lines.append("")
            lines.append(_md_or_na(article.get("summary")))
            if article.get("source"):
                lines.append("")
                lines.append(f"Source: {article['source']}")
            lines.append("")

    lines.extend(["## Competitors", ""])
    competitors = report.get("competitors") or []
    if not competitors:
        lines.append("_Unavailable_")
    else:
        lines.append("| Competitor | Website | Key difference | Source |")
        lines.append("|---|---|---|---|")
        for competitor in competitors:
            lines.append(
                "| {name} | {website} | {difference} | {source} |".format(
                    name=competitor.get("name") or "",
                    website=competitor.get("website") or "",
                    difference=competitor.get("difference") or "",
                    source=competitor.get("source") or "",
                )
            )
    lines.append("")

    missing = report.get("missing_information") or []
    lines.extend(["## Missing Information", ""])
    if missing:
        for item in missing:
            lines.append(f"- {item}")
    else:
        lines.append("None — all required categories contain usable, cited information.")
    lines.append("")

    lines.extend(["## Sources", ""])
    sources = report.get("sources") or []
    if not sources:
        lines.append("_No sources returned_")
    else:
        for idx, url in enumerate(sources, start=1):
            lines.append(f"{idx}. {url}")
    lines.append("")
    lines.append("---")
    lines.append("Generated by CompanyLens AI · Powered by Olostep")
    return "\n".join(lines)
