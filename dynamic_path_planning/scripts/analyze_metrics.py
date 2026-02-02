#!/usr/bin/env python3
"""
Enhanced Metrics Analyzer for MPPI vs TEB Comparison
Generates comparison report and visualizations
"""
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import argparse
from datetime import datetime


def get_default_log_dir():
    """Get the default log directory relative to this script"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(script_dir), 'log')


def load_benchmark_results(log_dir):
    """Load benchmark results CSV"""
    results_file = os.path.join(log_dir, 'benchmark_results.csv')
    if not os.path.exists(results_file):
        print(f"No benchmark results found at: {results_file}")
        print("Please run benchmark_runner.py first.")
        return None
    return pd.read_csv(results_file)


def generate_comparison_stats(df):
    """Generate comparison statistics between MPPI and TEB"""
    stats = {}
    
    for algo in ['mppi', 'teb']:
        algo_df = df[df['Algorithm'] == algo]
        if len(algo_df) == 0:
            continue
            
        stats[algo] = {
            'trials': len(algo_df),
            'success_rate': algo_df['success'].mean() * 100,
            'avg_time_to_goal': algo_df['time_to_goal'].mean(),
            'std_time_to_goal': algo_df['time_to_goal'].std(),
            'avg_path_length': algo_df['total_path_length'].mean(),
            'std_path_length': algo_df['total_path_length'].std(),
            'avg_planning_time': algo_df['planning_time_ms'].mean(),
            'std_planning_time': algo_df['planning_time_ms'].std(),
            'avg_min_obstacle_dist': algo_df['distance_to_pedestrian_min'].mean(),
            'min_obstacle_dist': algo_df['distance_to_pedestrian_min'].min(),
            'avg_angular_jitter': algo_df['angular_jitter_rad'].mean(),
            'std_angular_jitter': algo_df['angular_jitter_rad'].std(),
            'avg_cpu': algo_df['avg_cpu_percent'].mean() if 'avg_cpu_percent' in algo_df.columns else 0,
        }
    
    return stats


def create_comparison_plots(df, output_dir):
    """Create comparison visualizations"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    mppi_df = df[df['Algorithm'] == 'mppi']
    teb_df = df[df['Algorithm'] == 'teb']
    
    if len(mppi_df) == 0 or len(teb_df) == 0:
        print("Need both MPPI and TEB data for comparison plots")
        return
    
    # Set style
    plt.style.use('seaborn-v0_8-darkgrid') if 'seaborn-v0_8-darkgrid' in plt.style.available else None
    
    # Figure 1: Box plots for key metrics
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle('MPPI vs TEB Algorithm Comparison', fontsize=16, fontweight='bold')
    
    metrics = [
        ('time_to_goal', 'Time to Goal (s)', axes[0, 0]),
        ('total_path_length', 'Path Length (m)', axes[0, 1]),
        ('planning_time_ms', 'Planning Time (ms)', axes[0, 2]),
        ('distance_to_pedestrian_min', 'Min Obstacle Distance (m)', axes[1, 0]),
        ('angular_jitter_rad', 'Angular Jitter (rad)', axes[1, 1]),
    ]
    
    for metric, title, ax in metrics:
        data = [mppi_df[metric].dropna(), teb_df[metric].dropna()]
        bp = ax.boxplot(data, labels=['MPPI', 'TEB'], patch_artist=True)
        bp['boxes'][0].set_facecolor('#3498db')
        bp['boxes'][1].set_facecolor('#e74c3c')
        ax.set_ylabel(title)
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
    
    # Success rate bar chart
    ax = axes[1, 2]
    success_rates = [mppi_df['success'].mean() * 100, teb_df['success'].mean() * 100]
    bars = ax.bar(['MPPI', 'TEB'], success_rates, color=['#3498db', '#e74c3c'])
    ax.set_ylabel('Success Rate (%)')
    ax.set_title('Success Rate')
    ax.set_ylim(0, 105)
    for bar, rate in zip(bars, success_rates):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2, 
                f'{rate:.1f}%', ha='center', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'comparison_boxplots.png'), dpi=150, bbox_inches='tight')
    plt.close()
    
    # Figure 2: Trial-by-trial comparison
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    fig.suptitle('Trial-by-Trial Performance', fontsize=14, fontweight='bold')
    
    trial_metrics = [
        ('time_to_goal', 'Time to Goal (s)', axes[0, 0]),
        ('total_path_length', 'Path Length (m)', axes[0, 1]),
        ('planning_time_ms', 'Planning Time (ms)', axes[1, 0]),
        ('distance_to_pedestrian_min', 'Min Obstacle Distance (m)', axes[1, 1]),
    ]
    
    for metric, title, ax in trial_metrics:
        trials_mppi = range(1, len(mppi_df) + 1)
        trials_teb = range(1, len(teb_df) + 1)
        ax.plot(trials_mppi, mppi_df[metric].values, 'o-', label='MPPI', color='#3498db', linewidth=2, markersize=8)
        ax.plot(trials_teb, teb_df[metric].values, 's-', label='TEB', color='#e74c3c', linewidth=2, markersize=8)
        ax.set_xlabel('Trial')
        ax.set_ylabel(title)
        ax.set_title(title)
        ax.legend()
        ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'trial_comparison.png'), dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"Plots saved to: {output_dir}")


