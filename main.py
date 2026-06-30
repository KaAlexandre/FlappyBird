import pygame as pg
import random
import sys
import os

def resource_path(relative_path):
    """Retorna o caminho correto tanto rodando pelo Python quanto pelo exe."""
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class FlyingBird:
    def __init__(self, windows_size):
        self.white  = (255, 255, 255)
        self.black  = (  0,   0,   0)
        self.orange = (255, 165,   0)
        self.green  = ( 50, 200,  50)
        self.red    = (220,  50,  50)
        self.sky    = (113, 197, 207)

        self.window = pg.display.set_mode(windows_size)
        pg.display.set_caption("Flying Bird")

        pg.font.init()
        self.font       = pg.font.SysFont("Courier New", 50, bold=True)
        self.font_small = pg.font.SysFont("Courier New", 28, bold=True)
        self.font_big   = pg.font.SysFont("Courier New", 72, bold=True)

        self.clock = pg.time.Clock()
        self.last_click_status = (False, False, False)

        # Configurações do jogo
        self.gravity       = 5
        self.WIN_SCORE     = 10          # pontos para vencer
        self.PIPE_GAP      = 200         # espaço entre canos (pixels)
        self.PIPE_SPEED    = 3.0

        # Estados: 'menu' | 'playing' | 'dead' | 'win'
        self.state = 'menu'

        # Carrega (ou gera) imagens
        self._load_assets()

        self._init_positions()

    # ------------------------------------------------------------------
    # Assets
    # ------------------------------------------------------------------
    def _load_assets(self):
        """Tenta carregar imagens; se não encontrar, cria superfícies coloridas."""
        def try_load(path, fallback_color, size):
            try:
                img = pg.image.load(path).convert_alpha()
                return pg.transform.scale(img, size)
            except Exception:
                surf = pg.Surface(size, pg.SRCALPHA)
                surf.fill(fallback_color)
                return surf

        self.background = try_load(resource_path('assets/Background.png'),            self.sky,        (1280, 634))
        self.bird_img   = try_load(resource_path('assets/Bird.png'),                  (255, 200,   0), ( 51,  36))
        self.ground_img = try_load(resource_path('assets/Ground.png'),                (180, 120,  40), (1280,  86))
        self.pipe_img   = try_load(resource_path('assets/Pipe.png'),                  ( 80, 180,  80), (123,  600))
        self.pipe_usd   = try_load(resource_path('assets/Pipe Up Side Down.png'),     ( 80, 180,  80), (123,  600))

    # ------------------------------------------------------------------
    # Posições iniciais
    # ------------------------------------------------------------------
    def _init_positions(self):
        self.bird_pos      = [100, 280]
        self.vertical_speed = 0
        self.score          = 0
        self.last_random_h  = 0
        self.bird_passing   = False

        spacing = 400
        self.pipes = [
            [400  + i * spacing, self._new_pipe_height()]
            for i in range(5)
        ]

        self.bg_x      = [0, 1280]
        self.ground_x  = [0, 1280, 2560]

    # ------------------------------------------------------------------
    # Altura aleatória do cano
    # ------------------------------------------------------------------
    def _new_pipe_height(self):
        # altura Y onde o cano inferior começa
        # janela tem 720px; ground em 634; PIPE_GAP entre canos
        # cano inferior: entre 350 e 580
        new_h = random.randint(350, 530)
        while new_h == self.last_random_h:
            new_h = random.randint(350, 530)
        self.last_random_h = new_h
        return new_h

    # ------------------------------------------------------------------
    # Input de mouse (detecta clique único)
    # ------------------------------------------------------------------
    def mouse_has_clicked(self, current):
        result = [False, False, False]
        for i in range(3):
            if not self.last_click_status[i] and current[i]:
                result[i] = True
        return tuple(result)

    # ------------------------------------------------------------------
    # Limpa tela
    # ------------------------------------------------------------------
    def clear_window(self):
        self.window.fill(self.sky)

    # ------------------------------------------------------------------
    # Desenha o jogo
    # ------------------------------------------------------------------
    def draw_board(self):
        # Backgrounds
        for bx in self.bg_x:
            self.window.blit(self.background, (bx, 0))

        # Canos
        for px, py in self.pipes:
            self.window.blit(self.pipe_img, (px, py))                      # inferior
            self.window.blit(self.pipe_usd, (px, py - 600 - self.PIPE_GAP))  # superior

        # Chão
        for gx in self.ground_x:
            self.window.blit(self.ground_img, (gx, 634))

        # Pássaro
        self.window.blit(self.bird_img, (self.bird_pos[0], self.bird_pos[1]))

    # ------------------------------------------------------------------
    # Movimentação
    # ------------------------------------------------------------------
    def movement(self):
        # Canos
        for pipe in self.pipes:
            pipe[0] -= self.PIPE_SPEED

        # Recicla cano que saiu da tela
        if self.pipes[0][0] <= -123:
            self.pipes.pop(0)
            last_x = self.pipes[-1][0]
            self.pipes.append([last_x + 400, self._new_pipe_height()])

        # Background
        self.bg_x = [x - self.PIPE_SPEED for x in self.bg_x]
        if self.bg_x[0] <= -1280:
            self.bg_x = [0, 1280]

        # Chão
        self.ground_x = [x - self.PIPE_SPEED for x in self.ground_x]
        if self.ground_x[0] <= -1280:
            self.ground_x = [0, 1280, 2560]

        # Pássaro – física
        if self.vertical_speed < 8:
            self.vertical_speed += self.gravity / 12
        self.bird_pos[1] += self.vertical_speed

    # ------------------------------------------------------------------
    # Pontuação
    # ------------------------------------------------------------------
    def update_score(self):
        px, _ = self.pipes[0]
        bird_right = self.bird_pos[0] + 51

        if px < bird_right < px + 123 + self.PIPE_SPEED:
            if not self.bird_passing:
                self.bird_passing = True
        else:
            if self.bird_passing:
                self.score += 1
                self.bird_passing = False

        # Placar
        self._draw_label(str(self.score), 1100, 30, 150, 80)

        # Verifica vitória
        if self.score >= self.WIN_SCORE:
            self.state = 'win'

    # ------------------------------------------------------------------
    # Colisão
    # ------------------------------------------------------------------
    def check_collision(self):
        bx, by = self.bird_pos
        bw, bh = 51, 36

        for px, py in self.pipes:
            # Retângulo do cano inferior
            pipe_lower = pg.Rect(px, py, 123, 600)
            # Retângulo do cano superior
            pipe_upper = pg.Rect(px, py - 600 - self.PIPE_GAP, 123, 600)
            bird_rect  = pg.Rect(bx + 5, by + 5, bw - 10, bh - 10)  # margem de tolerância

            if bird_rect.colliderect(pipe_lower) or bird_rect.colliderect(pipe_upper):
                self.state = 'dead'
                return

        # Chão
        if by + bh > 634:
            self.state = 'dead'

        # Teto
        if by < 0:
            self.bird_pos[1] = 0
            self.vertical_speed = 0

    # ------------------------------------------------------------------
    # Tela de MENU
    # ------------------------------------------------------------------
    def draw_menu(self, mouse):
        self.clear_window()
        self.window.blit(self.background, (0, 0))
        self.window.blit(self.ground_img, (0, 634))
        self.window.blit(self.bird_img, (self.bird_pos[0], self.bird_pos[1]))

        # Título
        self._draw_text_centered("FLAPPY BIRD", self.font_big, self.white, 180, shadow=True)

        # Controles
        controls = [
            "ESPACO  -  Voar",
            "R       -  Reiniciar",
            "ESC     -  Sair",
            f"Meta: {self.WIN_SCORE} pontos para vencer!",
        ]
        for i, line in enumerate(controls):
            self._draw_text_centered(line, self.font_small, self.white, 320 + i * 40, shadow=True)

        # Botão jogar
        clicked = self._draw_button("JOGAR", 490, 540, 220, 70, mouse)
        if clicked:
            self._init_positions()
            self.state = 'playing'

    # ------------------------------------------------------------------
    # Tela de FIM DE JOGO
    # ------------------------------------------------------------------
    def draw_dead_screen(self, mouse):
        self._draw_text_centered("FIM DE JOGO", self.font_big, self.red, 240, shadow=True)
        self._draw_text_centered(f"Pontuacao: {self.score}", self.font, self.white, 340, shadow=True)
        clicked = self._draw_button("REINICIAR", 490, 430, 300, 70, mouse)
        if clicked:
            self._init_positions()
            self.state = 'playing'

    # ------------------------------------------------------------------
    # Tela de VITÓRIA AO ATINGIR OS 10 PONTOS
    # ------------------------------------------------------------------
    def draw_win_screen(self, mouse):
        self._draw_text_centered("PARABÉNS, VOCE VENCEU!", self.font_big, self.green, 240, shadow=True)
        self._draw_text_centered(f"Pontuacao: {self.score}", self.font, self.white, 340, shadow=True)
        clicked = self._draw_button("JOGAR NOVAMENTE", 390, 430, 500, 70, mouse)
        if clicked:
            self._init_positions()
            self.state = 'playing'

    # ------------------------------------------------------------------
    # Helpers de UI
    # ------------------------------------------------------------------
    def _draw_text_centered(self, text, font, color, y, shadow=False):
        surf = font.render(text, True, color)
        x = (self.window.get_width() - surf.get_width()) // 2
        if shadow:
            shadow_surf = font.render(text, True, self.black)
            self.window.blit(shadow_surf, (x + 2, y + 2))
        self.window.blit(surf, (x, y))

    def _draw_label(self, text, x, y, w, h):
        border = 4
        pg.draw.rect(self.window, self.orange, (x, y, w, h))
        pg.draw.rect(self.window, self.black,  (x, y, w, h), border)
        surf = self.font.render(text, True, self.white)
        tx = x + (w - surf.get_width())  // 2
        ty = y + (h - surf.get_height()) // 2
        self.window.blit(surf, (tx, ty))

    def _draw_button(self, text, x, y, w, h, mouse):
        """Desenha botão e retorna True se foi clicado."""
        pos, pressed, clicked = mouse
        rect = pg.Rect(x, y, w, h)
        color = tuple(min(c + 60, 255) for c in self.orange) if rect.collidepoint(pos) else self.orange
        pg.draw.rect(self.window, color, rect, border_radius=8)
        pg.draw.rect(self.window, self.black, rect, 3, border_radius=8)
        surf = self.font.render(text, True, self.white)
        self.window.blit(surf, (x + (w - surf.get_width()) // 2, y + (h - surf.get_height()) // 2))
        return rect.collidepoint(pos) and clicked[0]

    # ------------------------------------------------------------------
    # Pulo
    # ------------------------------------------------------------------
    def jump(self):
        self.vertical_speed = -10


# ======================================================================
# Loop principal
# ======================================================================
def main():
    pg.init()
    game = FlyingBird((1280, 720))

    while True:
        # Eventos
        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                quit()
            if event.type == pg.KEYDOWN:
                key = pg.key.name(event.key)
                if key == 'escape':
                    pg.quit()
                    quit()
                if key == 'space' and game.state == 'playing':
                    game.jump()
                if key == 'r' and game.state in ('dead', 'win'):
                    game._init_positions()
                    game.state = 'playing'

        # Mouse
        mouse_pos     = pg.mouse.get_pos()
        mouse_pressed = pg.mouse.get_pressed()
        mouse_clicked = game.mouse_has_clicked(mouse_pressed)
        mouse         = (mouse_pos, mouse_pressed, mouse_clicked)

        game.clock.tick(60)
        game.clear_window()

        if game.state == 'menu':
            game.draw_menu(mouse)

        elif game.state == 'playing':
            game.draw_board()
            game.movement()
            game.update_score()
            game.check_collision()

        elif game.state == 'dead':
            game.draw_board()
            game.draw_dead_screen(mouse)

        elif game.state == 'win':
            game.draw_board()
            game.draw_win_screen(mouse)

        game.last_click_status = mouse_pressed
        pg.display.update()


if __name__ == '__main__':
    main()