"""
PayPulse AI — Smart Financial Behavior & Reliability Analyzer
================================================================
Architecture:
  - Data generated ONCE → persisted to CSV (cache/ directory)
  - Summaries computed ONCE → persisted to JSON (cache/ directory)
  - On subsequent runs: loads from disk in < 500ms
  - Ollama llama3 queried only for explanations, never for data lookup
"""

import streamlit as st
import subprocess
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime
import genai_insights  # context injection layer

# Persistent cache directory
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
os.makedirs(CACHE_DIR, exist_ok=True)

# ─────────────────────────────────────────────────────────────────────────────
# 1. DATA LOADING  (CSV-persisted + Streamlit memory cache)
# ─────────────────────────────────────────────────────────────────────────────

def _csv_path(name: str) -> str:
    return os.path.join(CACHE_DIR, f'{name}.csv')

def _json_path(name: str) -> str:
    return os.path.join(CACHE_DIR, f'{name}.json')


@st.cache_data(show_spinner="Loading reliability data…")
def load_reliability_data() -> pd.DataFrame:
    """Load from CSV if available, otherwise generate once and persist."""
    csv = _csv_path('reliability')
    if os.path.exists(csv):
        return pd.read_csv(csv, parse_dates=['timestamp'])

    np.random.seed(42)
    n = 15_000
    apps = np.random.choice(['gpay', 'phonepe', 'paytm'], n, p=[0.40, 0.35, 0.25])
    failure_rates = {'gpay': 0.025, 'phonepe': 0.035, 'paytm': 0.055}
    reason_probs = {'gpay': [0.30, 0.50, 0.20],
                    'phonepe': [0.35, 0.40, 0.25],
                    'paytm': [0.25, 0.30, 0.45]}
    reason_types = ['server_timeout', 'bank_decline', 'network_issue']

    # Vectorized failure generation
    rng = np.random.default_rng(42)
    fail_thresholds = np.array([failure_rates[a] for a in apps])
    is_fail = rng.random(n) < fail_thresholds
    status = np.where(is_fail, 'FAILURE', 'SUCCESS')

    failure_reason = [None] * n
    for i in range(n):
        if is_fail[i]:
            failure_reason[i] = rng.choice(reason_types, p=reason_probs[apps[i]])

    base = datetime(2026, 3, 1)
    days = (np.arange(n) % 30) + 1
    hours = rng.integers(6, 23, n)
    minutes = rng.integers(0, 60, n)
    timestamps = [base.replace(day=int(d), hour=int(h), minute=int(m))
                  for d, h, m in zip(days, hours, minutes)]

    df = pd.DataFrame({
        'transaction_id': range(1, n + 1),
        'app': apps,
        'timestamp': timestamps,
        'amount': rng.uniform(10, 5000, n).round(2),
        'status': status,
        'failure_reason': failure_reason,
    })
    df.to_csv(csv, index=False)
    return df


@st.cache_data(show_spinner="Loading peak-hour data…")
def load_peak_data() -> pd.DataFrame:
    """Load from CSV if available, otherwise generate once and persist."""
    csv = _csv_path('peak_hour')
    if os.path.exists(csv):
        return pd.read_csv(csv, parse_dates=['timestamp'])

    np.random.seed(42)
    n = 10_000
    hour_probs = [
        0.02, 0.01, 0.01, 0.01, 0.01, 0.02,   # 00-05
        0.03, 0.04, 0.05, 0.06, 0.06, 0.05,   # 06-11
        0.05, 0.04, 0.05, 0.06, 0.06, 0.05,   # 12-17
        0.06, 0.07, 0.07, 0.06, 0.04, 0.02,   # 18-23
    ]
    rng = np.random.default_rng(42)
    hours = rng.choice(24, n, p=hour_probs)

    base = datetime(2026, 3, 1)
    days = (np.arange(n) % 30) + 1
    minutes = rng.integers(0, 60, n)
    timestamps = [base.replace(day=int(d), hour=int(h), minute=int(m))
                  for d, h, m in zip(days, hours, minutes)]

    # Vectorized status: higher failure rate at peak hours
    peak_set = {9, 10, 14, 15, 19}
    is_peak = np.array([h in peak_set for h in hours])
    fail_prob = np.where(is_peak, 0.08, 0.03)
    is_fail = rng.random(n) < fail_prob
    status = np.where(is_fail, 'FAILURE', 'SUCCESS')

    df = pd.DataFrame({
        'transaction_id': range(1, n + 1),
        'timestamp': timestamps,
        'hour': hours,
        'amount': rng.uniform(10, 5000, n).round(2),
        'status': status,
    })
    df.to_csv(csv, index=False)
    return df