def generate_report(stats, output_path):
    """Generate a markdown report"""
    report_lines = [
        "# Navigation Algorithm Evaluation Report",
        f"\n**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "\n---\n",
        "## Executive Summary\n",
        "This report compares the performance of **MPPI** (Model Predictive Path Integral) and ",
        "**TEB** (Timed Elastic Band) local planners for autonomous navigation in a simulated ",
        "environment with static and dynamic obstacles (moving pedestrians).\n",
        "\n## Test Configuration\n",
        "- **Test Environment**: 16m x 16m bounded area",
        "- **Static Obstacles**: Walls, narrow passages, zigzag corridor, pillars, L-shape",
        "- **Dynamic Obstacles**: 4 pedestrians with various movement patterns",
        "- **Navigation Goal**: From (-4, -4) to (4, 4)",
        "\n---\n",
        "## Results Summary\n",
    ]
    
    if 'mppi' in stats and 'teb' in stats:
        mppi = stats['mppi']
        teb = stats['teb']
        
        report_lines.extend([
            "| Metric | MPPI | TEB | Better |",
            "|--------|------|-----|--------|",
            f"| **Trials** | {mppi['trials']} | {teb['trials']} | - |",
            f"| **Success Rate** | {mppi['success_rate']:.1f}% | {teb['success_rate']:.1f}% | {'MPPI' if mppi['success_rate'] > teb['success_rate'] else 'TEB' if teb['success_rate'] > mppi['success_rate'] else 'Tie'} |",
            f"| **Avg Time to Goal** | {mppi['avg_time_to_goal']:.2f} ± {mppi['std_time_to_goal']:.2f}s | {teb['avg_time_to_goal']:.2f} ± {teb['std_time_to_goal']:.2f}s | {'MPPI' if mppi['avg_time_to_goal'] < teb['avg_time_to_goal'] else 'TEB'} |",
            f"| **Avg Path Length** | {mppi['avg_path_length']:.2f} ± {mppi['std_path_length']:.2f}m | {teb['avg_path_length']:.2f} ± {teb['std_path_length']:.2f}m | {'MPPI' if mppi['avg_path_length'] < teb['avg_path_length'] else 'TEB'} |",
            f"| **Avg Planning Time** | {mppi['avg_planning_time']:.2f}ms | {teb['avg_planning_time']:.2f}ms | {'MPPI' if mppi['avg_planning_time'] < teb['avg_planning_time'] else 'TEB'} |",
            f"| **Min Obstacle Distance** | {mppi['min_obstacle_dist']:.3f}m | {teb['min_obstacle_dist']:.3f}m | {'MPPI' if mppi['min_obstacle_dist'] > teb['min_obstacle_dist'] else 'TEB'} |",
            f"| **Angular Jitter** | {mppi['avg_angular_jitter']:.4f} rad | {teb['avg_angular_jitter']:.4f} rad | {'MPPI' if mppi['avg_angular_jitter'] < teb['avg_angular_jitter'] else 'TEB'} |",
        ])
        
        report_lines.extend([
            "\n---\n",
            "## Detailed Analysis\n",
            "### Navigation Efficiency\n",
        ])
        
        if mppi['avg_time_to_goal'] < teb['avg_time_to_goal']:
            diff_pct = (teb['avg_time_to_goal'] - mppi['avg_time_to_goal']) / teb['avg_time_to_goal'] * 100
            report_lines.append(f"MPPI achieved **{diff_pct:.1f}% faster** navigation time compared to TEB.\n")
        else:
            diff_pct = (mppi['avg_time_to_goal'] - teb['avg_time_to_goal']) / mppi['avg_time_to_goal'] * 100
            report_lines.append(f"TEB achieved **{diff_pct:.1f}% faster** navigation time compared to MPPI.\n")
        
        report_lines.extend([
            "### Safety Performance\n",
        ])
        
        if mppi['min_obstacle_dist'] > teb['min_obstacle_dist']:
            report_lines.append(f"MPPI maintained a **safer minimum distance** ({mppi['min_obstacle_dist']:.3f}m) from obstacles compared to TEB ({teb['min_obstacle_dist']:.3f}m).\n")
        else:
            report_lines.append(f"TEB maintained a **safer minimum distance** ({teb['min_obstacle_dist']:.3f}m) from obstacles compared to MPPI ({mppi['min_obstacle_dist']:.3f}m).\n")
        
        report_lines.extend([
            "### Trajectory Smoothness\n",
        ])
        
        if mppi['avg_angular_jitter'] < teb['avg_angular_jitter']:
            report_lines.append(f"MPPI produced **smoother trajectories** with less angular jitter ({mppi['avg_angular_jitter']:.4f} rad vs {teb['avg_angular_jitter']:.4f} rad).\n")
        else:
            report_lines.append(f"TEB produced **smoother trajectories** with less angular jitter ({teb['avg_angular_jitter']:.4f} rad vs {mppi['avg_angular_jitter']:.4f} rad).\n")
        
        report_lines.extend([
            "\n---\n",
            "## Conclusions\n",
        ])
        
        # Count wins
        mppi_wins = 0
        teb_wins = 0
        if mppi['success_rate'] > teb['success_rate']: mppi_wins += 1
        elif teb['success_rate'] > mppi['success_rate']: teb_wins += 1
        if mppi['avg_time_to_goal'] < teb['avg_time_to_goal']: mppi_wins += 1
        else: teb_wins += 1
        if mppi['avg_path_length'] < teb['avg_path_length']: mppi_wins += 1
        else: teb_wins += 1
        if mppi['min_obstacle_dist'] > teb['min_obstacle_dist']: mppi_wins += 1
        else: teb_wins += 1
        if mppi['avg_angular_jitter'] < teb['avg_angular_jitter']: mppi_wins += 1
        else: teb_wins += 1
        
        if mppi_wins > teb_wins:
            report_lines.append(f"Based on the evaluation metrics, **MPPI outperformed TEB** in {mppi_wins} out of 5 categories.\n")
        elif teb_wins > mppi_wins:
            report_lines.append(f"Based on the evaluation metrics, **TEB outperformed MPPI** in {teb_wins} out of 5 categories.\n")
        else:
            report_lines.append("Both algorithms showed **comparable performance** across the evaluation metrics.\n")
    
    else:
        report_lines.append("*Incomplete data - need both MPPI and TEB results for comparison*\n")
        for algo, data in stats.items():
            report_lines.extend([
                f"\n### {algo.upper()} Results\n",
                f"- Trials: {data['trials']}",
                f"- Success Rate: {data['success_rate']:.1f}%",
                f"- Avg Time to Goal: {data['avg_time_to_goal']:.2f}s",
                f"- Avg Path Length: {data['avg_path_length']:.2f}m",
            ])
    
    report_lines.extend([
        "\n---\n",
        "## Appendix\n",
        "### Files Generated\n",
        "- `benchmark_results.csv` - Raw trial data",
        "- `comparison_boxplots.png` - Statistical comparison visualization",
        "- `trial_comparison.png` - Trial-by-trial performance",
        "- `*_timeseries.csv` - Detailed trajectory data per trial",
    ])
    
    with open(output_path, 'w') as f:
        f.write('\n'.join(report_lines))
    
    print(f"Report saved to: {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Analyze MPPI vs TEB benchmark results')
    parser.add_argument('--log_dir', type=str, default=None, 
                       help='Directory containing benchmark logs')
    args = parser.parse_args()
    
    log_dir = args.log_dir if args.log_dir else get_default_log_dir()
    print(f"Analyzing results from: {log_dir}")
    
    # Load data
    df = load_benchmark_results(log_dir)
    if df is None:
        return
    
    print("\n=== Raw Data ===")
    print(df.to_string())
    
    # Generate statistics
    stats = generate_comparison_stats(df)
    
    print("\n=== Statistics Summary ===")
    for algo, data in stats.items():
        print(f"\n{algo.upper()}:")
        for key, value in data.items():
            if isinstance(value, float):
                print(f"  {key}: {value:.4f}")
            else:
                print(f"  {key}: {value}")
    
    # Create plots
    plots_dir = os.path.join(log_dir, 'plots')
    create_comparison_plots(df, plots_dir)
    
    # Generate report
    report_path = os.path.join(log_dir, 'evaluation_report.md')
    generate_report(stats, report_path)
    
    print("\n=== Analysis Complete ===")
    print(f"Results saved to: {log_dir}")


if __name__ == '__main__':
    main()
