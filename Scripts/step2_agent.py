import networkx as nx

class VehicleAgent:
    """
    Represents an autonomous evacuating vehicle navigating through the road network.
    """
    def __init__(self, agent_id, origin, destination):
        self.agent_id = agent_id
        self.origin = origin
        self.destination = destination
        
        # Current position of the car on the graph
        self.current_node = origin
        
        # Planned sequence of intersections [node1, node2, node3, ..., destination]
        self.path = []
        self.path_index = 0
        
        # Status tracking
        self.is_safe = False
        self.total_travel_time = 0.0
        self.last_reroute_step = -10  # Track step when last rerouted to prevent flapping

    def compute_static_route(self, G):
        """
        Naive routing: Calculates shortest path using Dijkstra's algorithm 
        based only on free-flow travel time (ignores congestion).
        """
        try:
            self.path = nx.shortest_path(
                G, 
                source=self.current_node, 
                target=self.destination, 
                weight='travel_time'
            )
            self.path_index = 0
            return self.path
        except nx.NetworkXNoPath:
            print(f"Agent {self.agent_id}: No path found between {self.current_node} and {self.destination}")
            return []

    def move_next_step(self, G):
        """
        Advances the vehicle to the next intersection along its planned path.
        """
        if self.is_safe or not self.path:
            return

        if self.current_node == self.destination:
            self.is_safe = True
            return

        if self.path_index + 1 < len(self.path):
            next_node = self.path[self.path_index + 1]
            edge_data = G.get_edge_data(self.current_node, next_node)
            if edge_data:
                first_edge = list(edge_data.values())[0]
                travel_time = float(first_edge.get('travel_time', 10.0))
            else:
                travel_time = 10.0

            self.total_travel_time += travel_time
            self.current_node = next_node
            self.path_index += 1

            if self.current_node == self.destination:
                self.is_safe = True
