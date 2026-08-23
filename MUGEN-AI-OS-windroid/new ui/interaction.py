from PyQt5.QtWidgets import QMenu, QAction
from PyQt5.QtCore import Qt, QPoint
from config import Config

class InteractionSystem:
    def __init__(self, behavior, app):
        self.behavior = behavior
        self.app = app 
        self.dragging = False
        self.drag_offset = None
        self.press_pos = None

    def handle_mouse_press(self, event):
        if event.button() == Qt.LeftButton:
            if self._is_on_character(event.pos()):
                self.dragging = True
                self.drag_offset = event.pos()
                self.press_pos = event.globalPos()
        elif event.button() == Qt.RightButton:
            self.show_context_menu(event.globalPos())

    def handle_mouse_move(self, event):
        if self.dragging:
            delta = event.pos() - self.drag_offset
            new_pos = self.app.pos() + delta
            self.app.move(new_pos)
            self.app.physics.x = float(new_pos.x())
            self.app.physics.y = float(new_pos.y())

    def handle_mouse_release(self, event):
        if event.button() == Qt.LeftButton:
            if self.dragging:
                self.dragging = False
                self.drag_offset = None
                if self.press_pos is not None:
                    dist = (event.globalPos() - self.press_pos).manhattanLength()
                    if dist < 15:
                        self.behavior.toggle_active()

    def _is_on_character(self, pos):
        cx, cy = 0, 0
        w, h = Config.RENDER_SIZE, Config.RENDER_SIZE
        padding = 10
        return cx - padding <= pos.x() <= cx + w + padding and cy - padding <= pos.y() <= cy + h + padding

    def show_context_menu(self, pos):
        menu = QMenu(self.app)
        menu.setStyleSheet("QMenu { background-color: #2b2b2b; color: white; border: 1px solid #555; } QMenu::item:selected { background-color: #444; }")
        
        act = QAction("Toggle Active", menu)
        act.triggered.connect(self.behavior.toggle_active)
        menu.addAction(act)
        
        menu.addSeparator()
        
        exit_act = QAction("Exit App", menu)
        exit_act.triggered.connect(self.app.close)
        menu.addAction(exit_act)
        
        menu.exec_(pos)
