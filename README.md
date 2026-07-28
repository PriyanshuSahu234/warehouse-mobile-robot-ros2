# Warehouse Mobile Robot — ROS2 Humble

An autonomous warehouse mobile robot built using ROS2 Humble with full 
navigation, SLAM, sensor fusion, and health monitoring capabilities.  
Developed during a 6-month internship at **Kody TechnoLab, Ahmedabad** (Jan–Jul 2026).

---

## Demo

> Add a GIF or screenshot of the robot navigating in Gazebo here

---

## Features

- Autonomous navigation using **Nav2 stack**
- **AMCL** localization on pre-built maps
- **Cartographer SLAM** for real-time map building
- **EKF-based sensor fusion** of odometry and IMU data
- **LiDAR** integration for obstacle detection
- Custom Python nodes for robot health monitoring
- **Battery monitoring** and emergency stop system
- **Gazebo simulation** with custom world and models
- **RViz** visualization and lifecycle node management

---

## System Architecture

```
ros2_ws/src/
│
├── warehouse_robot/              # Core robot nodes
│   ├── battery_monitor.py        # Battery state monitoring
│   ├── health_monitor.py         # Robot health diagnostics
│   ├── emergency_stop.py         # Safety stop system
│   ├── dashboard_node.py         # Status dashboard
│   └── robot_node.py             # Main robot node
│
├── my_robot_description/         # URDF/Xacro robot model
├── my_robot_bringup/             # Launch files and Gazebo world
├── my_robot_navigation/          # Nav2 config and maps
├── my_robot_cartographer/        # SLAM config and saved maps
├── warehouse_robot_msgs/         # Custom ROS2 messages and actions
└── ros_nodes_pkg/                # QoS utilities
```


---

## Tech Stack

| Technology | Purpose |
|---|---|
| ROS2 Humble | Robot middleware |
| Nav2 | Autonomous navigation |
| AMCL | Localization on existing map |
| Cartographer | SLAM map building |
| EKF (robot_localization) | Sensor fusion |
| LiDAR | Obstacle detection |
| Gazebo | Simulation |
| RViz | Visualization |
| Python | Custom nodes |
| URDF/Xacro | Robot model |

---

## Custom ROS2 Nodes

| Node | Purpose |
|---|---|
| `battery_monitor.py` | Monitors battery level and publishes warnings |
| `health_monitor.py` | Tracks robot system health in real time |
| `emergency_stop.py` | Triggers safety stop on critical events |
| `dashboard_node.py` | Central status dashboard |
| `robot_node.py` | Main robot control node |

---

## Navigation Stack

- **Global Planner** — NavFn planner for global path planning
- **Local Planner** — DWB controller with tuned critics
- **Costmaps** — Static + obstacle + inflation layers
- **Parameters tuned** — Inflation radius, footprint, 
  DWB critics (PathAlign, ObstacleFootprint, GoalAlign)

---

## Maps

Pre-built maps of the warehouse environment are included:
- `my_robot_navigation/maps/` — Nav2 compatible maps
- `my_robot_cartographer/maps/` — Cartographer generated maps

---

## How to Run

### 1. Build the workspace
```bash
cd ~/ros2_ws
colcon build
source install/setup.bash
```

### 2. Launch Gazebo simulation
```bash
ros2 launch my_robot_bringup my_robot_gazebo.launch.py
```

### 3. Launch SLAM
```bash
ros2 launch my_robot_cartographer cartographer.launch.py
```

### 4. Launch Navigation
```bash
ros2 launch my_robot_navigation nav2.launch.py
```

---

## Requirements

- ROS2 Humble
- Nav2
- Cartographer ROS
- robot_localization (EKF)
- Gazebo Fortress/Ignition
- Python 3.10+

---

## Internship Details

- **Company:** Kody TechnoLab, Ahmedabad
- **Role:** Robot Trainee Intern
- **Duration:** January 2026 – July 2026
