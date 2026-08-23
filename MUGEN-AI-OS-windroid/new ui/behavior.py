from config import Config

class BehaviorEngine:
    def __init__(self, physics, animation):
        self.physics = physics
        self.animation = animation
        self.current_state = "IDLE"
        self.state_timer = 0
        
        # Position it at the top-right corner by default
        screen_rect = Config.get_screen_available_rect(
            Config.VIRTUAL_LEFT + (Config.SCREEN_WIDTH // 2),
            Config.VIRTUAL_TOP + (Config.SCREEN_HEIGHT // 2),
        )
        # We only set initial position here. Then interaction handles the drag.
        # It'll start near the top right.
        self.physics.x = screen_rect.right() - Config.RENDER_SIZE - 20
        self.physics.y = screen_rect.top() + 20

    def update(self, dt):
        self.state_timer += dt * 1000.0
        # Sync animation state
        self.animation.set_state(self.current_state)

    def _change_state(self, new_state):
        if self.current_state == new_state: return
        self.current_state = new_state
        self.state_timer = 0

    def toggle_active(self):
        if self.current_state == "IDLE":
            self._change_state("ACTIVE")
        else:
            self._change_state("IDLE")