@st.cache_data(show_spinner="Loading risk data…")
def load_risk_data() -> pd.DataFrame:
    """Load from CSV if available, otherwise generate (fully vectorized) and persist."""
    csv = _csv_path('risk')
    if os.path.exists(csv):
        return pd.read_csv(csv)

    rng = np.random.default_rng(42)
    n_users, n_tx = 1000, 50_000
    user_ids = np.array([f"USER_{i:05d}" for i in range(1, n_users + 1)])

    # Vectorized risk assignment
    r = rng.random(n_users)
    risk_arr = np.where(r >= 0.90, 'high', np.where(r >= 0.70, 'medium', 'low'))
    risk_map = dict(zip(user_ids, risk_arr))

    # Vectorized transaction generation
    tx_users = rng.choice(user_ids, n_tx)
    tx_risks = np.array([risk_map[u] for u in tx_users])
    fail_rates = {'low': 0.02, 'medium': 0.15, 'high': 0.45}
    fail_probs = np.array([fail_rates[r] for r in tx_risks])
    is_fail = rng.random(n_tx) < fail_probs

    df = pd.DataFrame({
        'user_id': tx_users,
        'risk_profile': tx_risks,
        'amount': rng.uniform(10, 10000, n_tx).round(2),
        'status': np.where(is_fail, 'FAILURE', 'SUCCESS'),
        'app': rng.choice(['gpay', 'phonepe', 'paytm'], n_tx),
    })
    df.to_csv(csv, index=False)
    return df


# ─────────────────────────────────────────────────────────────────────────────
# 2. PRE-COMPUTED SUMMARIES  (derived from cached DataFrames)
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def compute_reliability_summary(_df: pd.DataFrame) -> dict:
    """Compute once → cache to JSON for instant subsequent loads."""
    jpath = _json_path('reliability_summary')
    if os.path.exists(jpath):
        with open(jpath) as f:
            return json.load(f)

    stats = _df.groupby('app').agg(
        total=('status', 'count'),
        success=('status', lambda x: (x == 'SUCCESS').sum()),
    )
    stats['success_rate'] = (stats['success'] / stats['total'] * 100).round(2)
    stats['failure_rate'] = (100 - stats['success_rate']).round(2)

    top_failure = (
        _df[_df['status'] == 'FAILURE']
        .groupby(['app', 'failure_reason'])
        .size()
        .reset_index(name='cnt')
        .sort_values('cnt', ascending=False)
        .groupby('app')
        .first()['failure_reason']
        .to_dict()
    )

    ranking = stats['success_rate'].sort_values(ascending=False)
    result = {
        'stats': stats.to_dict('index'),
        'top_failure': top_failure,
        'best_app': ranking.index[0],
        'worst_app': ranking.index[-1],
        'ranking': ranking.to_dict(),
    }
    with open(jpath, 'w') as f:
        json.dump(result, f)
    return result


@st.cache_data(show_spinner=False)
def compute_peak_summary(_df: pd.DataFrame) -> dict:
    """Compute once → cache to JSON for instant subsequent loads."""
    jpath = _json_path('peak_summary')
    if os.path.exists(jpath):
        with open(jpath) as f:
            data = json.load(f)
            # JSON keys are strings, convert hour keys back to int
            data['hourly'] = {int(k): v for k, v in data['hourly'].items()}
            return data

    hourly = _df.groupby('hour').agg(
        total=('status', 'count'),
        failures=('status', lambda x: (x == 'FAILURE').sum()),
    )
    hourly['failure_rate'] = (hourly['failures'] / hourly['total'] * 100).round(2)
    peak_hour = int(hourly['total'].idxmax())
    worst_hour = int(hourly['failure_rate'].idxmax())
    avg_failure = round(hourly['failure_rate'].mean(), 2)
    peak_tx = int(hourly['total'].max())
    off_peak_tx = int(hourly['total'].min())
    ratio = round(peak_tx / max(off_peak_tx, 1), 1)
    top5 = [int(x) for x in hourly['total'].nlargest(5).index.tolist()]
    result = {
        'peak_hour': peak_hour,
        'peak_tx': peak_tx,
        'off_peak_tx': off_peak_tx,
        'ratio': ratio,
        'worst_failure_hour': worst_hour,
        'worst_failure_rate': float(hourly['failure_rate'].max()),
        'avg_failure_rate': avg_failure,
        'top5_hours': top5,
        'hourly': {int(k): v for k, v in hourly.to_dict('index').items()},
    }
    with open(jpath, 'w') as f:
        json.dump(result, f)
    return result


@st.cache_data(show_spinner=False)
def compute_risk_summary(_df: pd.DataFrame) -> dict:
    """Compute once → cache to JSON for instant subsequent loads."""
    jpath = _json_path('risk_summary')
    if os.path.exists(jpath):
        with open(jpath) as f:
            return json.load(f)

    dist = _df.groupby('risk_profile')['user_id'].nunique().to_dict()
    total_users = int(_df['user_id'].nunique())
    high_risk_users = int(dist.get('high', 0))
    high_risk_failures = int(
        _df[(_df['risk_profile'] == 'high') & (_df['status'] == 'FAILURE')].shape[0]
    )
    high_risk_pct = round(high_risk_users / total_users * 100, 1)
    result = {
        'total_users': total_users,
        'distribution': dist,
        'high_risk_users': high_risk_users,
        'high_risk_pct': high_risk_pct,
        'high_risk_failures': high_risk_failures,
    }
    with open(jpath, 'w') as f:
        json.dump(result, f)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# 3. INTENT ROUTING
# ─────────────────────────────────────────────────────────────────────────────

