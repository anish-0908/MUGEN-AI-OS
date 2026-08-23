import time

class PhysicsEngine:
    def __init__(self):
        self.x: float = 0.0
        self.y: float = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.contact_surface = "air"
        self.swing_anchor = (0, 0) # Just to avoid error in renderer if accessed

    def update(self, dt, current_state):
        # No more gravity or bouncing around. It just floats.
        pass
