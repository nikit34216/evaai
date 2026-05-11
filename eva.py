"""
eva.py — Eva animated character for Jarvis.
Holographic AI girl drawn entirely with tkinter Canvas.
States: idle (breathing + blinking), thinking, speaking.
"""

import tkinter as tk
import math
import random
import time


class EvaCharacter:
    """
    Eva — holographic AI assistant character.
    Drawn with Canvas shapes, no external images needed.
    
    Usage:
        eva = EvaCharacter(parent_frame)
        eva.set_state("thinking")
        eva.set_state("speaking")
        eva.set_state("idle")
    """

    # Color palette
    C_BG         = "#080c10"
    C_GLOW       = "#00c8ff"
    C_GLOW_DIM   = "#004466"
    C_HAIR       = "#1a0a2e"
    C_HAIR2      = "#2d1458"
    C_SKIN       = "#f0d5c8"
    C_SKIN_DARK  = "#d4b8a8"
    C_EYE_WHITE  = "#e8f4ff"
    C_EYE_IRIS   = "#00aaff"
    C_EYE_PUPIL  = "#001830"
    C_EYE_SHINE  = "#ffffff"
    C_LIPS       = "#ff8899"
    C_LIPS_DARK  = "#cc5566"
    C_CLOTH      = "#0a1628"
    C_CLOTH2     = "#0d2040"
    C_ACCENT     = "#00c8ff"
    C_BLUSH      = "#ffb3c0"
    C_HOLO       = "#00ffcc"

    W = 280
    H = 420

    def __init__(self, parent):
        self.parent = parent
        self.state = "idle"

        self.canvas = tk.Canvas(
            parent,
            width=self.W,
            height=self.H,
            bg=self.C_BG,
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)

        # Animation state
        self._tick = 0
        self._blink_timer = 0
        self._blink_state = 0   # 0=open, 1=closing, 2=opening
        self._breath = 0.0
        self._float = 0.0
        self._mouth_open = 0.0
        self._thinking_angle = 0.0
        self._particle_timer = 0
        self._particles = []
        self._eye_x = 0.0  # eye look direction
        self._eye_y = 0.0
        self._target_eye_x = 0.0
        self._target_eye_y = 0.0
        self._next_blink = random.randint(80, 200)

        self._animate()

    # ─── State control ────────────────────────────────────────────

    def set_state(self, state: str) -> None:
        """Set Eva's state: 'idle', 'thinking', 'speaking'"""
        self.state = state
        if state == "thinking":
            self._target_eye_x = random.uniform(-3, 3)
            self._target_eye_y = random.uniform(-2, 1)

    # ─── Main animation loop ──────────────────────────────────────

    def _animate(self):
        self._tick += 1
        t = self._tick

        # Breathing (slow sine)
        self._breath = math.sin(t * 0.03) * 4

        # Floating
        self._float = math.sin(t * 0.02) * 5

        # Blink logic
        self._next_blink -= 1
        if self._next_blink <= 0:
            self._blink_state = 1  # start closing
            self._next_blink = random.randint(120, 300)

        if self._blink_state == 1:
            self._blink_timer += 1
            if self._blink_timer >= 4:
                self._blink_state = 2
                self._blink_timer = 0
        elif self._blink_state == 2:
            self._blink_timer += 1
            if self._blink_timer >= 4:
                self._blink_state = 0
                self._blink_timer = 0

        # Eye tracking
        self._eye_x += (self._target_eye_x - self._eye_x) * 0.1
        self._eye_y += (self._target_eye_y - self._eye_y) * 0.1

        # Thinking rotation
        if self.state == "thinking":
            self._thinking_angle += 3
            if t % 60 == 0:
                self._target_eye_x = random.uniform(-3, 3)
                self._target_eye_y = random.uniform(-2, 1)
        else:
            self._target_eye_x = 0
            self._target_eye_y = 0

        # Speaking mouth
        if self.state == "speaking":
            self._mouth_open = abs(math.sin(t * 0.25)) * 6
        else:
            self._mouth_open *= 0.7

        # Particles
        self._particle_timer += 1
        if self.state == "thinking" and self._particle_timer % 8 == 0:
            cx = self.W // 2 + random.randint(-60, 60)
            cy = 80 + self._float + random.randint(-20, 20)
            self._particles.append({
                "x": cx, "y": cy,
                "vx": random.uniform(-1, 1),
                "vy": random.uniform(-2, -0.5),
                "life": 40, "max_life": 40,
                "size": random.uniform(1.5, 3),
            })

        # Update particles
        alive = []
        for p in self._particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
        self._particles = alive

        self._draw()
        self.canvas.after(16, self._animate)  # ~60fps

    # ─── Drawing ──────────────────────────────────────────────────

    def _draw(self):
        c = self.canvas
        c.delete("all")

        cx = self.W // 2
        base_y = 50 + self._float

        self._draw_bg_glow(cx, base_y)
        self._draw_particles()
        self._draw_body(cx, base_y)
        self._draw_hair_back(cx, base_y)
        self._draw_head(cx, base_y)
        self._draw_face(cx, base_y)
        self._draw_hair_front(cx, base_y)
        self._draw_hair_details(cx, base_y)
        self._draw_thinking_orb()
        self._draw_holo_rings(cx, base_y)
        self._draw_name_tag(cx)

    def _oval(self, cx, cy, rx, ry, **kw):
        self.canvas.create_oval(cx-rx, cy-ry, cx+rx, cy+ry, **kw)

    def _draw_bg_glow(self, cx, base_y):
        # Ambient glow behind character
        for r in range(120, 0, -20):
            alpha_hex = format(int(255 * (1 - r/120) * 0.15), '02x')
            self.canvas.create_oval(
                cx-r, base_y+60-r//2, cx+r, base_y+60+r//2,
                fill="", outline=self.C_GLOW, width=1
            )

    def _draw_particles(self):
        for p in self._particles:
            ratio = p["life"] / p["max_life"]
            size = p["size"] * ratio
            self.canvas.create_oval(
                p["x"]-size, p["y"]-size, p["x"]+size, p["y"]+size,
                fill=self.C_HOLO, outline=""
            )

    def _draw_body(self, cx, base_y):
        c = self.canvas
        by = base_y + 195 + self._breath * 0.3

        # Shoulders and torso
        c.create_polygon(
            cx-75, by, cx-55, by-20, cx-30, by-30,
            cx+30, by-30, cx+55, by-20, cx+75, by,
            cx+70, by+80, cx-70, by+80,
            fill=self.C_CLOTH, outline=self.C_ACCENT, width=1, smooth=True
        )

        # Collar accent
        c.create_polygon(
            cx-20, by-28, cx, by-10, cx+20, by-28,
            fill=self.C_CLOTH2, outline=self.C_ACCENT, width=1
        )

        # Chest panel lines (sci-fi detail)
        c.create_line(cx-15, by+5, cx-15, by+40, fill=self.C_GLOW_DIM, width=1)
        c.create_line(cx+15, by+5, cx+15, by+40, fill=self.C_GLOW_DIM, width=1)
        c.create_line(cx-15, by+20, cx+15, by+20, fill=self.C_GLOW_DIM, width=1)

        # Glow dot center chest
        self._oval(cx, by+12, 5, 5, fill=self.C_GLOW, outline="")
        self._oval(cx, by+12, 3, 3, fill="white", outline="")

        # Neck
        c.create_rectangle(
            cx-12, by-35, cx+12, by-15,
            fill=self.C_SKIN, outline=""
        )

    def _draw_hair_back(self, cx, base_y):
        c = self.canvas
        hy = base_y + 70

        # Long back hair
        c.create_polygon(
            cx-52, hy-30,
            cx-65, hy+50,
            cx-70, hy+130,
            cx-55, hy+200,
            cx-20, hy+220,
            cx, hy+230,
            cx+20, hy+220,
            cx+55, hy+200,
            cx+70, hy+130,
            cx+65, hy+50,
            cx+52, hy-30,
            fill=self.C_HAIR, outline="", smooth=True
        )

    def _draw_head(self, cx, base_y):
        hy = base_y + 70
        # Head shape — slightly wider at top
        self._oval(cx, hy, 52, 62, fill=self.C_SKIN, outline=self.C_SKIN_DARK, width=1)
        # Jaw refinement
        self._oval(cx, hy+30, 40, 38, fill=self.C_SKIN, outline="")
        # Chin
        self._oval(cx, hy+58, 20, 16, fill=self.C_SKIN, outline="")

    def _draw_face(self, cx, base_y):
        c = self.canvas
        hy = base_y + 70

        # ── Eyebrows ──
        brow_y = hy - 18
        brow_raise = -2 if self.state == "thinking" else 0

        # Left brow
        c.create_line(
            cx-30, brow_y + brow_raise,
            cx-15, brow_y - 5 + brow_raise,
            fill="#3a2040", width=2, smooth=True
        )
        # Right brow
        c.create_line(
            cx+15, brow_y - 5 + brow_raise,
            cx+30, brow_y + brow_raise,
            fill="#3a2040", width=2, smooth=True
        )

        # ── Eyes ──
        eye_y = hy - 5
        eye_lx = cx - 20
        eye_rx = cx + 20

        blink = self._blink_timer if self._blink_state > 0 else 0
        blink_close = min(blink / 4, 1.0)
        ey_open = int(9 * (1 - blink_close))

        ex = self._eye_x
        eyo = self._eye_y

        for ex_pos in [eye_lx, eye_rx]:
            # Eye white
            self._oval(ex_pos, eye_y, 12, max(1, ey_open),
                       fill=self.C_EYE_WHITE, outline="#c8d8e0", width=1)

            if ey_open > 2:
                # Iris
                iris_x = ex_pos + ex
                iris_y = eye_y + eyo
                self._oval(iris_x, iris_y, 7, min(7, ey_open-1),
                           fill=self.C_EYE_IRIS, outline="")
                # Pupil
                self._oval(iris_x, iris_y, 4, min(4, ey_open-2),
                           fill=self.C_EYE_PUPIL, outline="")
                # Shine
                self._oval(iris_x-2, iris_y-2, 2, 2,
                           fill=self.C_EYE_SHINE, outline="")
                self._oval(iris_x+1, iris_y+2, 1, 1,
                           fill=self.C_EYE_SHINE, outline="")

            # Eyelid top
            c.create_arc(
                ex_pos-12, eye_y-ey_open,
                ex_pos+12, eye_y+ey_open,
                start=0, extent=180,
                fill=self.C_SKIN, outline=self.C_SKIN, width=1
            )
            # Lash line
            c.create_arc(
                ex_pos-13, eye_y-ey_open-1,
                ex_pos+13, eye_y+ey_open+1,
                start=10, extent=160,
                style="arc", outline="#220830", width=2
            )

        # ── Blush ──
        for bx in [cx-35, cx+35]:
            self._oval(bx, eye_y+14, 10, 5,
                       fill=self.C_BLUSH, outline="", stipple="gray25")

        # ── Nose ──
        self._oval(cx, hy+14, 3, 2, fill=self.C_SKIN_DARK, outline="")

        # ── Mouth ──
        mouth_y = hy + 28
        mo = int(self._mouth_open)

        if mo > 1:
            # Open mouth
            c.create_oval(
                cx-10, mouth_y-2,
                cx+10, mouth_y+mo+2,
                fill="#1a0510", outline=self.C_LIPS, width=1
            )
        # Upper lip
        c.create_arc(
            cx-10, mouth_y-4, cx+10, mouth_y+4,
            start=0, extent=180,
            style="arc", outline=self.C_LIPS, width=2
        )
        # Lower lip
        c.create_arc(
            cx-10, mouth_y-2, cx+10, mouth_y+mo+4,
            start=180, extent=180,
            style="arc", outline=self.C_LIPS_DARK, width=2
        )

    def _draw_hair_front(self, cx, base_y):
        c = self.canvas
        hy = base_y + 70

        # Main front hair mass
        c.create_polygon(
            cx-52, hy-55,
            cx-60, hy-30,
            cx-58, hy+10,
            cx-45, hy+30,
            cx-35, hy+10,
            cx-25, hy-20,
            fill=self.C_HAIR2, outline="", smooth=True
        )
        c.create_polygon(
            cx+52, hy-55,
            cx+60, hy-30,
            cx+58, hy+10,
            cx+45, hy+30,
            cx+35, hy+10,
            cx+25, hy-20,
            fill=self.C_HAIR2, outline="", smooth=True
        )

        # Top hair
        c.create_polygon(
            cx-52, hy-55,
            cx-40, hy-80,
            cx-20, hy-90,
            cx, hy-88,
            cx+20, hy-90,
            cx+40, hy-80,
            cx+52, hy-55,
            cx+30, hy-50,
            cx, hy-52,
            cx-30, hy-50,
            fill=self.C_HAIR, outline="", smooth=True
        )

    def _draw_hair_details(self, cx, base_y):
        c = self.canvas
        hy = base_y + 70

        # Hair strand lines for depth
        strands = [
            (cx-45, hy-60, cx-50, hy+20),
            (cx-35, hy-70, cx-38, hy+15),
            (cx+35, hy-70, cx+38, hy+15),
            (cx+45, hy-60, cx+50, hy+20),
        ]
        for x1, y1, x2, y2 in strands:
            c.create_line(x1, y1, x2, y2, fill=self.C_HAIR2, width=2, smooth=True)

        # Hair accessory — glowing pin
        pin_x = cx + 28
        pin_y = hy - 60
        self._oval(pin_x, pin_y, 5, 5, fill=self.C_GLOW, outline="white", width=1)
        self._oval(pin_x, pin_y, 3, 3, fill="white", outline="")

    def _draw_thinking_orb(self):
        if self.state != "thinking":
            return
        c = self.canvas
        cx = self.W // 2 + 65
        cy = 55 + self._float

        angle = math.radians(self._thinking_angle)
        for i in range(3):
            a = angle + (i * 2 * math.pi / 3)
            ox = cx + math.cos(a) * 18
            oy = cy + math.sin(a) * 10
            r = 4 - i
            self._oval(ox, oy, r, r, fill=self.C_GLOW, outline="")

        # Center orb
        glow_r = 8 + math.sin(self._thinking_angle * 0.1) * 2
        self._oval(cx, cy, glow_r+4, glow_r+4, fill=self.C_GLOW_DIM, outline="")
        self._oval(cx, cy, glow_r, glow_r, fill=self.C_GLOW, outline="")
        self._oval(cx, cy, glow_r-3, glow_r-3, fill="white", outline="")

    def _draw_holo_rings(self, cx, base_y):
        if self.state == "idle":
            return
        c = self.canvas
        hy = base_y + 70
        t = self._tick

        # Animated ring around head
        r = 65 + math.sin(t * 0.05) * 3
        color = self.C_GLOW if self.state == "thinking" else self.C_HOLO
        c.create_oval(
            cx-r, hy-r//2, cx+r, hy+r//2,
            outline=color, width=1, dash=(4, 6)
        )

    def _draw_name_tag(self, cx):
        c = self.canvas
        y = self.H - 35
        # Background pill
        c.create_rectangle(cx-35, y-12, cx+35, y+12,
                           fill="#0a1520", outline=self.C_GLOW, width=1)
        c.create_text(cx, y, text="E V A", fill=self.C_GLOW,
                     font=("Consolas", 10, "bold"))

        # Status dot
        dot_color = {
            "idle": "#00ff88",
            "thinking": "#ffaa00",
            "speaking": "#00c8ff",
        }.get(self.state, "#00ff88")
        self._oval(cx+28, y, 4, 4, fill=dot_color, outline="")


# ─── Standalone test ──────────────────────────────────────────────

if __name__ == "__main__":
    import threading

    root = tk.Tk()
    root.title("Eva")
    root.configure(bg="#080c10")
    root.geometry("280x460")
    root.resizable(False, False)

    eva = EvaCharacter(root)

    # Demo: cycle through states
    def demo():
        states = ["idle", "thinking", "speaking", "idle"]
        i = 0
        def next_state():
            nonlocal i
            eva.set_state(states[i % len(states)])
            i += 1
            root.after(3000, next_state)
        root.after(2000, next_state)

    demo()
    root.mainloop()
