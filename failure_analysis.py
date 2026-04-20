"""
Failure Reason Analysis Module

Analyzes transaction failures by root cause across UPI payment applications.
Identifies patterns in server_timeout, bank_decline, and network_issue failures.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime


def generate_sample_data(n_records=10000, days=30):
    """Generate sample transaction data with failure reasons."""
    np.random.seed(42)

    apps = ['gpay', 'phonepe', 'paytm']
    app_weights = [0.40, 0.35, 0.25]

    selected_apps = np.random.choice(apps, n_records, p=app_weights)

    app_failure_rates = {
        'gpay': 0.025,
        'phonepe': 0.035,
        'paytm': 0.055,
    }

    app_failure_reasons = {
        'gpay': [0.30, 0.50, 0.20],
        'phonepe': [0.35, 0.40, 0.25],
        'paytm': [0.25, 0.30, 0.45],
    }
    failure_reason_types = ['server_timeout', 'bank_decline', 'network_issue']

    base_date = datetime(2026, 3, 1)
    timestamps = [
        base_date.replace(
            day=(i % days) + 1,
            hour=np.random.randint(6, 23),
            minute=np.random.randint(0, 60),
            second=np.random.randint(0, 60)
        )
        for i in range(n_records)
    ]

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


def analyze_failures_by_reason(df):
    """Count failures by reason for each app."""
    failures = df[df['status'] == 'FAILURE']

    pivot = failures.groupby(['app', 'failure_reason']).size().unstack(fill_value=0)

    result = {}
    for app in ['gpay', 'phonepe', 'paytm']:
        if app in pivot.index:
            result[app] = pivot.loc[app].to_dict()
        else:
            result[app] = {'server_timeout': 0, 'bank_decline': 0, 'network_issue': 0}

    return result


def get_dominant_failure_reason(df, app):
    """Get the most common failure reason for a specific app."""
    failures_by_reason = analyze_failures_by_reason(df)
    app_reasons = failures_by_reason.get(app, {})

    if not app_reasons or sum(app_reasons.values()) == 0:
        return None, 0

    dominant = max(app_reasons.items(), key=lambda x: x[1])
    return dominant


def calculate_failure_reason_percentages(df):
    """Calculate percentage breakdown of failure reasons per app."""
    failures_by_reason = analyze_failures_by_reason(df)

    percentages = {}
    for app, reasons in failures_by_reason.items():
        total = sum(reasons.values())
        if total > 0:
            percentages[app] = {
                reason: round((count / total) * 100, 1)
                for reason, count in reasons.items()
            }
        else:
            percentages[app] = {'server_timeout': 0, 'bank_decline': 0, 'network_issue': 0}

    return percentages


def rank_apps_by_failure_volume(df):
    """Rank apps by total failure count."""
    failures = df[df['status'] == 'FAILURE']
    failure_counts = failures.groupby('app').size().to_dict()

    ranked = sorted(failure_counts.items(), key=lambda x: x[1], reverse=True)
    return [{'rank': i + 1, 'app': app, 'failures': count} for i, (app, count) in enumerate(ranked)]


def rank_apps_by_failure_rate(df):
    """Rank apps by failure rate percentage."""
    app_stats = df.groupby('app').agg(
        total=('status', 'count'),
        failures=('status', lambda x: (x == 'FAILURE').sum())
    )
    app_stats['failure_rate'] = (app_stats['failures'] / app_stats['total'] * 100).round(2)

    ranked = app_stats.sort_values('failure_rate', ascending=True)
    return [
        {'rank': i + 1, 'app': app, 'failure_rate': row['failure_rate'], 'total_failures': int(row['failures'])}
        for i, (app, row) in enumerate(ranked.iterrows())
    ]


def visualize_failure_analysis(df, save_path='failure_analysis_report.png'):
    """Create visualization dashboard for failure reason analysis."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Failure Reason Analysis Dashboard', fontsize=16, fontweight='bold')

    failures_by_reason = analyze_failures_by_reason(df)
    percentages = calculate_failure_reason_percentages(df)
    apps = ['gpay', 'phonepe', 'paytm']
    colors = {'gpay': '#4285F4', 'phonepe': '#5A32A3', 'paytm': '#00B9F5'}
    reason_colors = {'server_timeout': '#FF6B6B', 'bank_decline': '#4ECDC4', 'network_issue': '#FFE66D'}

    # 1. Failures by reason (grouped bar chart)
    ax1 = axes[0, 0]
    x = np.arange(len(apps))
    width = 0.25

    reasons = ['server_timeout', 'bank_decline', 'network_issue']
    for i, reason in enumerate(reasons):
        values = [failures_by_reason[app].get(reason, 0) for app in apps]
        ax1.bar(x + i * width, values, width, label=reason.replace('_', ' ').title(),
                color=reason_colors[reason], alpha=0.8)

    ax1.set_xlabel('Payment App')
    ax1.set_ylabel('Number of Failures')
    ax1.set_title('Failure Count by Reason and App')
    ax1.set_xticks(x + width)
    ax1.set_xticklabels(apps)
    ax1.legend()
    ax1.grid(axis='y', alpha=0.3)

    # 2. Failure reason distribution per app (stacked percentage bars)
    ax2 = axes[0, 1]
    for i, app in enumerate(apps):
        app_pcts = percentages.get(app, {})
        bottoms = [0]
        cumulative = 0
        for reason in reasons:
            pct = app_pcts.get(reason, 0)
            ax2.bar(i, pct, bottom=cumulative, color=reason_colors[reason],
                    edgecolor='white', linewidth=1, label=reason.replace('_', ' ').title() if i == 0 else '')
            cumulative += pct

    ax2.set_xlabel('Payment App')
    ax2.set_ylabel('Percentage of Failures (%)')
    ax2.set_title('Failure Reason Distribution by App')
    ax2.set_xticks(range(len(apps)))
    ax2.set_xticklabels(apps)
    ax2.legend(loc='upper right')

    # 3. Total failures comparison (horizontal bar)
    ax3 = axes[1, 0]
    failure_ranking = rank_apps_by_failure_volume(df)
    total_failures = [r['failures'] for r in failure_ranking]
    ranked_apps = [r['app'] for r in failure_ranking]

    bars = ax3.barh(ranked_apps, total_failures, color=[colors[app] for app in ranked_apps], alpha=0.8)
    ax3.set_xlabel('Number of Failures')
    ax3.set_title('Total Failures by App (Ranked)')
    for i, v in enumerate(total_failures):
        ax3.text(v + 1, i, str(v), va='center', fontweight='bold')
    ax3.grid(axis='x', alpha=0.3)

    # 4. Failure rate comparison
    ax4 = axes[1, 1]
    rate_ranking = rank_apps_by_failure_rate(df)
    failure_rates = [r['failure_rate'] for r in rate_ranking]
    rate_apps = [r['app'] for r in rate_ranking]

    bars = ax4.bar(rate_apps, failure_rates, color=[colors[app] for app in rate_apps], alpha=0.8)
    ax4.set_xlabel('Payment App')
    ax4.set_ylabel('Failure Rate (%)')
    ax4.set_title('Failure Rate by App')
    ax4.axhline(y=5, color='orange', linestyle='--', label='Warning Threshold (5%)', linewidth=2)
    ax4.legend()
    ax4.grid(axis='y', alpha=0.3)
    for i, rate in enumerate(failure_rates):
        ax4.text(i, rate + 0.2, f'{rate:.2f}%', ha='center', fontweight='bold')

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Visualization saved to: {save_path}")
    return save_path


