import argparse
import json
import math
import os
import sys
import time
import pygame

# Chemin absolu du dossier du script pour retrouver la sauvegarde quel que soit le répertoire courant
DOSSIER_SCRIPT = os.path.dirname(os.path.abspath(__file__))
FICHIER_SAUVEGARDE = os.path.join(DOSSIER_SCRIPT, "sauvegarde.json")


# Analyse les arguments en ligne de commande (--mode new ou load) et retourne le mode choisi
def analyser_arguments():
    argument = argparse.ArgumentParser()
    argument.add_argument(
        "--mode",
        choices=["new", "load"],
        default="new",
        help="Mode de jeu : 'new' pour une nouvelle partie, 'load' pour charger une partie existante"
    )
    args, _ = argument.parse_known_args()
    return args.mode


MODE_JEU = analyser_arguments()

# Initialisation de Pygame et création de la fenêtre redimensionnable
pygame.init()

info_ecran = pygame.display.Info()
LARGEUR_FENETRE = info_ecran.current_w - 100
HAUTEUR_FENETRE = info_ecran.current_h - 100
fenetre = pygame.display.set_mode((LARGEUR_FENETRE, HAUTEUR_FENETRE), pygame.RESIZABLE)
pygame.display.set_caption("Clash of NSI")

horloge = pygame.time.Clock()
IMAGES_PAR_SECONDE = 60

# Polices d'écriture de l'interface
police = pygame.font.SysFont("arial", 22)
petite_police = pygame.font.SysFont("arial", 16)
grande_police = pygame.font.SysFont("arial", 30, bold=True)

# Palette de couleurs du jeu
BLANC = (255, 255, 255)
NOIR = (25, 25, 25)
FONCE = (40, 45, 50)
COULEUR_PANNEAU = (48, 55, 60)
HERBE = (75, 155, 75)
HERBE_CLAIRE = (90, 175, 85)
COULEUR_OR = (245, 190, 45)
COULEUR_ELIXIR = (210, 70, 220)
BLEU = (65, 140, 230)
GRIS = (140, 145, 150)
ROUGE = (220, 60, 60)
VERT = (80, 185, 95)
COULEUR_FLECHE = (250, 225, 130)

# Dimensions de la grille isométrique
TAILLE_MIN = 32
NB_COLONNES = 24
NB_LIGNES = 16
ORIGIN_X = LARGEUR_FENETRE // 2 + 100
ORIGIN_Y = 150

total_cases = NB_COLONNES + NB_LIGNES
taille_max_par_largeur = ((LARGEUR_FENETRE - 100) * 2) / total_cases
taille_max_par_hauteur = ((HAUTEUR_FENETRE - ORIGIN_Y - 100) * 4) / total_cases

TILE_WIDTH = int(min(taille_max_par_largeur, taille_max_par_hauteur))
TILE_WIDTH = max(32, TILE_WIDTH)
TILE_HEIGHT = TILE_WIDTH // 2

# Ressources du joueur et état global du jeu ("village" ou "combat")
ressources_joueur = {
    "or": 500,
    "elixir": 500
}

menu_build_ouvert = False
etat_jeu = "village"

# Chargement des sprites des bâtiments depuis assets/
image_mine = pygame.image.load("assets/mine.png").convert_alpha()
image_mine = pygame.transform.flip(image_mine, True, False)

image_extracteur = pygame.image.load("assets/extracteur.png").convert_alpha()
image_extracteur = pygame.transform.flip(image_extracteur, True, False)

image_canon = pygame.image.load("assets/canon.png").convert_alpha()
image_canon = pygame.transform.flip(image_canon, True, False)

image_hotel_de_ville = pygame.image.load("assets/HDV.png").convert_alpha()
image_hotel_de_ville = pygame.transform.flip(image_hotel_de_ville, True, False)

IMAGES_BATIMENTS = {
    "mine_or": image_mine,
    "extracteur_elixir": image_extracteur,
    "canon": image_canon,
    "hotel_de_ville": image_hotel_de_ville,
}

# Chargement des images des troupes et configuration de leurs statistiques
IMAGES_TROUPES = {
    "barbare": pygame.image.load("assets/barbare.png").convert_alpha(),
    "geant": pygame.image.load("assets/geant.png").convert_alpha(),
    "archere": pygame.image.load("assets/archere.png").convert_alpha(),
    "gobelin": pygame.image.load("assets/gobelin.png").convert_alpha(),
}

TYPES_TROUPES = {
    "barbare": {
        "nom": "Barbare",
        "quantite_depart": 10,
        "pv": 140,
        "degats": 32,
        "vitesse_deplacement": 2.4,
        "portee": 1.1,
        "cible_preferee": "all",
    },
    "geant": {
        "nom": "Géant",
        "quantite_depart": 4,
        "pv": 520,
        "degats": 45,
        "vitesse_deplacement": 1.5,
        "portee": 1.2,
        "cible_preferee": "defenses",
    },
    "archere": {
        "nom": "Archère",
        "quantite_depart": 8,
        "pv": 90,
        "degats": 28,
        "vitesse_deplacement": 2.6,
        "portee": 4.2,
        "cible_preferee": "all",
    },
    "gobelin": {
        "nom": "Gobelin",
        "quantite_depart": 10,
        "pv": 100,
        "degats": 38,
        "vitesse_deplacement": 3.5,
        "portee": 1.0,
        "cible_preferee": "ressources",
    },
}

# Paliers d'amélioration des bâtiments (incluant gain_degats pour les canons)
NIVEAU_MAX = 3

AMELIORATIONS_BATIMENTS = {
    "mine_or": {
        2: {"cout_or": 150, "cout_elixir": 50, "gain_pv": 80, "gain_prod": 1.0, "gain_stock": 100},
        3: {"cout_or": 300, "cout_elixir": 120, "gain_pv": 120, "gain_prod": 1.5, "gain_stock": 150},
    },
    "extracteur_elixir": {
        2: {"cout_or": 50, "cout_elixir": 150, "gain_pv": 80, "gain_prod": 1.0, "gain_stock": 100},
        3: {"cout_or": 120, "cout_elixir": 300, "gain_pv": 120, "gain_prod": 1.5, "gain_stock": 150},
    },
    "canon": {
        2: {"cout_or": 180, "cout_elixir": 80, "gain_pv": 150, "gain_prod": 0.0, "gain_stock": 0, "gain_degats": 10},
        3: {"cout_or": 350, "cout_elixir": 160, "gain_pv": 250, "gain_prod": 0.0, "gain_stock": 0, "gain_degats": 16},
    },
    "hotel_de_ville": {
        2: {"cout_or": 250, "cout_elixir": 200, "gain_pv": 300, "gain_prod": 0.0, "gain_stock": 0},
        3: {"cout_or": 500, "cout_elixir": 400, "gain_pv": 500, "gain_prod": 0.0, "gain_stock": 0},
    },
}


