import pygame
import sys
import time
import argparse
import os
import json



DOSSIER_SCRIPT = os.path.dirname(os.path.abspath(__file__))
FICHIER_SAUVEGARDE = os.path.join(DOSSIER_SCRIPT, "sauvegarde.json")


def analyser_arguments():
    argument= argparse.ArgumentParser()
    argument.add_argument(
        "--mode",
        choices=["new", "load"],
        default="new",
        help="Mode de jeu : 'new' pour une nouvelle partie, 'load' pour charger une partie existante"
    )
    args, _ = argument.parse_known_args()
    return args.mode

MODE_JEU = analyser_arguments()

pygame.init()

# Fenêtre et horloge
info_ecran = pygame.display.Info()
LARGEUR_FENETRE = info_ecran.current_w - 100
HAUTEUR_FENETRE = info_ecran.current_h - 100
fenetre = pygame.display.set_mode((LARGEUR_FENETRE, HAUTEUR_FENETRE), pygame.RESIZABLE)
pygame.display.set_caption("Clash of NSI")

horloge = pygame.time.Clock()
IMAGES_PAR_SECONDE = 60

# Polices
police = pygame.font.SysFont("arial", 22)
petite_police = pygame.font.SysFont("arial", 16)
grande_police = pygame.font.SysFont("arial", 30, bold=True)

# Couleurs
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

ressources_joueur = {
    "or": 500,
    "elixir": 500
}

menu_build_ouvert = False

# Images (noms basiques à placer dans assets/)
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


def cart_to_iso(x, y):
    iso_x = (y - x) * (TILE_WIDTH // 2) + ORIGIN_X
    iso_y = (y + x) * (TILE_HEIGHT // 2) + ORIGIN_Y
    return iso_x, iso_y


def iso_to_cart(screen_x, screen_y):
    sx = screen_x - ORIGIN_X
    sy = screen_y - ORIGIN_Y
    half_w = TILE_WIDTH / 2
    half_h = TILE_HEIGHT / 2
    x = (sy / half_h - sx / half_w) / 2
    y = (sy / half_h + sx / half_w) / 2
    return round(x), round(y)


class Batiment:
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

    def mettre_a_jour_production(self):
        maintenant = time.time()
        temps_ecoule = maintenant - self.last_production_time
        self.last_production_time = maintenant

        if self.stock_maximum > 0 and self.stock_actuel < self.stock_maximum:
            self.stock_actuel += self.production_seconde * temps_ecoule
            self.stock_actuel = min(self.stock_actuel, self.stock_maximum)

    def recolter(self):
        if self.stock_maximum <= 0:
            return 0
        quantite = int(self.stock_actuel)
        self.stock_actuel -= quantite
        return quantite

    def dessiner(self, surface, selectionne=False):
        rectangle = self.obtenir_rectangle()
        img = IMAGES_BATIMENTS.get(self.cle_image, image_mine)
        img_redimensionnee = pygame.transform.scale(
            img,
            (max(TAILLE_MIN, rectangle.width), max(TAILLE_MIN, rectangle.height))
        )
        surface.blit(img_redimensionnee, rectangle.topleft)

        if self.stock_maximum > 0:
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


def creer_batiment_depuis_defaut(cle, x=None, y=None):
    donnees = dictionnaire_batiments_defaut[cle]
    return Batiment(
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
            }
            for b in liste_batiments
        ],
    }
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f, indent=2, ensure_ascii=False)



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
        bat.stock_actuel = item.get("stock_actuel", 0.0)
        bat.last_production_time = maintenant
        liste_batiments.append(bat)

    return True


liste_batiments = []
if MODE_JEU == "load":
    partie_chargee = charger_partie(FICHIER_SAUVEGARDE)
    if not partie_chargee:
        liste_batiments.append(creer_batiment_depuis_defaut("hotel_de_ville"))
else:
    liste_batiments.append(creer_batiment_depuis_defaut("hotel_de_ville"))

batiment_selectionne = None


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


def dessiner_barre_ressources():
    pygame.draw.rect(fenetre, COULEUR_PANNEAU, (0, 0, LARGEUR_FENETRE, 90))

    titre = grande_police.render("CLASH OF NSI", True, BLANC)
    fenetre.blit(titre, (20, 25))

    texte_or = police.render(f"Or : {ressources_joueur['or']}", True, COULEUR_OR)
    texte_elixir = police.render(f"Elixir : {ressources_joueur['elixir']}", True, COULEUR_ELIXIR)
    fenetre.blit(texte_or, (280, 32))
    fenetre.blit(texte_elixir, (440, 32))

    indication = petite_police.render(
        "Clic : selection | Glisser : deplacer | B : Boutique | E: Recolter | X: Supprimer",
        True, BLANC
    )
    fenetre.blit(indication, (650, 35))


