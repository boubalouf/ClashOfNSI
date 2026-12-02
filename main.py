import pygame
import sys
import time

pygame.init()

# Fenêtre et horloge
LARGEUR_FENETRE = 1100
HAUTEUR_FENETRE = 720
fenetre = pygame.display.set_mode((LARGEUR_FENETRE, HAUTEUR_FENETRE))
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

# Grille et terrain
TAILLE_CASE = 40
NB_COLONNES = 22
NB_LIGNES = 15
TERRAIN_X = 0
TERRAIN_Y = 100
LARGEUR_TERRAIN = NB_COLONNES * TAILLE_CASE
HAUTEUR_TERRAIN = NB_LIGNES * TAILLE_CASE

# Ressources du joueur
or_joueur = 500
elixir_joueur = 500
# Variable pour savoir si le menu d'achat est ouvert
menu_build_ouvert = False

# Rectangles des boutons de la boutique (définis globalement pour pouvoir cliquer dessus)
panneau_boutique = pygame.Rect(300, 150, 500, 400)
bouton_acheter_mine = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 90, 440, 60)
bouton_acheter_extracteur = pygame.Rect(panneau_boutique.x + 30, panneau_boutique.y + 170, 440, 60)

#Images
image_mine = pygame.image.load("assets/mine.png").convert_alpha()
image_extracteur = pygame.image.load("assets/extracteur.png").convert_alpha()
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
        """Convertit la position grille en rectangle pixels."""
        return pygame.Rect(
            TERRAIN_X + self.case_x * TAILLE_CASE,
            TERRAIN_Y + self.case_y * TAILLE_CASE,
            self.width * TAILLE_CASE,
            self.height * TAILLE_CASE
        )

    def mettre_a_jour_production(self):
        """Incrémente le stock en fonction du temps écoulé."""
        maintenant = time.time()
        temps_ecoule = maintenant - self.last_production_time
        self.last_production_time = maintenant

        if self.stock_actuel < self.stock_maximum:
            self.stock_actuel += self.production_seconde * temps_ecoule
            self.stock_actuel = min(self.stock_actuel, self.stock_maximum)

    def recolter(self):
        """Vide le stock actuel et retourne la quantité."""
        quantite = int(self.stock_actuel)
        self.stock_actuel -= quantite
        return quantite

    def dessiner(self, surface, selectionne=False):
        """Dessine l'image du bâtiment et ses informations."""
        rectangle = self.obtenir_rectangle()

        if self.type_ressource == "or_joueur":
            img = image_mine  
        else:
            img = image_extracteur
        img_redimensionnee = pygame.transform.scale(img, (rectangle.width, rectangle.height))

        surface.blit(img_redimensionnee, rectangle.topleft)

        texte_stock = petite_police.render(
            f"{int(self.stock_actuel)}/{self.stock_maximum}", True, BLANC
        )
        fond_stock = pygame.Rect(rectangle.x, rectangle.y - 22, rectangle.width, 20)
        pygame.draw.rect(surface, FONCE, fond_stock, border_radius=4)
        surface.blit(texte_stock, texte_stock.get_rect(center=fond_stock.center))
        if selectionne:
            pygame.draw.rect(surface, BLEU, rectangle.inflate(8, 8), 3, border_radius=10)

# Création des bâtiments initiaux
mine_or = Batiment(
    nom="Mine d'or",
    case_x=4, case_y=4,
    largeur=3, hauteur=3,
    couleur=(190, 145, 55),
    type_ressource="or_joueur",
    production_seconde=2,
    stock_maximum=250
)

extracteur_elixir = Batiment(
    nom="Extracteur d'elixir",
    case_x=12, case_y=6,
    largeur=3, hauteur=3,
    couleur=(155, 65, 185),
    type_ressource="elixir_joueur",
    production_seconde=2,
    stock_maximum=250
)

liste_batiments = []
batiment_selectionne = None


def dessiner_terrain():
    """Dessine le fond et la grille du terrain."""
    rectangle_terrain = pygame.Rect(TERRAIN_X, TERRAIN_Y, LARGEUR_TERRAIN, HAUTEUR_TERRAIN)
    pygame.draw.rect(fenetre, HERBE, rectangle_terrain)

    for ligne in range(NB_LIGNES):
        for colonne in range(NB_COLONNES):
            if (ligne + colonne) % 2 == 0:
                case = pygame.Rect(
                    TERRAIN_X + colonne * TAILLE_CASE,
                    TERRAIN_Y + ligne * TAILLE_CASE,
                    TAILLE_CASE,
                    TAILLE_CASE
                )
                pygame.draw.rect(fenetre, HERBE_CLAIRE, case)

    pygame.draw.rect(fenetre, FONCE, rectangle_terrain, 3)


def dessiner_barre_ressources():
    """Affiche le bandeau supérieur avec l'or et l'élixir."""
    pygame.draw.rect(fenetre, COULEUR_PANNEAU, (0, 0, LARGEUR_FENETRE, TERRAIN_Y))

    titre = grande_police.render("CLASH OF NSI", True, BLANC)
    fenetre.blit(titre, (20, 12))

    texte_or = police.render(f"Or : {or_joueur}", True, COULEUR_OR)
    texte_elixir = police.render(f"Elixir : {elixir_joueur}", True, COULEUR_ELIXIR)
    fenetre.blit(texte_or, (300, 25))
    fenetre.blit(texte_elixir, (500, 25))

    indication = petite_police.render("Clic : selection | Glisser : deplacer | B : Ouvrir/Fermer le menu de build | E: Récolter la ressource du bâtiment", True, BLANC)
    fenetre.blit(indication, (760, 30))