def generate_business_insights(df):
    """Generate business-focused insights from failure analysis."""
    print("\n" + "=" * 70)
    print("FAILURE REASON ANALYSIS - BUSINESS INSIGHTS REPORT")
    print("=" * 70)

    failures_by_reason = analyze_failures_by_reason(df)
    percentages = calculate_failure_reason_percentages(df)
    failure_ranking = rank_apps_by_failure_volume(df)
    rate_ranking = rank_apps_by_failure_rate(df)

    apps = ['gpay', 'phonepe', 'paytm']
    total_failures = sum(sum(reasons.values()) for reasons in failures_by_reason.values())

    print("\n1. FAILURE VOLUME OVERVIEW")
    print("-" * 40)
    for r in failure_ranking:
        print(f"   #{r['rank']}: {r['app'].upper()} - {r['failures']:,} total failures")
    print(f"   Total failures across all apps: {total_failures:,}")

    print("\n2. DOMINANT FAILURE REASONS BY APP")
    print("-" * 40)
    for app in ['gpay', 'phonepe', 'paytm']:
        app_reasons = failures_by_reason.get(app, {})
        if app_reasons and sum(app_reasons.values()) > 0:
            dominant = max(app_reasons.items(), key=lambda x: x[1])
            pct = percentages.get(app, {}).get(dominant[0], 0)
            reason_display = dominant[0].replace('_', ' ').title()
            print(f"   {app.upper()}: {reason_display} ({dominant[1]} failures, {pct:.1f}% of app failures)")

    print("\n3. ROOT CAUSE BREAKDOWN (ALL APPS)")
    print("-" * 40)
    all_reasons = {'server_timeout': 0, 'bank_decline': 0, 'network_issue': 0}
    for app_reasons in failures_by_reason.values():
        for reason, count in app_reasons.items():
            all_reasons[reason] = all_reasons.get(reason, 0) + count

    for reason, count in sorted(all_reasons.items(), key=lambda x: x[1], reverse=True):
        pct = (count / total_failures * 100) if total_failures > 0 else 0
        reason_display = reason.replace('_', ' ').title()
        print(f"   {reason_display}: {count:,} ({pct:.1f}%)")

    print("\n4. APP-SPECIFIC FAILURE PROFILES")
    print("-" * 40)
    for app in ['gpay', 'phonepe', 'paytm']:
        app_pcts = percentages.get(app, {})
        print(f"   {app.upper()}:")
        for reason in ['server_timeout', 'bank_decline', 'network_issue']:
            pct = app_pcts.get(reason, 0)
            reason_display = reason.replace('_', ' ').title()
            bar = '#' * int(pct / 5)
            print(f"      {reason_display}: {pct:.1f}% {bar}")

    print("\n5. ACTIONABLE RECOMMENDATIONS")
    print("-" * 40)

    # Find app with highest network issues
    network_issues = {app: failures_by_reason[app].get('network_issue', 0) for app in apps}
    worst_network_app = max(network_issues.items(), key=lambda x: x[1])

    # Find app with highest server timeouts
    timeout_issues = {app: failures_by_reason[app].get('server_timeout', 0) for app in apps}
    worst_timeout_app = max(timeout_issues.items(), key=lambda x: x[1])

    print(f"   1. INFRASTRUCTURE INVESTIGATION")
    print(f"      - {worst_network_app[0].upper()} has highest network issues ({worst_network_app[1]} cases)")
    print(f"      - Action: Review CDN/connectivity partnerships for {worst_network_app[0].upper()}")

    print(f"\n   2. SERVER CAPACITY PLANNING")
    print(f"      - {worst_timeout_app[0].upper()} leads in server timeouts ({worst_timeout_app[1]} cases)")
    print(f"      - Action: Scale server capacity or optimize request handling")

    print(f"\n   3. BANK INTEGRATION REVIEW")
    bank_decline_total = all_reasons.get('bank_decline', 0)
    print(f"      - Bank declines account for {bank_decline_total:,} failures ({all_reasons.get('bank_decline', 0) / total_failures * 100:.1f}%)")
    print(f"      - Action: These are external - improve user communication, not system fixes")

    print(f"\n   4. PRIORITIZATION MATRIX")
    highest_failure_app = failure_ranking[0]
    print(f"      - Primary focus: {highest_failure_app['app'].upper()} ({highest_failure_app['failures']} failures)")
    print(f"      - Quick win: Fix network issues in {worst_network_app[0].upper()} (controllable factor)")

    print("\n" + "=" * 70)
    print("KEY TAKEAWAYS FOR ENGINEERING")
    print("=" * 70)

    dominant_overall = max(all_reasons.items(), key=lambda x: x[1])
    print(f"   1. Top failure cause: {dominant_overall[0].replace('_', ' ').title()} ({dominant_overall[1]} cases)")
    print(f"   2. Highest failure volume: {failure_ranking[0]['app'].upper()} ({failure_ranking[0]['failures']} failures)")
    print(f"   3. Best reliability: {rate_ranking[0]['app'].upper()} ({rate_ranking[0]['failure_rate']:.2f}% failure rate)")
    print(f"   4. Network issues concentrated in: {worst_network_app[0].upper()}")
    print(f"   5. Recommended first fix: Optimize {dominant_overall[0].replace('_', ' ')} handling")
    print("=" * 70 + "\n")


def main(days=30):
    """Run complete failure reason analysis."""
    print(f"Starting Failure Reason Analysis (Days: {days})...")

    df = generate_sample_data(15000, days=days)
    print(f"Loaded {len(df):,} transactions")

    # Show failure reason column
    failure_df = df[df['status'] == 'FAILURE']
    print(f"Total failures: {len(failure_df):,}")
    print(f"Failure reasons distribution:\n{failure_df['failure_reason'].value_counts()}")

    print("\nCalculating metrics...")

    visualize_failure_analysis(df)
    generate_business_insights(df)

    return df


if __name__ == "__main__":
    main()
