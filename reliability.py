"""
App-Level Reliability Analysis Module

Analyzes transaction reliability across UPI payment applications (GPay, PhonePe, Paytm).
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime


def generate_sample_data(n_records=15000, days=30):
    """Generate highly realistic transaction logs."""
    np.random.seed(42)

    apps = ['gpay', 'phonepe', 'paytm']
    app_weights = [0.40, 0.35, 0.25]  # Market share distribution

    # Generate app assignments
    selected_apps = np.random.choice(apps, n_records, p=app_weights)

    # App-specific failure rates and reason distributions
    app_failure_rates = {
        'gpay': 0.025,    # 2.5% failure - most reliable
        'phonepe': 0.035, # 3.5% failure
        'paytm': 0.055,   # 5.5% failure - least reliable
    }

    # Failure reason distribution per app (different patterns per app)
    app_failure_reasons = {
        'gpay': [0.30, 0.50, 0.20],      # Mostly bank declines (good infra)
        'phonepe': [0.35, 0.40, 0.25],   # Balanced
        'paytm': [0.25, 0.30, 0.45],     # More network issues (infra problems)
    }
    failure_reason_types = ['server_timeout', 'bank_decline', 'network_issue']

    # Timestamps (spread over dynamic days)
    base_date = datetime(2026, 3, 1)
    timestamps = [
        base_date.replace(
            day=(i % days) + 1,
            hour=np.random.randint(0, 24),
            minute=np.random.randint(0, 60),
            second=np.random.randint(0, 60)
        )
        for i in range(n_records)
    ]

    # Generate status and failure reasons based on app reliability
    status = []
    failure_reasons = []
    for app in selected_apps:
        failure_rate = app_failure_rates[app]
        is_failure = np.random.choice(['FAILURE', 'SUCCESS'], p=[failure_rate, 1 - failure_rate])
        status.append('FAILURE' if is_failure == 'FAILURE' else 'SUCCESS')

        if is_failure == 'FAILURE':
            reason_dist = app_failure_reasons[app]
            failure_reasons.append(np.random.choice(failure_reason_types, p=reason_dist))
        else:
            failure_reasons.append(None)

    return pd.DataFrame({
        'transaction_id': range(1, n_records + 1),
        'app': selected_apps,
        'timestamp': timestamps,
        'amount': np.random.uniform(10, 5000, n_records).round(2),
        'status': status,
        'failure_reason': failure_reasons
    })


def calculate_transactions_per_app(df):
    """Calculate total transaction count per app."""
    return df.groupby('app').size().to_dict()


def calculate_success_rate_per_app(df):
    """Calculate success rate percentage for each app."""
    app_stats = df.groupby('app').agg(
        total=('status', 'count'),
        successes=('status', lambda x: (x == 'SUCCESS').sum()),
        failures=('status', lambda x: (x == 'FAILURE').sum())
    )
    app_stats['success_rate'] = (app_stats['successes'] / app_stats['total'] * 100).round(2)
    app_stats['failure_rate'] = (app_stats['failures'] / app_stats['total'] * 100).round(2)
    return app_stats[['total', 'successes', 'failures', 'success_rate', 'failure_rate']].to_dict('index')


def calculate_reliability_score(df):
    """
    Calculate Reliability Score for each app.
    Reliability Score = (success_count / total_count) * 100, normalized to 0-100 scale
    """
    app_stats = df.groupby('app').apply(
        lambda x: pd.Series({
            'total': len(x),
            'successes': (x['status'] == 'SUCCESS').sum(),
            'reliability_score': (x['status'] == 'SUCCESS').sum() / len(x) * 100
        }),
        include_groups=False
    ).round(2)

    return app_stats.to_dict('index')


def rank_apps_by_reliability(df):
    """Rank apps based on reliability score (highest to lowest)."""
    reliability_data = calculate_reliability_score(df)

    ranked = sorted(
        reliability_data.items(),
        key=lambda x: x[1]['reliability_score'],
        reverse=True
    )

    result = []
    for rank, (app, data) in enumerate(ranked, 1):
        result.append({
            'rank': rank,
            'app': app,
            'reliability_score': data['reliability_score'],
            'total_transactions': int(data['total']),
            'successful_transactions': int(data['successes'])
        })

    return result


def visualize_reliability_analysis(df, save_path='reliability_report.png'):
    """Create visualization dashboard for app reliability analysis."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('App Reliability Analysis Dashboard', fontsize=16, fontweight='bold')

    # Calculate metrics
    tx_per_app = calculate_transactions_per_app(df)
    success_stats = calculate_success_rate_per_app(df)
    rankings = rank_apps_by_reliability(df)

    apps = ['gpay', 'phonepe', 'paytm']
    colors = {'gpay': '#4285F4', 'phonepe': '#5A32A3', 'paytm': '#00B9F5'}

    # 1. Total transactions per app (bar chart)
    ax1 = axes[0, 0]
    tx_values = [tx_per_app.get(app, 0) for app in apps]
    bars1 = ax1.bar(apps, tx_values, color=[colors[app] for app in apps], alpha=0.8)
    ax1.set_xlabel('Payment App')
    ax1.set_ylabel('Number of Transactions')
    ax1.set_title('Transaction Volume by App')
    ax1.grid(axis='y', alpha=0.3)
    for i, v in enumerate(tx_values):
        ax1.text(i, v + max(tx_values) * 0.01, f'{v:,}', ha='center', fontweight='bold')

    # 2. Success rate comparison (horizontal bar chart)
    ax2 = axes[0, 1]
    success_rates = [success_stats.get(app, {}).get('success_rate', 0) for app in apps]
    bars2 = ax2.barh(apps, success_rates, color=[colors[app] for app in apps], alpha=0.8)
    ax2.set_xlabel('Success Rate (%)')
    ax2.set_title('Success Rate by App')
    ax2.set_xlim(90, 100)
    for i, rate in enumerate(success_rates):
        ax2.text(rate + 0.1, i, f'{rate:.2f}%', va='center', fontweight='bold')
    ax2.grid(alpha=0.3)

    # 3. Reliability Score Ranking
    ax3 = axes[1, 0]
    ranked_apps = [r['app'] for r in rankings]
    ranked_scores = [r['reliability_score'] for r in rankings]
    rank_colors = [colors[app] for app in ranked_apps]

    bars3 = ax3.bar(ranked_apps, ranked_scores, color=rank_colors, alpha=0.8)
    ax3.set_xlabel('Payment App')
    ax3.set_ylabel('Reliability Score (0-100)')
    ax3.set_title('Reliability Score Ranking')
    ax3.set_ylim(0, 100)
    ax3.axhline(y=95, color='orange', linestyle='--', label='Target (95%)', linewidth=2)
    ax3.axhline(y=90, color='red', linestyle='--', label='Minimum Acceptable (90%)', linewidth=2)
    ax3.legend(loc='lower left')
    for i, score in enumerate(ranked_scores):
        ax3.text(i, score + 1, f'{score:.2f}', ha='center', fontweight='bold')

    # 4. Success vs Failure breakdown (stacked bar)
    ax4 = axes[1, 1]
    successes = [success_stats.get(app, {}).get('successes', 0) for app in apps]
    failures = [success_stats.get(app, {}).get('failures', 0) for app in apps]

    ax4.bar(apps, successes, color='seagreen', label='Success', alpha=0.9)
    ax4.bar(apps, failures, bottom=successes, color='coral', label='Failure', alpha=0.9)
    ax4.set_xlabel('Payment App')
    ax4.set_ylabel('Transaction Count')
    ax4.set_title('Success vs Failure Breakdown')
    ax4.legend()
    ax4.grid(axis='y', alpha=0.3)

    # Add failure rate annotations
    for i, app in enumerate(apps):
        total = tx_per_app.get(app, 1)
        fail_rate = success_stats.get(app, {}).get('failure_rate', 0)
        ax4.text(i, total * 0.5, f'{fail_rate:.1f}% failure', ha='center', fontweight='bold',
                 bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Visualization saved to: {save_path}")
    return save_path


def generate_business_insights(df):
    """Generate business-focused insights from reliability analysis."""
    print("\n" + "=" * 70)
    print("APP RELIABILITY ANALYSIS - BUSINESS INSIGHTS REPORT")
    print("=" * 70)

    # Get all metrics
    tx_per_app = calculate_transactions_per_app(df)
    success_stats = calculate_success_rate_per_app(df)
    rankings = rank_apps_by_reliability(df)

    total_transactions = sum(tx_per_app.values())

    print("\n1. MARKET SHARE ANALYSIS")
    print("-" * 40)
    for app in ['gpay', 'phonepe', 'paytm']:
        count = tx_per_app.get(app, 0)
        pct = (count / total_transactions * 100)
        print(f"   {app.upper()}: {count:,} transactions ({pct:.1f}% market share)")

    print("\n2. RELIABILITY RANKINGS")
    print("-" * 40)
    for r in rankings:
        grade = 'A' if r['reliability_score'] >= 97 else 'B' if r['reliability_score'] >= 95 else 'C' if r['reliability_score'] >= 90 else 'D'
        print(f"   #{r['rank']}: {r['app'].upper()} - Score: {r['reliability_score']:.2f} (Grade: {grade})")

    # Identify best and worst performers
    best = rankings[0]
    worst = rankings[-1]

    print("\n3. PERFORMANCE GAP ANALYSIS")
    print("-" * 40)
    gap = best['reliability_score'] - worst['reliability_score']
    print(f"   Best performer: {best['app'].upper()} ({best['reliability_score']:.2f}%)")
    print(f"   Worst performer: {worst['app'].upper()} ({worst['reliability_score']:.2f}%)")
    print(f"   Reliability gap: {gap:.2f} percentage points")

    if gap > 2:
        print(f"   INSIGHT: Significant quality difference exists between providers")
        print(f"   Consider routing high-value transactions to {best['app'].upper()}")

    print("\n4. FAILURE IMPACT ASSESSMENT")
    print("-" * 40)
    for app in ['gpay', 'phonepe', 'paytm']:
        failures = success_stats.get(app, {}).get('failures', 0)
        total = tx_per_app.get(app, 1)
        fail_rate = success_stats.get(app, {}).get('failure_rate', 0)
        est_revenue_loss = failures * 50  # Assuming avg Rs. 50 per failed tx opportunity cost
        print(f"   {app.upper()}: {failures:,} failed transactions (~Rs. {est_revenue_loss:,.0f} opportunity cost)")

    print("\n5. STRATEGIC RECOMMENDATIONS")
    print("-" * 40)

    # Recommendation based on data
    if worst['reliability_score'] < 95:
        print(f"   1. ENGAGE {worst['app'].upper()} support team")
        print(f"      - Current reliability ({worst['reliability_score']:.2f}%) below industry standard (95%)")
        print(f"      - Request root cause analysis for failures")

    # Find app with most failures by volume
    max_failures_app = max(success_stats.items(), key=lambda x: x[1]['failures'])
    print(f"   2. PRIORITY FOCUS: {max_failures_app[0].upper()}")
    print(f"      - Highest absolute failure volume ({max_failures_app[1]['failures']:,} failures)")
    print(f"      - Even small improvements yield significant impact")

    print(f"   3. IMPLEMENT SMART ROUTING")
    print(f"      - Default routing: {best['app'].upper()} for transactions > Rs. 1000")
    print(f"      - Fallback chain: {best['app']} -> {rankings[1]['app']} -> {worst['app']}")

    print(f"   4. MONITORING ALERTS")
    print(f"      - Set alerts when any app drops below 90% success rate")
    print(f"      - Track hourly reliability to catch degradation early")

    print("\n" + "=" * 70)
    print("KEY TAKEAWAYS FOR MANAGEMENT")
    print("=" * 70)
    print(f"   1. {best['app'].upper()} is the most reliable partner ({best['reliability_score']:.2f}% score)")
    print(f"   2. {worst['app'].upper()} underperforms by {gap:.2f} percentage points")
    apps_list = ['gpay', 'phonepe', 'paytm']
    print(f"   3. Total failed transactions: {sum(success_stats[a]['failures'] for a in apps_list):,}")
    print(f"   4. Estimated monthly revenue impact: Rs. {sum(success_stats[a]['failures'] for a in apps_list) * 50:,.0f}")
    print(f"   5. Recommendation: Renegotiate SLA with underperforming providers")
    print("=" * 70 + "\n")


def main(days=30):
    """Run complete app reliability analysis."""
    print(f"Starting App Reliability Analysis (Days: {days})...")

    # Generate or load data
    df = generate_sample_data(15000, days=days)
    print(f"Loaded {len(df):,} transactions")

    # Run analysis
    print("\nCalculating metrics...")
    tx_per_app = calculate_transactions_per_app(df)
    success_stats = calculate_success_rate_per_app(df)
    rankings = rank_apps_by_reliability(df)

    # Display quick summary
    print("\nQuick Summary:")
    print(f"  Most used app: {max(tx_per_app, key=tx_per_app.get).upper()}")
    print(f"  Most reliable: {rankings[0]['app'].upper()} ({rankings[0]['reliability_score']:.2f}%)")
    print(f"  Least reliable: {rankings[-1]['app'].upper()} ({rankings[-1]['reliability_score']:.2f}%)")

    # Generate visualization
    visualize_reliability_analysis(df)

    # Generate business insights
    generate_business_insights(df)

    return df


if __name__ == "__main__":
    main()
