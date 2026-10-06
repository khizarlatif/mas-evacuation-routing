# Distributed Multi-Agent Evacuation Routing Simulator

An empirical spatial simulation benchmarking **uncoordinated static shortest-path routing (Dijkstra)** against a **decentralized, dynamic congestion-balancing Multi-Agent System (MAS)** on real-world urban road infrastructure during emergency mass evacuations.

Developed as an independent computational research project investigating Multi-Agent Systems, Spatial Graph Optimization, and Decentralized Congestion Balancing in Transportation Networks.

---

## 1. Research Problem & Motivation

During sudden disasters (earthquakes, flash flooding, tsunamis), uncoordinated civilian vehicles relying on static GPS shortest paths (naive Dijkstra) independently converge on the single shortest arterial highway. This creates catastrophic bottleneck gridlock, trapping evacuees for hours even while adjacent parallel corridors and secondary shelters sit virtually empty.

Centralized emergency routing controllers suffer from single points of failure when disaster communication infrastructure fails. This project implements a **decentralized, multi-agent spatial routing engine** where vehicle agents sense localized road congestion and dynamically redistribute traffic across parallel corridors and multiple evacuation shelters.

---

## 2. Experimental Benchmark Results

Evaluated on the real-world road network of **Sector F-7, Islamabad, Pakistan** (OpenStreetMap graph comprising **961 intersections** and **2,192 directed road links**) under a high-stress emergency evacuation scenario (**200 vehicles**, **2 geographically separated safe shelters**):

![Evacuation Benchmark Results](figures/evacuation_benchmark_results.png)

### Performance Comparison

| Metric | Static Dijkstra (Baseline) | Coordinated MAS (Proposed) | Improvement |
| :--- | :---: | :---: | :---: |
| **Average Evacuation Time** | **2,741.0 seconds** (45.7 min) | **1,007.5 seconds** (16.8 min) | **-63.2% (-28.9 min/vehicle)** |
| **Full Network Clearance (100% Safe)** | **10,344 seconds** (~172 min / 2.9 hrs) | **2,740 seconds** (~46 min) | **-126 minutes faster** |
| **Gridlock Behavior** | Severe prolonged corridor plateau | Smooth, continuous clearance | **Gridlock eliminated** |

---

## 3. Methodology & Core Mechanics

### A. Real-World Road Graph Ingestion
* Ingests real OpenStreetMap vector data via `osmnx`, projected to UTM coordinate system (meters) for accurate physical lengths and travel times.
* Dynamically assigns physical link capacity ($C$) based on highway classifications (primary, secondary, tertiary, residential) and segment length.

### B. Bureau of Public Roads (BPR) Congestion Modeling
Real-time link travel times update dynamically using the non-linear BPR congestion penalty function:

$$T = T_0 \times \left(1 + 0.15 \times \left(\frac{V}{C}\right)^4\right)$$

Where $T_0$ is the free-flow travel time, $V$ is current link occupancy, and $C$ is physical capacity.

### C. Coordinated Multi-Agent Decision Architecture
To prevent the classic **"Herding / Route Flapping Trap"** (where all agents stampede to the same bypass at the same second), the system enforces two decentralized coordination mechanisms:
1. **Stochastic Flow Splitting ($p = 0.40$):** When an upcoming road link exceeds 75% capacity, only 40% of congested vehicles divert, smoothly balancing traffic flow.
2. **Commitment Cooldown (`COOLDOWN_STEPS = 2`):** Prevents individual agent indecision by requiring vehicles to commit to an alternate corridor for at least 2 intersections before re-evaluating.

---

## 4. Repository Structure

```text
mas-evacuation-routing/
│
├── README.md                           # Documentation and findings
├── requirements.txt                    # Project dependencies
│
├── scripts/
│   ├── step0_setup_environment.bat     # One-click dependency installer (Windows)
│   ├── step1_build_network.py          # Downloads & caches OpenStreetMap road graph
│   ├── step2_agent.py                  # Autonomous VehicleAgent class definition
│   ├── step3_simulate_baseline.py      # Uncoordinated static Dijkstra simulation
│   ├── step4_simulate_multiagent.py    # Coordinated Multi-Agent dynamic rerouting
│   └── step5_evaluate_benchmark.py     # Comparative benchmarking & 300 DPI plot generation
│
├── data/
│   └── islamabad.graphml               # Offline cached road network graph
│
└── figures/
    └── evacuation_benchmark_results.png# Publication-quality benchmark figure
```

---

## 5. Quickstart & Installation

### Step 1: Clone the Repository
```bash
git clone https://github.com/your-username/mas-evacuation-routing.git
cd mas-evacuation-routing
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run the Benchmark Simulation
```bash
cd scripts
python step5_evaluate_benchmark.py
```

---

## 6. Limitations & Assumptions

Consistent with standard computational transportation benchmarks, this prototype acknowledges several structural assumptions:
* **Mesoscopic vs. Microscopic Resolution:** Road links are modeled using macroscopic capacity constraints and BPR travel-time functions rather than sub-second car-following (e.g., lane-changing or vehicle queueing physics).
* **Topological Shelter Designation:** Safe shelters are designated at boundary exits rather than verified against municipal gazetteer shelter locations.
* **Fixed Heuristic Parameters:** Stochastic diversion probability ($p = 0.40$) and commitment cooldown ($k = 2$) are fixed empirical heuristics rather than dynamically negotiated via formal multi-agent consensus protocols.
* **Deterministic Single-Seed Evaluation:** Both baseline and MAS models were evaluated against an identical random seed (`seed = 42`) to maintain controlled comparability across origin-destination pairings.

---

## 7. Author & Academic Context

* **Author:** Muhammad Khizar Latif (BSc Civil Engineering, UET Taxila, Pakistan)
* **Research Focus:** Geospatial AI, Graph Search Optimization, Multi-Agent Transportation Systems.
* **Postgraduate Outlook:** Serves as foundational exploratory research for proposed Master's study into formal Distributed Constraint Optimization Problems (DCOP), multi-agent consensus, and disaster evacuation logistics.
* **Keywords:** Multi-Agent Systems (MAS), OpenStreetMap, Dijkstra Algorithm, BPR Congestion Function, Disaster Evacuation Routing.

---

## License
MIT License. Open for academic research and collaborative benchmarking.