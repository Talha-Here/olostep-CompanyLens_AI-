"""CompanyLens AI — Streamlit company intelligence dashboard."""

from __future__ import annotations

from datetime import datetime
from html import escape
from typing import Any

import streamlit as st

from services.olostep import OlostepError, research_company
from utils.report import report_to_markdown

EXAMPLE_COMPANIES = ["Olostep", "Stripe", "Notion", "Figma", "Anthropic"]


def _esc(value: Any) -> str:
    return escape(str(value), quote=True) if value is not None else ""

st.set_page_config(
    page_title="CompanyLens AI",
    page_icon="◎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
    .stApp {
        background:
            radial-gradient(1200px 500px at 10% -10%, rgba(20, 184, 166, 0.18), transparent 55%),
            radial-gradient(900px 400px at 100% 0%, rgba(37, 99, 235, 0.12), transparent 50%),
            #0B1220;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }
    h1, h2, h3 {
        font-family: "Segoe UI", "Helvetica Neue", sans-serif;
        letter-spacing: -0.02em;
    }
    .hero-brand {
        color: #14B8A6;
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin-bottom: 0.35rem;
    }
    .hero-title {
        font-size: clamp(2rem, 4vw, 2.8rem);
        font-weight: 750;
        color: #F8FAFC;
        line-height: 1.15;
        margin: 0 0 0.6rem 0;
    }
    .hero-sub {
        color: #94A3B8;
        font-size: 1.05rem;
        max-width: 42rem;
        margin-bottom: 1.4rem;
    }
    .metric-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 0.75rem;
        margin: 0.5rem 0 1.25rem 0;
    }
    .metric-chip {
        background: rgba(17, 24, 39, 0.9);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 12px;
        padding: 0.75rem 1rem;
        min-width: 140px;
    }
    .metric-chip .label {
        color: #94A3B8;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .metric-chip .value {
        color: #F8FAFC;
        font-size: 1.05rem;
        font-weight: 650;
        margin-top: 0.2rem;
        word-break: break-word;
    }
    .card {
        background: rgba(17, 24, 39, 0.92);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 14px;
        padding: 1rem 1.1rem;
        height: 100%;
    }
    .card h4 {
        margin: 0 0 0.4rem 0;
        color: #F8FAFC;
    }
    .card p, .card li {
        color: #CBD5E1;
        font-size: 0.95rem;
    }
    .muted {
        color: #94A3B8;
    }
    .na {
        color: #64748B;
        font-style: italic;
    }
    a {
        color: #2DD4BF !important;
    }
    div[data-testid="stTabs"] button {
        color: #94A3B8;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _display(value: Any, fallback: str = "Unavailable") -> str:
    if value is None or value == "" or value == []:
        return fallback
    if isinstance(value, list):
        cleaned = [str(v).strip() for v in value if str(v).strip()]
        return ", ".join(cleaned) if cleaned else fallback
    return str(value)


def _source_link(url: str | None) -> str:
    if not url:
        return ""
    return f"[Source]({url})"


def init_state() -> None:
    defaults = {
        "report": None,
        "error": None,
        "query": "",
        "is_cached_demo": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_landing() -> None:
    st.markdown('<div class="hero-brand">CompanyLens AI</div>', unsafe_allow_html=True)
    st.markdown(
        '<p class="hero-title">One company name. One intelligent report.</p>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="hero-sub">Enter a company name or website. Get a comprehensive, '
        "real-time, source-backed intelligence report powered by Olostep.</p>",
        unsafe_allow_html=True,
    )

    with st.form("research_form", clear_on_submit=False):
        col_input, col_btn = st.columns([4, 1.2])
        with col_input:
            query = st.text_input(
                "Company name or website",
                value=st.session_state.query,
                placeholder="e.g. Olostep or https://olostep.com",
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button("Research Company", use_container_width=True)

    st.caption("Try an example:")
    example_cols = st.columns(len(EXAMPLE_COMPANIES))
    for idx, company in enumerate(EXAMPLE_COMPANIES):
        if example_cols[idx].button(company, use_container_width=True, key=f"ex_{company}"):
            st.session_state.query = company
            run_research(company)
            st.rerun()

    if submitted:
        st.session_state.query = query.strip()
        run_research(query.strip())
        st.rerun()


def run_research(query: str) -> None:
    st.session_state.error = None
    st.session_state.is_cached_demo = False
    if not query:
        st.session_state.error = "Enter a company name or website URL."
        st.session_state.report = None
        return

    with st.spinner(f"Researching {query} with Olostep… this can take 15–45 seconds."):
        try:
            report = research_company(query)
            st.session_state.report = report
        except OlostepError as exc:
            st.session_state.report = None
            st.session_state.error = str(exc)
        except Exception as exc:  # noqa: BLE001 — surface unexpected errors cleanly
            st.session_state.report = None
            st.session_state.error = f"Unexpected error: {exc}"


def render_metric_strip(report: dict[str, Any]) -> None:
    website = report.get("website") or "Unavailable"
    industry = _display((report.get("overview") or {}).get("industry"))
    coverage = report.get("coverage", 0)
    sources = len(report.get("sources") or [])
    researched_at = report.get("researched_at") or ""
    try:
        stamp = datetime.fromisoformat(researched_at.replace("Z", "+00:00")).strftime(
            "%Y-%m-%d %H:%M UTC"
        )
    except ValueError:
        stamp = researched_at or "Unavailable"

    website_html = (
        f'<a href="{_esc(website)}" target="_blank" rel="noopener noreferrer">{_esc(website)}</a>'
        if website.startswith("http")
        else _esc(website)
    )
    st.markdown(
        f"""
        <div class="metric-strip">
          <div class="metric-chip"><div class="label">Company</div>
            <div class="value">{_esc(_display(report.get("company_name")))}</div></div>
          <div class="metric-chip"><div class="label">Website</div>
            <div class="value">{website_html}</div></div>
          <div class="metric-chip"><div class="label">Industry</div>
            <div class="value">{_esc(industry)}</div></div>
          <div class="metric-chip"><div class="label">Coverage</div>
            <div class="value">{_esc(coverage)}%</div></div>
          <div class="metric-chip"><div class="label">Sources</div>
            <div class="value">{_esc(sources)}</div></div>
          <div class="metric-chip"><div class="label">Researched</div>
            <div class="value">{_esc(stamp)}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview(report: dict[str, Any]) -> None:
    overview = report.get("overview") or {}
    left, right = st.columns(2)
    with left:
        st.subheader("Description")
        description = overview.get("description")
        if description:
            st.write(description)
        else:
            st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        st.markdown("**Business model**")
        st.write(_display(overview.get("business_model")))
        st.markdown("**Target customers**")
        st.write(_display(overview.get("target_customers")))
    with right:
        st.markdown("**Founded**")
        st.write(_display(overview.get("founded")))
        st.markdown("**Headquarters**")
        st.write(_display(overview.get("headquarters")))
        sources = overview.get("sources") or []
        if sources:
            st.markdown("**Overview sources**")
            for url in sources:
                st.markdown(f"- [{url}]({url})")

    missing = report.get("missing_information") or []
    if missing:
        st.warning("Missing categories: " + ", ".join(missing))
    if report.get("gap_filled"):
        st.info("A targeted follow-up research pass filled additional gaps.")


def render_products(report: dict[str, Any]) -> None:
    products = report.get("products") or []
    if not products:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    cols = st.columns(2)
    for idx, product in enumerate(products):
        with cols[idx % 2]:
            features = product.get("features") or []
            feature_html = (
                "".join(f"<li>{_esc(f)}</li>" for f in features)
                or "<li class='na'>None listed</li>"
            )
            source_md = _source_link(product.get("source"))
            st.markdown(
                f"""
                <div class="card">
                  <h4>{_esc(product.get("name"))}</h4>
                  <p>{_esc(_display(product.get("description")))}</p>
                  <p class="muted"><strong>Features</strong></p>
                  <ul>{feature_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if source_md:
                st.markdown(source_md)
            st.write("")


def render_pricing(report: dict[str, Any]) -> None:
    pricing = report.get("pricing") or []
    if not pricing:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    rows = []
    for plan in pricing:
        rows.append(
            {
                "Plan": plan.get("plan") or "—",
                "Price": _display(plan.get("price"), "—"),
                "Currency": plan.get("currency") or "—",
                "Billing": plan.get("billing_period") or "—",
                "Features": ", ".join(plan.get("features") or []) or "—",
                "Source": plan.get("source") or "",
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)


def render_leadership(report: dict[str, Any]) -> None:
    people = report.get("leadership") or []
    if not people:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    cols = st.columns(3)
    for idx, person in enumerate(people):
        with cols[idx % 3]:
            source_md = _source_link(person.get("source"))
            st.markdown(
                f"""
                <div class="card">
                  <h4>{_esc(person.get("name"))}</h4>
                  <p>{_esc(_display(person.get("role")))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if source_md:
                st.markdown(source_md)
            st.write("")


def render_news(report: dict[str, Any]) -> None:
    news = report.get("news") or []
    if not news:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    for article in news:
        title = article.get("title") or "Untitled"
        with st.expander(f"{title} · {_display(article.get('date'), 'Date unavailable')}"):
            st.write(_display(article.get("summary")))
            if article.get("source"):
                st.markdown(f"[Read source]({article['source']})")


def render_competitors(report: dict[str, Any]) -> None:
    competitors = report.get("competitors") or []
    if not competitors:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    rows = [
        {
            "Competitor": c.get("name") or "—",
            "Website": c.get("website") or "—",
            "Key difference": c.get("difference") or "—",
            "Source": c.get("source") or "",
        }
        for c in competitors
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)


def render_sources(report: dict[str, Any]) -> None:
    sources = report.get("sources") or []
    if not sources:
        st.markdown('<p class="na">No sources returned</p>', unsafe_allow_html=True)
        return
    for idx, url in enumerate(sources, start=1):
        st.markdown(f"{idx}. [{url}]({url})")


def render_dashboard(report: dict[str, Any]) -> None:
    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.markdown('<div class="hero-brand">CompanyLens AI</div>', unsafe_allow_html=True)
        st.subheader(_display(report.get("company_name"), "Company report"))
    with top_r:
        if st.button("New research", use_container_width=True):
            st.session_state.report = None
            st.session_state.error = None
            st.rerun()

    if st.session_state.is_cached_demo:
        st.info("Showing a cached demo report (not a live Olostep response).")

    render_metric_strip(report)

    markdown = report_to_markdown(report)
    safe_name = "".join(
        ch if ch.isalnum() or ch in {"-", "_"} else "_"
        for ch in (report.get("company_name") or "company")
    )
    st.download_button(
        "Download Report",
        data=markdown,
        file_name=f"companylens_{safe_name}.md",
        mime="text/markdown",
        type="primary",
    )

    tabs = st.tabs(
        [
            "Overview",
            "Products",
            "Pricing",
            "Leadership",
            "Recent News",
            "Competitors",
            "Sources",
        ]
    )
    with tabs[0]:
        render_overview(report)
    with tabs[1]:
        render_products(report)
    with tabs[2]:
        render_pricing(report)
    with tabs[3]:
        render_leadership(report)
    with tabs[4]:
        render_news(report)
    with tabs[5]:
        render_competitors(report)
    with tabs[6]:
        render_sources(report)


def main() -> None:
    init_state()

    if st.session_state.error and not st.session_state.report:
        st.error(st.session_state.error)

    if st.session_state.report:
        render_dashboard(st.session_state.report)
    else:
        render_landing()


if __name__ == "__main__":
    main()
