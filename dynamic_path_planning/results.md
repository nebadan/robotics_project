# Benchmark Results

## Test Configuration
- **World**: dynamic_test.world
- **Trials per algorithm**: 5
- **Start Position**: (-4, -4)
- **Goal Position**: (4, 4)
- **Dynamic Obstacle**: Pedestrian crossing horizontally

## Results Table

| Algorithm | Trial | Path Length (m) | Time to Goal (s) | Min Distance to Pedestrian (m) | Angular Jitter (rad) | CPU (%) | Success |
|-----------|-------|-----------------|------------------|-------------------------------|---------------------|---------|---------|
| MPPI | 1 | - | - | - | - | - | - |
| MPPI | 2 | - | - | - | - | - | - |
| MPPI | 3 | - | - | - | - | - | - |
| MPPI | 4 | - | - | - | - | - | - |
| MPPI | 5 | - | - | - | - | - | - |
| TEB | 1 | - | - | - | - | - | - |
| TEB | 2 | - | - | - | - | - | - |
| TEB | 3 | - | - | - | - | - | - |
| TEB | 4 | - | - | - | - | - | - |
| TEB | 5 | - | - | - | - | - | - |

## Summary Statistics

| Metric | MPPI (Mean ± Std) | TEB (Mean ± Std) |
|--------|-------------------|------------------|
| Path Length | - | - |
| Time to Goal | - | - |
| Min Pedestrian Distance | - | - |
| Angular Jitter | - | - |
| CPU Usage | - | - |
| Success Rate | - | - |

## Notes

*Run the benchmarks to populate this table:*
```bash
# Terminal 1: Start simulation
ros2 launch dynamic_path_planning simulation.launch.py world:=dynamic_test.world

# Terminal 2: Start metrics logger
ros2 run dynamic_path_planning metrics_logger.py

# Terminal 3: Run MPPI benchmark
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=mppi
ros2 run dynamic_path_planning benchmark_runner.py --algorithm mppi

# Terminal 4: Run TEB benchmark  
ros2 launch dynamic_path_planning navigation.launch.py algorithm:=teb
ros2 run dynamic_path_planning benchmark_runner.py --algorithm teb
```

Results are logged to `dynamic_path_planning/log/benchmark_results.csv`
