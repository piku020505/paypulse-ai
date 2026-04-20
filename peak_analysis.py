"""
Peak Load Analysis Module

Analyzes transaction data to identify peak traffic hours and failure patterns.
"""

import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import numpy as np


def generate_sample_data(n_records=10000, days=30):
    """Generate sample transaction data with realistic patterns."""
    np.random.seed(42)

    # Generate timestamps over dynamic days with hourly patterns
    base_date = datetime(2026, 3, 1)
    hours = np.random.choice(range(24), n_records, p=[
        0.02, 0.01, 0.01, 0.01, 0.01, 0.02,  # 00-05: Night (low)
        0.03, 0.04, 0.05, 0.06, 0.06, 0.05,  # 06-11: Morning ramp
        0.05, 0.04, 0.05, 0.06, 0.06, 0.05,  # 12-17: Afternoon
        0.06, 0.07, 0.07, 0.06, 0.04, 0.02,  # 18-23: Evening peak
    ])

    timestamps = [
        base_date.replace(
            day=(i % days) + 1,
            hour=int(h),
            minute=np.random.randint(0, 60),
            second=np.random.randint(0, 60)
        )
        for i, h in enumerate(hours)
    ]

    # Status with higher failure rate during peak hours
    status = []
    for h in hours:
        if h in [9, 10, 14, 15, 19]:  # Peak hours have slightly higher failure
            status.append(np.random.choice(['SUCCESS', 'FAILURE'], p=[0.92, 0.08]))
        else:
            status.append(np.random.choice(['SUCCESS', 'FAILURE'], p=[0.97, 0.03]))

    return pd.DataFrame({
        'transaction_id': range(1, n_records + 1),
        'timestamp': timestamps,
        'amount': np.random.uniform(10, 5000, n_records).round(2),
        'status': status
    })


def extract_hour(df, timestamp_col='timestamp'):
    """Extract hour from timestamp column."""
    df['hour'] = pd.to_datetime(df[timestamp_col]).dt.hour
    return df


def calculate_transactions_per_hour(df):
    """Calculate transaction count per hour."""
    return df.groupby('hour').size().to_dict()


def calculate_failure_rate_per_hour(df):
    """Calculate failure rate percentage per hour."""
    hourly_stats = df.groupby('hour').agg(
        total=('status', 'count'),
        failures=('status', lambda x: (x == 'FAILURE').sum())
    )
    hourly_stats['failure_rate'] = (hourly_stats['failures'] / hourly_stats['total'] * 100).round(2)
    return hourly_stats[['total', 'failures', 'failure_rate']].to_dict('index')


def identify_peak_hours(df, top_n=5):
    """Identify top N peak hours by transaction volume."""
    tx_per_hour = calculate_transactions_per_hour(df)
    sorted_hours = sorted(tx_per_hour.items(), key=lambda x: x[1], reverse=True)

    peak_info = []
    total_tx = sum(tx_per_hour.values())

    for hour, count in sorted_hours[:top_n]:
        pct = (count / total_tx * 100)
        peak_info.append({
            'hour': hour,
            'hour_label': f"{hour:02d}:00",
            'transactions': count,
            'percentage_of_total': round(pct, 2)
        })

    return peak_info


