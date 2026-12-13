"""CompanyLens AI — Streamlit company intelligence dashboard."""

from __future__ import annotations

from datetime import datetime
from html import escape
from typing import Any
from urllib.parse import urlparse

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
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=Source+Sans+3:wght@400;500;600;700&display=swap');

:root {
    --bg: #070B14;
    --bg-elevated: rgba(15, 23, 42, 0.72);
    --ink: #F8FAFC;
    --muted: #94A3B8;
    --faint: #64748B;
    --line: rgba(148, 163, 184, 0.16);
    --teal: #14B8A6;
    --teal-bright: #5EEAD4;
    --teal-soft: rgba(20, 184, 166, 0.14);
    --blue-soft: rgba(56, 189, 248, 0.10);
}

html, body, [class*="css"] {
    font-family: "Source Sans 3", "Segoe UI", sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse 900px 520px at 12% -8%, rgba(20, 184, 166, 0.22), transparent 58%),
        radial-gradient(ellipse 700px 480px at 92% 4%, rgba(56, 189, 248, 0.12), transparent 52%),
        radial-gradient(ellipse 600px 400px at 70% 90%, rgba(20, 184, 166, 0.06), transparent 60%),
        linear-gradient(180deg, #070B14 0%, #0B1220 48%, #070B14 100%);
    color: var(--ink);
}

.stApp::before {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    opacity: 0.35;
    background-image:
        linear-gradient(rgba(148, 163, 184, 0.045) 1px, transparent 1px),
        linear-gradient(90deg, rgba(148, 163, 184, 0.045) 1px, transparent 1px);
    background-size: 48px 48px;
    mask-image: radial-gradient(ellipse at 50% 20%, black 20%, transparent 75%);
    z-index: 0;
}

.block-container {
    padding-top: 2rem !important;
    padding-bottom: 4rem !important;
    max-width: 1120px;
    position: relative;
    z-index: 1;
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stToolbar"], [data-testid="stDecoration"] { display: none; }
div[data-testid="stStatusWidget"] { display: none; }

h1, h2, h3, h4, .brand-mark, .hero-title, .report-title {
    font-family: "Outfit", "Source Sans 3", sans-serif;
    letter-spacing: -0.03em;
}

a { color: var(--teal-bright) !important; text-decoration: none; }
a:hover { text-decoration: underline; }

/* ----- Landing hero ----- */
.hero {
    position: relative;
    padding: 2.5rem 0 0.35rem;
    animation: rise 0.7s ease-out both;
}

.hero-visual {
    position: absolute;
    right: -2%;
    top: 8%;
    width: min(420px, 46vw);
    aspect-ratio: 1;
    border-radius: 50%;
    background:
        radial-gradient(circle at 50% 50%, transparent 34%, rgba(20, 184, 166, 0.08) 35%, transparent 36%),
        radial-gradient(circle at 50% 50%, transparent 52%, rgba(56, 189, 248, 0.07) 53%, transparent 54%),
        radial-gradient(circle at 50% 50%, transparent 70%, rgba(20, 184, 166, 0.05) 71%, transparent 72%);
    border: 1px solid rgba(94, 234, 212, 0.12);
    animation: pulse-ring 6s ease-in-out infinite;
    pointer-events: none;
}

.hero-visual::after {
    content: "";
    position: absolute;
    inset: 28%;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(20, 184, 166, 0.35), transparent 65%);
    filter: blur(18px);
    animation: glow 4.5s ease-in-out infinite;
}

.brand-mark {
    color: var(--teal-bright);
    font-size: clamp(2.4rem, 6vw, 4.2rem);
    font-weight: 800;
    line-height: 0.95;
    margin: 0 0 1.1rem 0;
    max-width: 14ch;
}

.hero-title {
    font-size: clamp(1.35rem, 2.6vw, 1.85rem);
    font-weight: 600;
    color: var(--ink);
    line-height: 1.25;
    margin: 0 0 0.7rem 0;
    max-width: 22ch;
}

.hero-sub {
    color: var(--muted);
    font-size: 1.08rem;
    line-height: 1.55;
    max-width: 34rem;
    margin: 0 0 1.75rem 0;
}

.hero-cta {
    max-width: 640px;
    margin-bottom: 1.25rem;
}

