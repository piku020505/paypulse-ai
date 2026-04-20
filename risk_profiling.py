"""
User Risk Profiling System

Classifies users into risk tiers based on transaction failure history.
Helps fintech companies identify and manage high-risk accounts.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime, timedelta


def generate_sample_data(n_users=1000, n_transactions=50000):
    """Generate sample transaction data with user-specific patterns."""
    np.random.seed(42)

    # Generate user IDs with varying risk profiles
    user_ids = [f"USER_{i:05d}" for i in range(1, n_users + 1)]

    # Assign risk profiles to users (most are low risk, few are high risk)
    user_risk_profile = {}
    for uid in user_ids:
        rand = np.random.random()
        if rand < 0.70:
            user_risk_profile[uid] = 'low'    # 70% low risk
        elif rand < 0.90:
            user_risk_profile[uid] = 'medium' # 20% medium risk
        else:
            user_risk_profile[uid] = 'high'   # 10% high risk

    # Failure rates by risk profile
    failure_rates = {
        'low': 0.02,    # 2% failure rate
        'medium': 0.15, # 15% failure rate
        'high': 0.45,   # 45% failure rate
    }

    # Generate transactions
    transactions = []
    base_date = datetime(2026, 3, 1)

    for i in range(n_transactions):
        uid = np.random.choice(user_ids)
        risk = user_risk_profile[uid]
        failure_rate = failure_rates[risk]

        # Generate timestamp over 90 days
        days_offset = np.random.randint(0, 90)
        timestamp = base_date + timedelta(days=days_offset, hours=np.random.randint(0, 24),
                                          minutes=np.random.randint(0, 60))

        is_failure = np.random.random() < failure_rate
        status = 'FAILURE' if is_failure else 'SUCCESS'

        transactions.append({
            'transaction_id': i + 1,
            'user_id': uid,
            'timestamp': timestamp,
            'amount': np.random.uniform(10, 10000, 1).round(2)[0],
            'status': status,
            'app': np.random.choice(['gpay', 'phonepe', 'paytm'])
        })

    return pd.DataFrame(transactions), user_risk_profile


def calculate_user_failure_rate(df):
    """Calculate failure rate for each user."""
    user_stats = df.groupby('user_id').agg(
        total_transactions=('status', 'count'),
        failures=('status', lambda x: (x == 'FAILURE').sum()),
        successes=('status', lambda x: (x == 'SUCCESS').sum())
    )
    user_stats['failure_rate'] = (user_stats['failures'] / user_stats['total_transactions'] * 100).round(2)
    return user_stats


def classify_user_risk(df):
    """
    Classify users into risk tiers based on failure rate.

    Risk Classification Rules:
    - Low Risk:    failure_rate < 10%
    - Medium Risk: failure_rate >= 10% and < 30%
    - High Risk:   failure_rate >= 30%
    """
    user_stats = calculate_user_failure_rate(df)

    def get_risk_tier(failure_rate):
        if failure_rate < 10:
            return 'Low Risk'
        elif failure_rate < 30:
            return 'Medium Risk'
        else:
            return 'High Risk'

    user_stats['risk_tier'] = user_stats['failure_rate'].apply(get_risk_tier)

    return user_stats


def calculate_risk_score(df):
    """
    Calculate risk score (0-100) for each user.

    Risk Score Formula:
    - Base: failure_rate * 100
    - Adjusted by transaction volume (more data = more confidence)
    - Minimum 5 transactions required for reliable scoring
    """
    user_stats = calculate_user_failure_rate(df)

    def compute_score(row):
        if row['total_transactions'] < 5:
            return 50  # Neutral score for insufficient data

        # Base score from failure rate (0-100)
        base_score = row['failure_rate']

        # Volume confidence adjustment
        volume_factor = min(1.0, row['total_transactions'] / 20)  # Max confidence at 20+ tx

        # Final score: blend of failure rate and confidence
        risk_score = base_score * volume_factor + 50 * (1 - volume_factor)
        return round(risk_score, 2)

    user_stats['risk_score'] = user_stats.apply(compute_score, axis=1)

    # Add risk tier classification
    def get_risk_tier(failure_rate):
        if failure_rate < 10:
            return 'Low Risk'
        elif failure_rate < 30:
            return 'Medium Risk'
        else:
            return 'High Risk'

    user_stats['risk_tier'] = user_stats['failure_rate'].apply(get_risk_tier)

    return user_stats


def add_risk_columns_to_dataframe(df):
    """Add risk_tier and risk_score columns to the original transaction dataframe."""
    user_risk_data = calculate_risk_score(df)

    # Merge back to original dataframe
    df_with_risk = df.merge(
        user_risk_data[['failure_rate', 'risk_tier', 'risk_score']],
        left_on='user_id',
        right_index=True,
        how='left'
    )

    return df_with_risk


def get_risk_distribution(df):
    """Get count of users in each risk tier."""
    user_risk = classify_user_risk(df)
    return user_risk['risk_tier'].value_counts().to_dict()


def visualize_risk_profiling(df, save_path='risk_profiling_report.png'):
    """Create visualization dashboard for user risk profiling."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('User Risk Profiling Dashboard', fontsize=16, fontweight='bold')

    user_risk = calculate_risk_score(df)
    risk_dist = get_risk_distribution(df)

    # 1. Risk tier distribution (pie chart)
    ax1 = axes[0, 0]
    tier_order = ['Low Risk', 'Medium Risk', 'High Risk']
    colors = ['#2ecc71', '#f39c12', '#e74c3c']
    values = [risk_dist.get(tier, 0) for tier in tier_order]

    wedges, texts, autotexts = ax1.pie(values, labels=tier_order, autopct='%1.1f%%',
                                        colors=colors, startangle=90, explode=(0.05, 0, 0))
    ax1.set_title('User Distribution by Risk Tier')
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')

    # 2. Risk score distribution (histogram)
    ax2 = axes[0, 1]
    ax2.hist(user_risk['risk_score'], bins=20, color='steelblue', edgecolor='black', alpha=0.8)
    ax2.set_xlabel('Risk Score (0-100)')
    ax2.set_ylabel('Number of Users')
    ax2.set_title('Risk Score Distribution')
    ax2.axvline(x=30, color='green', linestyle='--', linewidth=2, label='Low Risk threshold')
    ax2.axvline(x=70, color='red', linestyle='--', linewidth=2, label='High Risk threshold')
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)

    # 3. Failure rate vs Transaction volume (scatter)
    ax3 = axes[1, 0]
    scatter = ax3.scatter(user_risk['total_transactions'], user_risk['failure_rate'],
                          c=user_risk['risk_score'], cmap='RdYlGn_r', alpha=0.6, s=30)
    ax3.set_xlabel('Total Transactions')
    ax3.set_ylabel('Failure Rate (%)')
    ax3.set_title('Failure Rate vs Transaction Volume')
    ax3.axhline(y=10, color='green', linestyle='--', alpha=0.5)
    ax3.axhline(y=30, color='red', linestyle='--', alpha=0.5)
    plt.colorbar(scatter, ax=ax3, label='Risk Score')
    ax3.grid(alpha=0.3)

    # 4. Risk tier summary stats (bar chart)
    ax4 = axes[1, 1]
    tier_stats = user_risk.groupby('risk_tier').agg(
        user_count=('risk_score', 'count'),
        avg_risk_score=('risk_score', 'mean'),
        avg_failure_rate=('failure_rate', 'mean')
    )

    x = np.arange(len(tier_stats))
    bars = ax4.bar(x, tier_stats['avg_failure_rate'], color=colors, alpha=0.8)
    ax4.set_xlabel('Risk Tier')
    ax4.set_ylabel('Average Failure Rate (%)')
    ax4.set_title('Average Failure Rate by Risk Tier')
    ax4.set_xticks(x)
    ax4.set_xticklabels(tier_stats.index, rotation=15)
    for i, (idx, row) in enumerate(tier_stats.iterrows()):
        ax4.text(i, row['avg_failure_rate'] + 1,
                 f"{row['user_count']} users\n{row['avg_risk_score']:.1f} score",
                 ha='center', fontweight='bold')
    ax4.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()

    print(f"Visualization saved to: {save_path}")
    return save_path


