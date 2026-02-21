# PyBullet Simulation: Human-First vs Drone-First EOD Workflow

## Purpose

Simulate and compare two simplified EOD (Explosive Ordnance Disposal) workflows to quantify differences in time-to-assess, exposure risk, and error-driven outcomes using a lightweight physics environment.

## Core Idea

Build a 2D/3D scene in PyBullet where a "drone" performs early reconnaissance and a "ground robot" performs approach and disposal actions, and compare this against a baseline where a "human" must approach first.

## Key Outputs

- Measured time metrics (time to classify, time to neutralize)
- Exposure proxy metrics (minimum distance to device, time spent in risk radius)
- Error sensitivity (reaction delay, control noise, detection failure)
- Plots and a short report summarizing results

---

## Workflow Model (No Branches, Two Modes)

### Mode A: Human-First
```
Threat report -> perimeter -> human approach/inspect -> classify -> robot deploy -> disposal -> area reopen
```

### Mode B: Drone-First (Air-Ground Teaming)
```
Threat report -> perimeter -> drone recon/classify -> robot deploy on safe path -> robot confirm -> disposal -> area reopen
```

---

## 10-15 Hour Build Plan (PyBullet)

### Hour 1: Define the minimum viable simulation
- Decide environment size (e.g., 20m x 20m)
- Define the "device" as a fixed point with a risk radius (e.g., 5m)
- Define agent types: human, drone, ground robot (simple cylinders/boxes)

### Hour 2-3: Build the environment and movement
- PyBullet world + floor + obstacles (boxes, walls)
- Simple kinematic movement controls for each agent (WASD or scripted)
- Collision checks and boundary limits

### Hour 4: Implement sensing (recon)
- Drone "sensor cone" or ray-casts to detect device from distance
- Classification confidence model (simple probability / noise)
- Ground robot confirmation requires closer range than drone (configurable)

### Hour 5: Implement error model
Configurable parameters:
- Reaction delay: add random lag before control changes
- Control error: add gaussian noise to steering/velocity
- Detection failure: chance to miss or misclassify on first scan

### Hour 6: Implement the two workflows
- State machine for Mode A and Mode B
- Clear start/end conditions
- Failure conditions (e.g., entering too close, timeout, collision)

### Hour 7-8: Metrics logging
Log per run:
- Total mission time
- Time to first classification
- Minimum distance to device (human and robot separately)
- Time spent within risk radius
- Collisions / errors / failed mission

### Hour 9-10: Run experiments (batch runs)
- Run 30-100 trials per mode across different error settings
- Save results to CSV

### Hour 11: Graphs
- Bar chart: average mission time by mode
- Line chart: time vs error probability
- Box plot: distribution of min distance / risk exposure time
- Success rate comparison

### Hour 12-13: Clean packaging
- README explaining how to run
- Config file for parameters
- Short "results summary" markdown/PDF

### Hour 14-15: Presentation-ready proof
- 30-60s screen recording
- 1 slide: workflow
- 1 slide: results charts
- 1 slide: conclusions + limitations

---

## Current Implementation Status

### Fully Implemented
- PyBullet 3D city environment (120x120 units)
- Zone-based city generation (downtown, residential, parks)
- Dynamic road network with intelligent merging
- Traffic system with AI (4-state machine: driving, stopping, waiting, turning)
- First-person camera with collision detection
- Modern UI system (menu, loading screen)
- Real-time minimap overlay

### Human-First Workflow (Mode A) - Implemented
1. Suspicious device (backpack) spawns on random non-road tile
2. Civilian cars detect device when passing within radius
3. Detecting car flees the scene
4. Police car dispatches from police station
5. Police follows roads via A* pathfinding to reach device
6. Area sealed with barricades
7. Other traffic reroutes or stops at barricades

### Drone-First Workflow (Mode B) - Not Yet Implemented
- Drone agent system
- Aerial reconnaissance
- Cooperative drone-robot teaming

---

## Running the Simulation

```bash
python main.py
```

1. Select "Human-First Approach" or "Drone-First Approach" from the menu
2. Wait for city generation
3. Use WASD to fly, Arrow keys to look around
4. Watch the minimap for:
   - Red beacon/dot: Suspicious device location (also marked with tall red pillar in 3D view)
   - Blue dot: Police car
   - Orange lines: Barricades
   - Colored dots: Civilian traffic
   - Green triangle: Your position

---

## File Structure

```
main.py           - Entry point and simulation loop
config.py         - World parameters and constants
environment.py    - Ground plane and road generation
vehicles.py       - Traffic system with car AI
camera.py         - First-person camera control
buildings.py      - Building generation by zone
city_generator.py - City layout orchestration
props.py          - Decorative objects (trees, poles, etc.)
shapes.py         - Shape creation helpers
ui.py             - Tkinter menu and loading screens
minimap.py        - Real-time overlay window
utils.py          - Collision detection utilities

# Consolidated EOD Module
eod.py            - All EOD workflow components:
                    - SuspiciousDevice (backpack)
                    - DeviceBeacon (visual marker)
                    - BarricadeManager
                    - PoliceCar with A* pathfinding
                    - HumanFirstWorkflow state machine
```
