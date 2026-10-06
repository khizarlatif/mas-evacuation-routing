import networkx as nx
import osmnx as ox
import random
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

def run_multiagent_simulation(num_vehicles=50):
    print("=" * 60)
    print(f"RUNNING MULTI-AGENT EVACUATION SIMULATION ({num_vehicles} VEHICLES)")
    print("Routing Strategy: Coordinated Multi-Agent Congestion Balancing")
    print("=" * 60)

    G = get_islamabad_evacuation_network()

    for u, v, k, data in G.edges(keys=True, data=True):
        try: data['travel_time'] = float(data.get('travel_time', 10.0))
        except: data['travel_time'] = 10.0
        try: data['capacity'] = float(data.get('capacity', 5.0))
        except: data['capacity'] = 5.0
        data['dynamic_cost'] = data['travel_time']

    nodes_by_lat = sorted(G.nodes(data=True), key=lambda x: float(x[1].get('y', 0)), reverse=True)
    safe_destination = nodes_by_lat[-1][0]
    potential_origins = [node[0] for node in nodes_by_lat[:20] if nx.has_path(G, node[0], safe_destination)]

    random.seed(42)
    vehicles = []
    for i in range(num_vehicles):
        origin = random.choice(potential_origins)
        car = VehicleAgent(agent_id=i+1, origin=origin, destination=safe_destination)
        car.compute_static_route(G)
        vehicles.append(car)

    step = 0
    max_steps = 150
    edge_max_congestion = {}
    reroute_count = 0

    COOLDOWN_STEPS = 2
    DIVERSION_PROBABILITY = 0.40
    CONGESTION_THRESHOLD = 0.75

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
                if edge_occupancy[edge] > edge_max_congestion.get(edge, 0):
                    edge_max_congestion[edge] = edge_occupancy[edge]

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

                can_reroute = (step - car.last_reroute_step) >= COOLDOWN_STEPS
                is_congested = (current_on_road / cap) >= CONGESTION_THRESHOLD

                if can_reroute and is_congested and (random.random() < DIVERSION_PROBABILITY):
                    try:
                        new_path = nx.shortest_path(G, source=car.current_node, target=car.destination, weight='dynamic_cost')
                        if new_path and len(new_path) > 1 and new_path[1] != next_v:
                            car.path = new_path
                            car.path_index = 0
                            car.last_reroute_step = step
                            reroute_count += 1
                    except nx.NetworkXNoPath:
                        pass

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

                    if car.current_node == car.destination:
                        car.is_safe = True

    total_evacuated = sum(1 for car in vehicles if car.is_safe)
    travel_times = [car.total_travel_time for car in vehicles if car.is_safe]
    avg_travel_time = sum(travel_times) / len(travel_times) if travel_times else 0

    print("\n" + "=" * 60)
    print("COORDINATED MULTI-AGENT SIMULATION RESULTS")
    print("=" * 60)
    print(f"Total Vehicles Evacuated: {total_evacuated} / {num_vehicles}")
    print(f"Simulation Steps Taken: {step}")
    print(f"Dynamic Rerouting Decisions Made: {reroute_count}")
    print(f"Average Evacuation Time per Vehicle: {avg_travel_time:.2f} seconds")
    print("=" * 60)

if __name__ == "__main__":
    run_multiagent_simulation(num_vehicles=50)
