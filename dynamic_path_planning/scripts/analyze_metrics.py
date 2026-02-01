#!/usr/bin/env python3
import pandas as pd
import matplotlib.pyplot as plt
import glob
import os
import argparse

def main():
    parser = argparse.ArgumentParser(description='Analyze metrics from simulation runs')
    parser.add_argument('--log_dir', type=str, default='/home/neba/dev/ros2_ws/src/robotics_project/dynamic_path_planning/log', help='Directory containing logs')
    args = parser.parse_args()
    
    summary_file = os.path.join(args.log_dir, 'summary_metrics.csv')
    if not os.path.exists(summary_file):
        print(f"No summary file found at {summary_file}")
        return
        
    df = pd.read_csv(summary_file)
    print("Optimization Metrics Summary:")
    print(df)
    
    # Generate Plots
    output_dir = os.path.join(args.log_dir, 'plots')
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    # Bar Chart: Duration by Scenario & Algorithm
    # Assuming 'Scenario' format is '{algorithm}_{scenario_name}'
    df['Algorithm'] = df['Scenario'].apply(lambda x: x.split('_')[0])
    df['Task'] = df['Scenario'].apply(lambda x: '_'.join(x.split('_')[1:]))
    
    # Pivot for plotting
    tasks = df['Task'].unique()
    metrics = ['Duration', 'Distance', 'AvgVelocity', 'MinObstacleDist', 'Smoothness']
    
    for metric in metrics:
        plt.figure(figsize=(10, 6))
        pivot_df = df.pivot(index='Task', columns='Algorithm', values=metric)
        pivot_df.plot(kind='bar')
        plt.title(f'Comparison of {metric}')
        plt.ylabel(metric)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, f'comparison_{metric}.png'))
        plt.close()
        
    print(f"Plots saved to {output_dir}")
    
    # Path Visualization?
    # We would need to read the time-series files
    # timeseries_files = glob.glob(os.path.join(args.log_dir, '*_timeseries.csv'))
    # ...

if __name__ == '__main__':
    main()