def dessiner_panneau_selection():
    if batiment_selectionne is None:
        return
    panneau = pygame.Rect(LARGEUR_FENETRE - 350, HAUTEUR_FENETRE - 210, 330, 175)
    pygame.draw.rect(fenetre, COULEUR_PANNEAU, panneau, border_radius=10)
    pygame.draw.rect(fenetre, BLANC, panneau, 2, border_radius=10)

    texte_nom = police.render(batiment_selectionne.nom, True, BLANC)
    fenetre.blit(texte_nom, (panneau.x + 15, panneau.y + 15))

    if batiment_selectionne.stock_maximum > 0:
        couleur_ressource = (
            COULEUR_OR if batiment_selectionne.type_ressource == "or_joueur" else COULEUR_ELIXIR
        )
        texte_stock = police.render(
            f"Stock : {int(batiment_selectionne.stock_actuel)} / {batiment_selectionne.stock_maximum}",
            True, couleur_ressource
        )
        texte_production = petite_police.render(
            f"Production : {batiment_selectionne.production_seconde}/s",
            True, BLANC
        )
        fenetre.blit(texte_stock, (panneau.x + 15, panneau.y + 55))
        fenetre.blit(texte_production, (panneau.x + 15, panneau.y + 90))
    else:
        texte_pv = police.render(
            f"PV : {batiment_selectionne.pv} / {batiment_selectionne.pv_max}",
            True, BLANC
        )
        texte_type = petite_police.render(
            f"Taille : {batiment_selectionne.width}x{batiment_selectionne.height}",
            True, GRIS
        )
        fenetre.blit(texte_pv, (panneau.x + 15, panneau.y + 55))
        fenetre.blit(texte_type, (panneau.x + 15, panneau.y + 90))


def batiment_dans_terrain(batiment, case_x, case_y):
    return (
        case_x >= 0 and case_y >= 0
        and case_x + batiment.width <= NB_COLONNES
        and case_y + batiment.height <= NB_LIGNES
    )


def chevauche_autre_batiment(batiment, case_x, case_y):
    position_proposee = pygame.Rect(case_x, case_y, batiment.width, batiment.height)

    for autre in liste_batiments:
        if autre is batiment:
            continue
        rectangle_autre = pygame.Rect(
            autre.case_x, autre.case_y, autre.width, autre.height
        )
        if position_proposee.colliderect(rectangle_autre):
            return True

    return False


def deplacer_batiment(batiment, case_x, case_y):
    if not batiment_dans_terrain(batiment, case_x, case_y):
        return False
    if chevauche_autre_batiment(batiment, case_x, case_y):
        return False

    batiment.case_x = case_x
    batiment.case_y = case_y
    return True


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


def dessiner_menu_build():
    if not menu_build_ouvert:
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


def trouver_emplacement_libre(batiment):
    for y in range(NB_LIGNES):
        for x in range(NB_COLONNES):
            if batiment_dans_terrain(batiment, x, y) and not chevauche_autre_batiment(batiment, x, y):
                return x, y
    return None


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


# Variables de contrôle
deplacer = False
souris_bougee = False

jeu_en_cours = True

while jeu_en_cours:
    horloge.tick(IMAGES_PAR_SECONDE)

    for evenement in pygame.event.get():
        if evenement.type == pygame.QUIT:
            sauvegarder_partie(FICHIER_SAUVEGARDE)
            jeu_en_cours = False

        if evenement.type == pygame.KEYDOWN:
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

        if evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
            position_souris = pygame.mouse.get_pos()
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

        if evenement.type == pygame.MOUSEMOTION and deplacer:
            souris_bougee = True

        if evenement.type == pygame.MOUSEBUTTONUP and evenement.button == 1:
            if deplacer and batiment_selectionne is not None and souris_bougee:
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

    for batiment in liste_batiments:
        batiment.mettre_a_jour_production()

    fenetre.fill(NOIR)
    dessiner_terrain()

    batiments_tries = sorted(liste_batiments, key=lambda b: b.case_x + b.case_y)
    for batiment in batiments_tries:
        batiment.dessiner(fenetre, selectionne=(batiment is batiment_selectionne))

    dessiner_barre_ressources()
    dessiner_panneau_selection()
    dessiner_menu_build()

    pygame.display.flip()

pygame.quit()
sys.exit()