def dessiner_panneau_selection():
    """Affiche les détails du bâtiment sélectionné."""
    if batiment_selectionne is None:
        return
    panneau = pygame.Rect(750, 510, 330, 175)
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


def recolter_batiments_pleins():
    """Récolte automatiquement si un bâtiment atteint son stockage max."""
    global or_joueur, elixir_joueur

    for batiment in liste_batiments:
        if batiment.stock_actuel >= batiment.stock_maximum:
            quantite = batiment.recolter()
            if batiment.type_ressource == "or_joueur":
                or_joueur += quantite
            elif batiment.type_ressource == "elixir_joueur":
                elixir_joueur += quantite


def batiment_dans_terrain(batiment, case_x, case_y):
    """Vérifie si le bâtiment reste dans les limites de la grille."""
    return (
        case_x >= 0 and case_y >= 0
        and case_x + batiment.width <= NB_COLONNES
        and case_y + batiment.height <= NB_LIGNES
    )


def chevauche_autre_batiment(batiment, case_x, case_y):
    """Vérifie les collisions avec les autres bâtiments."""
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
    """Déplace un bâtiment si la position est valide."""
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
    """Trouve un emplacement libre pour un nouveau bâtiment."""
    for y in range(NB_LIGNES):
        for x in range(NB_COLONNES):
            if batiment_dans_terrain(batiment, x, y) and not chevauche_autre_batiment(batiment, x, y):
                return x, y
    return None
# Variables de contrôle du déplacement
deplacer = False
decalage_x = 0
decalage_y = 0

# Boucle principale du jeu
jeu_en_cours = True

while jeu_en_cours:
    horloge.tick(IMAGES_PAR_SECONDE)

    # Gestion des événements
    for evenement in pygame.event.get():
        if evenement.type == pygame.QUIT:
            jeu_en_cours = False

        # Touche E pour récolter manuellement
        if evenement.type == pygame.KEYDOWN:
            if evenement.key == pygame.K_e and batiment_selectionne is not None:
                quantite = batiment_selectionne.recolter()
                if batiment_selectionne.type_ressource == "or_joueur":
                    or_joueur += quantite
                else:
                    elixir_joueur += quantite

        # Clic gauche : sélection et début du déplacement
        if evenement.type == pygame.MOUSEBUTTONDOWN and evenement.button == 1:
            position_souris = pygame.mouse.get_pos()
            batiment_clique = None
            if menu_build_ouvert:
                if bouton_acheter_mine.collidepoint(position_souris):
                    if or_joueur >= 200:
                        or_joueur -= 200
                        nouveau_bat = Batiment("Mine d'or", 0, 0, 3, 3, (190, 145, 55), "or_joueur", 2, 250)
                        emplacement = trouver_emplacement_libre(nouveau_bat)
                        if emplacement:
                            x, y = emplacement
                            nouveau_bat.case_x = x
                            nouveau_bat.case_y = y
                        liste_batiments.append(nouveau_bat)
                        batiment_selectionne = nouveau_bat
                        deplacer = True
                        menu_build_ouvert = False  # Ferme le menu après l'achat
                elif bouton_acheter_extracteur.collidepoint(position_souris):
                    if elixir_joueur >= 300:
                        elixir_joueur -= 300
                        nouveau_bat = Batiment("Extracteur d'elixir", 0, 0, 3, 3, (155, 65, 185), "elixir_joueur", 2, 250)
                        emplacement = trouver_emplacement_libre(nouveau_bat)
                        if emplacement:
                            x, y = emplacement
                            nouveau_bat.case_x = x
                            nouveau_bat.case_y = y
                        liste_batiments.append(nouveau_bat)
                        batiment_selectionne = nouveau_bat
                        deplacer = True
                        menu_build_ouvert = False  # Ferme le menu après l'achat
            
            for batiment in reversed(liste_batiments):
                if batiment.obtenir_rectangle().collidepoint(position_souris):
                    batiment_clique = batiment
                    break

            if batiment_clique is not None:
                batiment_selectionne = batiment_clique
                deplacer = True
                rectangle = batiment_selectionne.obtenir_rectangle()
                decalage_x = position_souris[0] - rectangle.x
                decalage_y = position_souris[1] - rectangle.y
            else:
                batiment_selectionne = None
                deplacer = False

        # Relâcher le clic : fin du déplacement
        if evenement.type == pygame.MOUSEBUTTONUP and evenement.button == 1:
            if deplacer and batiment_selectionne is not None:
                position_souris = pygame.mouse.get_pos()
                destination_x = position_souris[0] - decalage_x
                destination_y = position_souris[1] - decalage_y

                case_x = round((destination_x - TERRAIN_X) / TAILLE_CASE)
                case_y = round((destination_y - TERRAIN_Y) / TAILLE_CASE)

                deplacer_batiment(batiment_selectionne, case_x, case_y)

            deplacer = False
        if evenement.type == pygame.KEYDOWN:
            # Ouvrir/Fermer le menu de build avec la touche 'b'
            if evenement.key == pygame.K_b:
                menu_build_ouvert = not menu_build_ouvert

    # Mise à jour des productions
    for batiment in liste_batiments:
        batiment.mettre_a_jour_production()

    recolter_batiments_pleins()

    # Affichage graphique
    fenetre.fill(NOIR)
    dessiner_terrain()
    dessiner_barre_ressources()

    for batiment in liste_batiments:
        batiment.dessiner(fenetre, selectionne=(batiment is batiment_selectionne))

    dessiner_panneau_selection()
    dessiner_menu_build()
    pygame.display.flip()

pygame.quit()
sys.exit()