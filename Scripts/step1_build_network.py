import osmnx as ox
import networkx as nx
import os
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
NETWORK_FILE = os.path.join(SCRIPT_DIR, "..", "data", "islamabad.graphml")

def get_islamabad_evacuation_network():
    """
    Loads Islamabad road network from local disk if available;
    otherwise downloads it once from OpenStreetMap and saves it locally.
    """
    if os.path.exists(NETWORK_FILE):
        print(f"Loading cached road network from '{NETWORK_FILE}' (Offline, Instant)...")
        G = ox.load_graphml(NETWORK_FILE)
        print(f"Loaded! Intersections (Nodes): {len(G.nodes)}, Roads (Edges): {len(G.edges)}")
        return G

    print("Downloading road network from OpenStreetMap (First-time setup)...")
    center_point = (33.7200, 73.0550) # Sector F-7, Islamabad
    G = ox.graph_from_point(center_point, dist=1500, network_type='drive')

    print("Projecting graph to UTM (meters) for accurate physical distances...")
    G = ox.project_graph(G)

    print("Calculating speeds, travel times, and vehicle capacities...")
    G = ox.routing.add_edge_speeds(G)
    G = ox.routing.add_edge_travel_times(G)

    # Assign vehicle capacities to every road
    for u, v, k, data in G.edges(keys=True, data=True):
        highway = data.get('highway', 'residential')
        if isinstance(highway, list):
            highway = highway[0]
            
        length = data.get('length', 100) # Length in meters
        
        # Wider roads have more capacity than residential streets
        if highway in ['primary', 'secondary', 'trunk']:
            capacity_per_100m = 25
        elif highway in ['tertiary']:
            capacity_per_100m = 15
        else:
            capacity_per_100m = 8

        data['capacity'] = max(3, int((length / 100.0) * capacity_per_100m))
        data['current_vehicles'] = 0

    print(f"Saving graph to local file '{NETWORK_FILE}' for fast offline loading...")
    ox.save_graphml(G, NETWORK_FILE)
    print(f"Network ready and saved! Nodes: {len(G.nodes)}, Edges: {len(G.edges)}")
    return G

if __name__ == "__main__":
    get_islamabad_evacuation_network()
