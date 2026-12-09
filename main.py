import pygame
import sys
import subprocess
import gif_pygame
pygame.init()


WIDTH, HEIGHT = 1080, 720
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Menu-ClashOfNSI")


background = gif_pygame.load("assets/menu.gif")
original_frames = [
    (surf.copy(), duration) for surf, duration in background.frames
]
for i, (orig_surf, duration) in enumerate(original_frames):
    background.frames[i] = (pygame.transform.scale(orig_surf, (WIDTH, HEIGHT)), duration)

pygame.mixer.music.load("assets/menu.wav")
pygame.mixer.music.play(-1)

#Couleurs
WHITE = (255, 255, 255)
TRANSLUCENT_BLUE = (0, 80, 200, 180)
HOVER_BLUE = (0, 140, 255, 220)
SHADOW=(0, 0, 0)

#Polices
FONT_TITLE = pygame.font.SysFont("Arial", 72)
FONT_BUTTON = pygame.font.SysFont("Arial", 36)

class Button:
    def __init__(self, text, center_y, action):
        self.text = text
        self.action = action
        self.center_y = center_y
        self.width, self.height = 320, 70
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.rect.center = (WIDTH // 2, center_y)

    def draw(self, win, mouse_pos):
        is_hover= self.rect.collidepoint(mouse_pos)
        color = HOVER_BLUE if is_hover else TRANSLUCENT_BLUE
        button_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        pygame.draw.rect(button_surface, color, (0, 0, self.width, self.height), border_radius=16)
        win.blit(button_surface, self.rect)

        text_surf = FONT_BUTTON.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)

        shadow= FONT_BUTTON.render(self.text, True, SHADOW)
        win.blit(shadow, (text_rect.x + 2, text_rect.y + 2))
        win.blit(text_surf, text_rect)

    def is_clicked(self, mouse_pos,mouse_pressed):
        return self.rect.collidepoint(mouse_pos) and mouse_pressed[0]



buttons = [
    Button("Nouvelle Partie", 320,"new"),
    Button("Charger Partie", 400,"load"),
    Button("Quitter", 520,"quit")
]

running = True
clock = pygame.time.Clock()

while running:
    clock.tick(60)
    background.render(screen, (0, 0))

    mouse_pos = pygame.mouse.get_pos()
    mouse_pressed = pygame.mouse.get_pressed()

    title= FONT_TITLE.render("Clash of NSI", True, WHITE)
    shadow= FONT_TITLE.render("Clash of NSI", True, SHADOW)
    screen.blit(shadow, (WIDTH//2 - title.get_width()//2 +3, 100 +3))
    screen.blit(title, (WIDTH//2 - title.get_width()//2, 100))


    for btn in buttons:
        btn.draw(screen, mouse_pos)
        if btn.is_clicked(mouse_pos, mouse_pressed):
            if btn.is_clicked(mouse_pos, mouse_pressed):
                pygame.time.delay(200)  # Ajout d'un délai pour éviter les clics multiples
                if btn.action == "new":
                    running = False
                    subprocess.run(["python3", "game.py", "--mode", "new"])
                    pygame.quit()


                    
                elif btn.action == "load":
                    running = False
                    
                    subprocess.run(["python3", "game.py", "--mode", "load"])
                    pygame.quit()
                elif btn.action == "quit":
                    running = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    pygame.display.flip()

pygame.quit()
            