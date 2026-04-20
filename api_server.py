from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import pandas as pd
import os
import json
import importlib

# Import the original analytical scripts
import failure_analysis
import peak_analysis
import reliability
import risk_profiling

app = FastAPI()

# Mount the static directory to serve the generated .png files directly from c:\UPI
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=BASE_DIR), name="static")

# Allow the React frontend to make requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to 'http://localhost:5173'
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')

@app.get("/api/metrics")
def get_metrics(days: int = 30):
    """Returns high-level summary metrics for the Dashboard view.
    Dynamically adjusts counts based on time-of-day for 'Today' mode and
    computes real trend comparisons against the equivalent prior period."""
    from datetime import datetime as dt
    
    rel_csv = os.path.join(CACHE_DIR, 'reliability.csv')
    now = dt.now()
    current_hour = now.hour
    
    # Determine time-of-day greeting
    if current_hour < 12:
        time_of_day = "morning"
    elif current_hour < 17:
        time_of_day = "afternoon"
    else:
        time_of_day = "evening"
    
    if os.path.exists(rel_csv):
        df_full = pd.read_csv(rel_csv, parse_dates=['timestamp'])
        
        # --- Current period ---
        max_date = df_full['timestamp'].max().date()
        min_date = max_date - pd.Timedelta(days=days-1)
        df = df_full[df_full['timestamp'].dt.date >= min_date].copy()
        
        # For "Today" (days=1), only count transactions up to the current hour
        # to simulate live daily active users growing through the day
        if days == 1:
            df = df[df['timestamp'].dt.hour <= current_hour]
        
        total = len(df)
        successes = len(df[df['status'] == 'SUCCESS'])
        failures_count = len(df[df['status'] == 'FAILURE'])
        success_rate = (successes / total) * 100 if total > 0 else 0
        
        # --- Previous period (for trend comparison) ---
        prev_min_date = min_date - pd.Timedelta(days=days)
        prev_max_date = min_date - pd.Timedelta(days=1)
        df_prev = df_full[(df_full['timestamp'].dt.date >= prev_min_date) & (df_full['timestamp'].dt.date <= prev_max_date)]
        if days == 1:
            df_prev = df_prev[df_prev['timestamp'].dt.hour <= current_hour]
        
        prev_total = len(df_prev)
        prev_successes = len(df_prev[df_prev['status'] == 'SUCCESS'])
        prev_success_rate = (prev_successes / prev_total) * 100 if prev_total > 0 else 0
        prev_failures = len(df_prev[df_prev['status'] == 'FAILURE'])
        
        # Calculate trend percentages
        user_trend = ((total - prev_total) / prev_total * 100) if prev_total > 0 else 0
        success_trend = success_rate - prev_success_rate
        failure_trend = failures_count - prev_failures
        
        user_trend_str = f"{'+' if user_trend >= 0 else ''}{user_trend:.1f}%"
        success_trend_str = f"{'+' if success_trend >= 0 else ''}{success_trend:.1f}%"
        failure_trend_str = f"{'+' if failure_trend >= 0 else ''}{failure_trend} fails" if failure_trend >= 0 else f"{failure_trend} fails"
        
        # Calculate Peak Failure Hour
        peak_csv = os.path.join(CACHE_DIR, 'peak_hour.csv')
        peak_hour = "20:00"
        if os.path.exists(peak_csv):
            pdf = pd.read_csv(peak_csv, parse_dates=['timestamp'])
            pdf = pdf[pdf['timestamp'].dt.date >= min_date]
            if days == 1:
                pdf = pdf[pdf['timestamp'].dt.hour <= current_hour]
            peak_failures = pdf[pdf['status'] == 'FAILURE'].copy()
            if not peak_failures.empty:
                peak_failures['hour'] = peak_failures['timestamp'].dt.hour
                peak_h = peak_failures['hour'].value_counts().idxmax()
                peak_hour = f"{peak_h:02d}:00"

        # Dynamically calculate Best App from filtered data
        best_app = "GPay"
        if not df.empty:
            app_stats = df.groupby('app').apply(lambda x: len(x[x['status'] == 'SUCCESS']) / len(x)).sort_values(ascending=False)
            best_app = app_stats.index[0].capitalize()
            if best_app == 'Phonepe': best_app = 'PhonePe'
        
        # Daily active users present right now (transactions in the current hour)
        daily_active_now = len(df[df['timestamp'].dt.hour == current_hour]) if days == 1 else total
        
        # Estimate projected total for today if days==1
        if days == 1 and current_hour > 0:
            projected_total = int(total * (24 / (current_hour + 1)))
        else:
            projected_total = total

        return {
            "totalUsers": f"{total:,}",
            "successRate": f"{success_rate:.1f}%",
            "peakFailureHour": peak_hour,
            "mostReliableApp": best_app,
            "timeOfDay": time_of_day,
            "currentHour": current_hour,
            "dailyActiveNow": daily_active_now,
            "projectedTotal": f"{projected_total:,}",
            "trends": {
                "users": user_trend_str,
                "success": success_trend_str,
                "failure": failure_trend_str,
                "reliability": f"{success_rate:.1f}%"
            }
        }
    
    return {}

