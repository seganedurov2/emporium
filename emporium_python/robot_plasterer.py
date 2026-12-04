"""Robot Plasterer — pygame game.

Control a tracked robot that applies plaster to wall patches.
Move left/right, raise/lower the plastering head, spray plaster on gray
patches until they turn white. Plaster mix depletes as you work — return
to the mixer station (bottom left) and press R to refill.

Controls:
  A/D or Left/Right  — move robot
  W/S or Up/Down     — raise/lower plaster head
  SPACE              — apply plaster (when head over a patch)
  R                  — refill mix at the station
  ESC                — quit
"""

import random
import sys

import pygame

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SCREEN_W = 1000
SCREEN_H = 700
FPS = 60

# Colours
COL_BG = (24, 26, 32)
COL_WALL = (60, 62, 72)
COL_PATCH_UNPLASTERED = (110, 110, 115)
COL_PATCH_PLASTERED = (235, 236, 240)
COL_PATCH_BORDER = (40, 40, 45)
COL_ROBOT = (100, 160, 220)
COL_ROBOT_TRACK = (40, 40, 45)
COL_HEAD = (220, 120, 60)
COL_HEAD_ARM = (150, 150, 160)
COL_MIXER = (80, 180, 100)
COL_MIXER_GLOW = (120, 220, 140)
COL_TEXT = (230, 230, 235)
COL_MIX_BAR_BG = (60, 60, 70)
COL_MIX_BAR_FILL = (100, 160, 220)
COL_MONEY = (180, 220, 100)

PATCH_W = 70
PATCH_H = 50
PAD_X = 20
PAD_Y = 16
COLS = 10
ROWS = 4

ROBOT_W = 70
ROBOT_H = 46
ROBOT_SPEED = 4
HEAD_SPEED = 5
HEAD_MIN_Y = 150
HEAD_MAX_Y = 560

MIX_MAX = 100.0
MIX_DRAIN_PER_PATCH = 22.0
MONEY_PER_PATCH = 25


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------
def clamp(value, low, high):
    return max(low, min(high, value))


# ---------------------------------------------------------------------------
# Patch
# ---------------------------------------------------------------------------
class Patch:
    __slots__ = ("rect", "plastered")

    def __init__(self, x, y, w, h):
        self.rect = pygame.Rect(x, y, w, h)
        self.plastered = False


