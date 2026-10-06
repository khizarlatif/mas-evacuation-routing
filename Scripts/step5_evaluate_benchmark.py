import os
import networkx as nx
import osmnx as ox
import random
import matplotlib.pyplot as plt
import numpy as np
from step1_build_network import get_islamabad_evacuation_network
from step2_agent import VehicleAgent

def bpr_dynamic_cost(free_flow_time, current_vehicles, capacity):
    try:
        free_flow_time = float(free_flow_time)
        capacity = float(capacity)
    except (ValueError, TypeError):
        free_flow_time = 10.0
        capacity = 5.0

    if capacity <= 0:
        capacity = 1.0

    volume_to_capacity = current_vehicles / capacity
    congestion_penalty = 1.0 + 0.15 * (volume_to_capacity ** 4)
    return free_flow_time * congestion_penalty

def choose_best_shelter(G, current_node, shelters, weight_attribute='travel_time'):
    best_path = []
    best_cost = float('inf')
    best_shelter = None
    
    for s in shelters:
        try:
            path = nx.shortest_path(G, source=current_node, target=s, weight=weight_attribute)
            cost = nx.path_weight(G, path, weight=weight_attribute)
            if cost < best_cost:
                best_cost = cost
                best_path = path
                best_shelter = s
        except nx.NetworkXNoPath:
            continue
            
    return best_shelter, best_path

def run_simulation(G, origins, shelters, num_vehicles=200, mode="baseline"):
    random.seed(42)
    vehicles = []
    
    for i in range(num_vehicles):
        origin = random.choice(origins)
        chosen_shelter, static_path = choose_best_shelter(G, origin, shelters, weight_attribute='travel_time')
        
        car = VehicleAgent(agent_id=i+1, origin=origin, destination=chosen_shelter)
        car.path = static_path
        car.path_index = 0
        vehicles.append(car)

    step = 0
    max_steps = 150
    COOLDOWN_STEPS = 2
    DIVERSION_PROB = 0.40
    CONGESTION_THRESH = 0.75

    while any(not car.is_safe for car in vehicles) and step < max_steps:
        step += 1
        edge_occupancy = {}
        active_vehicles = [car for car in vehicles if not car.is_safe]
        
        for car in active_vehicles:
            if car.path_index + 1 < len(car.path):
                u = car.current_node
                v = car.path[car.path_index + 1]
                edge = (u, v)
                edge_occupancy[edge] = edge_occupancy.get(edge, 0) + 1

        if mode == "multiagent":
            for u, v, k, data in G.edges(keys=True, data=True):
                free_time = data['travel_time']
                cap = data['capacity']
                occ = edge_occupancy.get((u, v), 0)
                data['dynamic_cost'] = bpr_dynamic_cost(free_time, occ, cap)

        for car in active_vehicles:
            if car.path_index + 1 < len(car.path):
                u = car.current_node
                next_v = car.path[car.path_index + 1]
                edge_data = G.get_edge_data(u, next_v)
                cap = float(list(edge_data.values())[0].get('capacity', 5.0)) if edge_data else 5.0
                current_on_road = edge_occupancy.get((u, next_v), 1)

                if mode == "multiagent":
                    can_reroute = (step - car.last_reroute_step) >= COOLDOWN_STEPS
                    is_congested = (current_on_road / cap) >= CONGESTION_THRESH
                    
                    if can_reroute and is_congested and (random.random() < DIVERSION_PROB):
                        new_shelter, new_path = choose_best_shelter(G, car.current_node, shelters, weight_attribute='dynamic_cost')
                        if new_path and len(new_path) > 1 and new_path[1] != next_v:
                            car.destination = new_shelter
                            car.path = new_path
                            car.path_index = 0
                            car.last_reroute_step = step

                if car.path_index + 1 < len(car.path):
                    v = car.path[car.path_index + 1]
                    edge_data = G.get_edge_data(car.current_node, v)
                    if edge_data:
                        first_edge = list(edge_data.values())[0]
                        free_time = float(first_edge.get('travel_time', 10.0))
                        cap = float(first_edge.get('capacity', 5.0))
                    else:
                        free_time = 10.0
                        cap = 5.0

                    actual_occ = edge_occupancy.get((car.current_node, v), 1)
                    actual_time = bpr_dynamic_cost(free_time, actual_occ, cap)

                    car.total_travel_time += actual_time
                    car.current_node = v
                    car.path_index += 1

                    if car.current_node in shelters:
                        car.is_safe = True

    travel_times = sorted([car.total_travel_time for car in vehicles if car.is_safe])
    avg_travel_time = sum(travel_times) / len(travel_times) if travel_times else 0
    max_clearance_time = max(travel_times) if travel_times else 0

    return {
        "avg_travel_time": avg_travel_time,
        "max_clearance_time": max_clearance_time,
        "travel_times": travel_times,
        "total_steps": step
    }

