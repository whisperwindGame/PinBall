import arcade
import pymunk
import math
import time
import os

# ---------------- НАСТРОЙКИ ----------------
SCREEN_WIDTH = 900
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Pinball"
GRAVITY = 1400
BALL_RADIUS = 14
BALL_MASS = 1
FLIPPER_LENGTH = 180
FLIPPER_Y = 120
FLIPPER_WIDTH = 18
LAUNCH_SPEED = 1800
WORLD_HEIGHT = 1200
PLUNGER_X_LEFT = 750
PLUNGER_X_RIGHT = 820
MAX_SPEED_FLIPPER = 700
MAX_SPEED_OTHER = 700
FLIPPER_SPEED_MULTIPLIER = 25

# ---------------- МУЗЫКА ----------------
MUSIC_FILE = "11. No Tomorrow.mp3"

# ---------------- ФАЙЛ РЕКОРДА ----------------
BEST_SCORE_FILE = "best_score.txt"


def load_best_score():
    if os.path.exists(BEST_SCORE_FILE):
        with open(BEST_SCORE_FILE, "r") as f:
            try:
                return int(f.read())
            except:
                return 0
    return 0


def save_best_score(score):
    best = load_best_score()
    if score > best:
        with open(BEST_SCORE_FILE, "w") as f:
            f.write(str(score))


# ---------------- МЕНЮ ----------------
class MenuView(arcade.View):
    def __init__(self):
        super().__init__()
        self.best_score = load_best_score()

    def on_show(self):
        arcade.set_background_color(arcade.color.DARK_SLATE_BLUE)

    def on_draw(self):
        self.clear()
        arcade.draw_text("PINBALL", self.window.width/2,
                         self.window.height*0.7,
                         arcade.color.WHITE, 60,
                         anchor_x="center")
        arcade.draw_text(f"Best Score: {self.best_score}",
                         self.window.width/2,
                         self.window.height*0.55,
                         arcade.color.YELLOW, 24,
                         anchor_x="center")
        arcade.draw_text("Press ENTER to Start",
                         self.window.width/2,
                         self.window.height*0.4,
                         arcade.color.GREEN, 20,
                         anchor_x="center")
        arcade.draw_text("Press ESC to Exit",
                         self.window.width/2,
                         self.window.height*0.3,
                         arcade.color.RED, 20,
                         anchor_x="center")

    def on_key_press(self, key, modifiers):
        if key == arcade.key.ENTER:
            self.window.show_view(PinballGame(self))
        elif key == arcade.key.ESCAPE:
            arcade.close_window()