@app.get("/api/charts")
def get_charts(days: int = 30):
    """Aggregates DataFrames and returns JSON structures expected by Recharts."""
    rel_csv = os.path.join(CACHE_DIR, 'reliability.csv')
    df = pd.read_csv(rel_csv, parse_dates=['timestamp'])
    
    # Filter by days
    max_date = df['timestamp'].max().date()
    min_date = max_date - pd.Timedelta(days=days-1)
    df = df[df['timestamp'].dt.date >= min_date]
    
    # 1. App Distribution & Success Rates
    app_counts = df['app'].value_counts()
    app_data = []
    for app_name, count in app_counts.items():
        success_count = len(df[(df['app'] == app_name) & (df['status'] == 'SUCCESS')])
        name_str = app_name.capitalize()
        if name_str == 'Phonepe': name_str = 'PhonePe'
        app_data.append({
            "name": name_str,
            "value": int(count),
            "rate": round((success_count / count) * 100, 1) if count > 0 else 0
        })

    # 2. Failure Reason Breakdown
    fail_counts = df[df['status'] == 'FAILURE']['failure_reason'].value_counts()
    failure_data = []
    for reason, count in fail_counts.items():
        name_map = {
            'server_timeout': 'Server Timeout',
            'bank_decline': 'Bank Decline',
            'network_issue': 'Network Issue'
        }
        failure_data.append({
            "name": name_map.get(reason, str(reason).replace('_', ' ').title()),
            "value": int(count)
        })

    # 3. Transaction Trends Over Time
    df['hour'] = df['timestamp'].dt.hour
    hourly = df.groupby('hour').agg(
        volume=('transaction_id', 'count'),
        failures=('status', lambda x: (x == 'FAILURE').sum())
    ).reset_index()
    
    # Take a representative sample (e.g., specific key hours) to match the visual feel
    target_hours = [8, 12, 16, 20, 23]
    sampled_hourly = hourly[hourly['hour'].isin(target_hours)]
    
    trend_data = []
    for _, row in sampled_hourly.iterrows():
        trend_data.append({
            "time": f"{int(row['hour']):02d}:00",
            "volume": int(row['volume']),
            "failures": int(row['failures'])
        })

    # 4. High Risk Users Data
    risk_csv = os.path.join(CACHE_DIR, 'risk.csv')
    risk_data = []
    if os.path.exists(risk_csv):
        rdf = pd.read_csv(risk_csv)
        high_risk = rdf[rdf['segment'] == 'high_risk'].head(5)
        for _, row in high_risk.iterrows():
            app_str = row['primary_app'].capitalize()
            if app_str == 'Phonepe': app_str = 'PhonePe'
            risk_data.append({
                "id": f"USR-{row['user_id']}",
                "app": app_str,
                "failRate": f"{row['failure_rate']*100:.1f}%",
                "status": "Flagged",
                "lastTx": "Recently"
            })
            
    if not risk_data:
        risk_data = [
            { "id": 'USR-891', "app": 'GPay', "failRate": '42%', "status": 'Flagged', "lastTx": '2 mins ago' }
        ]

    return {
        "trendData": trend_data,
        "appData": app_data,
        "failureData": failure_data,
        "riskData": risk_data
    }

