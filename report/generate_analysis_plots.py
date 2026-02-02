#!/usr/bin/env python3
"""
Generate analysis plots for MPPI vs DWB algorithm comparison.
This script reads the time series data from the benchmark logs and generates
publication-quality plots for the LaTeX report.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# Set the style for publication-quality plots
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['legend.fontsize'] = 9
plt.rcParams['figure.dpi'] = 150

# Paths
LOG_DIR = '../dynamic_path_planning/log'
OUTPUT_DIR = './figures'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Load the time series data
print("Loading time series data...")
mppi_df = pd.read_csv(os.path.join(LOG_DIR, 'mppi_test_1_timeseries.csv'))
dwb_df = pd.read_csv(os.path.join(LOG_DIR, 'dwb_test_1_timeseries.csv'))

# Load benchmark results
bench_df = pd.read_csv(os.path.join(LOG_DIR, 'benchmark_results.csv'))

# Clean column names (remove potential whitespace)
mppi_df.columns = mppi_df.columns.str.strip()
dwb_df.columns = dwb_df.columns.str.strip()
bench_df.columns = bench_df.columns.str.strip()

print(f"MPPI data points: {len(mppi_df)}")
print(f"DWB data points: {len(dwb_df)}")

# =============================================================================
# Figure 1: Linear Velocity Profile Comparison
# =============================================================================
print("Generating velocity profile plot...")
fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=False)

# Filter for movement phase (when velocity is non-zero)
mppi_moving = mppi_df[mppi_df['V_Lin'].abs() > 1e-6]
dwb_moving = dwb_df[dwb_df['V_Lin'].abs() > 1e-6]

# MPPI velocity
ax1 = axes[0]
ax1.plot(mppi_moving['Time'], mppi_moving['V_Lin'], 'b-', linewidth=0.5, alpha=0.7)
ax1.set_ylabel('Linear Velocity (m/s)')
ax1.set_title('MPPI Controller - Velocity Profile')
ax1.set_xlim([mppi_moving['Time'].min(), mppi_moving['Time'].max()])
ax1.axhline(y=0, color='gray', linestyle='--', linewidth=0.5)
ax1.fill_between(mppi_moving['Time'], 0, mppi_moving['V_Lin'], alpha=0.3)

# DWB velocity
ax2 = axes[1]
ax2.plot(dwb_moving['Time'], dwb_moving['V_Lin'], 'r-', linewidth=0.5, alpha=0.7)
ax2.set_xlabel('Time (s)')
ax2.set_ylabel('Linear Velocity (m/s)')
ax2.set_title('DWB Controller - Velocity Profile')
ax2.set_xlim([dwb_moving['Time'].min(), dwb_moving['Time'].max()])
ax2.axhline(y=0, color='gray', linestyle='--', linewidth=0.5)
ax2.fill_between(dwb_moving['Time'], 0, dwb_moving['V_Lin'], alpha=0.3, color='red')

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'velocity_profiles.pdf'), bbox_inches='tight')
plt.savefig(os.path.join(OUTPUT_DIR, 'velocity_profiles.png'), bbox_inches='tight', dpi=300)
print(f"  Saved: {OUTPUT_DIR}/velocity_profiles.pdf")

# =============================================================================
# Figure 2: Minimum Obstacle Distance Over Time
# =============================================================================
print("Generating obstacle distance plot...")
fig, ax = plt.subplots(figsize=(10, 4))

# Replace inf with NaN for plotting
mppi_obs = mppi_df.copy()
dwb_obs = dwb_df.copy()
mppi_obs.loc[mppi_obs['MinObsDist'] == np.inf, 'MinObsDist'] = np.nan
dwb_obs.loc[dwb_obs['MinObsDist'] == np.inf, 'MinObsDist'] = np.nan

# Downsample for cleaner plot
mppi_sample = mppi_obs.dropna(subset=['MinObsDist']).iloc[::100]
dwb_sample = dwb_obs.dropna(subset=['MinObsDist']).iloc[::50]

ax.plot(mppi_sample['Time'], mppi_sample['MinObsDist'], 'b-', 
        linewidth=1, alpha=0.8, label='MPPI')
ax.plot(dwb_sample['Time'], dwb_sample['MinObsDist'], 'r--', 
        linewidth=1, alpha=0.8, label='DWB')

ax.set_xlabel('Time (s)')
ax.set_ylabel('Minimum Distance to Obstacle (m)')
ax.set_title('Safety Margin: Distance to Nearest Obstacle Over Time')
ax.legend(loc='upper right')
ax.axhline(y=0.5, color='orange', linestyle=':', linewidth=2, label='Safety threshold (0.5m)')
ax.set_ylim([0, 1.5])

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'obstacle_distance.pdf'), bbox_inches='tight')
plt.savefig(os.path.join(OUTPUT_DIR, 'obstacle_distance.png'), bbox_inches='tight', dpi=300)
print(f"  Saved: {OUTPUT_DIR}/obstacle_distance.pdf")

# =============================================================================
# Figure 3: Trajectory Comparison (X-Y Plot)
# =============================================================================
print("Generating trajectory plot...")
fig, ax = plt.subplots(figsize=(8, 8))

# Downsample trajectories for cleaner plot
mppi_traj = mppi_df[['X', 'Y']].dropna().iloc[::50]
dwb_traj = dwb_df[['X', 'Y']].dropna().iloc[::30]

ax.plot(mppi_traj['X'], mppi_traj['Y'], 'b-', linewidth=1.5, alpha=0.7, label='MPPI Path')
ax.plot(dwb_traj['X'], dwb_traj['Y'], 'r--', linewidth=1.5, alpha=0.7, label='DWB Path')

# Mark start and end points
ax.scatter([0], [0], c='green', s=150, marker='o', zorder=5, label='Start')
ax.scatter([mppi_df['X'].iloc[-1]], [mppi_df['Y'].iloc[-1]], c='blue', s=100, marker='x', zorder=5)
ax.scatter([dwb_df['X'].iloc[-1]], [dwb_df['Y'].iloc[-1]], c='red', s=100, marker='x', zorder=5)

ax.set_xlabel('X Position (m)')
ax.set_ylabel('Y Position (m)')
ax.set_title('Navigation Trajectories: MPPI vs DWB')
ax.legend(loc='best')
ax.set_aspect('equal')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'trajectory_comparison.pdf'), bbox_inches='tight')
plt.savefig(os.path.join(OUTPUT_DIR, 'trajectory_comparison.png'), bbox_inches='tight', dpi=300)
print(f"  Saved: {OUTPUT_DIR}/trajectory_comparison.pdf")

# =============================================================================
# Figure 4: Performance Metrics Bar Chart
# =============================================================================
print("Generating performance metrics bar chart...")
fig, axes = plt.subplots(2, 3, figsize=(12, 6))

# Extract metrics from benchmark results
mppi_row = bench_df[bench_df['Algorithm'] == 'mppi'].iloc[0]
dwb_row = bench_df[bench_df['Algorithm'] == 'dwb'].iloc[0]

metrics = {
    'Planning Time\n(ms)': ('planning_time_ms', 'lower is better'),
    'Path Length\n(m)': ('total_path_length', 'lower is better'),
    'Time to Goal\n(s)': ('time_to_goal', 'lower is better'),
    'Angular Jitter\n(rad)': ('angular_jitter_rad', 'lower is better'),
    'Avg CPU\n(%)': ('avg_cpu_percent', 'lower is better'),
    'Min Obstacle\nDist (m)': ('distance_to_pedestrian_min', 'higher is better')
}

colors = ['#3498db', '#e74c3c']  # Blue for MPPI, Red for DWB

for idx, (label, (col, note)) in enumerate(metrics.items()):
    ax = axes.flatten()[idx]
    mppi_val = mppi_row[col]
    dwb_val = dwb_row[col]
    
    x = np.array([0, 1])
    values = [mppi_val, dwb_val]
    
    bars = ax.bar(x, values, color=colors, width=0.6, edgecolor='black', linewidth=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(['MPPI', 'DWB'])
    ax.set_ylabel(label)
    
    # Add value labels on bars
    for bar, val in zip(bars, values):
        height = bar.get_height()
        ax.annotate(f'{val:.2f}',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=8)
    
    # Highlight the better algorithm
    if note == 'lower is better':
        winner_idx = 0 if mppi_val < dwb_val else 1
    else:
        winner_idx = 0 if mppi_val > dwb_val else 1
    bars[winner_idx].set_edgecolor('green')
    bars[winner_idx].set_linewidth(2)

plt.suptitle('Performance Metrics Comparison: MPPI vs DWB', fontsize=14, fontweight='bold')
plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig(os.path.join(OUTPUT_DIR, 'metrics_comparison.pdf'), bbox_inches='tight')
plt.savefig(os.path.join(OUTPUT_DIR, 'metrics_comparison.png'), bbox_inches='tight', dpi=300)
print(f"  Saved: {OUTPUT_DIR}/metrics_comparison.pdf")

# =============================================================================
# Figure 5: Angular Velocity / Smoothness Comparison
# =============================================================================
print("Generating angular velocity plot...")
fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=False)

# MPPI angular velocity
ax1 = axes[0]
ax1.plot(mppi_moving['Time'], mppi_moving['V_Ang'], 'b-', linewidth=0.5, alpha=0.6)
ax1.set_ylabel('Angular Velocity (rad/s)')
ax1.set_title('MPPI Controller - Angular Velocity Profile')
ax1.axhline(y=0, color='gray', linestyle='--', linewidth=0.5)
ax1.set_ylim([-2, 2])

# DWB angular velocity
ax2 = axes[1]
ax2.plot(dwb_moving['Time'], dwb_moving['V_Ang'], 'r-', linewidth=0.5, alpha=0.6)
ax2.set_xlabel('Time (s)')
ax2.set_ylabel('Angular Velocity (rad/s)')
ax2.set_title('DWB Controller - Angular Velocity Profile')
ax2.axhline(y=0, color='gray', linestyle='--', linewidth=0.5)
ax2.set_ylim([-2, 2])

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, 'angular_velocity.pdf'), bbox_inches='tight')
plt.savefig(os.path.join(OUTPUT_DIR, 'angular_velocity.png'), bbox_inches='tight', dpi=300)
print(f"  Saved: {OUTPUT_DIR}/angular_velocity.pdf")

# =============================================================================
# Print Summary Statistics
# =============================================================================
print("\n" + "="*60)
print("PERFORMANCE SUMMARY")
print("="*60)
print(f"\n{'Metric':<30} {'MPPI':>12} {'DWB':>12} {'Winner':>10}")
print("-"*64)
print(f"{'Planning Time (ms)':<30} {mppi_row['planning_time_ms']:>12.2f} {dwb_row['planning_time_ms']:>12.2f} {'DWB':>10}")
print(f"{'Path Length (m)':<30} {mppi_row['total_path_length']:>12.2f} {dwb_row['total_path_length']:>12.2f} {'DWB':>10}")
print(f"{'Time to Goal (s)':<30} {mppi_row['time_to_goal']:>12.2f} {dwb_row['time_to_goal']:>12.2f} {'DWB':>10}")
print(f"{'Angular Jitter (rad)':<30} {mppi_row['angular_jitter_rad']:>12.4f} {dwb_row['angular_jitter_rad']:>12.4f} {'DWB':>10}")
print(f"{'Avg CPU (%)':<30} {mppi_row['avg_cpu_percent']:>12.2f} {dwb_row['avg_cpu_percent']:>12.2f} {'DWB':>10}")
print(f"{'Min Obstacle Distance (m)':<30} {mppi_row['distance_to_pedestrian_min']:>12.4f} {dwb_row['distance_to_pedestrian_min']:>12.4f} {'MPPI':>10}")
print("-"*64)
print("\nAll plots saved to:", OUTPUT_DIR)
print("="*60)