.examples-label {
    color: var(--faint);
    font-size: 0.82rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin: 0.4rem 0 0.55rem;
    font-weight: 600;
}

/* ----- Report header ----- */
.report-shell {
    animation: rise 0.55s ease-out both;
}

.brand-row {
    display: flex;
    align-items: baseline;
    gap: 0.65rem;
    margin-bottom: 0.35rem;
}

.brand-row .wordmark {
    font-family: "Outfit", sans-serif;
    font-weight: 800;
    font-size: 0.95rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--teal-bright);
}

.report-title {
    font-size: clamp(1.8rem, 3.5vw, 2.55rem);
    font-weight: 750;
    color: var(--ink);
    margin: 0 0 1rem 0;
    line-height: 1.1;
}

.metric-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 0.7rem;
    margin: 0.25rem 0 1.35rem 0;
}

.metric-chip {
    background: var(--bg-elevated);
    border: 1px solid var(--line);
    border-radius: 14px;
    padding: 0.85rem 1rem;
    backdrop-filter: blur(10px);
    transition: border-color 0.2s ease, transform 0.2s ease;
    animation: rise 0.6s ease-out both;
}

.metric-chip:nth-child(1) { animation-delay: 0.05s; }
.metric-chip:nth-child(2) { animation-delay: 0.10s; }
.metric-chip:nth-child(3) { animation-delay: 0.15s; }
.metric-chip:nth-child(4) { animation-delay: 0.20s; }
.metric-chip:nth-child(5) { animation-delay: 0.25s; }
.metric-chip:nth-child(6) { animation-delay: 0.30s; }

.metric-chip:hover {
    border-color: rgba(20, 184, 166, 0.35);
    transform: translateY(-1px);
}

.metric-chip .label {
    color: var(--faint);
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 600;
}

.metric-chip .value {
    color: var(--ink);
    font-family: "Outfit", sans-serif;
    font-size: 1.02rem;
    font-weight: 650;
    margin-top: 0.28rem;
    word-break: break-word;
    line-height: 1.3;
}

.metric-chip.coverage .value {
    color: var(--teal-bright);
}

.coverage-bar {
    margin-top: 0.55rem;
    height: 4px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.15);
    overflow: hidden;
}

.coverage-bar > span {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: linear-gradient(90deg, #0D9488, #5EEAD4);
    animation: fillbar 0.9s ease-out both;
}

/* Content panels */
.panel {
    background: var(--bg-elevated);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 1.15rem 1.25rem;
    backdrop-filter: blur(10px);
    margin-bottom: 0.85rem;
}

.panel h4 {
    margin: 0 0 0.45rem 0;
    color: var(--ink);
    font-size: 1.05rem;
}

.panel p, .panel li {
    color: #CBD5E1;
    font-size: 0.97rem;
    line-height: 1.5;
}

.panel .muted {
    color: var(--muted);
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    font-weight: 650;
    margin: 0.75rem 0 0.25rem;
}

.person-mark {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    display: grid;
    place-items: center;
    background: var(--teal-soft);
    color: var(--teal-bright);
    font-family: "Outfit", sans-serif;
    font-weight: 700;
    margin-bottom: 0.65rem;
}

.source-row {
    display: flex;
    gap: 0.75rem;
    align-items: baseline;
    padding: 0.65rem 0;
    border-bottom: 1px solid var(--line);
}

.source-row:last-child { border-bottom: none; }

.source-index {
    font-family: "Outfit", sans-serif;
    color: var(--teal);
    font-weight: 700;
    min-width: 1.5rem;
}

.na {
    color: var(--faint);
    font-style: italic;
}

.section-kicker {
    color: var(--muted);
    font-size: 0.85rem;
    margin-bottom: 0.85rem;
}

/* Streamlit controls */
div[data-testid="stForm"] {
    background: rgba(15, 23, 42, 0.55);
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 0.85rem 1rem 0.35rem;
    backdrop-filter: blur(12px);
}

div[data-testid="stTextInput"] input {
    background: rgba(7, 11, 20, 0.65) !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
    border-radius: 12px !important;
    color: var(--ink) !important;
    font-size: 1.02rem !important;
    padding: 0.85rem 1rem !important;
}

div[data-testid="stTextInput"] input:focus {
    border-color: rgba(20, 184, 166, 0.55) !important;
    box-shadow: 0 0 0 3px rgba(20, 184, 166, 0.15) !important;
}

.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
    border-radius: 12px !important;
    font-family: "Outfit", sans-serif !important;
    font-weight: 650 !important;
    letter-spacing: 0.01em !important;
    transition: transform 0.15s ease, filter 0.15s ease !important;
}