INTENT_KEYWORDS = {
    'best_app':   ['best app', 'which app', 'recommend', 'reliable', 'most reliable',
                   'top app', 'use which', 'preferred', 'better app', 'app to use'],
    'failures':   ['fail', 'failing', 'failure', 'why', 'error', 'decline', 'timeout',
                   'network issue', 'problem', 'issue', 'not working', 'reject'],
    'peak_time':  ['peak', 'busy', 'peak hour', 'high traffic', 'rush hour', 'what time',
                   'when is', 'busiest', 'traffic', 'volume', 'surge'],
    'high_risk':  ['high risk', 'risk', 'risky', 'fraud', 'at risk', 'risky user',
                   'dangerous', 'suspicious', 'flagged'],
}


def detect_intent(question: str) -> str:
    """Return intent key or 'unclear'."""
    q = question.lower()
    scores = {intent: sum(1 for kw in kws if kw in q)
              for intent, kws in INTENT_KEYWORDS.items()}
    best_intent, best_score = max(scores.items(), key=lambda x: x[1])
    return best_intent if best_score > 0 else 'unclear'


# ─────────────────────────────────────────────────────────────────────────────
# 4a. DIRECT ANSWER LAYER  (instant — no LLM involved)
# ─────────────────────────────────────────────────────────────────────────────

# Phrases that signal the user wants an explanation/recommendation → needs LLM
LLM_TRIGGERS = [
    'why', 'explain', 'how', 'recommend', 'suggest', 'should', 'strategy',
    'improve', 'reason', 'summarize', 'compare', 'what can', 'action',
    'advice', 'tell me more', 'elaborate',
]


def needs_llm(question: str) -> bool:
    q = question.lower()
    return any(trigger in q for trigger in LLM_TRIGGERS)


def direct_best_app(rel: dict) -> str:
    s = rel['stats']
    ranked = sorted(s.items(), key=lambda x: -x[1]['success_rate'])
    medals = ['gold_medal', 'silver_medal', 'bronze_medal']
    icons = ['🥇', '🥈', '🥉']
    lines = []
    for i, (app, data) in enumerate(ranked):
        icon = icons[i] if i < 3 else f"#{i+1}"
        top_fail = rel['top_failure'].get(app, 'N/A').replace('_', ' ')
        lines.append(
            f"{icon} **{app.upper()}** — {data['success_rate']}% success rate "
            f"({data['failure_rate']}% failures, primary cause: *{top_fail}*)"
        )
    best = rel['best_app'].upper()
    worst = rel['worst_app'].upper()
    gap = round(s[rel['best_app']]['success_rate'] - s[rel['worst_app']]['success_rate'], 2)
    return (
        "### 🏆 App Reliability Ranking\n\n"
        + "\n".join(lines)
        + f"\n\n**Recommendation:** Use **{best}** for all transactions."
        + f" It outperforms {worst} by **{gap} percentage points**."
        + "\n\n> 💡 *Ask me **why** this app is more reliable, or how to handle the worst performer.*"
    )


def direct_peak_time(peak: dict) -> str:
    top5 = ", ".join(f"{h:02d}:00" for h in sorted(peak['top5_hours']))
    return (
        "### 📈 Peak Transaction Hours\n\n"
        "| Metric | Value |\n|---|---|\n"
        f"| 🔴 Busiest hour | **{peak['peak_hour']:02d}:00** ({peak['peak_tx']:,} transactions) |\n"
        f"| 📊 Top 5 peak hours | {top5} |\n"
        f"| ⚡ Peak vs off-peak | **{peak['ratio']}x** more traffic |\n"
        f"| ⚠️ Avg failure rate | {peak['avg_failure_rate']}% |\n"
        f"| 🔺 Worst failure hour | {peak['worst_failure_hour']:02d}:00 "
        f"({peak['worst_failure_rate']:.1f}% failure rate) |\n\n"
        f"**Avoid** transacting at **{peak['worst_failure_hour']:02d}:00** — highest failure risk."
        "\n\n> 💡 *Ask me **why** failures spike at peak hours, or how to handle surge traffic.*"
    )


def direct_failures(rel: dict, peak: dict) -> str:
    s = rel['stats']
    lines = []
    for app, data in sorted(s.items(), key=lambda x: -x[1]['failure_rate']):
        top_fail = rel['top_failure'].get(app, 'N/A').replace('_', ' ')
        icon = '🔴' if data['failure_rate'] > 4 else ('🟡' if data['failure_rate'] > 2.5 else '🟢')
        lines.append(
            f"{icon} **{app.upper()}**: {data['failure_rate']}% failure rate "
            f"→ primary cause: *{top_fail}*"
        )
    return (
        "### ⚠️ Transaction Failure Breakdown\n\n"
        + "\n".join(lines)
        + f"\n\nPeak impact: Failure rate jumps to **{peak['worst_failure_rate']:.1f}%** "
        + f"at {peak['worst_failure_hour']:02d}:00 (vs {peak['avg_failure_rate']}% average)."
        + "\n\n> 💡 *Ask me **why** these failures happen or how to reduce them.*"
    )


