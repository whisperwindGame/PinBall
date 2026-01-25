import arcade
import math

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 1000
SCREEN_TITLE = "Pinball"

GRAVITY = 1400
LAUNCH_SPEED = 950
LAUNCH_ANGLE_DEG = 15


def clamp(v, min_v, max_v):
    return max(min_v, min(v, max_v))


# Шарик
class Ball:
    def __init__(self, x, y):
        self.start_x = x
        self.start_y = y

        self.x = x
        self.y = y
        self.radius = 12
        self.vx = 0
        self.vy = 0
        self.launched = False

    def reset(self):
        self.x = self.start_x
        self.y = self.start_y
        self.vx = 0
        self.vy = 0
        self.launched = False

    def update(self, dt):
        if self.launched:
            self.vy -= GRAVITY * dt

        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self):
        arcade.draw_circle_filled(self.x, self.y, self.radius, arcade.color.YELLOW)


# Флиперы тобишь палочки которые отталкивают
class Flipper:
    def __init__(self, x, y, length, side):
        self.x = x
        self.y = y
        self.length = length
        self.side = side

        self.rest_angle = 25 if side == "left" else 155
        self.active_angle = -35 if side == "left" else 215

        self.angle = self.rest_angle
        self.active = False
        self.speed = 1200

    def update(self, dt):
        target = self.active_angle if self.active else self.rest_angle

        if self.angle < target:
            self.angle = min(self.angle + self.speed * dt, target)
        elif self.angle > target:
            self.angle = max(self.angle - self.speed * dt, target)

    def get_endpoints(self):
        rad = math.radians(self.angle)
        x2 = self.x + math.cos(rad) * self.length
        y2 = self.y + math.sin(rad) * self.length
        return self.x, self.y, x2, y2

    def draw(self):
        x1, y1, x2, y2 = self.get_endpoints()
        arcade.draw_line(x1, y1, x2, y2, arcade.color.WHITE, 10)
        arcade.draw_circle_filled(x1, y1, 6, arcade.color.RED)


# Тестовые стены
class Wall:
    def __init__(self, x1, y1, x2, y2):
        self.x1, self.y1 = x1, y1
        self.x2, self.y2 = x2, y2

    def draw(self):
        arcade.draw_line(self.x1, self.y1, self.x2, self.y2, arcade.color.GRAY, 6)


# карта и тп
class PinballGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        arcade.set_background_color(arcade.color.DARK_BLUE_GRAY)

        self.ball = Ball(SCREEN_WIDTH // 2, 300)

        self.flippers = [
            Flipper(280, 160, 120, "left"),
            Flipper(520, 160, 120, "right")
        ]

        self.walls = [
            # наклонные
            Wall(80, 900, 200, 200),
            Wall(720, 900, 600, 200),

            # нижние боковые
            Wall(80, 200, 80, 900),
            Wall(720, 200, 720, 900),
        ]

    # добавление коллизии
    def collide_line(self, x1, y1, x2, y2, bounce_power=1.0):
        dx = x2 - x1
        dy = y2 - y1
        length_sq = dx * dx + dy * dy

        t = ((self.ball.x - x1) * dx + (self.ball.y - y1) * dy) / length_sq
        t = clamp(t, 0, 1)

        cx = x1 + t * dx
        cy = y1 + t * dy

        dist = math.hypot(self.ball.x - cx, self.ball.y - cy)

        if dist <= self.ball.radius:
            nx = -(y2 - y1)
            ny = (x2 - x1)
            length = math.hypot(nx, ny)
            nx /= length
            ny /= length

            dot = self.ball.vx * nx + self.ball.vy * ny
            self.ball.vx -= 2 * dot * nx * bounce_power
            self.ball.vy -= 2 * dot * ny * bounce_power

            self.ball.x += nx * 4
            self.ball.y += ny * 4

    # коллизия флиперов
    def check_flipper_collision(self, flipper):
        x1, y1, x2, y2 = flipper.get_endpoints()

        self.collide_line(
            x1, y1, x2, y2,
            bounce_power=1.4 if flipper.active else 1.0
        )

    def on_draw(self):
        self.clear()

        for w in self.walls:
            w.draw()

        for f in self.flippers:
            f.draw()

        self.ball.draw()

        arcade.draw_text(
            "SPACE — launch | A / D — flippers",
            SCREEN_WIDTH // 2,
            30,
            arcade.color.WHITE,
            16,
            anchor_x="center"
        )

    def on_update(self, dt):
        self.ball.update(dt)

        for f in self.flippers:
            f.update(dt)
            self.check_flipper_collision(f)

        for w in self.walls:
            self.collide_line(w.x1, w.y1, w.x2, w.y2)

        if self.ball.y < 50:
            self.ball.reset()

    # Управление
    def on_key_press(self, key, modifiers):
        if key == arcade.key.A:
            self.flippers[0].active = True
        elif key == arcade.key.D:
            self.flippers[1].active = True
        elif key == arcade.key.SPACE:
            if not self.ball.launched:
                angle = math.radians(90 - LAUNCH_ANGLE_DEG)
                self.ball.vx = math.cos(angle) * LAUNCH_SPEED
                self.ball.vy = math.sin(angle) * LAUNCH_SPEED
                self.ball.launched = True

    def on_key_release(self, key, modifiers):
        if key == arcade.key.A:
            self.flippers[0].active = False
        elif key == arcade.key.D:
            self.flippers[1].active = False


def main():
    PinballGame()
    arcade.run()


if __name__ == "__main__":
    main()
