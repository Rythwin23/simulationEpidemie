import community
import numpy as np
from graphe import *
from Personne import Personne

import random


def starter(n, k, md):

    # ---------------- graph random personnel
    # Création du graphe avec connexions basées sur la proximité et connectivité garantie
    G, pos = creer_graphe_proche(n, k, md)

    def connect_components(gr, ps):
        components = list(nx.connected_components(gr))
        min_distance = float('inf')
        best_pair = None

        # On compare chaque paire de composantes
        for i in range(len(components)):
            for j in range(i + 1, len(components)):
                comp1 = components[i]
                comp2 = components[j]
                for u in comp1:
                    for v in comp2:
                        d = distance(ps[u], ps[v])
                        if d < min_distance:
                            min_distance = d
                            best_pair = (u, v)

        # Ajouter l'arête entre les deux nœuds les plus proches
        if best_pair:
            gr.add_edge(*best_pair)
        return gr

    while not nx.is_connected(G):
        G = connect_components(G, pos)

    partition = community.community_louvain.best_partition(G)

    positions = {}
    n_clusters = len(set(partition.values()))
    radius = 10  # distance entre les clusters
    cluster_centers = [(radius * np.cos(2 * np.pi * i / n_clusters),
                        radius * np.sin(2 * np.pi * i / n_clusters))
                       for i in range(n_clusters)]

    # regrouper les noeuds par cluster
    clusters = {}
    for node, cluster_id in partition.items():
        clusters.setdefault(cluster_id, []).append(node)

    for i, (cluster_id, nodes) in enumerate(clusters.items()):
        center_x, center_y = cluster_centers[i]
        angle_step = 2 * np.pi / len(nodes)
        for j, node in enumerate(nodes):
            angle = j * angle_step
            positions[node] = (
                center_x + 2 * np.cos(angle),
                center_y + 2 * np.sin(angle)
            )

    # Création des instances Personne
    population = [Personne(i) for i in G.nodes]

    # Attribution des arêtes à chaque personne
    for n1, n2 in G.edges:
        population[n1].add_voisin(population[n2])
        population[n2].add_voisin(population[n1])

    return G, population, pos