def direct_risk(risk: dict) -> str:
    d = risk['distribution']
    total = risk['total_users']
    low_pct = round(d.get('low', 0) / total * 100, 1)
    med_pct = round(d.get('medium', 0) / total * 100, 1)
    return (
        "### 🚨 User Risk Profile\n\n"
        "| Risk Tier | Users | Share |\n|---|---|---|\n"
        f"| 🟢 Low Risk | {d.get('low', 0):,} | {low_pct}% |\n"
        f"| 🟡 Medium Risk | {d.get('medium', 0):,} | {med_pct}% |\n"
        f"| 🔴 High Risk | {risk['high_risk_users']:,} | {risk['high_risk_pct']}% |\n\n"
        f"High-risk users generated **{risk['high_risk_failures']:,} failed transactions** — "
        f"disproportionate impact despite being only {risk['high_risk_pct']}% of users."
        "\n\n> 💡 *Ask me what actions to take against high-risk users, or how to detect fraud.*"
    )


def try_direct_answer(question: str, intent: str, rel: dict, peak: dict, risk: dict):
    """Return instant data answer if query is factual. Returns None if LLM is needed."""
    if needs_llm(question):
        return None
    if intent == 'best_app':
        return direct_best_app(rel)
    if intent == 'peak_time':
        return direct_peak_time(peak)
    if intent == 'failures':
        return direct_failures(rel, peak)
    if intent == 'high_risk':
        return direct_risk(risk)
    return None  # Unclear intent → LLM


# ─────────────────────────────────────────────────────────────────────────────
# 4b. CONTEXT BUILDER — delegates to genai_insights.build_rich_prompt()
#     Injects ALL four data sources (reliability, peak, failure reasons, risk)
#     into every LLM call. No generic AI answers possible.
# ─────────────────────────────────────────────────────────────────────────────

def make_llm_prompt(
    question: str, intent: str,
    rel: dict, peak: dict, risk: dict
) -> str:
    """
    Single entry point for all LLM context building.
    Delegates to genai_insights.build_rich_prompt() which injects:
      - App reliability scores & rankings
      - Peak hour statistics
      - Failure reason analysis (infrastructure vs bank-side)
      - User risk distribution

    Format sent to Ollama:
      'Based on this data: [full stats block], answer: [user query]'
    """
    return genai_insights.build_rich_prompt(
        user_query=question,
        intent=intent,
        rel=rel,
        peak=peak,
        risk=risk,
    )



# ─────────────────────────────────────────────────────────────────────────────
# 5. OLLAMA QUERY
# ─────────────────────────────────────────────────────────────────────────────

import os

def query_gemini(prompt: str) -> str:
    """Send prompt to Google Gemini API. Returns response string."""
    try:
        import google.generativeai as genai
        import os
        
        # Configure the Gemini API via environment variable
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set")
            
        genai.configure(api_key=api_key)
        
        # Use gemini-2.0-flash for fast, reliable responses
        model = genai.GenerativeModel('gemini-2.0-flash')
        response = model.generate_content(prompt)
        return response.text.strip()
    except ImportError:
        return "❌ Google Generative AI Python package not found. Please stop the app, run `pip install google-generativeai`, and restart."
    except Exception as e:
        return f"❌ Gemini API error: {str(e)}"


def compute_confidence(question: str, intent: str, used_llm: bool) -> tuple[int, str]:
    """
    Estimate response confidence based on how the answer was produced.
    Returns (score 0-100, label).
    """
    if not used_llm and intent != 'unclear':
        return 97, 'Very High'  # Direct from computed data
    q = question.lower()
    kw_hits = sum(1 for kws in INTENT_KEYWORDS.values() for kw in kws if kw in q)
    if intent != 'unclear' and kw_hits >= 2:
        return 88, 'High'  # Clear intent + LLM with full context
    if intent != 'unclear':
        return 78, 'Medium-High'  # Known intent but weaker signal
    if any(t in q for t in LLM_TRIGGERS):
        return 65, 'Medium'  # Explanation query, unclear domain
    return 50, 'Low'  # Ambiguous question


INTENT_FOLLOWUPS = {
    'best_app':  ["Why is this app more reliable?", "How can the worst app improve?", "Compare failure reasons"],
    'failures':  ["How to reduce failures?", "Which hour has most failures?", "Explain bank declines"],
    'peak_time': ["Why do failures spike at peak?", "Best time to transact?", "How to handle surge traffic?"],
    'high_risk': ["What actions for high-risk users?", "How to detect fraud?", "Reduce failure rate for risky users"],
    'unclear':   ["Which app is most reliable?", "When do failures peak?", "Show high risk users"],
}


def get_ai_response(question: str, rel: dict, peak: dict, risk: dict):
    """
    Two-tier response:
      1. Try direct computed answer (instant, no LLM)
      2. Fall back to Ollama for explanations / recommendations
    Returns (response, intent, used_llm, confidence_score, confidence_label).
    """
    intent = detect_intent(question)

    # Tier 1: instant answer from data
    direct = try_direct_answer(question, intent, rel, peak, risk)
    if direct is not None:
        score, label = compute_confidence(question, intent, False)
        return direct, intent, False, score, label

    # Tier 2: Ollama with full context injection
    context = make_llm_prompt(question, intent, rel, peak, risk)
    result = query_gemini(context)
    score, label = compute_confidence(question, intent, True)
    return result, intent, True, score, label


# ─────────────────────────────────────────────────────────────────────────────
# 6. STREAMLIT UI — Modern Fintech Dashboard
# ─────────────────────────────────────────────────────────────────────────────