def main():
    num_vehicles = 200
    print(f"Loading network and running evacuation simulation ({num_vehicles} Vehicles, 2 Shelters)...")
    G = get_islamabad_evacuation_network()

    for u, v, k, data in G.edges(keys=True, data=True):
        try: data['travel_time'] = float(data.get('travel_time', 10.0))
        except: data['travel_time'] = 10.0
        try: data['capacity'] = float(data.get('capacity', 5.0))
        except: data['capacity'] = 5.0
        data['dynamic_cost'] = data['travel_time']

    nodes_by_lat = sorted(G.nodes(data=True), key=lambda x: float(x[1].get('y', 0)))
    shelters = [nodes_by_lat[0][0], nodes_by_lat[15][0]]

    northern_nodes = sorted(G.nodes(data=True), key=lambda x: float(x[1].get('y', 0)), reverse=True)
    origins = [node[0] for node in northern_nodes[:30] if nx.has_path(G, node[0], shelters[0]) and nx.has_path(G, node[0], shelters[1])]

    print("\n1. Running Baseline Simulation (Static Dijkstra)...")
    res_base = run_simulation(G, origins, shelters, num_vehicles=num_vehicles, mode="baseline")

    print("2. Running Proposed Coordinated MAS Simulation (COOLDOWN = 2)...")
    res_mas = run_simulation(G, origins, shelters, num_vehicles=num_vehicles, mode="multiagent")

    time_reduction_pct = ((res_base['avg_travel_time'] - res_mas['avg_travel_time']) / res_base['avg_travel_time']) * 100.0
    time_saved_sec = res_base['avg_travel_time'] - res_mas['avg_travel_time']

    print("\n" + "=" * 65)
    print(f"--- BENCHMARK RESULTS ({num_vehicles} VEHICLES, 2 SHELTERS) ---")
    print(f"Baseline Avg Evacuation Time:    {res_base['avg_travel_time']:.1f} seconds ({res_base['avg_travel_time']/60:.1f} mins)")
    print(f"Coordinated MAS Avg Evac Time:   {res_mas['avg_travel_time']:.1f} seconds ({res_mas['avg_travel_time']/60:.1f} mins)")
    print(f"Performance Improvement:         {time_saved_sec:.1f}s faster (-{time_reduction_pct:.1f}%)")
    print(f"Full Network Clearance (100%):   Baseline = {res_base['max_clearance_time']:.0f}s vs MAS = {res_mas['max_clearance_time']:.0f}s")
    print("=" * 65)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    plt.suptitle(
        f"Emergency Evacuation Simulation: Static Shortest-Path vs. Coordinated Multi-Agent Routing\n"
        f"(Study Area: Sector F-7, Islamabad | High-Stress Scenario: {num_vehicles} Vehicles, 2 Safe Shelters)",
        fontsize=12,
        fontweight='bold'
    )

    methods = ['Static Dijkstra\n(Uncoordinated Baseline)', 'Coordinated MAS\n(Dynamic Rerouting)']
    avg_times = [res_base['avg_travel_time'], res_mas['avg_travel_time']]
    colors = ['#e74c3c', '#2ecc71']

    bars = ax1.bar(methods, avg_times, color=colors, width=0.45, edgecolor='black', linewidth=1.2)
    ax1.set_ylabel('Average Evacuation Time (Seconds)', fontsize=11, fontweight='bold')
    ax1.set_title('Average Evacuation Travel Time', fontsize=12, fontweight='bold')
    ax1.set_ylim(0, max(avg_times) * 1.25)
    ax1.grid(axis='y', linestyle='--', alpha=0.5)

    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., h + 60, f"{h:.1f}s\n({h/60:.1f} min)", ha='center', va='bottom', fontsize=10, fontweight='bold')

    ax1.text(0.5, max(avg_times) * 1.12, f"Time Saved: -{time_reduction_pct:.1f}%\n(-{time_saved_sec/60:.1f} Minutes/Vehicle)", ha='center', va='center', fontsize=10, fontweight='bold', bbox=dict(boxstyle="round,pad=0.4", fc="#d5f5e3", ec="#2ecc71", lw=1.5))

    pct_arrivals = np.linspace(1, 100, len(res_base['travel_times']))
    ax2.plot(res_base['travel_times'], pct_arrivals, color='#e74c3c', linewidth=2.5, linestyle='--', label=f"Static Dijkstra (Full Clear: {res_base['max_clearance_time']/60:.0f}m)")
    ax2.plot(res_mas['travel_times'], pct_arrivals, color='#2ecc71', linewidth=2.8, label=f"Coordinated MAS (Full Clear: {res_mas['max_clearance_time']/60:.0f}m)")

    ax2.set_xlabel('Real Evacuation Time (Seconds)', fontsize=11, fontweight='bold')
    ax2.set_ylabel('% of Population Safely Evacuated', fontsize=11, fontweight='bold')
    ax2.set_title('Cumulative Evacuation Clearance Rate (S-Curve)', fontsize=12, fontweight='bold')
    ax2.set_ylim(0, 105)
    ax2.legend(loc='lower right', fontsize=10)
    ax2.grid(True, linestyle='--', alpha=0.5)

    plt.tight_layout()
    figures_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures")
    os.makedirs(figures_dir, exist_ok=True)
    output_filename = os.path.join(figures_dir, "evacuation_benchmark_results.png")
    plt.savefig(output_filename, dpi=300)
    print(f"\nFigure successfully saved to '{output_filename}' (High Resolution 300 DPI)!")
    plt.show()

if __name__ == "__main__":
    main()
