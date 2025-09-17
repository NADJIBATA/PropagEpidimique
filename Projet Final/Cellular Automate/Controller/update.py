import math  
import random
import networkx as nx

def apply_infection(G, infection_prob, pending_infections, infected_set):
    already_pending = {node for node, _ in pending_infections}

    for node in G.nodes:
        if G.nodes[node]["state"] == "I":
            for neighbor in G.neighbors(node):
                if (
                    G.nodes[neighbor]["state"] == "S"
                    and neighbor not in already_pending
                    and not G.nodes[neighbor].get("vaccinated", False)  
                ):
                    if random.random() < infection_prob:
                        delay = random.randint(1, 8)
                        pending_infections.append((neighbor, delay))
                        
                        

def update_states(G, new_states, recovery_time, quarantine_edges, recovered_set=None):
    for node in G.nodes:
        node_data = G.nodes[node]
        state = node_data["state"]

        
        if state == "I":
            node_data["days_infected"] += 1
            if node_data["days_infected"] >= recovery_time:
                new_states[node] = "R"
                node_data["days_immune"] = 0
                G.graph["total_recovered_set"].add(node)

        elif state == "Q":
            node_data["days_in_quarantine"] += 1
            if node_data["days_in_quarantine"] >= recovery_time:
                reason = node_data.get("quarantine_reason")
                if reason == "infected":
                    new_states[node] = "I"
                    node_data["days_infected"] = 0
                else:
                    new_states[node] = "S"

                edges = quarantine_edges.pop(node, [])
                if edges:
                    G.add_edges_from(edges)

                if "quarantine_reason" in G.nodes[node]:
                    del G.nodes[node]["quarantine_reason"]
                G.graph["total_quarantined_set"].discard(node)


    for node, state in new_states.items():
        G.nodes[node]["state"] = state
        if state in ["S", "I"]:
            G.nodes[node]["days_infected"] = 0


def apply_vaccination(G, step, vaccine_start_day, vaccination_rate, vaccination_acceleration, vaccinated_set, pending_infections):
    if step >= vaccine_start_day:
        if "vaccinated_total" not in G.graph:
            G.graph["vaccinated_total"] = 0

        total_population = G.number_of_nodes()
        max_vaccinated = int(vaccination_rate * total_population)
        
        
        susceptibles = [
            n for n in G.nodes 
            if G.nodes[n]["state"] == "S" and not G.nodes[n].get("vaccinated", False)
        ]

        remaining_capacity = max_vaccinated - G.graph["vaccinated_total"]

        if susceptibles and remaining_capacity > 0:
            days_since_start = step - vaccine_start_day

            
            if G.graph["vaccinated_total"] < max_vaccinated * 0.8:
                effective_rate = math.log1p(vaccination_acceleration * days_since_start)
                num_to_vaccinate = min(int(effective_rate * len(susceptibles)), remaining_capacity, 50)
            else:
                
                num_to_vaccinate = min(10, remaining_capacity, len(susceptibles))

            vaccinated_today = 0
            if num_to_vaccinate > 0:
                random.shuffle(susceptibles) 
                vaccinated_today = 0
                
                for v in susceptibles:
                    if vaccinated_today >= num_to_vaccinate:
                        break

                    node_state = G.nodes[v]["state"]
                   
                    if node_state in ("I", "R", "Q", "V"):
                        continue  
                    
                    G.nodes[v]["state"] = "V"
                    G.nodes[v]["vaccinated"] = True
                    vaccinated_set.add(v)
                    pending_infections[:] = [(n, d) for (n, d) in pending_infections if n != v]
                    G.graph["total_vaccinated_set"].add(v)
                    vaccinated_today += 1

                G.graph["vaccinated_total"] += vaccinated_today

                print(f"[Jour {step}] Vaccinés aujourd'hui : {vaccinated_today} | Total : {G.graph['vaccinated_total']} / {max_vaccinated}")
                return True, vaccinated_today

    return False, 0

def apply_quarantine(G, quarantine_rate_max, quarantine_edges, quarantine_duration=7, quarantined_set=None):
    infected = sum(1 for n in G.nodes if G.nodes[n]["state"] == "I")
    taux = infected / len(G.nodes)

    if taux < 0.40:
        return 0, 0 

    dynamic_quarantine_rate = quarantine_rate_max * (1 - taux)

    for node in G.nodes:
        if G.nodes[node]["state"] == "I" and random.random() < dynamic_quarantine_rate:
            G.nodes[node]["state"] = "Q"
            G.nodes[node]["quarantine_reason"] = "infected"
            quarantine_edges[node] = list(G.edges(node))
            G.remove_edges_from(quarantine_edges[node])
            G.nodes[node]["days_in_quarantine"] = 0
            G.graph["total_quarantined_set"].add(node)

    total_quarantined = sum(1 for n in G.nodes if G.nodes[n]["state"] == "Q")
    return dynamic_quarantine_rate, total_quarantined