INTENT_BADGE = {
    'best_app':  ('🏆', 'Best App'),
    'failures':  ('⚠️', 'Failure Analysis'),
    'peak_time': ('📈', 'Peak Hours'),
    'high_risk': ('🚨', 'Risk Profiling'),
    'unclear':   ('💬', 'General'),
}

QUICK_QUESTIONS = [
    "Which UPI app is best?",
    "Why are transactions failing?",
    "What is peak transaction time?",
    "Which users are high risk?",
]

# Real UPI app logos (reliable PNG sources)
APP_LOGOS = {
    'gpay': 'https://www.gstatic.com/images/branding/product/2x/pay_96dp.png',
    'phonepe': 'https://cdn.worldvectorlogo.com/logos/phonepe-1.svg',
    'paytm': 'https://img.icons8.com/color/96/paytm.png',
}
APP_COLORS = {
    'gpay':    '#4285F4',
    'phonepe': '#5F259F',
    'paytm':   '#00B9F5',
}

st.set_page_config(page_title="PayPulse AI", layout="wide")

# ── Custom CSS — Clean White + Blue Fintech Style ──────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');

/* 1. Global Typography & Background */
html, body, [class*="st-"], .st-emotion-cache-1104gpd, .st-emotion-cache-16txtl3 { 
    font-family: 'Plus Jakarta Sans', sans-serif !important; 
    color: #0f172a !important; /* Force dark text globally */
}

/* Force headers and markdown to be dark */
h1, h2, h3, h4, h5, h6, p, .stMarkdown, .stText, label {
    color: #1e293b !important;
}

/* Fix text colors inside inputs and dropdowns */
div[data-baseweb="select"] *, div[data-baseweb="input"] * {
    color: #0f172a !important;
}

/* Hide Streamlit default branding */
#MainMenu {visibility: hidden !important;}
footer {visibility: hidden !important;}
header[data-testid="stHeader"] {background: transparent !important;}

/* Soft Mesh Gradient Background for Glassmorphism */
[data-testid="stAppViewContainer"], .stApp {
    background: radial-gradient(at 0% 0%, rgba(224, 231, 255, 0.8) 0px, transparent 50%),
                radial-gradient(at 100% 0%, rgba(207, 250, 254, 0.7) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(233, 213, 255, 0.6) 0px, transparent 50%) !important;
    background-color: #f8fafc !important;
    background-attachment: fixed !important;
}

/* 3. Native Metric Override */
div[data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.55) !important;
    backdrop-filter: blur(16px) !important;
    -webkit-backdrop-filter: blur(16px) !important;
    border: 1px solid rgba(255, 255, 255, 0.9) !important;
    box-shadow: 0 8px 32px rgba(31, 38, 135, 0.05) !important;
    border-radius: 16px !important;
    padding: 1.5rem !important;
    text-align: center !important;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
    margin-bottom: 0.5rem !important;
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-4px) !important;
    box-shadow: 0 14px 40px rgba(31, 38, 135, 0.08) !important;
    border: 1px solid rgba(255, 255, 255, 1) !important;
}
div[data-testid="stMetricLabel"] > div {
    justify-content: center !important;
    color: #64748b !important;
    font-size: 0.85rem !important;
    font-weight: 700 !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
}
div[data-testid="stMetricValue"] > div {
    color: #0f172a !important;
    font-weight: 800 !important;
    font-size: 2.2rem !important;
    letter-spacing: -1px !important;
    justify-content: center !important;
}