# ---------------- ИГРА ----------------
class PinballGame(arcade.View):
    def __init__(self, menu_view):
        super().__init__()
        arcade.set_background_color(arcade.color.ALMOND)

        # МУЗЫКА
        self.music = arcade.Sound(MUSIC_FILE, streaming=True)
        self.music_player = self.music.play(loop=True)

        self.menu_view = menu_view

        self.camera = arcade.Camera2D()
        self.ui_camera = arcade.Camera2D()

        self.space = pymunk.Space()
        self.space.gravity = (0, -GRAVITY)

        self.score = 0
        self.lives = 3
        self.game_over = False

        self.ball_body = pymunk.Body(
            BALL_MASS,
            pymunk.moment_for_circle(BALL_MASS, 0, BALL_RADIUS)
        )
        self.ball_shape = pymunk.Circle(self.ball_body, BALL_RADIUS)
        self.ball_shape.elasticity = 0.95
        self.space.add(self.ball_body, self.ball_shape)

        self.ball_launched = False
        self.channel_closed = False
        self.launch_time = None
        self.channel_wall = None

        self.walls = []
        self.bumpers = []
        self.flippers = []

        self.create_playfield()
        self.create_flipper(220, FLIPPER_Y, "left")
        self.create_flipper(660, FLIPPER_Y, "right")
        self.setup_collision_handlers()

    # ---------------- КАРТА ----------------
    def create_playfield(self):
        self.add_wall(50, 70, 50, 1150)
        self.add_wall(850, 70, 850, 1150)

        prev_x, prev_y = 50, 1150
        for i in range(1, 21):
            x = 50 + (800 / 20) * i
            y = 1150 + math.sin(math.pi * i / 20) * 50
            self.add_wall(prev_x, prev_y, x, y)
            prev_x, prev_y = x, y

        self.add_wall(50, 70, 210, 70)
        self.add_wall(680, 70, 850, 70)

        self.add_wall(PLUNGER_X_LEFT, 70, PLUNGER_X_LEFT, 550)
        self.add_wall(PLUNGER_X_RIGHT, 70, PLUNGER_X_RIGHT, 550)
        self.add_wall(PLUNGER_X_LEFT, 550, 680, 580)
        self.add_wall(PLUNGER_X_RIGHT, 550, 850, 580)
        self.add_wall(PLUNGER_X_LEFT, 70, PLUNGER_X_RIGHT, 70)

        self.add_wall(150, 900, 100, 700)
        self.add_wall(100, 700, 150, 650)
        self.add_wall(750, 900, 800, 700)
        self.add_wall(800, 700, 750, 650)
        self.add_wall(300, 700, 250, 500)
        self.add_wall(600, 700, 650, 500)

        self.add_wall(150, 350, 50, 200)
        self.add_wall(650, 350, 750, 200)

        self.add_triangle(350, 600)
        self.add_triangle(550, 600, flip=True)

        bumper_positions = [(250, 800), (650, 800),
                            (450, 900), (80, 1120),
                            (820, 1120), (450, 600)]
        bumper_colors = [arcade.color.RED, arcade.color.BLUE,
                         arcade.color.PURPLE, arcade.color.YELLOW,
                         arcade.color.GREEN, arcade.color.ORANGE]
        bumper_scores = [500, 900, 1200, 1500, 1800, 2000]

        for pos, color, score in zip(
                bumper_positions, bumper_colors, bumper_scores):
            self.add_bumper(pos[0], pos[1],
                            int(BALL_RADIUS*2*0.85*0.9),
                            color, score)

        self.reset_ball_only()

    # ---------------- ПРИМИТИВЫ ----------------
    def add_wall(self, x1, y1, x2, y2):
        body = pymunk.Body(body_type=pymunk.Body.STATIC)
        shape = pymunk.Segment(body, (x1, y1), (x2, y2), 6)
        shape.elasticity = 0.95
        self.space.add(body, shape)
        self.walls.append(shape)
        return shape

    def add_bumper(self, x, y, r, color, score):
        body = pymunk.Body(body_type=pymunk.Body.STATIC)
        body.position = (x, y)
        shape = pymunk.Circle(body, r)
        shape.elasticity = 0.95
        shape.is_bumper = True
        shape.color = color
        shape.score = score
        self.space.add(body, shape)
        self.bumpers.append(shape)

    def add_triangle(self, x, y, flip=False):
        body = pymunk.Body(body_type=pymunk.Body.STATIC)
        verts = [(x, y), (x - 50, y - 20),
                 (x - 15, y - 70)] if not flip else \
                [(x, y), (x + 50, y - 20),
                 (x + 15, y - 70)]
        shape = pymunk.Poly(body, verts)
        shape.elasticity = 1.2
        self.space.add(body, shape)
        self.walls.append(shape)

    # ---------------- СБРОС ----------------
    def reset_ball_only(self):
        self.ball_body.position = (
            (PLUNGER_X_LEFT + PLUNGER_X_RIGHT)/2,
            BALL_RADIUS + 72
        )
        self.ball_body.velocity = (0, 0)
        self.ball_launched = False
        self.channel_closed = False
        self.launch_time = None
        if self.channel_wall:
            self.space.remove(self.channel_wall.body,
                              self.channel_wall)
            self.walls.remove(self.channel_wall)
            self.channel_wall = None

    # ---------------- ФЛИППЕРЫ ----------------
    def create_flipper(self, x, y, side):
        body = pymunk.Body(body_type=pymunk.Body.KINEMATIC)
        body.position = (x, y)
        shape = pymunk.Segment(body, (0, 0),
                               (FLIPPER_LENGTH, 0),
                               FLIPPER_WIDTH)
        shape.elasticity = 1.3
        shape.is_flipper = True
        self.space.add(body, shape)
        body.angle = math.radians(-30 if side=="left" else 210)
        self.flippers.append(
            {"body": body, "shape": shape,
             "side": side, "active": False})

    # ---------------- УСКОРЕНИЕ ----------------
    def setup_collision_handlers(self):
        handler = self.space.add_default_collision_handler()
        handler.post_solve = self.on_any_collision

    def on_any_collision(self, arbiter, space, data):
        flipper_hit = False
        bumper_hit = None

        for shape in arbiter.shapes:
            if hasattr(shape, "is_flipper"):
                flipper_hit = True
            if hasattr(shape, "is_bumper"):
                bumper_hit = shape

        if flipper_hit:
            self.boost_ball_velocity(MAX_SPEED_FLIPPER, 700)
        elif bumper_hit:
            self.score += bumper_hit.score
            self.boost_ball_velocity(MAX_SPEED_OTHER, 100)
        else:
            self.boost_ball_velocity(MAX_SPEED_OTHER, 100)
        return True

    def boost_ball_velocity(self, max_speed, increment):
        vx, vy = self.ball_body.velocity
        speed = math.hypot(vx, vy)
        if speed < max_speed and speed != 0:
            factor = min((speed+increment)/speed,
                         max_speed/speed)
            self.ball_body.velocity = (vx*factor,
                                       vy*factor)

    # ---------------- УПРАВЛЕНИЕ ----------------
    def on_key_press(self, key, modifiers):
        if not self.game_over:
            if key == arcade.key.A:
                self.flippers[0]["active"] = True
            if key == arcade.key.D:
                self.flippers[1]["active"] = True
            if key == arcade.key.SPACE and not self.ball_launched:
                self.ball_body.velocity = (0, LAUNCH_SPEED)
                self.ball_launched = True
                self.launch_time = time.time()
            if key == arcade.key.R:
                self.reset_ball_only()
        else:
            if key == arcade.key.ENTER:
                self.score = 0
                self.lives = 3
                self.game_over = False
                self.reset_ball_only()
                self.menu_view.best_score = load_best_score()

    def on_key_release(self, key, modifiers):
        if key == arcade.key.A:
            self.flippers[0]["active"] = False
        if key == arcade.key.D:
            self.flippers[1]["active"] = False

    # ---------------- ЛОГИКА ----------------
    def on_update(self, dt):
        if not self.game_over:
            for f in self.flippers:
                base = -30 if f["side"]=="left" else 210
                if f["active"]:
                    base += 40 if f["side"]=="left" else -40
                f["body"].angle += (
                    math.radians(base)-f["body"].angle
                ) * FLIPPER_SPEED_MULTIPLIER * dt

            if self.ball_launched and not self.channel_closed \
                    and self.launch_time:
                if time.time()-self.launch_time >= 0.4:
                    self.channel_wall = self.add_wall(
                        PLUNGER_X_LEFT, 550,
                        PLUNGER_X_RIGHT, 550)
                    self.channel_closed = True

            if self.ball_launched:
                cx, cy = self.camera.position
                target_y = max(
                    SCREEN_HEIGHT/2,
                    min(self.ball_body.position.y,
                        WORLD_HEIGHT-SCREEN_HEIGHT/2)
                )
                self.camera.position = (
                    SCREEN_WIDTH/2,
                    cy + (target_y-cy)*6*dt
                )

            self.space.step(dt)

            if self.ball_body.position.y < 0:
                self.lives -= 1
                if self.lives <= 0:
                    self.game_over = True
                    save_best_score(self.score)
                self.reset_ball_only()

    # ---------------- ОТРИСОВКА ----------------
    def on_draw(self):
        self.clear()
        self.camera.use()

        for w in self.walls:
            if isinstance(w, pymunk.Segment):
                arcade.draw_line(w.a[0], w.a[1],
                                 w.b[0], w.b[1],
                                 arcade.color.BLACK, 3)
            else:
                pts = [(v.x, v.y) for v in w.get_vertices()]
                arcade.draw_polygon_outline(
                    pts, arcade.color.BLACK, 2)

        for b in self.bumpers:
            arcade.draw_circle_filled(
                b.body.position.x,
                b.body.position.y,
                b.radius, b.color)
            arcade.draw_circle_outline(
                b.body.position.x,
                b.body.position.y,
                b.radius,
                arcade.color.BLACK, 3)

        arcade.draw_circle_filled(
            self.ball_body.position.x,
            self.ball_body.position.y,
            BALL_RADIUS,
            arcade.color.BLUE)

        for f in self.flippers:
            x1, y1 = f["shape"].a.rotated(
                f["body"].angle) + f["body"].position
            x2, y2 = f["shape"].b.rotated(
                f["body"].angle) + f["body"].position
            arcade.draw_line(x1, y1, x2, y2,
                             arcade.color.DARK_BLUE,
                             FLIPPER_WIDTH)

        self.ui_camera.use()
        arcade.draw_text(f"SCORE: {self.score}",
                         20, SCREEN_HEIGHT-40,
                         arcade.color.BLACK, 18)
        arcade.draw_text(f"LIVES: {self.lives}",
                         20, SCREEN_HEIGHT-70,
                         arcade.color.BLACK, 18)

        if self.game_over:
            arcade.draw_text("GAME OVER",
                             SCREEN_WIDTH/2,
                             SCREEN_HEIGHT/2,
                             arcade.color.RED, 42,
                             anchor_x="center")
            arcade.draw_text("Press ENTER to restart",
                             SCREEN_WIDTH/2,
                             SCREEN_HEIGHT/2-50,
                             arcade.color.BLACK, 20,
                             anchor_x="center")

    def on_hide_view(self):
        if self.music_player:
            self.music.stop(self.music_player)


# ---------------- ЗАПУСК ----------------
def main():
    window = arcade.Window(SCREEN_WIDTH,
                           SCREEN_HEIGHT,
                           SCREEN_TITLE)
    window.show_view(MenuView())
    arcade.run()


if __name__ == "__main__":
    main()
