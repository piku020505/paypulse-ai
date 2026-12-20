# PayPulse AI: which UPI app fails, when, and why

**Live:** [piku020505.github.io/paypulse-ai](https://piku020505.github.io/paypulse-ai/) shows the day as a 3D night market: one pillar per hour, app kiosks, failure causes and risk tiers, with a clock you can scrub. The earlier status page is at [/explorer.html](https://piku020505.github.io/paypulse-ai/explorer.html). Rebuild with `python page/build.py`.

A reliability dashboard for UPI payments. It answers four questions an ops or product team would ask:

1. Which app (Google Pay, PhonePe, Paytm) has the highest success rate?
2. At which hours do failures spike?
3. Are failures caused by the network, the bank or the server?
4. Which users put disproportionate load on the system?

> **Data note.** All transactions are **simulated** (15,000 in `app.py` for the app and hourly views; the risk-tier module generates its own sample) with app-specific failure patterns, so the numbers below show the method, not real UPI performance.

**Stack:** Python (pandas, NumPy, matplotlib) · FastAPI · Streamlit · optional LLM assistant (Ollama locally, Gemini as fallback)

## What it found on the simulated data

| | Google Pay | PhonePe | Paytm |
|---|---|---|---|
| Transactions | 6,051 | 5,223 | 3,726 |
| Success rate | 97.4% | 97.0% | 94.3% |
| Most common failure | bank decline | server timeout | network issue |

- Traffic peaks at 8 PM (701 transactions vs 105 in the quietest hour, 6.7x).
- Failures peak an hour earlier, at 7 PM (9.3% vs a 4.3% daily average), so the busiest hour is not the riskiest one.
- Mid-morning (9 to 10 AM) and mid-afternoon (2 to 3 PM) also run at about 8% failure.

| Reliability by app | Failures by hour |
|---|---|
| ![reliability](reliability_report.png) | ![peak](peak_analysis_report.png) |
| ![failure causes](failure_analysis_report.png) | ![risk tiers](risk_profiling_report.png) |

## How it works

| Module | What it does |
|---|---|
| `reliability.py` | Success and failure rates per app |
| `peak_analysis.py` | Hourly volume and failure rate, peak vs riskiest hour |
| `failure_analysis.py` | Splits failures into network, bank and server causes |
| `risk_profiling.py` | Puts users into low, medium and high risk tiers |
| `decision_engine.py` | Turns the metrics into routing and timing recommendations |
| `api_server.py` | FastAPI endpoints (`/api/metrics`, `/api/charts`, `/api/app-intelligence`, `/api/traffic-safety`, `/api/chat`) |
| `genai_insights.py` | Chat assistant: answers simple lookups from the metrics directly, and passes harder questions to a local Llama 3 model through Ollama, or Gemini if Ollama isn't running |
| `app.py` | Streamlit admin view; also regenerates the simulated data |

Processed results are cached in `cache/` so the API doesn't recompute them on every call.

## Run it

```bash
pip install pandas numpy matplotlib streamlit fastapi uvicorn google-generativeai
streamlit run app.py                         # admin dashboard + data generation
uvicorn api_server:app --port 8000 --reload  # API
```

The chat assistant needs either Ollama running locally with `llama3`, or a `GEMINI_API_KEY` environment variable. Everything else works without them.

The React dashboard described in `walkthrough.md` is not included in this repo; `frontend/` only holds a placeholder page.

---

*Author: Pravin Kumar Mahato*