.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {
    transform: translateY(-1px);
    filter: brightness(1.05);
}

.stFormSubmitButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"],
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #0F766E, #14B8A6) !important;
    border: none !important;
    color: #042F2E !important;
}

/* Example chips */
div[data-testid="stHorizontalBlock"] .stButton > button[kind="secondary"] {
    background: rgba(15, 23, 42, 0.7) !important;
    border: 1px solid var(--line) !important;
    color: var(--ink) !important;
}

div[data-testid="stTabs"] button {
    font-family: "Outfit", sans-serif;
    font-weight: 600;
    color: var(--muted);
}

div[data-testid="stTabs"] button[aria-selected="true"] {
    color: var(--teal-bright) !important;
}

div[data-testid="stDataFrame"] {
    border: 1px solid var(--line);
    border-radius: 14px;
    overflow: hidden;
}

@keyframes rise {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}

@keyframes pulse-ring {
    0%, 100% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.03); opacity: 0.85; }
}

@keyframes glow {
    0%, 100% { opacity: 0.55; transform: scale(1); }
    50% { opacity: 0.9; transform: scale(1.08); }
}

@keyframes fillbar {
    from { width: 0 !important; }
}

@media (max-width: 900px) {
    .hero-visual { display: none; }
    .hero { padding-top: 1.25rem; }
    .brand-mark { max-width: none; }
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


def _host_label(url: str) -> str:
    try:
        host = urlparse(url).netloc.replace("www.", "")
        return host or url
    except Exception:
        return url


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
    st.markdown(
        """
        <div class="hero">
          <div class="hero-visual" aria-hidden="true"></div>
          <div class="brand-mark">CompanyLens</div>
          <p class="hero-title">One company name. One intelligent report.</p>
          <p class="hero-sub">
            Live web research powered by Olostep — overview, products, pricing,
            leadership, news, and competitors with source-backed citations.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("research_form", clear_on_submit=False):
        col_input, col_btn = st.columns([3.6, 1.15])
        with col_input:
            query = st.text_input(
                "Company name or website",
                value=st.session_state.query,
                placeholder="Search a company — e.g. Olostep or https://olostep.com",
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button(
                "Research",
                use_container_width=True,
                type="primary",
            )

    st.markdown('<p class="examples-label">Try an example</p>', unsafe_allow_html=True)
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

    with st.spinner(f"Researching {query} with Olostep… usually 15–45 seconds."):
        try:
            report = research_company(query)
            st.session_state.report = report
        except OlostepError as exc:
            st.session_state.report = None
            st.session_state.error = str(exc)
        except Exception as exc:  # noqa: BLE001
            st.session_state.report = None
            st.session_state.error = f"Unexpected error: {exc}"


def render_metric_strip(report: dict[str, Any]) -> None:
    website = report.get("website") or "Unavailable"
    industry = _display((report.get("overview") or {}).get("industry"))
    coverage = float(report.get("coverage") or 0)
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
        if isinstance(website, str) and website.startswith("http")
        else _esc(website)
    )
    coverage_width = max(0, min(100, coverage))

    st.markdown(
        f"""
        <div class="metric-strip">
          <div class="metric-chip">
            <div class="label">Company</div>
            <div class="value">{_esc(_display(report.get("company_name")))}</div>
          </div>
          <div class="metric-chip">
            <div class="label">Website</div>
            <div class="value">{website_html}</div>
          </div>
          <div class="metric-chip">
            <div class="label">Industry</div>
            <div class="value">{_esc(industry)}</div>
          </div>
          <div class="metric-chip coverage">
            <div class="label">Coverage</div>
            <div class="value">{_esc(coverage)}%</div>
            <div class="coverage-bar"><span style="width:{coverage_width}%"></span></div>
          </div>
          <div class="metric-chip">
            <div class="label">Sources</div>
            <div class="value">{_esc(sources)}</div>
          </div>
          <div class="metric-chip">
            <div class="label">Researched</div>
            <div class="value">{_esc(stamp)}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_overview(report: dict[str, Any]) -> None:
    overview = report.get("overview") or {}
    left, right = st.columns([1.35, 1])
    with left:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("#### Description")
        description = overview.get("description")
        if description:
            st.write(description)
        else:
            st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        st.markdown("**Business model**")
        st.write(_display(overview.get("business_model")))
        st.markdown("**Target customers**")
        st.write(_display(overview.get("target_customers")))
        st.markdown("</div>", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown("#### Snapshot")
        st.markdown(f"**Founded**  \n{_display(overview.get('founded'))}")
        st.markdown(f"**Headquarters**  \n{_display(overview.get('headquarters'))}")
        sources = overview.get("sources") or []
        if sources:
            st.markdown("**Overview sources**")
            for url in sources:
                st.markdown(f"- [{_host_label(url)}]({url})")
        st.markdown("</div>", unsafe_allow_html=True)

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
    st.markdown(
        '<p class="section-kicker">Products and services discovered from live sources</p>',
        unsafe_allow_html=True,
    )
    cols = st.columns(2)
    for idx, product in enumerate(products):
        with cols[idx % 2]:
            features = product.get("features") or []
            feature_html = (
                "".join(f"<li>{_esc(f)}</li>" for f in features[:6])
                or "<li class='na'>None listed</li>"
            )
            source_md = _source_link(product.get("source"))
            st.markdown(
                f"""
                <div class="panel">
                  <h4>{_esc(product.get("name"))}</h4>
                  <p>{_esc(_display(product.get("description")))}</p>
                  <p class="muted">Features</p>
                  <ul>{feature_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if source_md:
                st.markdown(source_md)


def render_pricing(report: dict[str, Any]) -> None:
    pricing = report.get("pricing") or []
    if not pricing:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    rows = [
        {
            "Plan": plan.get("plan") or "—",
            "Price": _display(plan.get("price"), "—"),
            "Currency": plan.get("currency") or "—",
            "Billing": plan.get("billing_period") or "—",
            "Features": ", ".join(plan.get("features") or []) or "—",
            "Source": plan.get("source") or "",
        }
        for plan in pricing
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)


def render_leadership(report: dict[str, Any]) -> None:
    people = report.get("leadership") or []
    if not people:
        st.markdown('<p class="na">Unavailable</p>', unsafe_allow_html=True)
        return
    cols = st.columns(3)
    for idx, person in enumerate(people):
        with cols[idx % 3]:
            name = _display(person.get("name"))
            initial = (name[:1] or "?").upper()
            source_md = _source_link(person.get("source"))
            st.markdown(
                f"""
                <div class="panel">
                  <div class="person-mark">{_esc(initial)}</div>
                  <h4>{_esc(name)}</h4>
                  <p>{_esc(_display(person.get("role")))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if source_md:
                st.markdown(source_md)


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
    rows_html = []
    for idx, url in enumerate(sources, start=1):
        rows_html.append(
            f'<div class="source-row">'
            f'<div class="source-index">{idx:02d}</div>'
            f'<div><a href="{_esc(url)}" target="_blank" rel="noopener noreferrer">'
            f"{_esc(_host_label(url))}</a>"
            f'<div style="color:#64748B;font-size:0.82rem;margin-top:0.15rem">{_esc(url)}</div>'
            f"</div></div>"
        )
    st.markdown(
        f'<div class="panel">{"".join(rows_html)}</div>',
        unsafe_allow_html=True,
    )


def render_dashboard(report: dict[str, Any]) -> None:
    st.markdown('<div class="report-shell">', unsafe_allow_html=True)
    top_l, top_r = st.columns([3.2, 1])
    with top_l:
        st.markdown(
            """
            <div class="brand-row">
              <div class="wordmark">CompanyLens</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<p class="report-title">{_esc(_display(report.get("company_name"), "Company report"))}</p>',
            unsafe_allow_html=True,
        )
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
    dl_l, dl_r = st.columns([1, 3])
    with dl_l:
        st.download_button(
            "Download report",
            data=markdown,
            file_name=f"companylens_{safe_name}.md",
            mime="text/markdown",
            type="primary",
            use_container_width=True,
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

    st.markdown("</div>", unsafe_allow_html=True)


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