@app.get("/api/app-intelligence")
def get_app_intelligence():
    """Returns technical specifications and drawbacks for merchant apps."""
    return [
        {
            "id": "gpay",
            "name": "Google Pay",
            "logoUrl": "https://upload.wikimedia.org/wikipedia/commons/f/f2/Google_Pay_Logo.svg",
            "brandColor": "#ea4335",
            "specs": ["Multi-bank routing", "High concurrency handling", "Tokenized cards"],
            "drawbacks": [
                "Heavy dependency on UPI NPCI core switches causing bottlenecks during massive sales.",
                "Bank node failures immediately reflect as timeouts to the end-user.",
                "High latency on cross-border nodes."
            ]
        },
        {
            "id": "phonepe",
            "name": "PhonePe",
            "logoUrl": "https://upload.wikimedia.org/wikipedia/commons/7/71/PhonePe_Logo.svg",
            "brandColor": "#5f259f",
            "specs": ["Direct bank integrations", "In-house switch layer", "Offline cache"],
            "drawbacks": [
                "Aggressive caching can lead to desynced balance states.",
                "High resource usage on client-side mobile applications.",
                "Intermittent failure rates on Tier-3 banking partners."
            ]
        },
        {
            "id": "paytm",
            "name": "Paytm",
            "logoUrl": "https://upload.wikimedia.org/wikipedia/commons/2/24/Paytm_Logo_%28standalone%29.svg",
            "brandColor": "#002970",
            "specs": ["Integrated wallet fallback", "Microservices architecture", "Merchant-first APIs"],
            "drawbacks": [
                "Wallet-to-UPI fallback logic often causes duplicate transaction flags.",
                "Regulatory compliance overhead adds latency to onboarding.",
                "Complex monolithic legacy components slow down routing."
            ]
        }
    ]

class ChatRequest(BaseModel):
    message: str

# ── Intent detection & direct answers (no LLM needed) ───────────────────
INTENT_KEYWORDS = {
    'best_app':  ['best app', 'which app', 'recommend', 'reliable', 'most reliable', 'top app', 'better app'],
    'failures':  ['fail', 'failing', 'failure', 'error', 'decline', 'timeout', 'network issue', 'problem'],
    'peak_time': ['peak', 'busy', 'peak hour', 'high traffic', 'rush hour', 'what time', 'busiest', 'volume'],
    'high_risk': ['high risk', 'risk', 'risky', 'fraud', 'flagged', 'suspicious'],
}
LLM_TRIGGERS = ['why', 'explain', 'how', 'recommend', 'suggest', 'should', 'strategy', 'improve', 'reason', 'summarize', 'compare', 'elaborate']

def _detect_intent(q: str) -> str:
    q = q.lower()
    scores = {intent: sum(1 for kw in kws if kw in q) for intent, kws in INTENT_KEYWORDS.items()}
    best, score = max(scores.items(), key=lambda x: x[1])
    return best if score > 0 else 'unclear'

def _needs_llm(q: str) -> bool:
    return any(t in q.lower() for t in LLM_TRIGGERS)

