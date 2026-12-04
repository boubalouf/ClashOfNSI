import pygame
import sys
import time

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

# Images
image_mine = pygame.image.load("assets/mine.png").convert_alpha()
image_mine = pygame.transform.flip(image_mine, True, False)
image_extracteur = pygame.image.load("assets/extracteur.png").convert_alpha()
image_extracteur = pygame.transform.flip(image_extracteur, True, False)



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
                couleur, type_ressource, production_seconde, stock_maximum):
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

        if self.stock_actuel < self.stock_maximum:
            self.stock_actuel += self.production_seconde * temps_ecoule
            self.stock_actuel = min(self.stock_actuel, self.stock_maximum)

    def recolter(self):
        quantite = int(self.stock_actuel)
        self.stock_actuel -= quantite
        return quantite

    def dessiner(self, surface, selectionne=False):
        rectangle = self.obtenir_rectangle()

        if self.type_ressource == "or_joueur":
            img = image_mine  
        else:
            img = image_extracteur
            
        img_redimensionnee = pygame.transform.scale(img, (max(40, rectangle.width), max(40, rectangle.height)))
        surface.blit(img_redimensionnee, rectangle.topleft)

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
    "mine_or": {
        "nom": "Mine d'or",
        "case_x": 3, "case_y": 3,
        "largeur": 2, "hauteur": 2,
        "couleur": (190, 145, 55),
        "type_ressource": "or_joueur",
        "production_seconde": 2,
        "stock_maximum": 250
    },
    "extracteur_elixir": {
        "nom": "Extracteur d'elixir",
        "case_x": 8, "case_y": 5,
        "largeur": 2, "hauteur": 2,
        "couleur": (155, 65, 185),
        "type_ressource": "elixir_joueur",
        "production_seconde": 2,
        "stock_maximum": 250
    }
}

liste_batiments = []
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

    indication = petite_police.render("Clic : selection | Glisser : deplacer | B : Boutique | E: Recolter | X: Supprimer", True, BLANC)
    fenetre.blit(indication, (650, 35))


def dessiner_panneau_selection():
    if batiment_selectionne is None:
        return
    panneau = pygame.Rect(LARGEUR_FENETRE - 350, HAUTEUR_FENETRE - 210, 330, 175)
    pygame.draw.rect(fenetre, COULEUR_PANNEAU, panneau, border_radius=10)
    pygame.draw.rect(fenetre, BLANC, panneau, 2, border_radius=10)

    texte_nom = police.render(batiment_selectionne.nom, True, BLANC)
    fenetre.blit(texte_nom, (panneau.x + 15, panneau.y + 15))

    couleur_ressource = COULEUR_OR if batiment_selectionne.type_ressource == "or_joueur" else COULEUR_ELIXIR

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


def dessiner_menu_build():
    if not menu_build_ouvert:
        return
    
    panneau_boutique = pygame.Rect((LARGEUR_FENETRE - 500) // 2, (HAUTEUR_FENETRE - 400) // 2, 500, 400)
    bouton_acheter_mine = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 90, 440, 60)
    bouton_acheter_extracteur = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 170, 440, 60)

    pygame.draw.rect(fenetre, COULEUR_PANNEAU, panneau_boutique, border_radius=15)
    pygame.draw.rect(fenetre, BLANC, panneau_boutique, 3, border_radius=15)

    titre = grande_police.render("Boutique - Acheter un bâtiment", True, BLANC)
    fenetre.blit(titre, (panneau_boutique.x + 30, panneau_boutique.y + 20))

    pygame.draw.rect(fenetre, (190, 145, 55), bouton_acheter_mine, border_radius=8)
    pygame.draw.rect(fenetre, (155, 65, 185), bouton_acheter_extracteur, border_radius=8)
    
    texte_bouton = police.render("Acheter Mine d'or (Coût: 200 Or)", True, NOIR)
    fenetre.blit(texte_bouton, (bouton_acheter_mine.x + 20, bouton_acheter_mine.y + 15))

    texte_bouton_extracteur = police.render("Acheter Extracteur (Coût: 300 Elixir)", True, NOIR)
    fenetre.blit(texte_bouton_extracteur, (bouton_acheter_extracteur.x + 20, bouton_acheter_extracteur.y + 15))


def trouver_emplacement_libre(batiment):
    for y in range(NB_LIGNES):
        for x in range(NB_COLONNES):
            if batiment_dans_terrain(batiment, x, y) and not chevauche_autre_batiment(batiment, x, y):
                return x, y
    return None


# Variables de contrôle
deplacer = False
souris_bougee = False

# Boucle principale du jeu
jeu_en_cours = True

while jeu_en_cours:
    horloge.tick(IMAGES_PAR_SECONDE)

    for evenement in pygame.event.get():
        if evenement.type == pygame.QUIT:
            jeu_en_cours = False

        if evenement.type == pygame.KEYDOWN:
            if evenement.key == pygame.K_e and batiment_selectionne is not None:
                quantite = batiment_selectionne.recolter()
                if batiment_selectionne.type_ressource == "or_joueur":
                    ressources_joueur["or"] += quantite
                else:
                    ressources_joueur["elixir"] += quantite

            if evenement.key == pygame.K_b:
                menu_build_ouvert = not menu_build_ouvert
            if evenement.key == pygame.K_ESCAPE and menu_build_ouvert:
                menu_build_ouvert = False
            if evenement.key == pygame.K_ESCAPE and not menu_build_ouvert:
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
                panneau_boutique = pygame.Rect((LARGEUR_FENETRE - 500) // 2, (HAUTEUR_FENETRE - 400) // 2, 500, 400)
                bouton_acheter_mine = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 90, 440, 60)
                bouton_acheter_extracteur = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 170, 440, 60)

                if bouton_acheter_mine.collidepoint(position_souris):
                    if ressources_joueur["or"] >= 200:
                        ressources_joueur["or"] -= 200
                        nouveau_bat = Batiment("Mine d'or", 0, 0, 2, 2, (190, 145, 55), "or_joueur", 2, 250)
                        emplacement = trouver_emplacement_libre(nouveau_bat)
                        if emplacement:
                            x, y = emplacement
                            nouveau_bat.case_x = x
                            nouveau_bat.case_y = y
                        liste_batiments.append(nouveau_bat)
                        batiment_selectionne = nouveau_bat
                        deplacer = True
                        menu_build_ouvert = False
                elif bouton_acheter_extracteur.collidepoint(position_souris):
                    if ressources_joueur["elixir"] >= 300:
                        ressources_joueur["elixir"] -= 300
                        nouveau_bat = Batiment("Extracteur d'elixir", 0, 0, 2, 2, (155, 65, 185), "elixir_joueur", 2, 250)
                        emplacement = trouver_emplacement_libre(nouveau_bat)
                        if emplacement:
                            x, y = emplacement
                            nouveau_bat.case_x = x
                            nouveau_bat.case_y = y
                        liste_batiments.append(nouveau_bat)
                        batiment_selectionne = nouveau_bat
                        deplacer = True
                        menu_build_ouvert = False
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