/* 4. App Cards & Custom HTML Cards */
.app-card {
    background: rgba(255, 255, 255, 0.55) !important;
    backdrop-filter: blur(16px) !important;
    border: 1px solid rgba(255, 255, 255, 0.9) !important;
    border-radius: 16px !important; padding: 1.5rem !important; text-align: center !important;
    box-shadow: 0 4px 20px rgba(0,0,0,0.03) !important;
    transition: all 0.3s ease !important;
}
.app-card:hover { transform: translateY(-3px) !important; box-shadow: 0 12px 30px rgba(0,0,0,0.06) !important; }
.app-card img { height: 42px !important; margin-bottom: 1rem !important; object-fit: contain !important; filter: drop-shadow(0 4px 6px rgba(0,0,0,0.05)) !important; }
.app-card .app-name { color: #1e293b !important; font-size: 1rem !important; font-weight: 700 !important; margin-bottom: 0.25rem !important; }
.app-card .app-stat { font-size: 1.6rem !important; font-weight: 800 !important; margin: 0.25rem 0 !important; color: #0f172a !important; }
.app-card .app-detail { color: #64748b !important; font-size: 0.8rem !important; font-weight: 500 !important; }
.app-rank { display: inline-block !important; padding: 4px 10px !important; border-radius: 8px !important; font-size: 0.7rem !important; font-weight: 700 !important; margin-bottom: 0.75rem !important; text-transform: uppercase !important; letter-spacing: 0.5px !important;}
.rank-1 { background: rgba(22, 163, 74, 0.15) !important; color: #16a34a !important; }
.rank-2 { background: rgba(202, 138, 4, 0.15) !important; color: #ca8a04 !important; }
.rank-3 { background: rgba(220, 38, 38, 0.15) !important; color: #dc2626 !important; }

.insight-card {
    background: rgba(255, 255, 255, 0.55) !important;
    backdrop-filter: blur(16px) !important;
    border: 1px solid rgba(255, 255, 255, 0.9) !important;
    border-radius: 16px !important; padding: 1.5rem !important;
    margin-bottom: 1rem !important;
    box-shadow: 0 4px 20px rgba(0,0,0,0.03) !important;
    transition: all 0.3s ease !important;
}
.insight-card:hover { box-shadow: 0 8px 25px rgba(0,0,0,0.05) !important; border-color: #ffffff !important; }
.insight-card h4 { color: #0f172a !important; margin: 0 0 0.5rem 0 !important; font-size: 1.05rem !important; font-weight: 700 !important; }
.insight-card p  { color: #475569 !important; margin: 0 !important; font-size: 0.9rem !important; line-height: 1.6 !important; }

.metric-card {
    background: rgba(255, 255, 255, 0.55) !important;
    backdrop-filter: blur(16px) !important;
    border: 1px solid rgba(255, 255, 255, 0.9) !important;
    border-radius: 16px !important; padding: 1.5rem !important; text-align: center !important;
    box-shadow: 0 4px 20px rgba(0,0,0,0.03) !important;
}
.metric-card .label { color: #64748b !important; font-size: 0.7rem !important; font-weight: 700 !important; text-transform: uppercase !important; letter-spacing: 1px !important; }
.metric-card .value { color: #0f172a !important; font-size: 1.8rem !important; font-weight: 800 !important; margin: 0.4rem 0 !important; }
.metric-card .delta { font-size: 0.8rem !important; font-weight: 600 !important; }
.delta-green { color: #16a34a !important; }
.delta-amber { color: #ca8a04 !important; }
.delta-red   { color: #dc2626 !important; }

/* 5. Segmented Tabs Styling */
div[data-testid="stTabs"] {
    background: transparent !important;
}
div[data-baseweb="tab-list"] {
    gap: 0.5rem !important; padding: 0.4rem !important;
    background: rgba(255, 255, 255, 0.4) !important;
    backdrop-filter: blur(16px) !important;
    border-radius: 14px !important;
    border: 1px solid rgba(255, 255, 255, 0.7) !important;
    box-shadow: inset 0 2px 4px rgba(0,0,0,0.02) !important;
}
div[data-baseweb="tab"] {
    border-radius: 10px !important; padding: 0.7rem 1.5rem !important;
    font-weight: 600 !important; font-size: 0.9rem !important;
    color: #64748b !important;
    border: none !important;
    background: transparent !important;
    transition: all 0.2s ease !important;
}
div[data-baseweb="tab"]:hover {
    color: #0f172a !important;
    background: rgba(255, 255, 255, 0.6) !important;
}
div[aria-selected="true"] {
    background: #ffffff !important;
    color: #2563eb !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05) !important;
}
div[data-baseweb="tab-highlight"] { display: none !important; }

/* 6. Sidebar Pro Styling */
section[data-testid="stSidebar"] {
    background: rgba(255, 255, 255, 0.3) !important;
    backdrop-filter: blur(24px) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.6) !important;
}

/* 7. Button Enhancements */
.stButton > button {
    background: rgba(255, 255, 255, 0.7) !important;
    border: 1px solid rgba(255, 255, 255, 0.9) !important;
    border-radius: 12px !important;
    font-size: 0.85rem !important; font-weight: 600 !important; color: #334155 !important;
    box-shadow: 0 2px 6px rgba(0,0,0,0.04) !important;
    transition: all 0.2s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
}
.stButton > button:hover {
    background: #ffffff !important;
    border-color: #3b82f6 !important;
    color: #2563eb !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 15px rgba(37, 99, 235, 0.1) !important;
}

.block-container { padding-top: 2rem !important; }
</style>
""", unsafe_allow_html=True)

# ── Load Data (cached) ────────────────────────────────────────────────────────
df_rel  = load_reliability_data()
df_peak = load_peak_data()
df_risk = load_risk_data()

rel_summary  = compute_reliability_summary(df_rel)
peak_summary = compute_peak_summary(df_peak)
risk_summary = compute_risk_summary(df_risk)

# ── Sidebar ──────────────────────────────────────────────────────────────────
st.sidebar.title("⚙️ Controls")
st.sidebar.selectbox("Select App", ["All", "GPay", "PhonePe", "Paytm"])

# ── Header ────────────────────────────────────────────────────────────────────
st.title("💳 PayPulse AI")
st.caption("Smart Financial Behavior & Reliability Analyzer")
st.divider()

# ── Top KPI Metrics ──────────────────────────────────────────────────────────
overall_success = round(
    sum(s['success'] for s in rel_summary['stats'].values()) /
    sum(s['total']   for s in rel_summary['stats'].values()) * 100, 1
)
total_tx = sum(s['total'] for s in rel_summary['stats'].values())
best = rel_summary['best_app']
worst = rel_summary['worst_app']
gap = round(
    rel_summary['stats'][best]['success_rate'] -
    rel_summary['stats'][worst]['success_rate'], 2
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Users", f"{risk_summary['total_users']:,}")
col2.metric("Success Rate", f"{overall_success}%")
col3.metric("Peak Hour", f"{peak_summary['peak_hour']:02d}:00")
col4.metric("Best App", best.upper())

st.divider()

# ── Pre-compute shared chart data ────────────────────────────────────────────
hourly_df = pd.DataFrame([
    {"Hour": f"{h:02d}:00", "Transactions": data['total'],
     "Failure Rate (%)": data['failure_rate']}
    for h, data in sorted(peak_summary['hourly'].items())
])

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Dashboard", "📈 Analytics", "⚠️ Risk", "🤖 AI Assistant"]
)

# ━━━━━━━━━━━━━━━━━━━ TAB 1: DASHBOARD ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab1:

    # ── Transaction Trends ────────────────────────────────────────────────────
    st.subheader("📈 Transaction Trends")
    _daily = df_rel.copy()
    _daily['date'] = _daily['timestamp'].dt.date
    daily_trend = _daily.groupby('date').agg(
        Transactions=('status', 'count'),
        Failures=('status', lambda x: (x == 'FAILURE').sum()),
    ).reset_index()
    daily_trend['date'] = pd.to_datetime(daily_trend['date'])
    daily_trend = daily_trend.set_index('date')

    t1, t2 = st.columns(2)
    with t1:
        st.markdown("##### Daily Volume")
        st.area_chart(daily_trend[['Transactions']], color="#3b82f6")
    with t2:
        st.markdown("##### Daily Failures")
        st.area_chart(daily_trend[['Failures']], color="#f87171")

    st.divider()

    # ── App Comparison ────────────────────────────────────────────────────────
    st.subheader("🏆 App Comparison")
    ranked_apps = sorted(rel_summary['stats'].items(), key=lambda x: -x[1]['success_rate'])
    ac1, ac2, ac3 = st.columns(3)
    for idx, (col, (app, data)) in enumerate(zip([ac1, ac2, ac3], ranked_apps)):
        rank_class = f"rank-{idx+1}"
        rank_label = ['#1 Best', '#2', '#3'][idx]
        logo_url = APP_LOGOS.get(app, '')
        color = APP_COLORS.get(app, '#64748b')
        top_fail = rel_summary['top_failure'].get(app, '—').replace('_', ' ').title()
        with col:
            st.markdown(f"""<div class="app-card">
                <span class="app-rank {rank_class}">{rank_label}</span><br>
                <img src="{logo_url}" alt="{app}">
                <div class="app-name">{app.upper()}</div>
                <div class="app-stat" style="color:{color}">{data['success_rate']}%</div>
                <div class="app-detail">Success Rate</div>
                <div class="app-detail" style="margin-top:0.5rem; color:#94a3b8">
                    {data['total']:,} txns · Fails: <span style="color:#f87171">{data['failure_rate']}%</span>
                </div>
                <div class="app-detail">Primary: {top_fail}</div>
            </div>""", unsafe_allow_html=True)

    st.divider()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### 📊 Volume by App")
        app_chart_df = pd.DataFrame([
            {"App": app.upper(), "Transactions": data['total']}
            for app, data in rel_summary['stats'].items()
        ])
        st.bar_chart(app_chart_df, x="App", y="Transactions", color="#3b82f6")
    with c2:
        st.markdown("##### 📋 Reliability Data")
        full_rel_df = pd.DataFrame([
            {"App": app.upper(),
             "Total": data['total'],
             "Success Rate (%)": data['success_rate'],
             "Failure Rate (%)": data['failure_rate'],
             "Top Failure": rel_summary['top_failure'].get(app, '—').replace('_', ' ').title()}
            for app, data in rel_summary['stats'].items()
        ]).sort_values("Success Rate (%)", ascending=False)
        st.dataframe(full_rel_df, use_container_width=True, hide_index=True)

# ━━━━━━━━━━━━━━━━━━━ TAB 2: ANALYTICS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab2:

    # ── Peak Hour Analysis ────────────────────────────────────────────────────
    st.subheader("📈 Peak Hour Analysis")
    a1, a2 = st.columns(2)
    with a1:
        st.markdown("##### Hourly Transaction Volume")
        st.line_chart(hourly_df, x="Hour", y="Transactions", color="#4ade80")
    with a2:
        st.markdown("##### Hourly Failure Rate")
        st.area_chart(hourly_df, x="Hour", y="Failure Rate (%)", color="#f87171")

    st.markdown(f"""<div class="insight-card">
        <h4>⏰ Peak Hour Summary</h4>
        <p>Busiest hour: <strong>{peak_summary['peak_hour']:02d}:00</strong> ({peak_summary['peak_tx']:,} transactions).
        Traffic surges <strong>{peak_summary['ratio']}x</strong> versus off-peak.
        Worst failure rate at <strong>{peak_summary['worst_failure_hour']:02d}:00</strong>
        ({peak_summary['worst_failure_rate']:.1f}%) versus {peak_summary['avg_failure_rate']}% average.</p>
    </div>""", unsafe_allow_html=True)

    st.divider()

    # ── Failure Reason Breakdown ──────────────────────────────────────────────
    st.subheader("⚠️ Failure Reason Breakdown")
    failure_only = df_rel[df_rel['status'] == 'FAILURE'].copy()
    fr_counts = failure_only.groupby(['app', 'failure_reason']).size().reset_index(name='Count')
    fr_counts['App'] = fr_counts['app'].str.upper()
    fr_counts['Reason'] = fr_counts['failure_reason'].str.replace('_', ' ').str.title()

    f1, f2 = st.columns(2)
    with f1:
        st.markdown("##### By App & Reason")
        fr_pivot = fr_counts.pivot_table(index='App', columns='Reason', values='Count', fill_value=0)
        st.bar_chart(fr_pivot)
    with f2:
        st.markdown("##### Overall Reason Distribution")
        reason_totals = fr_counts.groupby('Reason')['Count'].sum().reset_index()
        reason_totals = reason_totals.set_index('Reason')
        st.bar_chart(reason_totals, color="#fbbf24")

    st.markdown("##### 📋 Failure Details")
    fr_display = fr_counts.pivot_table(
        index='App', columns='Reason', values='Count', fill_value=0
    ).reset_index()
    st.dataframe(fr_display, use_container_width=True, hide_index=True)

    st.markdown("##### ⏰ Hourly Breakdown")
    st.dataframe(hourly_df, use_container_width=True, hide_index=True)

# ━━━━━━━━━━━━━━━━━━━ TAB 3: RISK ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab3:

    # ── Risk Tier Cards ───────────────────────────────────────────────────────
    st.subheader("🚨 User Risk Segmentation")
    risk_d = risk_summary['distribution']
    total_u = risk_summary['total_users']

    r1, r2, r3 = st.columns(3)
    with r1:
        low_count = risk_d.get('low', 0)
        low_pct = round(low_count / total_u * 100, 1)
        st.markdown(f"""<div class="metric-card">
            <div class="label">🟢 Low Risk</div>
            <div class="value">{low_count:,}</div>
            <div class="delta delta-green">{low_pct}% of users</div>
        </div>""", unsafe_allow_html=True)
    with r2:
        med_count = risk_d.get('medium', 0)
        med_pct = round(med_count / total_u * 100, 1)
        st.markdown(f"""<div class="metric-card">
            <div class="label">🟡 Medium Risk</div>
            <div class="value">{med_count:,}</div>
            <div class="delta delta-amber">{med_pct}% of users</div>
        </div>""", unsafe_allow_html=True)
    with r3:
        st.markdown(f"""<div class="metric-card">
            <div class="label">🔴 High Risk</div>
            <div class="value">{risk_summary['high_risk_users']:,}</div>
            <div class="delta delta-red">{risk_summary['high_risk_pct']}% of users</div>
        </div>""", unsafe_allow_html=True)

    st.divider()

    # ── Risk Insights ─────────────────────────────────────────────────────────
    ri1, ri2 = st.columns(2)
    with ri1:
        st.markdown(f"""<div class="insight-card">
            <h4>📊 Risk Distribution</h4>
            <p>Out of <strong>{total_u:,}</strong> users, <strong>{risk_summary['high_risk_users']:,}</strong>
            are classified as high-risk ({risk_summary['high_risk_pct']}%).
            These users generated <strong>{risk_summary['high_risk_failures']:,} failed transactions</strong> —
            a disproportionate impact relative to their population share.</p>
        </div>""", unsafe_allow_html=True)
    with ri2:
        st.markdown(f"""<div class="insight-card">
            <h4>⚡ Recommended Actions</h4>
            <p>• Implement transaction limits for flagged accounts<br>
            • Enable step-up authentication for high-value payments<br>
            • Monitor medium-risk users for escalation patterns<br>
            • <strong>Quick win:</strong> Velocity checks on users with &gt;40% failure rate</p>
        </div>""", unsafe_allow_html=True)

    st.divider()

    # ── Risk by App Table ─────────────────────────────────────────────────────
    st.markdown("##### 📋 Risk Profile by App")
    risk_by_app = df_risk.groupby(['risk_profile', 'app']).agg(
        Transactions=('status', 'count'),
        Failures=('status', lambda x: (x == 'FAILURE').sum()),
    ).reset_index()
    risk_by_app['Failure Rate (%)'] = (risk_by_app['Failures'] / risk_by_app['Transactions'] * 100).round(2)
    risk_by_app['Risk Profile'] = risk_by_app['risk_profile'].str.title()
    risk_by_app['App'] = risk_by_app['app'].str.upper()
    st.dataframe(
        risk_by_app[['Risk Profile', 'App', 'Transactions', 'Failures', 'Failure Rate (%)']],
        use_container_width=True, hide_index=True
    )

# ━━━━━━━━━━━━━━━━━━━ TAB 4: AI CHAT ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
with tab4:
    st.subheader("🤖 PayPulse AI Assistant")
    st.caption("I analyze UPI transactions and help you understand failures, risks, and best apps")

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "👋 **Welcome to PayPulse AI!**\n\nI can help you understand App Reliability, Peak Hour Intelligence, Failure Root-Cause Analysis, and User Risk Profiling.\n\nAsk me anything about your transaction data!"}
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    user_input = st.chat_input("Ask about PayPulse insights...")

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Analyzing..."):
                response, intent, used_llm, conf_score, conf_label = get_ai_response(
                    user_input, rel_summary, peak_summary, risk_summary
                )
                st.write(response)

        st.session_state.messages.append({"role": "assistant", "content": response})