def _direct_answer(intent: str, rel: dict, peak: dict, risk: dict):
    """Return instant data answer for factual queries — no LLM needed."""
    if intent == 'best_app' and rel:
        s = rel['stats']
        ranked = sorted(s.items(), key=lambda x: -x[1]['success_rate'])
        lines = []
        icons = ['🥇', '🥈', '🥉']
        for i, (app_name, data) in enumerate(ranked):
            top_fail = rel['top_failure'].get(app_name, 'N/A').replace('_', ' ')
            lines.append(f"{icons[i]} **{app_name.upper()}** — {data['success_rate']}% success rate ({data['failure_rate']}% failures, primary cause: *{top_fail}*)")
        best = rel['best_app'].upper()
        worst = rel['worst_app'].upper()
        gap = round(s[rel['best_app']]['success_rate'] - s[rel['worst_app']]['success_rate'], 2)
        return "### 🏆 App Reliability Ranking\n\n" + "\n".join(lines) + f"\n\n**Recommendation:** Use **{best}** for all transactions. It outperforms {worst} by **{gap} percentage points**.\n\n> 💡 *Ask me **why** this app is more reliable for a deeper AI-powered explanation.*"

    if intent == 'peak_time' and peak:
        top5 = ", ".join(f"{h:02d}:00" for h in sorted(peak.get('top5_hours', [])))
        return (
            "### 📈 Peak Transaction Hours\n\n"
            "| Metric | Value |\n|---|---|\n"
            f"| 🔴 Busiest hour | **{peak.get('peak_hour', 0):02d}:00** ({peak.get('peak_tx', 0):,} transactions) |\n"
            f"| 📊 Top 5 peak hours | {top5} |\n"
            f"| ⚡ Peak vs off-peak | **{peak.get('ratio', 0)}x** more traffic |\n"
            f"| ⚠️ Avg failure rate | {peak.get('avg_failure_rate', 0)}% |\n"
            f"| 🔺 Worst failure hour | {peak.get('worst_failure_hour', 0):02d}:00 ({peak.get('worst_failure_rate', 0):.1f}% failure rate) |\n\n"
            f"**Avoid** transacting at **{peak.get('worst_failure_hour', 0):02d}:00** — highest failure risk.\n\n> 💡 *Ask me **why** failures spike at peak hours for AI analysis.*"
        )

    if intent == 'failures' and rel and peak:
        s = rel['stats']
        lines = []
        for app_name, data in sorted(s.items(), key=lambda x: -x[1]['failure_rate']):
            top_fail = rel['top_failure'].get(app_name, 'N/A').replace('_', ' ')
            icon = '🔴' if data['failure_rate'] > 4 else ('🟡' if data['failure_rate'] > 2.5 else '🟢')
            lines.append(f"{icon} **{app_name.upper()}**: {data['failure_rate']}% failure rate → primary cause: *{top_fail}*")
        return (
            "### ⚠️ Transaction Failure Breakdown\n\n" + "\n".join(lines)
            + f"\n\nPeak impact: Failure rate jumps to **{peak.get('worst_failure_rate', 0):.1f}%** at {peak.get('worst_failure_hour', 0):02d}:00 (vs {peak.get('avg_failure_rate', 0)}% average)."
            + "\n\n> 💡 *Ask me **why** these failures happen or how to reduce them.*"
        )

    if intent == 'high_risk' and risk:
        d = risk.get('distribution', {})
        total = risk.get('total_users', 1)
        low_pct = round(d.get('low', 0) / total * 100, 1)
        med_pct = round(d.get('medium', 0) / total * 100, 1)
        return (
            "### 🚨 User Risk Profile\n\n"
            "| Risk Tier | Users | Share |\n|---|---|---|\n"
            f"| 🟢 Low Risk | {d.get('low', 0):,} | {low_pct}% |\n"
            f"| 🟡 Medium Risk | {d.get('medium', 0):,} | {med_pct}% |\n"
            f"| 🔴 High Risk | {risk.get('high_risk_users', 0):,} | {risk.get('high_risk_pct', 0)}% |\n\n"
            f"High-risk users generated **{risk.get('high_risk_failures', 0):,} failed transactions** — disproportionate impact despite being only {risk.get('high_risk_pct', 0)}% of users."
            + "\n\n> 💡 *Ask me what actions to take against high-risk users for AI recommendations.*"
        )
    return None


