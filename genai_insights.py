"""
GenAI-Powered Insights Engine

Uses Ollama (llama3) to generate human-like insights from:
- Peak hour analysis
- App reliability scores
- Transaction clustering patterns
"""

import subprocess
import json


def check_ollama_installed():
    """Check if Ollama is installed and running."""
    try:
        result = subprocess.run(
            ['ollama', 'list'],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception:
        return False


def ensure_model_available(model_name='llama3'):
    """Ensure the specified model is available, pull if needed."""
    try:
        result = subprocess.run(
            ['ollama', 'list'],
            capture_output=True,
            text=True,
            timeout=10
        )
        if model_name not in result.stdout:
            print(f"Pulling {model_name} model (first time setup)...")
            subprocess.run(
                ['ollama', 'pull', model_name],
                capture_output=True,
                timeout=300
            )
            print(f"Model {model_name} ready.")
        return True
    except Exception as e:
        print(f"Warning: Could not verify model availability: {e}")
        return False


def query_ollama(prompt, model='llama3', timeout=180):
    """Send a prompt to Ollama and get the response."""
    try:
        # Use stdin to pass prompt (avoids Windows command-line encoding issues)
        result = subprocess.run(
            ['ollama', 'run', model],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0,
            encoding='utf-8'
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Error: Request timed out. Try running with --mock for instant results."
    except Exception as e:
        return f"Error: {str(e)}"


# ─────────────────────────────────────────────────────────────────────────────
# CONTEXT INJECTION LAYER
# Assembles all project data into a structured block for rich, data-driven prompts.
# Used by both genai_insights.py sections and imported into app.py chatbot.
# ─────────────────────────────────────────────────────────────────────────────

def build_rich_context(
    rel: dict = None,
    peak: dict = None,
    risk: dict = None,
) -> str:
    """
    Assemble a structured data block from reliability, peak, and risk summaries.

    Each argument accepts either:
      - A pre-computed summary dict from app.py (compute_*_summary output)
      - None  → falls back to the static genai_insights data generators

    Returns a multi-section string ready to inject into any LLM prompt.
    """
    lines = ["=" * 60, "LIVE UPI ANALYTICS CONTEXT", "=" * 60]

    # ── 1. App Reliability ────────────────────────────────────────────────────
    if rel is not None:
        # rel is a compute_reliability_summary() dict from app.py
        s = rel['stats']
        lines.append("\n[APP RELIABILITY SCORES]")
        for app, data in sorted(s.items(), key=lambda x: -x[1]['success_rate']):
            primary = rel['top_failure'].get(app, 'N/A').replace('_', ' ')
            lines.append(
                f"  • {app.upper()}: {data['success_rate']}% success rate, "
                f"{data['failure_rate']}% failure rate | "
                f"primary failure cause: {primary}"
            )
        lines.append(
            f"  ★ Best app: {rel['best_app'].upper()} | "
            f"Worst app: {rel['worst_app'].upper()} | "
            f"Gap: {round(s[rel['best_app']]['success_rate'] - s[rel['worst_app']]['success_rate'], 2)} pp"
        )
    else:
        # Fallback to static data
        rd = generate_reliability_data()
        lines.append("\n[APP RELIABILITY SCORES]")
        for app, data in rd.items():
            lines.append(
                f"  • {app.upper()}: {data['success_rate']}% success, "
                f"{data['failure_rate']}% failure, "
                f"{data['market_share']}% market share | "
                f"primary failure: {data['primary_failure'].replace('_', ' ')}"
            )

    # ── 2. Peak Hour Statistics ───────────────────────────────────────────────
    if peak is not None:
        # peak is a compute_peak_summary() dict from app.py
        top5 = ", ".join(f"{h:02d}:00" for h in sorted(peak['top5_hours']))
        lines.append("\n[PEAK HOUR STATISTICS]")
        lines.append(f"  • Peak hour: {peak['peak_hour']:02d}:00 ({peak['peak_tx']:,} transactions)")
        lines.append(f"  • Top 5 busy hours: {top5}")
        lines.append(f"  • Traffic surge: {peak['ratio']}x above off-peak baseline")
        lines.append(f"  • Average failure rate: {peak['avg_failure_rate']}%")
        lines.append(
            f"  • Worst hour for failures: {peak['worst_failure_hour']:02d}:00 "
            f"({peak['worst_failure_rate']:.1f}% failure rate)"
        )
    else:
        # Fallback to static data
        pd_ = generate_peak_analysis_data()
        lines.append("\n[PEAK HOUR STATISTICS]")
        lines.append(f"  • Peak window: {pd_['peak_hours']} ({pd_['peak_traffic_multiplier']}x traffic)")
        lines.append(f"  • Average failure rate: {pd_['avg_failure_rate']}%")
        lines.append(f"  • Peak failure rate: {pd_['peak_failure_rate']}%")
        lines.append(f"  • Lowest traffic window: {pd_['lowest_hour']}")
        lines.append(f"  • Load variation: {pd_['load_variation_ratio']}x peak-to-valley")

    # ── 3. Failure Reasons ────────────────────────────────────────────────────
    lines.append("\n[FAILURE REASON ANALYSIS]")
    if rel is not None:
        for app, reason in rel['top_failure'].items():
            category = (
                "⚠ Infrastructure issue (fixable)"
                if reason in ('server_timeout', 'network_issue')
                else "ℹ Bank-side decline (external)"
            )
            lines.append(f"  • {app.upper()} primary failure: {reason.replace('_', ' ')} → {category}")
    else:
        rd = generate_reliability_data()
        for app, data in rd.items():
            reason = data['primary_failure']
            category = (
                "⚠ Infrastructure issue (fixable)"
                if reason in ('server_timeout', 'network_issue')
                else "ℹ Bank-side decline (external)"
            )
            lines.append(f"  • {app.upper()}: {reason.replace('_', ' ')} → {category}")

    # ── 4. User Risk Distribution ─────────────────────────────────────────────
    if risk is not None:
        # risk is a compute_risk_summary() dict from app.py
        d = risk['distribution']
        total = risk['total_users']
        lines.append("\n[USER RISK DISTRIBUTION]")
        lines.append(f"  • Total users: {total:,}")
        lines.append(f"  • Low risk:    {d.get('low', 0):,} users ({round(d.get('low',0)/total*100,1)}%)")
        lines.append(f"  • Medium risk: {d.get('medium', 0):,} users ({round(d.get('medium',0)/total*100,1)}%)")
        lines.append(
            f"  • High risk:   {risk['high_risk_users']:,} users ({risk['high_risk_pct']}%) — "
            f"{risk['high_risk_failures']:,} failed transactions generated"
        )
    else:
        lines.append("\n[USER RISK DISTRIBUTION]")
        lines.append("  • ~70% Low Risk | ~20% Medium Risk | ~10% High Risk (estimated)")
        lines.append("  • High-risk users have ~45% transaction failure rate")
        lines.append("  • Medium-risk users have ~15% transaction failure rate")

    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


def build_rich_prompt(user_query: str, intent: str = "general",
                      rel: dict = None, peak: dict = None, risk: dict = None) -> str:
    """
    Wrap a user query in a fully-injected, data-grounded prompt.

    Format:
        "Based on this data: [stats block], answer: [user query]"

    Args:
        user_query: The raw question from the user.
        intent: Hint for the model about which aspect to focus on.
        rel, peak, risk: Pre-computed summary dicts (pass None to use static fallbacks).
    """
    context_block = build_rich_context(rel=rel, peak=peak, risk=risk)

    focus_instructions = {
        'best_app': (
            "Focus on app reliability comparison. "
            "Explain WHY the best app outperforms others using the data above. "
            "Give a clear business recommendation."
        ),
        'failures': (
            "Focus on failure root causes. "
            "Distinguish infrastructure issues (server timeout, network) from external bank declines. "
            "Explain how peak hours amplify failures."
        ),
        'peak_time': (
            "Focus on peak hour patterns. "
            "Advise when transactions are safest, when to avoid, "
            "and what businesses should do to manage surge traffic."
        ),
        'high_risk': (
            "Focus on user risk profiling. "
            "Explain what high-risk users indicate (fraud, bad UX, insufficient funds). "
            "Give 2-3 concrete actions to mitigate risk."
        ),
        'general': (
            "Answer the question using the data provided. "
            "If the data does not cover the question, ask one targeted follow-up question."
        ),
    }

    instruction = focus_instructions.get(intent, focus_instructions['general'])

    return f"""You are a senior fintech data analyst. Answer in 3-5 sentences, in business-friendly language.
Do NOT give generic advice. Every claim must reference the specific numbers in the data below.

Based on this data:
{context_block}

Answer this question: {user_query}

Instruction: {instruction}"""


def generate_peak_analysis_data():
    """Generate peak hour analysis summary."""
    return {
        'peak_hours': '18:00-21:00',
        'peak_traffic_multiplier': 1.8,
        'avg_failure_rate': 3.2,
        'peak_failure_rate': 5.8,
        'lowest_hour': '04:00-06:00',
        'load_variation_ratio': 4.2,
    }


def generate_reliability_data():
    """Generate app reliability summary."""
    return {
        'gpay': {
            'success_rate': 97.5,
            'failure_rate': 2.5,
            'market_share': 40,
            'primary_failure': 'bank_decline',
        },
        'phonepe': {
            'success_rate': 96.8,
            'failure_rate': 3.2,
            'market_share': 35,
            'primary_failure': 'bank_decline',
        },
        'paytm': {
            'success_rate': 94.5,
            'failure_rate': 5.5,
            'market_share': 25,
            'primary_failure': 'network_issue',
        },
    }


def generate_clustering_data():
    """Generate transaction clustering patterns."""
    return {
        'clusters': [
            {
                'name': 'Low-Value Frequent',
                'percentage': 45,
                'avg_amount': 150,
                'failure_rate': 2.1,
                'behavior': 'Daily small payments (tea, snacks, transit)'
            },
            {
                'name': 'Medium-Value Regular',
                'percentage': 35,
                'avg_amount': 850,
                'failure_rate': 3.8,
                'behavior': 'Weekly shopping, bill payments'
            },
            {
                'name': 'High-Value Occasional',
                'percentage': 15,
                'avg_amount': 5200,
                'failure_rate': 6.2,
                'behavior': 'Monthly bills, large purchases'
            },
            {
                'name': 'Merchant Payments',
                'percentage': 5,
                'avg_amount': 2100,
                'failure_rate': 4.5,
                'behavior': 'Business transactions, B2B payments'
            },
        ],
        'high_risk_patterns': [
            'Multiple rapid retries within 60 seconds',
            'Transactions across 3+ apps in 5 minutes',
            'Failures concentrated at specific hours'
        ]
    }


def build_analysis_prompt():
    """Build comprehensive prompt for GenAI analysis."""
    peak_data = generate_peak_analysis_data()
    reliability_data = generate_reliability_data()
    clustering_data = generate_clustering_data()

    prompt = f"""You are a fintech analytics expert analyzing UPI payment data. Provide clear, actionable insights.

DATA SUMMARY:

1. PEAK HOUR PATTERNS:
   - Peak hours: {peak_data['peak_hours']} ({peak_data['peak_traffic_multiplier']}x normal traffic)
   - Average failure rate: {peak_data['avg_failure_rate']}%
   - Peak hour failure rate: {peak_data['peak_failure_rate']}%
   - Lowest traffic: {peak_data['lowest_hour']}
   - Load varies {peak_data['load_variation_ratio']}x between peak and off-peak

2. APP RELIABILITY:
   - Google Pay: {reliability_data['gpay']['success_rate']}% success, {reliability_data['gpay']['failure_rate']}% failure, {reliability_data['gpay']['market_share']}% market share
     Primary failure cause: {reliability_data['gpay']['primary_failure'].replace('_', ' ')}
   - PhonePe: {reliability_data['phonepe']['success_rate']}% success, {reliability_data['phonepe']['failure_rate']}% failure, {reliability_data['phonepe']['market_share']}% market share
     Primary failure cause: {reliability_data['phonepe']['primary_failure'].replace('_', ' ')}
   - Paytm: {reliability_data['paytm']['success_rate']}% success, {reliability_data['paytm']['failure_rate']}% failure, {reliability_data['paytm']['market_share']}% market share
     Primary failure cause: {reliability_data['paytm']['primary_failure'].replace('_', ' ')}

3. TRANSACTION CLUSTERS:
"""

    for cluster in clustering_data['clusters']:
        prompt += f"   - {cluster['name']}: {cluster['percentage']}% of transactions, avg Rs. {cluster['avg_amount']}, {cluster['failure_rate']}% failure rate\n"
        prompt += f"     Pattern: {cluster['behavior']}\n"

    prompt += "\n4. HIGH-RISK PATTERNS DETECTED:\n"
    for pattern in clustering_data['high_risk_patterns']:
        prompt += f"   - {pattern}\n"

    prompt += """
QUESTIONS TO ANSWER:

1. WHY DO FAILURES HAPPEN?
   - Explain the root causes based on the data
   - Which failure types are infrastructure vs external (bank) issues?
   - Why do peak hours have higher failure rates?

2. WHICH APP PERFORMS BEST?
   - Rank the apps with reasoning
   - What makes the best performer more reliable?
   - Should users switch apps or is the difference negligible?

3. WHAT ACTIONS SHOULD BE TAKEN?
   - Give 3-5 specific, actionable recommendations
   - Prioritize by impact and implementation effort
   - Include both technical fixes and user-facing improvements

Format your response in clear sections with headings. Be conversational but professional.
"""

    return prompt


def generate_executive_summary_prompt():
    """Build prompt for executive summary."""
    return """Based on UPI transaction analysis, write a 5-bullet executive summary for the CEO.

Include:
- The single most important finding
- Which app to recommend and why
- One quick win (can implement this week)
- One strategic recommendation (3-6 month initiative)
- Estimated impact of improvements

Keep each bullet under 20 words. Use business language, not technical jargon.
"""


def generate_user_guidance_prompt():
    """Build prompt for end-user guidance."""
    return """Based on UPI reliability data, write simple guidance for end users.

Data:
- Google Pay: 97.5% success rate
- PhonePe: 96.8% success rate
- Paytm: 94.5% success rate
- Peak hours (6-9 PM): 5.8% failure rate vs 3.2% average

Write 5 tips for users to avoid transaction failures.
Use simple Hindi-English mix (Hinglish) that Indian users understand.
Example: "Shaam ke time payment karna ho to PhonePe use karein"
"""


def safe_print(text):
    """Print text with Unicode characters handled for Windows console."""
    if text is None:
        return
    # Encode to utf-8, replace unsupported chars
    try:
        print(text.encode('utf-8', errors='replace').decode('utf-8', errors='replace'))
    except Exception:
        # Fallback: ascii only
        print(text.encode('ascii', errors='replace').decode('ascii', errors='replace'))


def print_genai_insights():
    """Main function to generate and display GenAI insights."""
    print("=" * 70)
    print("GENAI INSIGHTS ENGINE (Ollama + llama3)")
    print("=" * 70)

    # Check Ollama availability
    print("\nChecking Ollama availability...")
    if not check_ollama_installed():
        print("\nERROR: Ollama is not installed or not running.")
        print("\nTo install Ollama:")
        print("  1. Visit https://ollama.ai")
        print("  2. Download and install for your OS")
        print("  3. Run: ollama pull llama3")
        print("\nAlternatively, run with mock insights (no Ollama):")
        print("  python genai_insights.py --mock")
        return None

    ensure_model_available('llama3')

    # Generate data for context
    peak_data = generate_peak_analysis_data()
    reliability_data = generate_reliability_data()

    # SECTION 1: Why Failures Happen (smaller prompt)
    print("\n" + "=" * 70)
    print("SECTION 1: WHY FAILURES HAPPEN")
    print("=" * 70)

    why_failures_prompt = f"""Analyze why UPI transactions fail. Keep it under 150 words.

Data:
- Peak hours ({peak_data['peak_hours']}): {peak_data['peak_failure_rate']}% failure rate vs {peak_data['avg_failure_rate']}% average
- Traffic increases {peak_data['peak_traffic_multiplier']}x during peak
- Google Pay primary failure: bank_decline
- PhonePe primary failure: bank_decline
- Paytm primary failure: network_issue

Explain:
1. Why do failures happen during peak hours?
2. Which failures are infrastructure vs external (bank) issues?"""

    print("\nQuerying Ollama for failure analysis...\n")
    why_response = query_ollama(why_failures_prompt, timeout=120)
    safe_print(why_response)

    # SECTION 2: Which App is Best
    print("\n" + "=" * 70)
    print("SECTION 2: WHICH APP PERFORMS BEST?")
    print("=" * 70)

    best_app_prompt = f"""Rank these UPI apps by reliability. Under 100 words.

Data:
- Google Pay: {reliability_data['gpay']['success_rate']}% success, {reliability_data['gpay']['market_share']}% market share
- PhonePe: {reliability_data['phonepe']['success_rate']}% success, {reliability_data['phonepe']['market_share']}% market share
- Paytm: {reliability_data['paytm']['success_rate']}% success, {reliability_data['paytm']['market_share']}% market share

Answer:
1. Which app is best and why?
2. Should users switch apps for better reliability?"""

    print("\nQuerying Ollama for app ranking...\n")
    app_response = query_ollama(best_app_prompt, timeout=120)
    safe_print(app_response)

    # SECTION 3: Actions to Take
    print("\n" + "=" * 70)
    print("SECTION 3: WHAT ACTIONS SHOULD BE TAKEN?")
    print("=" * 70)

    actions_prompt = f"""Give 5 actionable recommendations to reduce UPI failures. Under 150 words.

Context:
- Peak failure rate: {peak_data['peak_failure_rate']}%
- Best app: Google Pay ({reliability_data['gpay']['success_rate']}%)
- Worst app: Paytm ({reliability_data['paytm']['success_rate']}%)

Prioritize by:
1. Quick wins (this week)
2. Medium-term (this month)
3. Strategic (this quarter)"""

    print("\nQuerying Ollama for recommendations...\n")
    actions_response = query_ollama(actions_prompt, timeout=120)
    safe_print(actions_response)

    # Executive Summary
    print("\n" + "=" * 70)
    print("SECTION 4: EXECUTIVE SUMMARY FOR LEADERSHIP")
    print("=" * 70)

    exec_prompt = generate_executive_summary_prompt()
    print("\nQuerying Ollama for executive summary...\n")
    exec_response = query_ollama(exec_prompt, timeout=120)
    safe_print(exec_response)

    # User Guidance
    print("\n" + "=" * 70)
    print("SECTION 5: USER GUIDANCE (HINGLISH)")
    print("=" * 70)

    user_prompt = generate_user_guidance_prompt()
    print("\nQuerying Ollama for user tips...\n")
    user_response = query_ollama(user_prompt, timeout=120)
    safe_print(user_response)

    print("\n" + "=" * 70)
    print("GenAI Insights Generation Complete")
    print("=" * 70)

    return {
        'why_failures': why_response,
        'app_ranking': app_response,
        'actions': actions_response,
        'executive_summary': exec_response,
        'user_guidance': user_response,
    }


def generate_mock_insights():
    """Generate mock insights when Ollama is not available."""
    print("\n" + "=" * 70)
    print("MOCK GENAI INSIGHTS (Ollama not available)")
    print("=" * 70)

    mock_analysis = """
1. WHY FAILURES HAPPEN

Based on the transaction data, failures occur due to three main reasons:

a) Server Capacity Overload (Peak Hours)
   During 6-9 PM, traffic increases 1.8x but server capacity doesn't scale proportionally.
   This causes timeout errors, especially for Paytm which shows 4.2% server timeout rate.

b) Bank-Side Rejections (External Factor)
   Google Pay and PhonePe's primary failure is 'bank_decline' - this is NOT their fault.
   These happen when: insufficient funds, daily limit reached, or bank server issues.
   This is actually a GOOD sign - means the UPI app worked, but the bank said no.

c) Network Infrastructure Gaps (Paytm-specific)
   Paytm has 3.5% network issue rate vs 1.2% for PhonePe.
   This indicates CDN or server distribution problems - fixable with engineering investment.

2. WHICH APP PERFORMS BEST

Ranking:
  1st: Google Pay (97.5% success) - Best overall, lowest timeout rate
  2nd: PhonePe (96.8% success) - Close second, fastest response time
  3rd: Paytm (94.5% success) - 3% gap, mainly due to network issues

Should users switch?
- For transactions >Rs. 500: Yes, use GPay or PhonePe
- For small payments: Difference is negligible (2-3 extra failures per 100 transactions)

3. WHAT ACTIONS SHOULD BE TAKEN

Priority 1 (This Week):
  - Implement smart routing: Default to GPay, fallback to PhonePe
  - Expected impact: Reduce failures by 30-40%

Priority 2 (This Month):
  - Add peak-hour capacity scaling for server infrastructure
  - Expected impact: Reduce peak-hour failures from 5.8% to ~3.5%

Priority 3 (This Quarter):
  - Build retry logic with intelligent backoff
  - Expected impact: Recover 60% of transient failures automatically

Priority 4 (Ongoing):
  - Monitor Paytm's network issue rate; engage their team if no improvement in 30 days
  - Consider contract renegotiation if reliability stays below 95%
"""

    mock_executive = """
EXECUTIVE SUMMARY:

- Key Finding: 3% reliability gap between best (GPay) and worst (Paytm) provider
- Recommendation: Route high-value transactions through Google Pay by default
- Quick Win: Implement fallback routing (2 days effort, 30% failure reduction)
- Strategic: Build real-time reliability scoring engine for dynamic routing
- Impact: 40% fewer failures = ~Rs. 15M monthly revenue recovered
"""

    mock_user_guidance = """
USER TIPS (Hinglish):

1. Shaam 6-9 baje transaction hai to PhonePe ya GPay use karein - sabse reliable

2. Agar transaction fail ho, turant retry mat karein - 2 minute wait karein

3. Rs. 500 se zyada ka payment hai to Paytm avoid karein

4. Subah 4-6 baje sabse kam traffic hai - important payments is time karein

5. "Bank declined" error aaye to app change karo, phone ya network theek hai
"""

    print("\n" + "=" * 70)
    print("SECTION 1: WHY FAILURES HAPPEN & WHICH APP IS BEST")
    print("=" * 70)
    print(mock_analysis)

    print("\n" + "=" * 70)
    print("SECTION 2: EXECUTIVE SUMMARY FOR LEADERSHIP")
    print("=" * 70)
    print(mock_executive)

    print("\n" + "=" * 70)
    print("SECTION 3: USER GUIDANCE (HINGLISH)")
    print("=" * 70)
    print(mock_user_guidance)

    print("\n" + "=" * 70)
    print("Note: Install Ollama for AI-generated insights: https://ollama.ai")
    print("=" * 70)

    return {
        'analysis': mock_analysis,
        'executive_summary': mock_executive,
        'user_guidance': mock_user_guidance,
    }


def main():
    """Main entry point."""
    import sys

    if '--mock' in sys.argv:
        return generate_mock_insights()
    else:
        result = print_genai_insights()
        if result is None:
            print("\nFalling back to mock insights...\n")
            return generate_mock_insights()
        return result


if __name__ == "__main__":
    main()
