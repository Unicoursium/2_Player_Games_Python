import math
import pygame

WIDTH, HEIGHT = 900, 700
CENTER = (WIDTH // 2, HEIGHT // 2)
BOARD_RADIUS = 250

# Dartboard proportions (standard)
DOUBLE_OUTER = BOARD_RADIUS
DOUBLE_INNER = BOARD_RADIUS * (162 / 170)
TRIPLE_OUTER = BOARD_RADIUS * (107 / 170)
TRIPLE_INNER = BOARD_RADIUS * (99 / 170)
OUTER_BULL = BOARD_RADIUS * (15.9 / 170)
INNER_BULL = BOARD_RADIUS * (6.35 / 170)

SECTOR_VALUES = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]
ANGLE_PER_SECTOR = 360 / 20

BG = (20, 30, 40)
WHITE = (245, 245, 245)
BLACK = (30, 30, 30)
RED = (200, 40, 40)
GREEN = (40, 150, 60)
GOLD = (220, 190, 40)
BLUE = (40, 170, 220)


class DartGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("301 Dart Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 32)
        self.small_font = pygame.font.SysFont(None, 26)
        self.number_font = pygame.font.SysFont(None, 30)

        self.score = 301
        self.phase = "x_aim"  # x_aim -> y_aim -> result
        self.cursor_x = CENTER[0] - BOARD_RADIUS
        self.cursor_y = CENTER[1] - BOARD_RADIUS
        self.x_dir = 1
        self.y_dir = 1
        self.x_speed = 360  # px/s
        self.y_speed = 360

        self.fixed_x = None
        self.fixed_y = None
        self.last_hit = None
        self.last_desc = ""

    def reset_turn(self):
        self.phase = "x_aim"
        self.cursor_x = CENTER[0] - BOARD_RADIUS
        self.cursor_y = CENTER[1] - BOARD_RADIUS
        self.x_dir = 1
        self.y_dir = 1
        self.fixed_x = None
        self.fixed_y = None

    def draw_board(self):
        # Base circle and scoring rings. The 20 segment is centered at the top.
        pygame.draw.circle(self.screen, BLACK, CENTER, int(BOARD_RADIUS))

        half_sector = ANGLE_PER_SECTOR / 2
        for i, value in enumerate(SECTOR_VALUES):
            start_deg = -90 - half_sector + i * ANGLE_PER_SECTOR
            end_deg = start_deg + ANGLE_PER_SECTOR
            single_color = WHITE if i % 2 == 0 else BLACK
            triple_color = RED if i % 2 == 0 else GREEN
            double_color = GREEN if i % 2 == 0 else RED

            self.draw_sector_ring(OUTER_BULL, TRIPLE_INNER, start_deg, end_deg, single_color)
            self.draw_sector_ring(TRIPLE_INNER, TRIPLE_OUTER, start_deg, end_deg, triple_color)
            self.draw_sector_ring(TRIPLE_OUTER, DOUBLE_INNER, start_deg, end_deg, single_color)
            self.draw_sector_ring(DOUBLE_INNER, DOUBLE_OUTER, start_deg, end_deg, double_color)
            self.draw_sector_number(value, -90 + i * ANGLE_PER_SECTOR)

        pygame.draw.circle(self.screen, GREEN, CENTER, int(OUTER_BULL))
        pygame.draw.circle(self.screen, RED, CENTER, int(INNER_BULL))

        # Sector divider lines
        for i in range(20):
            a = math.radians(-90 - half_sector + i * ANGLE_PER_SECTOR)
            x = CENTER[0] + BOARD_RADIUS * math.cos(a)
            y = CENTER[1] + BOARD_RADIUS * math.sin(a)
            pygame.draw.line(self.screen, (80, 80, 80), CENTER, (x, y), 1)

    def draw_sector_ring(self, r_in, r_out, start_deg, end_deg, color):
        points = []
        for deg in range(int(start_deg), int(end_deg) + 1, 2):
            rad = math.radians(deg)
            points.append((CENTER[0] + r_out * math.cos(rad), CENTER[1] + r_out * math.sin(rad)))
        for deg in range(int(end_deg), int(start_deg) - 1, -2):
            rad = math.radians(deg)
            points.append((CENTER[0] + r_in * math.cos(rad), CENTER[1] + r_in * math.sin(rad)))
        pygame.draw.polygon(self.screen, color, points)

    def draw_sector_number(self, value, angle_deg):
        number_radius = BOARD_RADIUS + 28
        rad = math.radians(angle_deg)
        x = CENTER[0] + number_radius * math.cos(rad)
        y = CENTER[1] + number_radius * math.sin(rad)
        text = self.number_font.render(str(value), True, WHITE)
        rect = text.get_rect(center=(x, y))
        self.screen.blit(text, rect)

    def calculate_score(self, x, y):
        dx = x - CENTER[0]
        dy = y - CENTER[1]
        r = math.hypot(dx, dy)

        if r > DOUBLE_OUTER:
            return 0, "Miss"
        if r <= INNER_BULL:
            return 50, "Inner bull (50)"
        if r <= OUTER_BULL:
            return 25, "Outer bull (25)"

        # Convert angle so 0 is top and increases clockwise. Add half a
        # sector so the 20 segment is centered at the top of the board.
        angle = (math.degrees(math.atan2(dy, dx)) + 90) % 360
        sector_idx = int(((angle + ANGLE_PER_SECTOR / 2) % 360) // ANGLE_PER_SECTOR)
        base = SECTOR_VALUES[sector_idx]

        if TRIPLE_INNER <= r <= TRIPLE_OUTER:
            return base * 3, f"Triple {base} x3"
        if DOUBLE_INNER <= r <= DOUBLE_OUTER:
            return base * 2, f"Double {base} x2"
        return base, f"Single {base}"

    def apply_throw(self):
        pts, desc = self.calculate_score(self.fixed_x, self.fixed_y)
        self.last_hit = (self.fixed_x, self.fixed_y)
        self.last_desc = f"Hit: {desc}, scored {pts}"

        # 301 regular rule: score cannot go below 0, bust keeps score
        if self.score - pts >= 0:
            self.score -= pts
        else:
            self.last_desc += " (Bust, no points deducted)"

        self.phase = "result"

    def update(self, dt):
        if self.phase == "x_aim":
            self.cursor_x += self.x_speed * self.x_dir * dt
            left = CENTER[0] - BOARD_RADIUS
            right = CENTER[0] + BOARD_RADIUS
            if self.cursor_x <= left:
                self.cursor_x = left
                self.x_dir = 1
            elif self.cursor_x >= right:
                self.cursor_x = right
                self.x_dir = -1

        elif self.phase == "y_aim":
            self.cursor_y += self.y_speed * self.y_dir * dt
            top = CENTER[1] - BOARD_RADIUS
            bottom = CENTER[1] + BOARD_RADIUS
            if self.cursor_y <= top:
                self.cursor_y = top
                self.y_dir = 1
            elif self.cursor_y >= bottom:
                self.cursor_y = bottom
                self.y_dir = -1

    def draw_ui(self):
        score_surf = self.font.render(f"Remaining score: {self.score}", True, GOLD)
        self.screen.blit(score_surf, (20, 20))

        if self.phase == "x_aim":
            hint = "Step 1: Press SPACE to lock the X coordinate"
        elif self.phase == "y_aim":
            hint = "Step 2: Press SPACE to lock the Y coordinate and throw"
        else:
            hint = "Press ENTER for the next dart"
        hint_surf = self.small_font.render(hint, True, BLUE)
        self.screen.blit(hint_surf, (20, 60))

        if self.last_desc:
            desc_surf = self.small_font.render(self.last_desc, True, WHITE)
            self.screen.blit(desc_surf, (20, HEIGHT - 50))

        if self.score == 0:
            win = self.font.render("You reached exactly 0. You win!", True, (255, 120, 120))
            self.screen.blit(win, (20, 100))

    def draw_cursors(self):
        if self.phase == "x_aim":
            x = int(self.cursor_x)
            pygame.draw.line(self.screen, BLUE, (x, CENTER[1] - BOARD_RADIUS), (x, CENTER[1] + BOARD_RADIUS), 2)
        elif self.phase == "y_aim":
            x = int(self.fixed_x)
            y = int(self.cursor_y)
            pygame.draw.line(self.screen, BLUE, (x, CENTER[1] - BOARD_RADIUS), (x, CENTER[1] + BOARD_RADIUS), 2)
            pygame.draw.line(self.screen, BLUE, (CENTER[0] - BOARD_RADIUS, y), (CENTER[0] + BOARD_RADIUS, y), 2)

        if self.last_hit:
            pygame.draw.circle(self.screen, (255, 255, 0), (int(self.last_hit[0]), int(self.last_hit[1])), 6)

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        if self.phase == "x_aim" and self.score > 0:
                            self.fixed_x = self.cursor_x
                            self.phase = "y_aim"
                        elif self.phase == "y_aim" and self.score > 0:
                            self.fixed_y = self.cursor_y
                            self.apply_throw()
                    elif event.key == pygame.K_RETURN:
                        if self.phase == "result" and self.score > 0:
                            self.reset_turn()

            self.update(dt)
            self.screen.fill(BG)
            self.draw_board()
            self.draw_cursors()
            self.draw_ui()
            pygame.display.flip()

        pygame.quit()


if __name__ == "__main__":
    DartGame().run()