@app.post("/api/chat")
def chat(request: ChatRequest):
    """Three-tier chat: 1) Instant data answers  2) Ollama local  3) Gemini fallback."""
    try:
        import genai_insights

        # Load cached summaries
        rel, peak, risk = None, None, None
        rel_json = os.path.join(CACHE_DIR, 'reliability_summary.json')
        peak_json = os.path.join(CACHE_DIR, 'peak_summary.json')
        risk_json = os.path.join(CACHE_DIR, 'risk_summary.json')
        if os.path.exists(rel_json):
            with open(rel_json) as f: rel = json.load(f)
        if os.path.exists(peak_json):
            with open(peak_json) as f:
                peak = json.load(f)
                peak['hourly'] = {int(k): v for k, v in peak.get('hourly', {}).items()}
        if os.path.exists(risk_json):
            with open(risk_json) as f: risk = json.load(f)

        # ── TIER 1: Instant data answer (no LLM, <1ms) ──
        intent = _detect_intent(request.message)
        if not _needs_llm(request.message):
            direct = _direct_answer(intent, rel, peak, risk)
            if direct:
                return {"reply": direct}

        # ── TIER 2: Ollama local LLM (free, no rate limits) ──
        prompt = genai_insights.build_rich_prompt(
            user_query=request.message, intent=intent, rel=rel, peak=peak, risk=risk
        )
        try:
            ollama_response = genai_insights.query_ollama(prompt, timeout=120)
            if ollama_response and not ollama_response.startswith("Error"):
                return {"reply": ollama_response}
        except Exception:
            pass  # Ollama not available, fall through

        # ── TIER 3: Gemini API fallback ──
        try:
            import google.generativeai as genai
            import os
            
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY environment variable is not set")
                
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-2.0-flash')
            response = model.generate_content(prompt)
            return {"reply": response.text.strip()}
        except Exception as gemini_err:
            if "429" in str(gemini_err):
                return {"reply": "⏳ **Rate limit reached.** Please wait 60 seconds and try again, or install [Ollama](https://ollama.ai) for unlimited local AI."}
            raise gemini_err

    except Exception as e:
        return {"reply": f"I'm sorry, I encountered an error: {str(e)[:200]}"}