def visualize_peak_analysis(df, save_path='peak_analysis_report.png'):
    """Create visualization dashboard for peak load analysis."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('Peak Load Analysis Dashboard', fontsize=16, fontweight='bold')

    # 1. Transactions per hour
    tx_per_hour = calculate_transactions_per_hour(df)
    hours = list(range(24))
    tx_counts = [tx_per_hour.get(h, 0) for h in hours]

    ax1 = axes[0, 0]
    bars = ax1.bar(hours, tx_counts, color='steelblue', alpha=0.8)
    ax1.set_xlabel('Hour of Day')
    ax1.set_ylabel('Number of Transactions')
    ax1.set_title('Transactions per Hour')
    ax1.set_xticks(hours)
    ax1.grid(axis='y', alpha=0.3)

    # Highlight peak hours
    peak_hours = [p['hour'] for p in identify_peak_hours(df, top_n=3)]
    for i, bar in enumerate(bars):
        if i in peak_hours:
            bar.set_color('coral')
            bar.set_alpha(0.9)

    # 2. Failure rate per hour
    failure_stats = calculate_failure_rate_per_hour(df)
    failure_rates = [failure_stats.get(h, {}).get('failure_rate', 0) for h in hours]

    ax2 = axes[0, 1]
    ax2.plot(hours, failure_rates, marker='o', color='darkred', linewidth=2, markersize=6)
    ax2.set_xlabel('Hour of Day')
    ax2.set_ylabel('Failure Rate (%)')
    ax2.set_title('Failure Rate per Hour')
    ax2.set_xticks(hours)
    ax2.set_ylim(0, max(failure_rates) * 1.2)
    ax2.grid(alpha=0.3)
    ax2.axhline(y=np.mean(failure_rates), color='gray', linestyle='--', label=f'Average: {np.mean(failure_rates):.2f}%')
    ax2.legend()

    # 3. Peak hours comparison
    peak_info = identify_peak_hours(df, top_n=5)
    peak_labels = [p['hour_label'] for p in peak_info]
    peak_values = [p['transactions'] for p in peak_info]

    ax3 = axes[1, 0]
    bars3 = ax3.barh(peak_labels, peak_values, color='seagreen', alpha=0.8)
    ax3.set_xlabel('Number of Transactions')
    ax3.set_title('Top 5 Peak Hours by Volume')
    ax3.invert_yaxis()
    for i, v in enumerate(peak_values):
        ax3.text(v + max(peak_values) * 0.01, i, f'{v:,}', va='center')

    # 4. Load distribution heatmap style
    ax4 = axes[1, 1]
    load_matrix = np.array(tx_counts).reshape(24, 1)
    im = ax4.imshow(load_matrix, aspect='auto', cmap='YlOrRd')
    ax4.set_xlabel('Load Intensity')
    ax4.set_ylabel('Hour of Day')
    ax4.set_title('24-Hour Load Distribution')
    ax4.set_yticks(range(24))
    ax4.set_yticklabels([f'{h:02d}:00' for h in range(24)])
    ax4.set_xticks([])
    plt.colorbar(im, ax=ax4, label='Transaction Count')

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Visualization saved to: {save_path}")
    return save_path


def generate_business_insights(df):
    """Generate business-focused insights from the analysis."""
    print("\n" + "=" * 70)
    print("PEAK LOAD ANALYSIS - BUSINESS INSIGHTS REPORT")
    print("=" * 70)

    # Transaction volume insights
    tx_per_hour = calculate_transactions_per_hour(df)
    total_tx = sum(tx_per_hour.values())
    avg_per_hour = total_tx / 24

    peak_hours = identify_peak_hours(df, top_n=5)
    lowest_hours = identify_peak_hours(df, top_n=5)
    lowest_hours.reverse()

    print("\n1. TRAFFIC PATTERNS")
    print("-" * 40)

    if peak_hours:
        peak_times = ", ".join([f"{p['hour']:02d}:00" for p in peak_hours[:3]])
        peak_volume = sum(p['transactions'] for p in peak_hours[:3])
        peak_pct = sum(p['percentage_of_total'] for p in peak_hours[:3])
        print(f"   Peak Period: {peak_times}")
        print(f"   Volume: {peak_volume:,} transactions ({peak_pct:.1f}% of daily traffic)")
        print(f"   Recommendation: Ensure maximum capacity during these hours")

    print("\n2. CAPACITY PLANNING")
    print("-" * 40)
    max_hour = max(tx_per_hour, key=tx_per_hour.get)
    min_hour = min(tx_per_hour, key=tx_per_hour.get)
    ratio = tx_per_hour[max_hour] / max(tx_per_hour[min_hour], 1)
    print(f"   Peak hour ({max_hour:02d}:00): {tx_per_hour[max_hour]:,} transactions")
    print(f"   Lowest hour ({min_hour:02d}:00): {tx_per_hour.get(min_hour, 0):,} transactions")
    print(f"   Peak-to-valley ratio: {ratio:.1f}x")
    print(f"   Insight: Infrastructure must handle {ratio:.1f}x load variation")

    # Failure rate insights
    failure_stats = calculate_failure_rate_per_hour(df)
    failure_rates = {h: stats['failure_rate'] for h, stats in failure_stats.items()}
    avg_failure_rate = np.mean(list(failure_rates.values()))
    max_failure_hour = max(failure_rates, key=failure_rates.get)

    print("\n3. RELIABILITY ANALYSIS")
    print("-" * 40)
    print(f"   Average failure rate: {avg_failure_rate:.2f}%")
    print(f"   Highest failure hour: {max_failure_hour:02d}:00 ({failure_rates[max_failure_hour]:.2f}%)")

    if failure_rates[max_failure_hour] > avg_failure_rate * 1.5:
        print(f"   WARNING: Failure rate at {max_failure_hour:02d}:00 is significantly elevated")
        print(f"   Action: Investigate system stress during this hour")

    # Cost optimization opportunities
    print("\n4. COST OPTIMIZATION OPPORTUNITIES")
    print("-" * 40)
    low_traffic_hours = [h for h, count in tx_per_hour.items() if count < avg_per_hour * 0.5]
    if low_traffic_hours:
        print(f"   Low-traffic window: {min(low_traffic_hours):02d}:00 - {max(low_traffic_hours):02d}:00")
        print(f"   Opportunity: Schedule maintenance, backups, deployments during these hours")
        print(f"   Potential savings: Scale down resources by 50-70% during off-peak")

    # Risk assessment
    print("\n5. RISK ASSESSMENT")
    print("-" * 40)
    high_load_hours = [h for h, count in tx_per_hour.items() if count > avg_per_hour * 1.5]
    print(f"   High-risk hours (>1.5x average): {len(high_load_hours)} hours/day")
    if high_load_hours:
        print(f"   Hours: {', '.join([f'{h:02d}:00' for h in sorted(high_load_hours)])}")
        print(f"   Recommendation: Redundancy and auto-scaling critical during these periods")

    print("\n" + "=" * 70)
    print("KEY TAKEAWAYS FOR MANAGEMENT")
    print("=" * 70)
    print(f"   1. Peak traffic occurs at {peak_hours[0]['hour']:02d}:00 with {peak_hours[0]['transactions']:,} transactions")
    print(f"   2. System experiences {avg_failure_rate:.2f}% average failure rate")
    print(f"   3. Load varies {ratio:.1f}x between peak and off-peak hours")
    print(f"   4. Infrastructure should be sized for {tx_per_hour[max_hour]:,} transactions/hour")
    print("=" * 70 + "\n")


def main(days=30):
    """Run complete peak hour analysis."""
    print(f"Starting Peak Load Analysis (Days: {days})...")

    # Generate or load data
    df = generate_sample_data(10000, days=days)
    print(f"Loaded {len(df):,} transactions")

    # Extract hour
    df = extract_hour(df)

    # Run analysis
    print("\nCalculating metrics...")
    tx_per_hour = calculate_transactions_per_hour(df)
    failure_stats = calculate_failure_rate_per_hour(df)
    peak_hours = identify_peak_hours(df)

    # Display quick summary
    print("\nQuick Summary:")
    print(f"  Total transactions: {len(df):,}")
    print(f"  Peak hour: {peak_hours[0]['hour']:02d}:00 ({peak_hours[0]['transactions']:,} tx)")
    print(f"  Average failure rate: {np.mean([s['failure_rate'] for s in failure_stats.values()]):.2f}%")

    # Generate visualization
    visualize_peak_analysis(df)

    # Generate business insights
    generate_business_insights(df)

    return df


if __name__ == "__main__":
    main()