# ---------------------------------------------------------------------------
# Robot
# ---------------------------------------------------------------------------
class Robot:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = y
        self.head_y = float(HEAD_MAX_Y)
        self.mix = MIX_MAX
        self.money = 0
        self.plastered_count = 0

    @property
    def rect(self):
        return pygame.Rect(int(self.x), self.y, ROBOT_W, ROBOT_H)

    @property
    def head_rect(self):
        head_w = 34
        head_h = 30
        return pygame.Rect(
            int(self.x + ROBOT_W // 2 - head_w // 2),
            int(self.head_y),
            head_w,
            head_h,
        )

    def move(self, dx, screen_w):
        self.x = clamp(self.x + dx * ROBOT_SPEED, 0, screen_w - ROBOT_W)

    def move_head(self, dy):
        self.head_y = clamp(self.head_y + dy * HEAD_SPEED, HEAD_MIN_Y, HEAD_MAX_Y)

    def refill(self):
        self.mix = MIX_MAX


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Robot Plasterer")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 20, bold=True)
        self.font_big = pygame.font.SysFont("consolas", 32, bold=True)

        self.reset()

    def reset(self):
        self.patches = []
        total_w = COLS * PATCH_W + (COLS + 1) * PAD_X
        start_x = (SCREEN_W - total_w) // 2
        wall_top = 120
        for row in range(ROWS):
            for col in range(COLS):
                x = start_x + PAD_X + col * (PATCH_W + PAD_X)
                y = wall_top + PAD_Y + row * (PATCH_H + PAD_Y)
                self.patches.append(Patch(x, y, PATCH_W, PATCH_H))

        self.robot = Robot(SCREEN_W // 2 - ROBOT_W // 2, SCREEN_H - ROBOT_H - 20)
        self.message = ""
        self.message_timer = 0
        self.game_won = False

    def unplastered_patches(self):
        return [p for p in self.patches if not p.plastered]

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return False
            if self.game_won and event.key == pygame.K_r:
                self.reset()
                return True
            if event.key == pygame.K_r:
                self.robot.refill()
                self.set_message("Mix refilled!", 120)
        return True

    def set_message(self, text, frames):
        self.message = text
        self.message_timer = frames

    def update(self, keys):
        if self.game_won:
            return

        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1
        self.robot.move(dx, SCREEN_W)

        dy = 0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += 1
        self.robot.move_head(dy)

        if keys[pygame.K_SPACE]:
            self.apply_plaster()

    def apply_plaster(self):
        if self.game_won:
            return
        if self.robot.mix <= 0:
            self.set_message("Out of mix! Refill at station (R).", 100)
            return

        head = self.robot.head_rect
        applied = False
        for patch in self.unplastered_patches():
            if head.colliderect(patch.rect) and self.robot.mix > 0:
                patch.plastered = True
                self.robot.mix = clamp(self.robot.mix - MIX_DRAIN_PER_PATCH, 0, MIX_MAX)
                self.robot.plastered_count += 1
                self.robot.money += MONEY_PER_PATCH
                applied = True

        if applied:
            self.set_message("Patch plastered!", 30)

    def check_mixer(self):
        # Mixer station occupies bottom-left area.
        mixer_rect = pygame.Rect(40, SCREEN_H - 120, 160, 90)
        if self.robot.rect.colliderect(mixer_rect) and self.robot.mix < MIX_MAX:
            self.set_message("At mixer — press R to refill", 60)

    def draw(self):
        self.screen.fill(COL_BG)

        # Floor
        pygame.draw.rect(self.screen, (34, 36, 44), (0, SCREEN_H - 80, SCREEN_W, 80))
        pygame.draw.line(self.screen, (50, 52, 60), (0, SCREEN_H - 80), (SCREEN_W, SCREEN_H - 80), 2)

        # Wall
        wall_rect = pygame.Rect(0, 100, SCREEN_W, 340)
        pygame.draw.rect(self.screen, COL_WALL, wall_rect)
        pygame.draw.line(self.screen, (40, 40, 45), (0, 100), (SCREEN_W, 100), 3)

        # Patches
        for patch in self.patches:
            colour = COL_PATCH_PLASTERED if patch.plastered else COL_PATCH_UNPLASTERED
            pygame.draw.rect(self.screen, colour, patch.rect, border_radius=4)
            pygame.draw.rect(self.screen, COL_PATCH_BORDER, patch.rect, width=2, border_radius=4)
            if not patch.plastered:
                # hatch lines to show it needs work
                for i in range(0, patch.rect.w, 14):
                    pygame.draw.line(
                        self.screen, COL_PATCH_BORDER,
                        (patch.rect.left + i, patch.rect.top),
                        (patch.rect.left + i, patch.rect.bottom), 1,
                    )

        # Mixer station (bottom left)
        mixer_rect = pygame.Rect(40, SCREEN_H - 120, 160, 90)
        glow = COL_MIXER_GLOW if self.robot.rect.colliderect(mixer_rect) else COL_MIXER
        pygame.draw.rect(self.screen, glow, mixer_rect, border_radius=8)
        pygame.draw.rect(self.screen, COL_MIXER, mixer_rect, width=3, border_radius=8)
        label = self.font.render("MIXER STATION", True, COL_BG)
        self.screen.blit(label, label.get_rect(center=mixer_rect.center))

        # Robot tracks
        track_rect = pygame.Rect(int(self.robot.x), self.robot.y + 22, ROBOT_W, ROBOT_H - 22)
        pygame.draw.rect(self.screen, COL_ROBOT_TRACK, track_rect, border_radius=4)
        # Robot body
        body_rect = pygame.Rect(int(self.robot.x + 6), self.robot.y + 6, ROBOT_W - 12, 26)
        pygame.draw.rect(self.screen, COL_ROBOT, body_rect, border_radius=4)
        # Arm
        arm_x = int(self.robot.x + ROBOT_W // 2 - 6)
        pygame.draw.line(
            self.screen, COL_HEAD_ARM,
            (arm_x, self.robot.y + 18),
            (arm_x, int(self.robot.head_y)), 10,
        )
        # Plaster head
        pygame.draw.rect(self.screen, COL_HEAD, self.robot.head_rect, border_radius=4)
        pygame.draw.rect(self.screen, (40, 40, 45), self.robot.head_rect, width=2, border_radius=4)
        # Nozzle
        nozzle = pygame.Rect(self.robot.head_rect.centerx - 6, self.robot.head_rect.bottom, 12, 8)
        pygame.draw.rect(self.screen, (180, 100, 40), nozzle)

        # Mix bar
        self.draw_mix_bar()

        # HUD
        money_surf = self.font.render(f"Money: ${self.robot.money}", True, COL_MONEY)
        self.screen.blit(money_surf, (20, 20))
        done = self.robot.plastered_count
        total = len(self.patches)
        prog_surf = self.font.render(f"Progress: {done}/{total}", True, COL_TEXT)
        self.screen.blit(prog_surf, (SCREEN_W - prog_surf.get_width() - 20, 20))

        if self.message and self.message_timer > 0:
            msg_surf = self.font.render(self.message, True, COL_TEXT)
            self.screen.blit(msg_surf, msg_surf.get_rect(center=(SCREEN_W // 2, SCREEN_H - 40)))
            self.message_timer -= 1

        if self.game_won:
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            self.screen.blit(overlay, (0, 0))
            win = self.font_big.render("WALL COMPLETE!", True, COL_MONEY)
            self.screen.blit(win, win.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 - 20)))
            hint = self.font.render("Press R to play again", True, COL_TEXT)
            self.screen.blit(hint, hint.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + 30)))

        pygame.display.flip()

    def draw_mix_bar(self):
        bar_w = 200
        bar_h = 18
        x = 20
        y = 56
        bg = pygame.Rect(x, y, bar_w, bar_h)
        fill = pygame.Rect(x, y, int(bar_w * (self.robot.mix / MIX_MAX)), bar_h)
        pygame.draw.rect(self.screen, COL_MIX_BAR_BG, bg, border_radius=4)
        pygame.draw.rect(self.screen, COL_MIX_BAR_FILL, fill, border_radius=4)
        pygame.draw.rect(self.screen, COL_PATCH_BORDER, bg, width=2, border_radius=4)
        label = self.font.render("MIX", True, COL_TEXT)
        self.screen.blit(label, (x + 6, y - 20))

    def run(self):
        running = True
        while running:
            keys = pygame.key.get_pressed()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif not self.handle_event(event):
                    running = False

            self.update(keys)
            self.check_mixer()
            self.draw()

            if not any(not p.plastered for p in self.patches):
                self.game_won = True

            self.clock.tick(FPS)

        pygame.quit()
        sys.exit()


def main():
    Game().run()


if __name__ == "__main__":
    main()