@app.get("/api/generate-reports")
def generate_reports(days: int = 30):
    """Triggers the original Matplotlib scripts to dynamically overwrite their PNG files based on the requested date range."""
    try:
        failure_analysis.main(days=days)
        peak_analysis.main(days=days)
        reliability.main(days=days)
        risk_profiling.main(days=days)
        return {"success": True, "message": f"Successfully generated reports for last {days} days"}
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.get("/api/animated-reports")
def get_animated_reports(days: int = 30):
    """Processes datasets and returns specific shapes required for the Deep Dive Animated Recharts."""
    rel_csv = os.path.join(CACHE_DIR, 'reliability.csv')
    df_rel = pd.read_csv(rel_csv, parse_dates=['timestamp']) if os.path.exists(rel_csv) else pd.DataFrame()
    
    if not df_rel.empty:
        max_date = df_rel['timestamp'].max().date()
        min_date = max_date - pd.Timedelta(days=days-1)
        df_rel = df_rel[df_rel['timestamp'].dt.date >= min_date]
    
    # 1. Failure Distribution (Stacked Bar)
    failure_distribution = []
    if not df_rel.empty:
        failures = df_rel[df_rel['status'] == 'FAILURE']
        for app in ['gpay', 'phonepe', 'paytm']:
            app_fails = failures[failures['app'] == app]
            counts = app_fails['failure_reason'].value_counts()
            failure_distribution.append({
                "app": app.capitalize() if app != 'phonepe' else 'PhonePe',
                "serverTimeout": int(counts.get('server_timeout', 0)),
                "bankDecline": int(counts.get('bank_decline', 0)),
                "networkIssue": int(counts.get('network_issue', 0))
            })

    # 2. Peak Load Analysis (Area Chart)
    peak_csv = os.path.join(CACHE_DIR, 'peak_hour.csv')
    peak_load = []
    if os.path.exists(peak_csv):
        df_peak = pd.read_csv(peak_csv, parse_dates=['timestamp'])
        max_p_date = df_peak['timestamp'].max().date()
        min_p_date = max_p_date - pd.Timedelta(days=days-1)
        df_peak = df_peak[df_peak['timestamp'].dt.date >= min_p_date]
        
        hourly_vol = df_peak.groupby('hour').size()
        for hour in range(24):
            peak_load.append({
                "hour": f"{hour:02d}:00",
                "volume": int(hourly_vol.get(hour, 0))
            })

    # 3. Reliability Scores (Bar Chart)
    reliability_scores = []
    if not df_rel.empty:
        for app in ['gpay', 'phonepe', 'paytm']:
            app_data = df_rel[df_rel['app'] == app]
            total = len(app_data)
            success = len(app_data[app_data['status'] == 'SUCCESS'])
            rate = (success / total * 100) if total > 0 else 0
            reliability_scores.append({
                "app": app.capitalize() if app != 'phonepe' else 'PhonePe',
                "score": round(rate, 2)
            })

    # 4. Risk Profiling (Donut Chart)
    risk_csv = os.path.join(CACHE_DIR, 'risk.csv')
    risk_tiers = []
    if os.path.exists(risk_csv):
        df_risk = pd.read_csv(risk_csv)
        counts = df_risk['segment'].value_counts()
        risk_tiers = [
            {"name": "Low Risk", "value": int(counts.get('low_risk', 0)), "color": "#10b981"},
            {"name": "Medium Risk", "value": int(counts.get('medium_risk', 0)), "color": "#f59e0b"},
            {"name": "High Risk", "value": int(counts.get('high_risk', 0)), "color": "#ef4444"}
        ]
        
    return {
        "failureDistribution": failure_distribution,
        "peakLoad": peak_load,
        "reliabilityScores": reliability_scores,
        "riskTiers": risk_tiers
    }