def generate_business_insights(df):
    """Generate business-focused insights from risk profiling."""
    print("\n" + "=" * 70)
    print("USER RISK PROFILING - BUSINESS INSIGHTS REPORT")
    print("=" * 70)

    user_risk = calculate_risk_score(df)
    risk_dist = get_risk_distribution(df)

    total_users = len(user_risk)
    total_transactions = len(df)

    print("\n1. RISK TIER DISTRIBUTION")
    print("-" * 40)
    for tier in ['Low Risk', 'Medium Risk', 'High Risk']:
        count = risk_dist.get(tier, 0)
        pct = (count / total_users * 100)
        print(f"   {tier}: {count:,} users ({pct:.1f}%)")

    print("\n2. RISK SCORE STATISTICS")
    print("-" * 40)
    print(f"   Total users analyzed: {total_users:,}")
    print(f"   Total transactions: {total_transactions:,}")
    print(f"   Average risk score: {user_risk['risk_score'].mean():.2f}")
    print(f"   Median risk score: {user_risk['risk_score'].median():.2f}")
    print(f"   Min risk score: {user_risk['risk_score'].min():.2f}")
    print(f"   Max risk score: {user_risk['risk_score'].max():.2f}")

    print("\n3. HIGH-RISK USER PROFILE")
    print("-" * 40)
    high_risk = user_risk[user_risk['risk_tier'] == 'High Risk']
    if len(high_risk) > 0:
        print(f"   Total high-risk users: {len(high_risk):,}")
        print(f"   Average failure rate: {high_risk['failure_rate'].mean():.2f}%")
        print(f"   Average transactions: {high_risk['total_transactions'].mean():.1f}")
        print(f"   Total failed transactions from high-risk: {high_risk['failures'].sum():,}")

    print("\n4. FINANCIAL IMPACT ASSESSMENT")
    print("-" * 40)
    df_with_risk = add_risk_columns_to_dataframe(df)

    for tier in ['Low Risk', 'Medium Risk', 'High Risk']:
        tier_df = df_with_risk[df_with_risk['risk_tier'] == tier]
        failed_tx = tier_df[tier_df['status'] == 'FAILURE']
        total_amount = failed_tx['amount'].sum()
        print(f"   {tier}: Rs. {total_amount:,.0f} in failed transaction value")

    print("\n5. ACTIONABLE RECOMMENDATIONS")
    print("-" * 40)

    high_risk_count = risk_dist.get('High Risk', 0)
    medium_risk_count = risk_dist.get('Medium Risk', 0)

    print(f"   1. IMMEDIATE ACTION: Review {high_risk_count} high-risk accounts")
    print(f"      - Potential fraud or account compromise")
    print(f"      - Consider temporary transaction limits")

    print(f"\n   2. MONITORING: Track {medium_risk_count} medium-risk users")
    print(f"      - Early intervention can prevent escalation")
    print(f"      - Send account health notifications")

    print(f"\n   3. REVENUE PROTECTION:")
    print(f"      - High-risk users cause disproportionate failures")
    print(f"      - Focus support resources on this segment")

    print(f"\n   4. FRAUD PREVENTION:")
    print(f"      - Users with >40% failure rate may be testing stolen cards")
    print(f"      - Implement velocity checks and step-up authentication")

    print("\n" + "=" * 70)
    print("KEY TAKEAWAYS FOR RISK TEAM")
    print("=" * 70)
    print(f"   1. {risk_dist.get('High Risk', 0):,} users classified as High Risk")
    print(f"   2. High-risk users account for {high_risk['failures'].sum():,} failed transactions")
    print(f"   3. Average high-risk failure rate: {high_risk['failure_rate'].mean():.2f}%")
    print(f"   4. Recommended: Implement real-time risk scoring at transaction time")
    print("=" * 70 + "\n")


def main():
    """Run complete user risk profiling analysis."""
    print("Starting User Risk Profiling...")

    df, true_risk_profiles = generate_sample_data(n_users=1000, n_transactions=50000)
    print(f"Loaded {len(df):,} transactions from {df['user_id'].nunique()} users")

    # Add risk columns
    print("\nCalculating risk metrics...")
    df_with_risk = add_risk_columns_to_dataframe(df)

    # Display sample
    print("\nSample data with risk columns:")
    print(df_with_risk[['user_id', 'status', 'failure_rate', 'risk_tier', 'risk_score']].head(10))

    # Show risk distribution
    risk_dist = get_risk_distribution(df)
    print(f"\nRisk Distribution: {risk_dist}")

    # Generate visualization
    visualize_risk_profiling(df)

    # Generate business insights
    generate_business_insights(df)

    return df_with_risk


if __name__ == "__main__":
    main()
