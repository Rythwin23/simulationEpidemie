class Personne:
    def __init__(self, id):
        self.id = id
        self.etat = "S"
        self.voisins = []
        self.jours_incubation = 0
        self.jours_infection = 0

    def get_id(self):
        return self.id

    def get_etat(self):
        return self.etat

    def set_etat(self, etat):
        self.etat = etat

    def get_voisins(self):
        return self.voisins

    def add_voisin(self, voisin):
        self.voisins.append(voisin)

    def get_jours_incubation(self):
        return self.jours_incubation

    def set_jours_incubation(self, j):
        self.jours_incubation = j

    def get_jours_infection(self):
        return self.jours_infection

    def set_jours_infection(self, j):
        self.jours_infection = j

