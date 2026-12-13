# CompanyLens AI

> Enter a company name. Get a comprehensive, real-time, source-backed company intelligence report powered by [Olostep](https://olostep.com).

**Live demo:** [https://complanylens.streamlit.app/](https://complanylens.streamlit.app/)

## Demo

<video src="CompanyLens_Promo.mp4" controls autoplay muted loop playsinline width="100%">
  Your browser does not support the video tag.
  <a href="CompanyLens_Promo.mp4">Watch the CompanyLens promo</a>
</video>

## What it does

CompanyLens AI researches a company on the live web via the Olostep Answers API and returns a structured intelligence report with citations.

You get:

- Company overview (description, industry, founding year, HQ, business model)
- Products & services
- Pricing plans
- Leadership
- Recent news
- Top competitors
- Clickable source URLs
- Markdown report download

## Stack

| Layer | Technology |
|---|---|
| UI | Streamlit |
| Research | Olostep Answers API |
| HTTP | Requests |
| Config | python-dotenv |
| Hosting | Streamlit Community Cloud |

## Project layout

```text
app.py                 # Streamlit dashboard
services/olostep.py    # Olostep client + research orchestration
utils/prompts.py       # Research prompts + JSON schema
utils/report.py        # Normalization + Markdown export
.streamlit/config.toml # Theme
requirements.txt
.env.example
```

## Local setup

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file:

```env
OLOSTEP_API_KEY=your_api_key
```

Run:

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501).

## Deploy (Streamlit Community Cloud)

1. Push this repo to GitHub.
2. Create an app at [share.streamlit.io](https://share.streamlit.io/) pointing at `app.py`.
3. Add this secret in **Advanced settings → Secrets**:

```toml
OLOSTEP_API_KEY = "your_api_key"
```

Do not commit `.env` or secrets.

## How research works

1. User enters a company name or website.
2. One Olostep Answers request gathers structured company data.
3. Results are normalized and coverage is scored across five categories.
4. If critical gaps remain, a targeted follow-up Answers request may run.
5. The dashboard shows seven tabs and a downloadable Markdown report.

## Acceptance checklist

- [x] Enter any company name
- [x] Live research through Olostep
- [x] Overview, products, pricing, leadership, news, competitors, sources
- [x] Clickable citations
- [x] Explicit missing-information labels
- [x] Graceful API error handling
- [x] Markdown download
- [x] API key kept server-side / in secrets
- [x] One-command local run + cloud deploy

