import math
import os
import random
import sys
import time

try:
    import msvcrt
except ImportError:
    msvcrt = None


WIDTH = 78
HEIGHT = 24
PADDLE_HEIGHT = 5
WIN_SCORE = 7
FRAME_TIME = 1 / 30


def clear_screen():
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def hide_cursor():
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def show_cursor():
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


def enable_ansi_on_windows():
    if os.name == "nt":
        os.system("")


def get_key():
    if msvcrt is None or not msvcrt.kbhit():
        return None

    key = msvcrt.getch()
    if key in (b"\x00", b"\xe0"):
        key = msvcrt.getch()
    try:
        return key.decode("utf-8").lower()
    except UnicodeDecodeError:
        return None


class Pong:
    def __init__(self):
        self.player_y = HEIGHT // 2 - PADDLE_HEIGHT // 2
        self.cpu_y = HEIGHT // 2 - PADDLE_HEIGHT // 2
        self.player_score = 0
        self.cpu_score = 0
        self.paused = False
        self.running = True
        self.message = "W/S move  P pause  R reset  Q quit"
        self.reset_ball(random.choice([-1, 1]))

    def reset_ball(self, direction):
        self.ball_x = WIDTH // 2
        self.ball_y = HEIGHT // 2
        angle = random.uniform(-0.45, 0.45)
        self.ball_dx = direction * 1.25
        self.ball_dy = angle

    def reset_game(self):
        self.player_score = 0
        self.cpu_score = 0
        self.player_y = HEIGHT // 2 - PADDLE_HEIGHT // 2
        self.cpu_y = HEIGHT // 2 - PADDLE_HEIGHT // 2
        self.message = "Game reset"
        self.reset_ball(random.choice([-1, 1]))

    def handle_input(self):
        key = get_key()
        if key is None:
            return

        if key == "q":
            self.running = False
        elif key == "p":
            self.paused = not self.paused
            self.message = "Paused" if self.paused else "Playing"
        elif key == "r":
            self.reset_game()
        elif key == "w":
            self.player_y = max(1, self.player_y - 2)
        elif key == "s":
            self.player_y = min(HEIGHT - PADDLE_HEIGHT - 1, self.player_y + 2)

    def update_cpu(self):
        target = self.ball_y - PADDLE_HEIGHT / 2
        if target > self.cpu_y + 0.4:
            self.cpu_y += 0.85
        elif target < self.cpu_y - 0.4:
            self.cpu_y -= 0.85
        self.cpu_y = max(1, min(HEIGHT - PADDLE_HEIGHT - 1, self.cpu_y))

    def update_ball(self):
        self.ball_x += self.ball_dx
        self.ball_y += self.ball_dy

        if self.ball_y <= 1:
            self.ball_y = 1
            self.ball_dy *= -1
        elif self.ball_y >= HEIGHT - 2:
            self.ball_y = HEIGHT - 2
            self.ball_dy *= -1

        player_hit = (
            self.ball_x <= 3
            and self.player_y <= self.ball_y <= self.player_y + PADDLE_HEIGHT
        )
        cpu_hit = (
            self.ball_x >= WIDTH - 4
            and self.cpu_y <= self.ball_y <= self.cpu_y + PADDLE_HEIGHT
        )

        if player_hit:
            self.ball_x = 4
            self.bounce_from_paddle(self.player_y, 1)
        elif cpu_hit:
            self.ball_x = WIDTH - 5
            self.bounce_from_paddle(self.cpu_y, -1)

        if self.ball_x < 0:
            self.cpu_score += 1
            self.message = "CPU scored"
            self.reset_ball(1)
        elif self.ball_x >= WIDTH:
            self.player_score += 1
            self.message = "You scored"
            self.reset_ball(-1)

        if self.player_score >= WIN_SCORE or self.cpu_score >= WIN_SCORE:
            winner = "You win" if self.player_score > self.cpu_score else "CPU wins"
            self.message = f"{winner}! Press R to play again or Q to quit"
            self.paused = True

    def bounce_from_paddle(self, paddle_y, direction):
        relative = (self.ball_y - (paddle_y + PADDLE_HEIGHT / 2)) / (PADDLE_HEIGHT / 2)
        self.ball_dx = direction * min(abs(self.ball_dx) + 0.08, 2.25)
        self.ball_dy = max(-1.2, min(1.2, relative * 0.9))
        if math.isclose(self.ball_dy, 0.0, abs_tol=0.05):
            self.ball_dy = random.choice([-0.25, 0.25])

    def tick(self):
        self.handle_input()
        if self.paused:
            return
        self.update_cpu()
        self.update_ball()

    def draw(self):
        grid = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]

        for x in range(WIDTH):
            grid[0][x] = "-"
            grid[HEIGHT - 1][x] = "-"
        for y in range(HEIGHT):
            grid[y][0] = "|"
            grid[y][WIDTH - 1] = "|"
        for y in range(2, HEIGHT - 2, 2):
            grid[y][WIDTH // 2] = ":"

        for i in range(PADDLE_HEIGHT):
            py = int(self.player_y) + i
            cy = int(self.cpu_y) + i
            grid[py][2] = "#"
            grid[cy][WIDTH - 3] = "#"

        bx = int(round(self.ball_x))
        by = int(round(self.ball_y))
        if 0 <= bx < WIDTH and 0 <= by < HEIGHT:
            grid[by][bx] = "O"

        title = f" Terminal Pong   You {self.player_score} : {self.cpu_score} CPU "
        start = max(1, WIDTH // 2 - len(title) // 2)
        for i, char in enumerate(title):
            if start + i < WIDTH - 1:
                grid[0][start + i] = char

        status = f" {self.message} "
        start = max(1, WIDTH // 2 - len(status) // 2)
        for i, char in enumerate(status[: WIDTH - 2]):
            grid[HEIGHT - 1][start + i] = char

        sys.stdout.write("\033[H" + "\n".join("".join(row) for row in grid))
        sys.stdout.flush()


def main():
    if msvcrt is None:
        print("This terminal Pong game currently supports Windows terminals.")
        return

    enable_ansi_on_windows()
    game = Pong()
    clear_screen()
    hide_cursor()
    try:
        while game.running:
            start = time.perf_counter()
            game.tick()
            game.draw()
            elapsed = time.perf_counter() - start
            time.sleep(max(0, FRAME_TIME - elapsed))
    finally:
        show_cursor()
        clear_screen()
        print("Thanks for playing Terminal Pong.")


if __name__ == "__main__":
    main()