@app.get("/api/traffic-safety")
def get_traffic_safety(days: int = 30):
    """Analyzes hourly traffic patterns and categorizes each hour by safety level.
    Returns per-hour, per-app safety data plus current time for live indicator."""
    from datetime import datetime as dt
    import math

    rel_csv = os.path.join(CACHE_DIR, 'reliability.csv')
    if not os.path.exists(rel_csv):
        return {"error": "No data available"}

    df = pd.read_csv(rel_csv, parse_dates=['timestamp'])

    # Filter by days
    max_date = df['timestamp'].max().date()
    min_date = max_date - pd.Timedelta(days=days - 1)
    df = df[df['timestamp'].dt.date >= min_date]

    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.day_name()

    apps = ['gpay', 'phonepe', 'paytm']
    app_display = {'gpay': 'GPay', 'phonepe': 'PhonePe', 'paytm': 'Paytm'}

    # Thresholds for safety levels
    SAFE_THRESHOLD = 3.0      # < 3% failure = safe
    MODERATE_THRESHOLD = 5.5  # 3-5.5% = moderate, > 5.5% = risky

    def classify(rate):
        if rate < SAFE_THRESHOLD:
            return "safe"
        elif rate < MODERATE_THRESHOLD:
            return "moderate"
        return "risky"

    # 1. Build hourly traffic data with per-app breakdown
    hourly_traffic = []
    for hour in range(24):
        hour_df = df[df['hour'] == hour]
        total = len(hour_df)
        failures = len(hour_df[hour_df['status'] == 'FAILURE'])
        failure_rate = round((failures / total * 100), 2) if total > 0 else 0

        app_breakdown = {}
        for app in apps:
            app_df = hour_df[hour_df['app'] == app]
            app_total = len(app_df)
            app_fails = len(app_df[app_df['status'] == 'FAILURE'])
            app_rate = round((app_fails / app_total * 100), 2) if app_total > 0 else 0
            app_breakdown[app_display[app]] = {
                "volume": int(app_total),
                "failureRate": app_rate,
                "safetyLevel": classify(app_rate)
            }

        hourly_traffic.append({
            "hour": f"{hour:02d}:00",
            "hourNum": hour,
            "totalVolume": int(total),
            "failures": int(failures),
            "failureRate": failure_rate,
            "safetyLevel": classify(failure_rate),
            "appBreakdown": app_breakdown
        })

    # 2. Identify safest and riskiest windows
    safe_hours = [h for h in hourly_traffic if h['safetyLevel'] == 'safe']
    risky_hours = [h for h in hourly_traffic if h['safetyLevel'] == 'risky']
    moderate_hours = [h for h in hourly_traffic if h['safetyLevel'] == 'moderate']

    # Find contiguous safe/risky ranges
    def find_ranges(hours_list):
        if not hours_list:
            return []
        hour_nums = sorted([h['hourNum'] for h in hours_list])
        ranges = []
        start = hour_nums[0]
        prev = hour_nums[0]
        for h in hour_nums[1:]:
            if h == prev + 1:
                prev = h
            else:
                ranges.append(f"{start:02d}:00 - {prev:02d}:59")
                start = h
                prev = h
        ranges.append(f"{start:02d}:00 - {prev:02d}:59")
        return ranges

    safest_windows = find_ranges(safe_hours)
    riskiest_windows = find_ranges(risky_hours)

    # 3. Day-of-week pattern analysis
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_safety = []
    for day in day_order:
        day_df = df[df['day_of_week'] == day]
        total = len(day_df)
        fails = len(day_df[day_df['status'] == 'FAILURE'])
        rate = round((fails / total * 100), 2) if total > 0 else 0
        day_safety.append({
            "day": day[:3],
            "dayFull": day,
            "failureRate": rate,
            "volume": int(total),
            "safetyLevel": classify(rate)
        })

    # 4. Per-app overall safety score (0-100, 100=safest)
    app_safety_scores = []
    for app in apps:
        app_df = df[df['app'] == app]
        total = len(app_df)
        fails = len(app_df[app_df['status'] == 'FAILURE'])
        rate = round((fails / total * 100), 2) if total > 0 else 0
        score = round(100 - (rate * 10), 1)  # Scale: 0% fail = 100, 10% fail = 0
        score = max(0, min(100, score))
        # Find the safest hour for this app
        best_hour = None
        best_rate = 100
        for h_data in hourly_traffic:
            app_info = h_data['appBreakdown'].get(app_display[app], {})
            if app_info.get('failureRate', 100) < best_rate and app_info.get('volume', 0) > 0:
                best_rate = app_info['failureRate']
                best_hour = h_data['hour']

        app_safety_scores.append({
            "app": app_display[app],
            "safetyScore": score,
            "overallFailureRate": rate,
            "bestHour": best_hour or "N/A",
            "bestHourRate": best_rate
        })

    # 5. Current time info
    now = dt.now()

    return {
        "hourlyTraffic": hourly_traffic,
        "daySafety": day_safety,
        "appSafetyScores": app_safety_scores,
        "safestWindows": safest_windows,
        "riskiestWindows": riskiest_windows,
        "summary": {
            "safeHoursCount": len(safe_hours),
            "moderateHoursCount": len(moderate_hours),
            "riskyHoursCount": len(risky_hours),
            "bestTimeToTransact": safest_windows[0] if safest_windows else "N/A",
            "worstTimeToTransact": riskiest_windows[0] if riskiest_windows else "N/A"
        },
        "currentTime": {
            "hour": now.hour,
            "minute": now.minute,
            "formatted": now.strftime("%I:%M %p"),
            "iso": now.isoformat()
        }
    }
