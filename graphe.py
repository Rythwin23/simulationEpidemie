import math
import networkx as nx
import random


# --- Fonction d'infection ---
def contamination(contaminateur, proba):
    liste_inf = []
    # Infecter les voisins susceptibles
    for voisin in contaminateur.get_voisins():
        if voisin.get_etat() == 'S' and random.random() < proba:
            liste_inf.append(voisin)

    return liste_inf


# --- Propagation de l'épidémie ---
def propager_epidemie(population, proba_infection, jour_inc_min, jour_inc_max, jour_inf_min, jour_inf_max):
    nouveaux_Inf = []
    nouveaux_Inc = []
    nouveaux_R = []

    for personne in population:
        etat = personne.get_etat()

        # --- Cas infecté avec symptômes ---
        if etat == 'Inf':
            # Tentative de contamination d'autres personnes
            new = contamination(personne, proba_infection * 0.5)  # proba d'infection moins importante, car le sujet
                                                                  # devient conscient de son infection
            for i in new:
                if i.get_etat() == 'S' and i not in nouveaux_Inc:  # éviter de contaminer ceux déjà malades
                    nouveaux_Inc.append(i)

            jours_inf = personne.get_jours_infection()

            if jours_inf >= jour_inf_min:
                # Si au-delà du max, on force la transition
                if jours_inf > jour_inf_max or random.random() < 1 / (jour_inf_max - jour_inf_min + 1):
                    nouveaux_R.append(personne)
                else:
                    personne.set_jours_infection(jours_inf + 1)
            else:
                personne.set_jours_infection(jours_inf + 1)

        # --- Cas incubateur ---
        elif etat == 'Inc':
            # Tentative de contamination d'autres personnes
            new = contamination(personne, proba_infection)
            for i in new:
                if i.get_etat() == 'S' and i not in nouveaux_Inc:  # éviter de contaminer ceux déjà malades
                    nouveaux_Inc.append(i)

            jours_inc = personne.get_jours_incubation()

            if jours_inc >= jour_inc_min:
                if jours_inc > jour_inc_max or random.random() < 1 / (jour_inc_max - jour_inc_min + 1):
                    nouveaux_Inf.append(personne)
                else:
                    personne.set_jours_incubation(jours_inc + 1)
            else:
                personne.set_jours_incubation(jours_inc + 1)

    # Mise à jour des états
    for p in nouveaux_R:
        p.set_etat('R')

    for p in nouveaux_Inf:
        p.set_etat('Inf')

    for p in nouveaux_Inc:
        p.set_etat('Inc')


# --- Calcul de la distance euclidienne entre deux points (nœuds) ---
def distance(n1, n2):
    return math.sqrt((n1[0] - n2[0]) ** 2 + (n1[1] - n2[1]) ** 2)


# --- Génère des positions avec un minimum de séparation ---
def generer_positions_espacees(n):
    p = []
    for i in range(n):
        x, y = random.random(), random.random()
        p.append((x, y))
    """
    essais = 0
    while len(p) < n and essais < 5000:
        x, y = random.random(), random.random()
        trop_proche = any(distance((x, y), pos) < min_dist for pos in p)
        if not trop_proche:
            p.append((x, y))
        essais += 1"""

    return {i: pos for i, pos in enumerate(p)}


# --- Crée le graphe avec k connexions les plus proches ---
def creer_graphe_proche(n, k_voisins, max_dist):
    G = nx.Graph()
    positions = generer_positions_espacees(n)

    # Ajouter les nœuds
    for i in range(len(positions)):
        G.add_node(i, pos=positions[i])

    # Connexions aux k voisins les plus proches sous contrainte de distance
    for i in range(len(positions)):
        dists = [(j, distance(positions[i], positions[j])) for j in range(len(positions)) if i != j]
        dists.sort(key=lambda x: x[1])  # Trier par proximité

        connexions = random.randint(1, k_voisins)
        voisins_actuels = 0
        for j, dist_ij in dists:
            if voisins_actuels < connexions and dist_ij <= max_dist:
                G.add_edge(i, j)
                voisins_actuels += 1
            elif dist_ij > max_dist:
                break

    return G, positions
