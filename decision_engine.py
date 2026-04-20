"""
UPI Transaction Decision Engine

Routes transactions to the best payment app based on:
- Peak hour patterns
- Real-time reliability scores
- Historical failure rates
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def generate_peak_data():
    """Generate peak hour traffic patterns for UPI apps."""
    return {
        'morning_peak': {'hours': '09:00-11:00', 'traffic_multiplier': 1.3},
        'lunch_peak': {'hours': '13:00-15:00', 'traffic_multiplier': 1.4},
        'evening_peak': {'hours': '18:00-21:00', 'traffic_multiplier': 1.8},
        'weekend_peak': {'hours': '10:00-22:00', 'traffic_multiplier': 1.5},
    }


def generate_reliability_scores():
    """
    Generate reliability scores for each app.
    In production, these would come from real-time monitoring.
    """
    return {
        'gpay': {
            'overall_reliability': 97.5,
            'peak_reliability': 95.2,
            'server_timeout_rate': 2.1,
            'network_issue_rate': 1.8,
            'avg_response_time_ms': 320,
        },
        'phonepe': {
            'overall_reliability': 98.2,
            'peak_reliability': 96.8,
            'server_timeout_rate': 1.5,
            'network_issue_rate': 1.2,
            'avg_response_time_ms': 280,
        },
        'paytm': {
            'overall_reliability': 94.5,
            'peak_reliability': 91.3,
            'server_timeout_rate': 4.2,
            'network_issue_rate': 3.5,
            'avg_response_time_ms': 450,
        },
    }


def get_current_period():
    """Determine current time period for routing decisions."""
    now = datetime.now()
    hour = now.hour
    is_weekend = now.weekday() >= 5

    if is_weekend:
        return 'weekend_peak'
    elif 9 <= hour < 11:
        return 'morning_peak'
    elif 13 <= hour < 15:
        return 'lunch_peak'
    elif 18 <= hour < 21:
        return 'evening_peak'
    else:
        return 'off_peak'


def calculate_routing_score(app_metrics, period_data, is_current_period=True):
    """
    Calculate routing score (0-100) for an app.
    Higher score = better choice for routing.

    Factors:
    - Base reliability (40% weight)
    - Peak performance (30% weight)
    - Response time (20% weight)
    - Traffic load adjustment (10% weight)
    """
    # Base reliability score
    base_score = app_metrics['overall_reliability']

    # Peak performance adjustment
    peak_score = app_metrics['peak_reliability']

    # Response time penalty (slower = lower score)
    response_penalty = min(10, app_metrics['avg_response_time_ms'] / 100)
    response_score = max(0, 100 - response_penalty)

    # Traffic load adjustment
    traffic_multiplier = period_data.get('traffic_multiplier', 1.0)
    load_penalty = (traffic_multiplier - 1.0) * 5
    load_adjusted_score = peak_score - load_penalty

    # Weighted final score
    final_score = (
        base_score * 0.40 +
        load_adjusted_score * 0.30 +
        response_score * 0.20 +
        (100 - load_penalty * 10) * 0.10
    )

    return round(max(0, min(100, final_score)), 1)


def recommend_best_app(reliability_scores, peak_data, current_period=None):
    """
    Recommend the best app for current conditions.

    Returns:
        dict: Recommendation with app name, confidence, and reasoning
    """
    if current_period is None:
        current_period = get_current_period()

    period_info = peak_data.get(current_period, peak_data['evening_peak'])

    # Calculate scores for all apps
    app_scores = {}
    for app, metrics in reliability_scores.items():
        score = calculate_routing_score(metrics, period_info)
        app_scores[app] = score

    # Rank apps
    ranked = sorted(app_scores.items(), key=lambda x: x[1], reverse=True)
    best_app = ranked[0][0]
    best_score = ranked[0][1]

    # Calculate confidence
    score_gap = ranked[0][1] - ranked[1][1] if len(ranked) > 1 else 10
    confidence = 'HIGH' if score_gap > 5 else 'MEDIUM' if score_gap > 2 else 'LOW'

    return {
        'recommended_app': best_app,
        'routing_score': best_score,
        'confidence': confidence,
        'current_period': current_period,
        'traffic_multiplier': period_info['traffic_multiplier'],
        'all_scores': app_scores,
        'ranking': ranked,
    }


def generate_failure_reduction_strategies(reliability_scores, recommendation):
    """Generate specific strategies to reduce transaction failures."""
    strategies = []

    best_app = recommendation['recommended_app']
    worst_app = min(reliability_scores.items(), key=lambda x: x[1]['peak_reliability'])

    # Strategy 1: Dynamic Routing
    strategies.append({
        'category': 'ROUTING',
        'priority': 'HIGH',
        'action': f"Route {recommendation['current_period'].replace('_', ' ')} transactions to {best_app.upper()}",
        'impact': f"Expected {reliability_scores[best_app]['peak_reliability']}% success rate",
        'implementation': 'Configure load balancer to prefer {} during {} (traffic: {}x normal)'.format(
            best_app,
            recommendation['current_period'].replace('_', ' '),
            recommendation['traffic_multiplier']
        ),
    })

    # Strategy 2: Avoid worst performer
    strategies.append({
        'category': 'ROUTING',
        'priority': 'MEDIUM',
        'action': f"Minimize routing to {worst_app[0].upper()} during peak hours",
        'impact': f"Avoid {100 - worst_app[1]['peak_reliability']:.1f}% failure rate",
        'implementation': 'Set {} as fallback only; max 10% traffic allocation'.format(worst_app[0]),
    })

    # Strategy 3: Timeout optimization
    slowest_app = max(reliability_scores.items(), key=lambda x: x[1]['avg_response_time_ms'])
    strategies.append({
        'category': 'TIMEOUT_CONFIG',
        'priority': 'MEDIUM',
        'action': f"Adjust timeout thresholds for {slowest_app[0].upper()}",
        'impact': f"Reduce timeout failures (current avg: {slowest_app[1]['avg_response_time_ms']}ms)",
        'implementation': 'Set timeout to {}ms for {} endpoints'.format(
            int(slowest_app[1]['avg_response_time_ms'] * 1.5),
            slowest_app[0]
        ),
    })

    # Strategy 4: Retry logic
    strategies.append({
        'category': 'RETRY_POLICY',
        'priority': 'HIGH',
        'action': 'Implement smart retry with app failover',
        'impact': 'Recover 60-80% of transient failures',
        'implementation': 'On failure: wait 500ms, retry on 2nd ranked app, max 2 retries',
    })

    # Strategy 5: User communication
    strategies.append({
        'category': 'USER_EXPERIENCE',
        'priority': 'LOW',
        'action': 'Display optimal transaction times to users',
        'impact': 'Reduce peak load by 10-15% through behavior shaping',
        'implementation': 'Show "High traffic - expect delays" banner during {}x peak periods'.format(
            recommendation['traffic_multiplier']
        ),
    })

    return strategies


def print_decision_report(recommendation, strategies, reliability_scores, peak_data):
    """Print business-friendly decision report."""
    print("\n" + "=" * 70)
    print("UPI TRANSACTION DECISION ENGINE - RECOMMENDATIONS")
    print("=" * 70)

    print("\n1. BEST APP FOR CURRENT PERIOD")
    print("-" * 40)
    print(f"   Time Period: {recommendation['current_period'].replace('_', ' ').title()}")
    print(f"   Traffic Level: {recommendation['traffic_multiplier']}x normal volume")
    print(f"   Recommended App: {recommendation['recommended_app'].upper()}")
    print(f"   Routing Score: {recommendation['routing_score']}/100")
    print(f"   Confidence: {recommendation['confidence']}")

    print("\n   App Rankings (by routing score):")
    for i, (app, score) in enumerate(recommendation['ranking'], 1):
        bar = '#' * int(score / 10)
        print(f"   {i}. {app.upper():10} {score:5.1f} {bar}")

    print("\n2. STRATEGIES TO REDUCE FAILURES")
    print("-" * 40)

    for i, strategy in enumerate(strategies, 1):
        priority_icon = '!!!' if strategy['priority'] == 'HIGH' else '!!' if strategy['priority'] == 'MEDIUM' else '!'
        print(f"\n   {i}. [{strategy['priority']}{priority_icon}] {strategy['category']}")
        print(f"      Action: {strategy['action']}")
        print(f"      Impact: {strategy['impact']}")
        print(f"      How: {strategy['implementation']}")

    print("\n3. RELIABILITY COMPARISON")
    print("-" * 40)
    print(f"   {'App':<12} {'Overall':<10} {'Peak':<10} {'Timeout%':<10} {'Response':<10}")
    print(f"   {'-'*12} {'-'*10} {'-'*10} {'-'*10} {'-'*10}")
    for app, metrics in reliability_scores.items():
        print(f"   {app.upper():<12} {metrics['overall_reliability']:<10.1f} {metrics['peak_reliability']:<10.1f} {metrics['server_timeout_rate']:<10.1f} {metrics['avg_response_time_ms']:<10.0f}ms")

    print("\n4. PEAK HOUR SCHEDULE")
    print("-" * 40)
    for period, info in peak_data.items():
        print(f"   {period.replace('_', ' ').title():<20} {info['hours']:<15} ({info['traffic_multiplier']}x traffic)")

    print("\n" + "=" * 70)
    print("EXECUTIVE SUMMARY")
    print("=" * 70)
    print(f"   - Primary: Route transactions through {recommendation['recommended_app'].upper()}")
    print(f"   - Expected success rate: {reliability_scores[recommendation['recommended_app']]['peak_reliability']}%")
    print(f"   - Avoid: {min(reliability_scores.items(), key=lambda x: x[1]['peak_reliability'])[0].upper()} during peak hours")
    print(f"   - Quick win: Implement smart retry logic (recovers 60-80% of failures)")
    print("=" * 70 + "\n")


def run_decision_engine():
    """Main entry point for the decision engine."""
    print("Initializing UPI Decision Engine...")

    # Load data
    peak_data = generate_peak_data()
    reliability_scores = generate_reliability_scores()

    # Get recommendation
    recommendation = recommend_best_app(reliability_scores, peak_data)

    # Generate strategies
    strategies = generate_failure_reduction_strategies(reliability_scores, recommendation)

    # Output report
    print_decision_report(recommendation, strategies, reliability_scores, peak_data)

    return {
        'recommendation': recommendation,
        'strategies': strategies,
    }


if __name__ == "__main__":
    run_decision_engine()