# Convertit des coordonnées cartésiennes (grille x, y) en coordonnées écran isométriques
def cart_to_iso(x, y):
    iso_x = (y - x) * (TILE_WIDTH // 2) + ORIGIN_X
    iso_y = (y + x) * (TILE_HEIGHT // 2) + ORIGIN_Y
    return iso_x, iso_y


# Convertit des coordonnées écran (souris) en coordonnées de case (x, y) arrondies
def iso_to_cart(screen_x, screen_y):
    sx = screen_x - ORIGIN_X
    sy = screen_y - ORIGIN_Y
    half_w = TILE_WIDTH / 2
    half_h = TILE_HEIGHT / 2
    x = (sy / half_h - sx / half_w) / 2
    y = (sy / half_h + sx / half_w) / 2
    return round(x), round(y)


# Représente un bâtiment (ressource, défense ou HDV) sur la carte
class Batiment:
    # Initialise les attributs du bâtiment, y compris degats_canon pour les tirs défensifs
    def __init__(self, nom, case_x, case_y, largeur, hauteur,
                 couleur, type_ressource, production_seconde, stock_maximum,
                 cle_image="mine_or", pv=200):
        self.nom = nom
        self.case_x = case_x
        self.case_y = case_y
        self.width = largeur
        self.height = hauteur
        self.couleur = couleur
        self.type_ressource = type_ressource
        self.production_seconde = production_seconde
        self.stock_maximum = stock_maximum
        self.stock_actuel = 0.0
        self.last_production_time = time.time()
        self.cle_image = cle_image
        self.pv = pv
        self.pv_max = pv
        self.niveau = 1
        self.cooldown_attaque = 0.0
        self.degats_canon = 24

    # Retourne le centre géométrique du bâtiment en coordonnées de grille
    def centre_carte(self):
        return self.case_x + self.width / 2.0, self.case_y + self.height / 2.0

    # Calcule le rectangle englobant à l'écran pour le clic et l'affichage de l'image
    def obtenir_rectangle(self):
        x1, y1 = cart_to_iso(self.case_x, self.case_y)
        x2, y2 = cart_to_iso(self.case_x + self.width, self.case_y)
        x3, y3 = cart_to_iso(self.case_x + self.width, self.case_y + self.height)
        x4, y4 = cart_to_iso(self.case_x, self.case_y + self.height)

        largeur_losange = abs(x4 - x2)
        hauteur_losange = abs(y3 - y1)
        centre_x = (x2 + x4) // 2

        return pygame.Rect(
            centre_x - (largeur_losange // 2),
            y1,
            largeur_losange,
            hauteur_losange
        )

    # Accumule les ressources produites depuis la dernière mise à jour
    def mettre_a_jour_production(self):
        maintenant = time.time()
        temps_ecoule = maintenant - self.last_production_time
        self.last_production_time = maintenant

        if self.stock_maximum > 0 and self.stock_actuel < self.stock_maximum:
            self.stock_actuel += self.production_seconde * temps_ecoule
            self.stock_actuel = min(self.stock_actuel, self.stock_maximum)

    # Retire et retourne la quantité entière de ressources prête à être récoltée
    def recolter(self):
        if self.stock_maximum <= 0:
            return 0
        quantite = int(self.stock_actuel)
        self.stock_actuel -= quantite
        return quantite

    # Dessine le bâtiment, sa barre de vie (en combat) ou son stock et sa sélection (en village)
    def dessiner(self, surface, selectionne=False, afficher_pv_combat=False):
        rectangle = self.obtenir_rectangle()
        img = IMAGES_BATIMENTS.get(self.cle_image, image_mine)
        img_redimensionnee = pygame.transform.scale(
            img,
            (max(TAILLE_MIN, rectangle.width), max(TAILLE_MIN, rectangle.height))
        )
        surface.blit(img_redimensionnee, rectangle.topleft)

        if afficher_pv_combat:
            largeur_barre = max(36, rectangle.width)
            barre_fond = pygame.Rect(rectangle.centerx - largeur_barre // 2, rectangle.y - 14, largeur_barre, 7)
            ratio = max(0.0, min(1.0, self.pv / max(1, self.pv_max)))
            barre_vie = pygame.Rect(barre_fond.x, barre_fond.y, int(barre_fond.width * ratio), barre_fond.height)
            pygame.draw.rect(surface, NOIR, barre_fond)
            pygame.draw.rect(surface, ROUGE if ratio < 0.35 else VERT, barre_vie)
        elif self.stock_maximum > 0:
            texte_stock = petite_police.render(
                f"{int(self.stock_actuel)}/{self.stock_maximum}", True, BLANC
            )
            fond_stock = pygame.Rect(rectangle.centerx - 30, rectangle.y - 10, 60, 20)
            pygame.draw.rect(surface, FONCE, fond_stock, border_radius=4)
            surface.blit(texte_stock, texte_stock.get_rect(center=fond_stock.center))

        if selectionne:
            x1, y1 = cart_to_iso(self.case_x, self.case_y)
            x2, y2 = cart_to_iso(self.case_x + self.width, self.case_y)
            x3, y3 = cart_to_iso(self.case_x + self.width, self.case_y + self.height)
            x4, y4 = cart_to_iso(self.case_x, self.case_y + self.height)
            pygame.draw.polygon(surface, BLEU, [(x1, y1), (x2, y2), (x3, y3), (x4, y4)], 2)

    # Retourne le dictionnaire du prochain palier d'amélioration ou None si niveau max atteint
    def obtenir_prochaine_amelioration(self):
        if self.niveau >= NIVEAU_MAX:
            return None
        paliers = AMELIORATIONS_BATIMENTS.get(self.cle_image, {})
        return paliers.get(self.niveau + 1)

    # Vérifie si le joueur a assez d'or et d'élixir pour améliorer le bâtiment
    def peut_ameliorer(self, ressources):
        palier = self.obtenir_prochaine_amelioration()
        if palier is None:
            return False
        return (
            ressources["or"] >= palier["cout_or"]
            and ressources["elixir"] >= palier["cout_elixir"]
        )

    # Débite les ressources et applique les gains de statistiques du niveau suivant
    def ameliorer(self, ressources):
        palier = self.obtenir_prochaine_amelioration()
        if palier is None or not self.peut_ameliorer(ressources):
            return False

        ressources["or"] -= palier["cout_or"]
        ressources["elixir"] -= palier["cout_elixir"]

        self.niveau += 1
        self.pv_max += palier["gain_pv"]
        self.pv += palier["gain_pv"]
        self.production_seconde = round(self.production_seconde + palier["gain_prod"], 2)
        self.stock_maximum += palier["gain_stock"]
        self.degats_canon += palier.get("gain_degats", 0)
        return True


# Gère un projectile en vol (boule de canon ou flèche d'archère) jusqu'à l'impact
class Projectile:
    # Initialise la position, la cible (troupe ou bâtiment), les dégâts et le type de projectile
    def __init__(self, pos_x, pos_y, cible_troupe=None, cible_batiment=None, degats=100, vitesse=10.0, type_proj="boule"):
        self.pos_x = float(pos_x)
        self.pos_y = float(pos_y)
        self.cible_troupe = cible_troupe
        self.cible_batiment = cible_batiment
        self.degats = degats
        self.vitesse = vitesse
        self.type_proj = type_proj
        self.actif = True

    # Retourne les coordonnées actuelles de la cible si elle est encore vivante, sinon None
    def obtenir_position_cible(self):
        if self.cible_troupe is not None:
            if self.cible_troupe.pv <= 0:
                return None
            return self.cible_troupe.pos_x, self.cible_troupe.pos_y
        if self.cible_batiment is not None:
            if self.cible_batiment.pv <= 0:
                return None
            return self.cible_batiment.centre_carte()
        return None

    # Applique les dégâts du projectile à la cible touchée
    def infliger_degats(self):
        if self.cible_troupe is not None and self.cible_troupe.pv > 0:
            self.cible_troupe.pv -= self.degats
        elif self.cible_batiment is not None and self.cible_batiment.pv > 0:
            self.cible_batiment.pv -= self.degats

    # Déplace le projectile vers sa cible et déclenche l'impact lorsqu'il arrive à portée
    def mettre_a_jour(self, dt):
        if not self.actif:
            return
        pos_cible = self.obtenir_position_cible()
        if pos_cible is None:
            self.actif = False
            return

        tx, ty = pos_cible
        dx = tx - self.pos_x
        dy = ty - self.pos_y
        distance = math.hypot(dx, dy)
        pas = self.vitesse * dt

        if distance <= max(0.35, pas):
            self.infliger_degats()
            self.actif = False
        elif distance > 0.001:
            self.pos_x += (dx / distance) * pas
            self.pos_y += (dy / distance) * pas

    # Dessine une flèche orientée vers la cible ou une boule de canon
    def dessiner(self, surface):
        if not self.actif:
            return
        sx, sy = cart_to_iso(self.pos_x, self.pos_y)

        if self.type_proj == "fleche":
            pos_cible = self.obtenir_position_cible()
            angle = 0.0
            if pos_cible is not None:
                csx, csy = cart_to_iso(pos_cible[0], pos_cible[1])
                angle = math.atan2(csy - sy, csx - sx)
            longueur = max(10, int(TILE_WIDTH * 0.35))
            hauteur_centre = sy - max(6, int(TILE_WIDTH * 0.2))
            ext_x = sx + math.cos(angle) * longueur
            ext_y = hauteur_centre + math.sin(angle) * longueur
            pygame.draw.line(surface, COULEUR_FLECHE, (sx, hauteur_centre), (ext_x, ext_y), 3)
            pygame.draw.circle(surface, BLANC, (int(ext_x), int(ext_y)), 2)
        else:
            rayon = max(4, int(TILE_WIDTH * 0.16))
            pygame.draw.circle(surface, NOIR, (int(sx), int(sy - rayon)), rayon)
            pygame.draw.circle(surface, GRIS, (int(sx) - 1, int(sy - rayon) - 1), max(2, rayon // 2))


# Représente une troupe déployée pendant un combat
class Troupe:
    # Initialise les statistiques et la position d'une troupe selon son type
    def __init__(self, cle_troupe, pos_x, pos_y):
        stats = TYPES_TROUPES[cle_troupe]
        self.cle_troupe = cle_troupe
        self.nom = stats["nom"]
        self.pos_x = float(pos_x)
        self.pos_y = float(pos_y)
        self.pv = stats["pv"]
        self.pv_max = stats["pv"]
        self.degats = stats["degats"]
        self.vitesse_deplacement = stats["vitesse_deplacement"]
        self.portee = stats["portee"]
        self.cible_preferee = stats["cible_preferee"]
        self.cooldown_attaque = 0.0
        self.regarde_gauche = False

    # Choisit le bâtiment ennemi vivant le plus proche selon la cible préférée de la troupe
    def choisir_cible(self, batiments):
        vivants = [b for b in batiments if b.pv > 0]
        if not vivants:
            return None

        cibles_candidates = vivants
        if self.cible_preferee == "defenses":
            defenses = [b for b in vivants if b.cle_image == "canon"]
            if defenses:
                cibles_candidates = defenses
        elif self.cible_preferee == "ressources":
            ressources_b = [b for b in vivants if b.stock_maximum > 0]
            if ressources_b:
                cibles_candidates = ressources_b

        def distance_au_batiment(bat):
            cx, cy = bat.centre_carte()
            return math.hypot(cx - self.pos_x, cy - self.pos_y)

        return min(cibles_candidates, key=distance_au_batiment)

    # Fait avancer la troupe vers sa cible ou déclenche une attaque (flèche pour l'archère, mêlée sinon)
    def mettre_a_jour(self, dt, batiments, projectiles_actifs=None):
        if self.pv <= 0:
            return

        if self.cooldown_attaque > 0:
            self.cooldown_attaque = max(0.0, self.cooldown_attaque - dt)

        cible = self.choisir_cible(batiments)
        if cible is None:
            return

        cx, cy = cible.centre_carte()
        dx = cx - self.pos_x
        dy = cy - self.pos_y
        distance = math.hypot(dx, dy)

        if distance > 0.001:
            self.regarde_gauche = dx < 0

        rayon_batiment = max(cible.width, cible.height) * 0.45
        distance_effective = max(0.0, distance - rayon_batiment)

        if distance_effective > self.portee and distance > 0.001:
            pas = min(distance - rayon_batiment, self.vitesse_deplacement * dt)
            if pas > 0:
                self.pos_x += (dx / distance) * pas
                self.pos_y += (dy / distance) * pas
        elif self.cooldown_attaque <= 0:
            if self.cle_troupe == "archere" and projectiles_actifs is not None:
                projectiles_actifs.append(
                    Projectile(
                        self.pos_x,
                        self.pos_y,
                        cible_batiment=cible,
                        degats=self.degats,
                        vitesse=12.0,
                        type_proj="fleche",
                    )
                )
            else:
                cible.pv -= self.degats
            self.cooldown_attaque = 0.85

    # Dessine l'image de la troupe et sa barre de vie au-dessus d'elle
    def dessiner(self, surface):
        if self.pv <= 0:
            return

        sx, sy = cart_to_iso(self.pos_x, self.pos_y)
        taille = max(24, int(TILE_WIDTH * 0.85))
        sprite = IMAGES_TROUPES.get(self.cle_troupe)

        if sprite is not None:
            img = pygame.transform.scale(sprite, (taille, taille))
            if self.regarde_gauche:
                img = pygame.transform.flip(img, True, False)
            rect = img.get_rect(center=(sx, sy - taille // 4))
            surface.blit(img, rect)
        else:
            rect = pygame.Rect(sx - taille // 2, sy - taille // 2, taille, taille)
            pygame.draw.circle(surface, BLEU, rect.center, taille // 3)

        largeur_barre = 26
        barre_fond = pygame.Rect(sx - largeur_barre // 2, sy - taille - 4, largeur_barre, 5)
        ratio = max(0.0, min(1.0, self.pv / max(1, self.pv_max)))
        barre_vie = pygame.Rect(barre_fond.x, barre_fond.y, int(barre_fond.width * ratio), barre_fond.height)
        pygame.draw.rect(surface, NOIR, barre_fond)
        pygame.draw.rect(surface, VERT, barre_vie)


dictionnaire_batiments_defaut = {
    "hotel_de_ville": {
        "nom": "Hotel de ville",
        "case_x": 10, "case_y": 6,
        "largeur": 3, "hauteur": 3,
        "couleur": (130, 140, 155),
        "type_ressource": "aucun",
        "production_seconde": 0,
        "stock_maximum": 0,
        "cle_image": "hotel_de_ville",
        "pv": 1000
    },
    "mine_or": {
        "nom": "Mine d'or",
        "case_x": 3, "case_y": 3,
        "largeur": 2, "hauteur": 2,
        "couleur": (190, 145, 55),
        "type_ressource": "or_joueur",
        "production_seconde": 2,
        "stock_maximum": 250,
        "cle_image": "mine_or",
        "pv": 300
    },
    "extracteur_elixir": {
        "nom": "Extracteur d'elixir",
        "case_x": 8, "case_y": 3,
        "largeur": 2, "hauteur": 2,
        "couleur": (155, 65, 185),
        "type_ressource": "elixir_joueur",
        "production_seconde": 2,
        "stock_maximum": 250,
        "cle_image": "extracteur_elixir",
        "pv": 300
    },
    "canon": {
        "nom": "Canon",
        "case_x": 6, "case_y": 8,
        "largeur": 2, "hauteur": 2,
        "couleur": (110, 115, 125),
        "type_ressource": "aucun",
        "production_seconde": 0,
        "stock_maximum": 0,
        "cle_image": "canon",
        "pv": 450
    },
}

# Village de départ léger du joueur
VILLAGE_DEFAUT_CONFIG = [
    ("hotel_de_ville", 10, 6, 1),
   
]

# Villages ennemis du mode combat (1 HDV, 2 extracteurs, 2 mines d'or, 3 à 4 canons)
VILLAGES_ENNEMIS = [
    {
        "nom": "Campement des débutants",
        "butin_or": 250,
        "butin_elixir": 200,
        "batiments": [
            {"cle": "hotel_de_ville", "x": 11, "y": 6, "niveau": 1},
            {"cle": "extracteur_elixir", "x": 7, "y": 4, "niveau": 1},
            {"cle": "extracteur_elixir", "x": 15, "y": 4, "niveau": 1},
            {"cle": "mine_or", "x": 7, "y": 9, "niveau": 1},
            {"cle": "mine_or", "x": 15, "y": 9, "niveau": 1},
            {"cle": "canon", "x": 9, "y": 6, "niveau": 1},
            {"cle": "canon", "x": 14, "y": 6, "niveau": 1},
            {"cle": "canon", "x": 11, "y": 10, "niveau": 1},
        ],
    },
    {
        "nom": "Avant-poste fortifié",
        "butin_or": 400,
        "butin_elixir": 350,
        "batiments": [
            {"cle": "hotel_de_ville", "x": 12, "y": 6, "niveau": 2},
            {"cle": "extracteur_elixir", "x": 8, "y": 4, "niveau": 2},
            {"cle": "extracteur_elixir", "x": 16, "y": 4, "niveau": 1},
            {"cle": "mine_or", "x": 8, "y": 9, "niveau": 2},
            {"cle": "mine_or", "x": 16, "y": 9, "niveau": 1},
            {"cle": "canon", "x": 10, "y": 5, "niveau": 1},
            {"cle": "canon", "x": 15, "y": 5, "niveau": 1},
            {"cle": "canon", "x": 10, "y": 9, "niveau": 2},
            {"cle": "canon", "x": 15, "y": 9, "niveau": 1},
        ],
    },
    {
        "nom": "Citadelle du clan",
        "butin_or": 650,
        "butin_elixir": 600,
        "batiments": [
            {"cle": "hotel_de_ville", "x": 12, "y": 6, "niveau": 3},
            {"cle": "extracteur_elixir", "x": 8, "y": 3, "niveau": 2},
            {"cle": "extracteur_elixir", "x": 16, "y": 3, "niveau": 2},
            {"cle": "mine_or", "x": 8, "y": 10, "niveau": 2},
            {"cle": "mine_or", "x": 16, "y": 10, "niveau": 2},
            {"cle": "canon", "x": 10, "y": 5, "niveau": 2},
            {"cle": "canon", "x": 15, "y": 5, "niveau": 2},
            {"cle": "canon", "x": 10, "y": 9, "niveau": 3},
            {"cle": "canon", "x": 15, "y": 9, "niveau": 2},
        ],
    },
]


# Instancie un bâtiment à partir du dictionnaire par défaut et applique ses niveaux initiaux
def creer_batiment_depuis_defaut(cle, x=None, y=None, niveau=1):
    donnees = dictionnaire_batiments_defaut[cle]
    bat = Batiment(
        donnees["nom"],
        donnees["case_x"] if x is None else x,
        donnees["case_y"] if y is None else y,
        donnees["largeur"],
        donnees["hauteur"],
        donnees["couleur"],
        donnees["type_ressource"],
        donnees["production_seconde"],
        donnees["stock_maximum"],
        cle_image=donnees["cle_image"],
        pv=donnees["pv"]
    )
    for niv in range(2, niveau + 1):
        palier = AMELIORATIONS_BATIMENTS.get(cle, {}).get(niv)
        if palier:
            bat.niveau = niv
            bat.pv_max += palier["gain_pv"]
            bat.pv = bat.pv_max
            bat.production_seconde = round(bat.production_seconde + palier["gain_prod"], 2)
            bat.stock_maximum += palier["gain_stock"]
            bat.degats_canon += palier.get("gain_degats", 0)
    return bat


# Construit la liste des bâtiments du village de départ par défaut
def creer_village_defaut():
    return [
        creer_batiment_depuis_defaut(cle, x=x, y=y, niveau=niv)
        for cle, x, y, niv in VILLAGE_DEFAUT_CONFIG
    ]


# Enregistre les ressources et les bâtiments du joueur dans un fichier JSON
def sauvegarder_partie(chemin=FICHIER_SAUVEGARDE):
    donnees = {
        "ressources": ressources_joueur,
        "batiments": [
            {
                "nom": b.nom,
                "case_x": b.case_x,
                "case_y": b.case_y,
                "largeur": b.width,
                "hauteur": b.height,
                "couleur": list(b.couleur),
                "type_ressource": b.type_ressource,
                "production_seconde": b.production_seconde,
                "stock_maximum": b.stock_maximum,
                "stock_actuel": b.stock_actuel,
                "cle_image": b.cle_image,
                "pv": b.pv,
                "pv_max": b.pv_max,
                "niveau": b.niveau,
            }
            for b in liste_batiments
        ],
    }
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f, indent=2, ensure_ascii=False)


# Charge les ressources et bâtiments depuis la sauvegarde JSON si elle existe
def charger_partie(chemin=FICHIER_SAUVEGARDE):
    if not os.path.exists(chemin):
        return False

    with open(chemin, "r", encoding="utf-8") as f:
        donnees = json.load(f)

    ressources_joueur["or"] = donnees.get("ressources", {}).get("or", 500)
    ressources_joueur["elixir"] = donnees.get("ressources", {}).get("elixir", 500)

    liste_batiments.clear()
    maintenant = time.time()
    for item in donnees.get("batiments", []):
        bat = Batiment(
            nom=item["nom"],
            case_x=item["case_x"],
            case_y=item["case_y"],
            largeur=item["largeur"],
            hauteur=item["hauteur"],
            couleur=tuple(item["couleur"]),
            type_ressource=item["type_ressource"],
            production_seconde=item["production_seconde"],
            stock_maximum=item["stock_maximum"],
            cle_image=item["cle_image"],
            pv=item.get("pv", 200),
        )
        bat.pv_max = item.get("pv_max", bat.pv)
        bat.niveau = item.get("niveau", 1)
        bat.stock_actuel = item.get("stock_actuel", 0.0)
        bat.last_production_time = maintenant
        liste_batiments.append(bat)

    return True


liste_batiments = []
if MODE_JEU == "load":
    partie_chargee = charger_partie(FICHIER_SAUVEGARDE)
    if not partie_chargee:
        liste_batiments = creer_village_defaut()
else:
    liste_batiments = creer_village_defaut()

batiment_selectionne = None

# Variables d'état propres au mode combat
index_village_actuel = 0
batiments_ennemis = []
troupes_actives = []
projectiles_actifs = []
reserve_troupes = {}
troupe_selectionnee_cle = "barbare"
butin_gagne_or = 0
butin_gagne_elixir = 0
message_fin_combat = ""
combat_termine = False


# Retourne le rectangle du bouton "Mode Combat" en haut à droite
def obtenir_rect_bouton_combat_haut():
    return pygame.Rect(LARGEUR_FENETRE - 210, 22, 185, 45)


# Retourne le rectangle du bouton "Retour Village" pendant un combat
def obtenir_rect_bouton_retour_combat():
    return pygame.Rect(LARGEUR_FENETRE - 230, 22, 205, 45)


# Calcule et retourne la zone cliquable de chaque troupe dans la barre du bas
def obtenir_rects_barre_troupes():
    rects = {}
    largeur_carte = 120
    hauteur_carte = 68
    espacement = 12
    cles = list(TYPES_TROUPES.keys())
    total_largeur = len(cles) * largeur_carte + (len(cles) - 1) * espacement
    debut_x = (LARGEUR_FENETRE - total_largeur) // 2
    y = HAUTEUR_FENETRE - hauteur_carte - 16

    for index, cle in enumerate(cles):
        rects[cle] = pygame.Rect(debut_x + index * (largeur_carte + espacement), y, largeur_carte, hauteur_carte)
    return rects


# Initialise un combat sur le village ennemi désigné et réinitialise les troupes/projectiles
def demarrer_combat(index_village=0):
    global etat_jeu, index_village_actuel, batiments_ennemis, troupes_actives, projectiles_actifs
    global reserve_troupes, troupe_selectionnee_cle, butin_gagne_or, butin_gagne_elixir
    global message_fin_combat, combat_termine, menu_build_ouvert, batiment_selectionne

    index_village_actuel = index_village % len(VILLAGES_ENNEMIS)
    village = VILLAGES_ENNEMIS[index_village_actuel]

    batiments_ennemis = [
        creer_batiment_depuis_defaut(
            b["cle"], x=b["x"], y=b["y"], niveau=b.get("niveau", 1)
        )
        for b in village["batiments"]
    ]
    troupes_actives = []
    projectiles_actifs = []
    reserve_troupes = {
        cle: stats["quantite_depart"] for cle, stats in TYPES_TROUPES.items()
    }
    troupe_selectionnee_cle = "barbare"
    butin_gagne_or = 0
    butin_gagne_elixir = 0
    message_fin_combat = ""
    combat_termine = False
    menu_build_ouvert = False
    batiment_selectionne = None
    etat_jeu = "combat"


# Quitte le mode combat, ajoute éventuellement le butin gagné et revient au village
def terminer_combat(appliquer_butin=True):
    global etat_jeu, batiments_ennemis, troupes_actives, projectiles_actifs
    if appliquer_butin:
        ressources_joueur["or"] += butin_gagne_or
        ressources_joueur["elixir"] += butin_gagne_elixir
    batiments_ennemis = []
    troupes_actives = []
    projectiles_actifs = []
    etat_jeu = "village"


# Met à jour troupes, tirs multi-cibles des canons, projectiles et conditions de fin de combat
def mettre_a_jour_combat(dt):
    global butin_gagne_or, butin_gagne_elixir, message_fin_combat, combat_termine

    if combat_termine:
        return

    village = VILLAGES_ENNEMIS[index_village_actuel]
    total_batiments = max(1, len(village["batiments"]))

    # Mise à jour des troupes (dont l'envoi de flèches par les archères)
    for troupe in troupes_actives:
        troupe.mettre_a_jour(dt, batiments_ennemis, projectiles_actifs)

    # Tir des boules de canon sur plusieurs troupes à portée simultanément
    nb_cibles_max = 2
    for bat in batiments_ennemis:
        if bat.pv <= 0 or bat.cle_image != "canon":
            continue
        if bat.cooldown_attaque > 0:
            bat.cooldown_attaque = max(0.0, bat.cooldown_attaque - dt)
            continue

        cx, cy = bat.centre_carte()
        portee_canon = 4.8
        troupes_a_portee = [
            t for t in troupes_actives
            if t.pv > 0 and math.hypot(t.pos_x - cx, t.pos_y - cy) <= portee_canon
        ]
        if troupes_a_portee:
            troupes_a_portee.sort(key=lambda t: math.hypot(t.pos_x - cx, t.pos_y - cy))
            for cible_troupe in troupes_a_portee[:nb_cibles_max]:
                projectiles_actifs.append(
                    Projectile(
                        cx,
                        cy,
                        cible_troupe=cible_troupe,
                        degats=bat.degats_canon,
                        vitesse=9.5,
                        type_proj="boule",
                    )
                )
            bat.cooldown_attaque = 1.05

    # Mise à jour des projectiles en vol et suppression de ceux arrivés à destination
    for proj in projectiles_actifs:
        proj.mettre_a_jour(dt)
    projectiles_actifs[:] = [p for p in projectiles_actifs if p.actif]

    # Nettoyage des troupes éliminées et des bâtiments détruits
    troupes_actives[:] = [t for t in troupes_actives if t.pv > 0]
    batiments_ennemis[:] = [b for b in batiments_ennemis if b.pv > 0]

    detruits = total_batiments - len(batiments_ennemis)
    proportion = detruits / total_batiments
    butin_gagne_or = int(village["butin_or"] * proportion)
    butin_gagne_elixir = int(village["butin_elixir"] * proportion)

    if len(batiments_ennemis) == 0:
        butin_gagne_or = village["butin_or"]
        butin_gagne_elixir = village["butin_elixir"]
        message_fin_combat = f"Victoire ! +{butin_gagne_or} Or, +{butin_gagne_elixir} Elixir"
        combat_termine = True
    elif len(troupes_actives) == 0 and sum(reserve_troupes.values()) == 0:
        message_fin_combat = f"Combat terminé ! Butin : +{butin_gagne_or} Or, +{butin_gagne_elixir} Elixir"
        combat_termine = True


# Dessine l'ensemble des cases isométriques de la carte
def dessiner_terrain():
    for ligne in range(NB_LIGNES):
        for colonne in range(NB_COLONNES):
            x, y = cart_to_iso(colonne, ligne)
            points = [
                (x, y),
                (x + TILE_WIDTH // 2, y + TILE_HEIGHT // 2),
                (x, y + TILE_HEIGHT),
                (x - TILE_WIDTH // 2, y + TILE_HEIGHT // 2)
            ]
            couleur_case = HERBE if (ligne + colonne) % 2 == 0 else HERBE_CLAIRE
            pygame.draw.polygon(fenetre, couleur_case, points)
            pygame.draw.polygon(fenetre, FONCE, points, 1)


# Dessine le bandeau supérieur avec ressources, raccourcis et boutons de mode
def dessiner_barre_ressources():
    pygame.draw.rect(fenetre, COULEUR_PANNEAU, (0, 0, LARGEUR_FENETRE, 90))

    titre = grande_police.render("CLASH OF NSI", True, BLANC)
    fenetre.blit(titre, (20, 25))

    texte_or = police.render(f"Or : {ressources_joueur['or']}", True, COULEUR_OR)
    texte_elixir = police.render(f"Elixir : {ressources_joueur['elixir']}", True, COULEUR_ELIXIR)
    fenetre.blit(texte_or, (280, 32))
    fenetre.blit(texte_elixir, (440, 32))

    if etat_jeu == "village":
        indication = petite_police.render(
            "Clic : selection | Glisser : deplacer | B : Boutique | E: Recolter | X: Supprimer | C: Combat",
            True, BLANC
        )
        fenetre.blit(indication, (620, 35))

        btn_combat = obtenir_rect_bouton_combat_haut()
        pygame.draw.rect(fenetre, ROUGE, btn_combat, border_radius=8)
        texte_btn = police.render("Mode Combat", True, BLANC)
        fenetre.blit(texte_btn, texte_btn.get_rect(center=btn_combat.center))
    else:
        village = VILLAGES_ENNEMIS[index_village_actuel]
        info_combat = petite_police.render(
            f"Cible : {village['nom']} | Butin actuel : +{butin_gagne_or} Or / +{butin_gagne_elixir} Elixir",
            True, BLANC
        )
        fenetre.blit(info_combat, (620, 35))

        btn_retour = obtenir_rect_bouton_retour_combat()
        pygame.draw.rect(fenetre, BLEU, btn_retour, border_radius=8)
        texte_retour = police.render("Retour Village", True, BLANC)
        fenetre.blit(texte_retour, texte_retour.get_rect(center=btn_retour.center))


# Dessine la barre de sélection des troupes et la bannière de fin de combat
def dessiner_barre_troupes_combat():
    rects = obtenir_rects_barre_troupes()
    for cle, rect in rects.items():
        stats = TYPES_TROUPES[cle]
        est_choisie = (cle == troupe_selectionnee_cle)
        couleur_fond = COULEUR_PANNEAU if not est_choisie else (70, 82, 92)
        couleur_bordure = COULEUR_OR if est_choisie else BLANC

        pygame.draw.rect(fenetre, couleur_fond, rect, border_radius=8)
        pygame.draw.rect(fenetre, couleur_bordure, rect, 3 if est_choisie else 2, border_radius=8)

        sprite = IMAGES_TROUPES.get(cle)
        if sprite is not None:
            icone = pygame.transform.scale(sprite, (36, 36))
            fenetre.blit(icone, (rect.x + 8, rect.y + (rect.height - 36) // 2))

        nom_txt = petite_police.render(stats["nom"], True, BLANC)
        qte_txt = police.render(f"x{reserve_troupes.get(cle, 0)}", True, COULEUR_OR)
        fenetre.blit(nom_txt, (rect.x + 50, rect.y + 12))
        fenetre.blit(qte_txt, (rect.x + 50, rect.y + 34))

    if combat_termine and message_fin_combat:
        banniere = pygame.Rect((LARGEUR_FENETRE - 520) // 2, 110, 520, 56)
        pygame.draw.rect(fenetre, FONCE, banniere, border_radius=10)
        pygame.draw.rect(fenetre, COULEUR_OR, banniere, 2, border_radius=10)
        txt = police.render(message_fin_combat, True, BLANC)
        fenetre.blit(txt, txt.get_rect(center=banniere.center))


# Retourne le rectangle du bouton "Améliorer" dans le panneau de sélection
def obtenir_rect_amelioration():
    panneau = pygame.Rect(LARGEUR_FENETRE - 350, HAUTEUR_FENETRE - 245, 330, 210)
    return pygame.Rect(panneau.x + 15, panneau.y + 158, 300, 38)


# Dessine le panneau d'informations et d'amélioration du bâtiment sélectionné
def dessiner_panneau_selection():
    if etat_jeu != "village" or batiment_selectionne is None:
        return

    panneau = pygame.Rect(LARGEUR_FENETRE - 350, HAUTEUR_FENETRE - 245, 330, 210)
    pygame.draw.rect(fenetre, COULEUR_PANNEAU, panneau, border_radius=10)
    pygame.draw.rect(fenetre, BLANC, panneau, 2, border_radius=10)

    palier = batiment_selectionne.obtenir_prochaine_amelioration()

    texte_nom = police.render(
        f"{batiment_selectionne.nom} (Niv. {batiment_selectionne.niveau}/{NIVEAU_MAX})",
        True, BLANC
    )
    fenetre.blit(texte_nom, (panneau.x + 15, panneau.y + 12))

    gain_pv_str = f" (+{palier['gain_pv']} PV)" if palier and palier["gain_pv"] > 0 else ""
    texte_pv = petite_police.render(
        f"PV : {batiment_selectionne.pv}/{batiment_selectionne.pv_max}{gain_pv_str}",
        True, BLANC
    )
    fenetre.blit(texte_pv, (panneau.x + 15, panneau.y + 46))

    if batiment_selectionne.stock_maximum > 0:
        couleur_ressource = (
            COULEUR_OR if batiment_selectionne.type_ressource == "or_joueur" else COULEUR_ELIXIR
        )
        gain_stock_str = f" (+{palier['gain_stock']})" if palier and palier["gain_stock"] > 0 else ""
        texte_stock = petite_police.render(
            f"Stock : {int(batiment_selectionne.stock_actuel)}/{batiment_selectionne.stock_maximum}{gain_stock_str}",
            True, couleur_ressource
        )
        gain_prod_str = f" (+{palier['gain_prod']}/s)" if palier and palier["gain_prod"] > 0 else ""
        texte_prod = petite_police.render(
            f"Prod : {batiment_selectionne.production_seconde}/s{gain_prod_str}",
            True, BLANC
        )
        fenetre.blit(texte_stock, (panneau.x + 15, panneau.y + 72))
        fenetre.blit(texte_prod, (panneau.x + 15, panneau.y + 98))
    else:
        texte_type = petite_police.render(
            f"Taille : {batiment_selectionne.width}x{batiment_selectionne.height}",
            True, GRIS
        )
        fenetre.blit(texte_type, (panneau.x + 15, panneau.y + 72))

    if palier is None:
        texte_max = petite_police.render("Niveau maximum atteint", True, COULEUR_OR)
        fenetre.blit(texte_max, (panneau.x + 15, panneau.y + 128))
        return

    texte_cout = petite_police.render(
        f"Coût : {palier['cout_or']} Or + {palier['cout_elixir']} Elixir",
        True, BLANC
    )
    fenetre.blit(texte_cout, (panneau.x + 15, panneau.y + 128))

    bouton = obtenir_rect_amelioration()
    peut = batiment_selectionne.peut_ameliorer(ressources_joueur)
    couleur_bouton = VERT if peut else GRIS
    pygame.draw.rect(fenetre, couleur_bouton, bouton, border_radius=6)
    texte_btn = petite_police.render("Améliorer", True, NOIR)
    fenetre.blit(texte_btn, texte_btn.get_rect(center=bouton.center))


# Vérifie qu'un bâtiment placé en (case_x, case_y) reste dans les limites de la carte
def batiment_dans_terrain(batiment, case_x, case_y):
    return (
        case_x >= 0 and case_y >= 0
        and case_x + batiment.width <= NB_COLONNES
        and case_y + batiment.height <= NB_LIGNES
    )


# Vérifie si la position proposée chevauche un autre bâtiment existant
def chevauche_autre_batiment(batiment, case_x, case_y, liste_ref=None):
    if liste_ref is None:
        liste_ref = liste_batiments
    position_proposee = pygame.Rect(case_x, case_y, batiment.width, batiment.height)

    for autre in liste_ref:
        if autre is batiment:
            continue
        rectangle_autre = pygame.Rect(
            autre.case_x, autre.case_y, autre.width, autre.height
        )
        if position_proposee.colliderect(rectangle_autre):
            return True

    return False


# Déplace un bâtiment vers une nouvelle case si l'emplacement est valide et libre
def deplacer_batiment(batiment, case_x, case_y):
    if not batiment_dans_terrain(batiment, case_x, case_y):
        return False
    if chevauche_autre_batiment(batiment, case_x, case_y):
        return False

    batiment.case_x = case_x
    batiment.case_y = case_y
    return True


# Retourne le panneau et les boutons d'achat de la boutique de construction
def obtenir_rects_boutique():
    panneau_boutique = pygame.Rect(
        (LARGEUR_FENETRE - 520) // 2,
        (HAUTEUR_FENETRE - 470) // 2,
        520,
        470
    )
    bouton_mine = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 75, 460, 56)
    bouton_extracteur = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 141, 460, 56)
    bouton_canon = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 207, 460, 56)
    bouton_hdv = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 339, 460, 56)
    return panneau_boutique, bouton_mine, bouton_extracteur, bouton_canon, bouton_hdv


# Dessine la fenêtre de la boutique lorsqu'elle est ouverte
def dessiner_menu_build():
    if etat_jeu != "village" or not menu_build_ouvert:
        return

    panneau_boutique, bouton_mine, bouton_extracteur, bouton_canon, bouton_hdv = obtenir_rects_boutique()

    pygame.draw.rect(fenetre, COULEUR_PANNEAU, panneau_boutique, border_radius=15)
    pygame.draw.rect(fenetre, BLANC, panneau_boutique, 3, border_radius=15)

    titre = grande_police.render("Boutique - Acheter un bâtiment", True, BLANC)
    fenetre.blit(titre, (panneau_boutique.x + 30, panneau_boutique.y + 18))

    pygame.draw.rect(fenetre, (190, 145, 55), bouton_mine, border_radius=8)
    pygame.draw.rect(fenetre, (155, 65, 185), bouton_extracteur, border_radius=8)
    pygame.draw.rect(fenetre, (130, 140, 150), bouton_canon, border_radius=8)
    pygame.draw.rect(fenetre, (90, 145, 210), bouton_hdv, border_radius=8)

    options = [
        (bouton_mine, "Acheter Mine d'or (Coût : 200 Or)"),
        (bouton_extracteur, "Acheter Extracteur (Coût : 300 Elixir)"),
        (bouton_canon, "Acheter Canon (Coût : 250 Or)"),
        (bouton_hdv, "Acheter Hotel de ville (Coût : 400 Or)"),
    ]
    for rect, libelle in options:
        texte = police.render(libelle, True, NOIR)
        fenetre.blit(texte, (rect.x + 18, rect.y + 15))


# Cherche la première case libre sur le terrain où poser un nouveau bâtiment
def trouver_emplacement_libre(batiment):
    for y in range(NB_LIGNES):
        for x in range(NB_COLONNES):
            if batiment_dans_terrain(batiment, x, y) and not chevauche_autre_batiment(batiment, x, y):
                return x, y
    return None


# Débite le coût, crée le bâtiment et le place sur un emplacement libre
def acheter_et_placer_batiment(cle_batiment, ressource, cout):
    global batiment_selectionne, deplacer, menu_build_ouvert
    if ressources_joueur[ressource] < cout:
        return
    nouveau_bat = creer_batiment_depuis_defaut(cle_batiment, x=0, y=0)
    emplacement = trouver_emplacement_libre(nouveau_bat)
    if emplacement is None:
        return
    ressources_joueur[ressource] -= cout
    nouveau_bat.case_x, nouveau_bat.case_y = emplacement
    liste_batiments.append(nouveau_bat)
    batiment_selectionne = nouveau_bat
    deplacer = True
    menu_build_ouvert = False


# Indique si la case (case_x, case_y) est occupée par un bâtiment donné (utile pour poser des troupes)
def case_occupee_par_batiment(case_x, case_y, batiments):
    for bat in batiments:
        if bat.case_x <= case_x < bat.case_x + bat.width and bat.case_y <= case_y < bat.case_y + bat.height:
            return True
    return False


# Boucle principale du jeu (événements, mise à jour et rendu)
deplacer = False
souris_bougee = False
jeu_en_cours = True

while jeu_en_cours:
    dt = horloge.tick(IMAGES_PAR_SECONDE) / 1000.0

    for evenement in pygame.event.get():
        if evenement.type == pygame.QUIT:
            sauvegarder_partie(FICHIER_SAUVEGARDE)
            jeu_en_cours = False

        if evenement.type == pygame.KEYDOWN:
            if evenement.key == pygame.K_c:
                if etat_jeu == "village":
                    demarrer_combat(index_village_actuel)
                else:
                    terminer_combat(appliquer_butin=True)

            if etat_jeu == "village":
                if evenement.key == pygame.K_e and batiment_selectionne is not None:
                    quantite = batiment_selectionne.recolter()
                    if batiment_selectionne.type_ressource == "or_joueur":
                        ressources_joueur["or"] += quantite
                    elif batiment_selectionne.type_ressource == "elixir_joueur":
                        ressources_joueur["elixir"] += quantite

                if evenement.key == pygame.K_b:
                    menu_build_ouvert = not menu_build_ouvert
                if evenement.key == pygame.K_ESCAPE and menu_build_ouvert:
                    menu_build_ouvert = False
                elif evenement.key == pygame.K_ESCAPE and not menu_build_ouvert:
                    batiment_selectionne = None
                    deplacer = False
                if evenement.key == pygame.K_x and batiment_selectionne:
                    liste_batiments.remove(batiment_selectionne)
                    batiment_selectionne = None
                    deplacer = False
            elif etat_jeu == "combat" and evenement.key == pygame.K_ESCAPE:
                terminer_combat(appliquer_butin=True)

        if evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
            position_souris = pygame.mouse.get_pos()

            if etat_jeu == "village":
                if obtenir_rect_bouton_combat_haut().collidepoint(position_souris):
                    demarrer_combat(index_village_actuel)
                    continue

                batiment_clique = None
                if menu_build_ouvert:
                    _, bouton_mine, bouton_extracteur, bouton_canon, bouton_hdv = obtenir_rects_boutique()

                    if bouton_mine.collidepoint(position_souris):
                        acheter_et_placer_batiment("mine_or", "or", 200)
                    elif bouton_extracteur.collidepoint(position_souris):
                        acheter_et_placer_batiment("extracteur_elixir", "elixir", 300)
                    elif bouton_canon.collidepoint(position_souris):
                        acheter_et_placer_batiment("canon", "or", 250)
                    elif bouton_hdv.collidepoint(position_souris):
                        acheter_et_placer_batiment("hotel_de_ville", "or", 400)
                else:
                    bouton_ameliorer = obtenir_rect_amelioration()
                    if batiment_selectionne is not None and bouton_ameliorer.collidepoint(position_souris):
                        batiment_selectionne.ameliorer(ressources_joueur)
                        continue

                    for batiment in reversed(liste_batiments):
                        if batiment.obtenir_rectangle().collidepoint(position_souris):
                            batiment_clique = batiment
                            break

                    if batiment_clique is not None:
                        batiment_selectionne = batiment_clique
                        deplacer = True
                        souris_bougee = False
                    else:
                        batiment_selectionne = None
                        deplacer = False

            elif etat_jeu == "combat":
                if obtenir_rect_bouton_retour_combat().collidepoint(position_souris):
                    terminer_combat(appliquer_butin=True)
                    continue

                rects_troupes = obtenir_rects_barre_troupes()
                clic_sur_barre = False
                for cle, rect in rects_troupes.items():
                    if rect.collidepoint(position_souris):
                        troupe_selectionnee_cle = cle
                        clic_sur_barre = True
                        break

                if not clic_sur_barre and not combat_termine:
                    case_x, case_y = iso_to_cart(position_souris[0], position_souris[1])
                    if (
                        0 <= case_x < NB_COLONNES
                        and 0 <= case_y < NB_LIGNES
                        and not case_occupee_par_batiment(case_x, case_y, batiments_ennemis)
                        and reserve_troupes.get(troupe_selectionnee_cle, 0) > 0
                    ):
                        troupes_actives.append(Troupe(troupe_selectionnee_cle, case_x + 0.5, case_y + 0.5))
                        reserve_troupes[troupe_selectionnee_cle] -= 1

        if evenement.type == pygame.MOUSEMOTION and etat_jeu == "village" and deplacer:
            souris_bougee = True

        if evenement.type == pygame.MOUSEBUTTONUP and evenement.button == 1:
            if etat_jeu == "village" and deplacer and batiment_selectionne is not None and souris_bougee:
                position_souris = pygame.mouse.get_pos()
                case_x, case_y = iso_to_cart(position_souris[0], position_souris[1])
                deplacer_batiment(batiment_selectionne, case_x, case_y)

            deplacer = False

        if evenement.type == pygame.VIDEORESIZE:
            LARGEUR_FENETRE, HAUTEUR_FENETRE = evenement.size
            fenetre = pygame.display.set_mode((LARGEUR_FENETRE, HAUTEUR_FENETRE), pygame.RESIZABLE)

            ORIGIN_X = LARGEUR_FENETRE // 2 + 100
            ORIGIN_Y = 120

            total_cases = NB_COLONNES + NB_LIGNES
            taille_par_largeur = ((LARGEUR_FENETRE - 100) * 2) / total_cases
            taille_par_hauteur = ((HAUTEUR_FENETRE - ORIGIN_Y - 100) * 4) / total_cases

            TILE_WIDTH = int(min(taille_par_largeur, taille_par_hauteur))
            TILE_WIDTH = max(32, TILE_WIDTH)
            TILE_HEIGHT = TILE_WIDTH // 2

    if etat_jeu == "village":
        for batiment in liste_batiments:
            batiment.mettre_a_jour_production()
    elif etat_jeu == "combat":
        mettre_a_jour_combat(dt)

    fenetre.fill(NOIR)
    dessiner_terrain()

    if etat_jeu == "village":
        batiments_tries = sorted(liste_batiments, key=lambda b: b.case_x + b.case_y)
        for batiment in batiments_tries:
            batiment.dessiner(fenetre, selectionne=(batiment is batiment_selectionne))
    else:
        batiments_tries = sorted(batiments_ennemis, key=lambda b: b.case_x + b.case_y)
        for batiment in batiments_tries:
            batiment.dessiner(fenetre, selectionne=False, afficher_pv_combat=True)

        troupes_triees = sorted(troupes_actives, key=lambda t: t.pos_x + t.pos_y)
        for troupe in troupes_triees:
            troupe.dessiner(fenetre)

        for proj in projectiles_actifs:
            proj.dessiner(fenetre)

    dessiner_barre_ressources()
    dessiner_panneau_selection()
    dessiner_menu_build()
    if etat_jeu == "combat":
        dessiner_barre_troupes_combat()

    pygame.display.flip()

pygame.quit()
sys.exit()