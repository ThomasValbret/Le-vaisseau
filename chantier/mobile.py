"""Cinématique plane commune : un mobile, sa position et sa vitesse."""
from math import hypot


class Mobile:
    """Ce qui a une position et un élan. Rien d'autre ne le fait changer que sa propre poussée."""

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy

    def avancer(self, ax=0.0, ay=0.0, dt=1):
        self.x += self.vx * dt + ax * dt * dt / 2
        self.y += self.vy * dt + ay * dt * dt / 2
        self.vx += ax * dt
        self.vy += ay * dt

    def vers(self, autre):
        """(dx, dy, dvx, dvy) de l'autre par rapport à soi."""
        return autre.x - self.x, autre.y - self.y, autre.vx - self.vx, autre.vy - self.vy

    def distance(self, autre):
        return hypot(autre.x - self.x, autre.y - self.y)
