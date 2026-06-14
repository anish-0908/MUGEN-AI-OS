from PyQt5.QtGui import QPainter, QPen, QColor, QBrush, QRadialGradient, QConicalGradient
from PyQt5.QtCore import Qt, QPointF, QRectF
import math
import time

class JarvisDesign:
    def __init__(self, render_size):
        self.render_size = render_size
        # JARVIS Matrix Colors (Age of Ultron Style)
        self.c_primary = QColor("#FF6600")   # Deep Orange
        self.c_secondary = QColor("#FFB300") # Golden Yellow
        self.c_core = QColor("#FFFFFF")      # Bright White
        self.c_faint = QColor(255, 100, 0, 80) # Transparent Orange

    def draw(self, painter, x, y, animation):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        
        cx = x + self.render_size // 2
        cy = y + self.render_size // 2
        
        # Gentle floating effect
        float_y = math.sin(time.time() * 2) * 5
        cy += float_y
        
        t = time.time() % 3600
        
        painter.translate(cx, cy)
        radius = self.render_size * 0.4
        
        is_active = (animation.current_state == "ACTIVE")
        
        if is_active:
            # --- OPENED JARVIS MATRIX (Age of Ultron Precise Match) ---
            
            # 1. Background Ambient Glow
            glow_rad = QRadialGradient(0, 0, radius * 1.5)
            glow_rad.setColorAt(0, QColor(255, 120, 0, 100))
            glow_rad.setColorAt(0.6, QColor(255, 40, 0, 40))
            glow_rad.setColorAt(1, QColor(0, 0, 0, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(glow_rad))
            painter.drawEllipse(QPointF(0, 0), radius * 1.5, radius * 1.5)
            
            # 2. Outer Spherical 3D Web
            painter.setBrush(Qt.NoBrush)
            for i in range(30):
                painter.save()
                painter.rotate(i * 12 + (t * 6))
                
                w = abs(radius * (0.7 + 0.3 * math.sin(t * 0.4 + i)))
                h = abs(radius * (0.2 + 0.8 * math.cos(t * 0.3 + i)))
                
                base_color = self.c_secondary if i % 5 == 0 else self.c_primary
                alpha = int(100 + 100 * math.sin(t * 1.5 + i))
                color = QColor(base_color)
                color.setAlpha(max(10, min(255, alpha)))
                
                pen = QPen(color, 1.0 if i % 4 == 0 else 0.4)
                if i % 2 == 0:
                    pen.setDashPattern([2, 3, 8, 3])
                else:
                    pen.setDashPattern([1, 2])
                painter.setPen(pen)
                
                span = 180 + 120 * math.sin(t * 1.2 + i)
                start_angle = int((i * 30 + t * 40) * 16)
                painter.drawArc(QRectF(-w, -h, w*2, h*2), start_angle, int(span * 16))
                
                # Add tiny bright nodes on the edges of the 3D rings
                if i % 3 == 0:
                    painter.setBrush(self.c_core)
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(QPointF(w, 0), 1.5, 1.5)
                    painter.drawEllipse(QPointF(-w, 0), 1.5, 1.5)
                
                painter.restore()

            # 3. Radial Spokes (Connecting core to outer web)
            painter.save()
            painter.rotate(-t * 8)
            for i in range(16):
                painter.rotate(22.5)
                alpha = int(50 + 50 * math.sin(t * 3 + i))
                painter.setPen(QPen(QColor(255, 180, 0, alpha), 0.8))
                painter.drawLine(0, int(radius * 0.2), 0, int(radius * 0.85))
            painter.restore()

            # 4. Detailed Outer Equator Boundaries (Solid with specific details)
            painter.save()
            base_rot = t * 15
            
            w_eq = radius * 0.95
            h_eq = radius * 0.3
            
            # Layer 1: Thick, solid background band
            painter.save()
            painter.rotate(base_rot)
            painter.setPen(QPen(QColor(255, 100, 0, 80), 6.0))
            painter.drawEllipse(QPointF(0, 0), w_eq, h_eq)
            
            # Layer 2: "Written on it" text simulation OVER the thick band
            pen_text = QPen(self.c_core, 4.0)
            pen_text.setDashPattern([0.5, 1, 1, 0.5, 0.5, 1, 2, 1, 0.5, 0.5, 3, 1])
            painter.setPen(pen_text)
            painter.drawArc(QRectF(-w_eq, -h_eq, w_eq*2, h_eq*2), 30 * 16, 45 * 16)
            painter.drawArc(QRectF(-w_eq, -h_eq, w_eq*2, h_eq*2), 210 * 16, 30 * 16)
            painter.restore()
            
            # Layer 3: Sharp, bright structural ring (Broken at only ONE part)
            painter.save()
            painter.rotate(-base_rot * 1.2)
            painter.setPen(QPen(self.c_secondary, 2.0))
            w2 = radius * 0.97
            h2 = radius * 0.32
            # Draw an arc that almost goes all the way around, leaving a 30 degree gap
            painter.drawArc(QRectF(-w2, -h2, w2*2, h2*2), 15 * 16, 330 * 16)
            painter.restore()
            
            # Layer 4: Crossing diagonal outer ring (Solid)
            painter.save()
            painter.rotate(t * 25 + 90)
            painter.setPen(QPen(QColor(255, 150, 0, 150), 1.5))
            w4 = radius * 0.90
            h4 = radius * 0.25
            painter.drawEllipse(QPointF(0, 0), w4, h4)
            # Nodes on this cross ring
            painter.setBrush(self.c_core)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(w4, 0), 2.5, 2.5)
            painter.drawEllipse(QPointF(-w4, 0), 2.5, 2.5)
            painter.restore()
            
            painter.restore()
                
            # 5. Prominent Central "Eye" Core
            # Deep core glow
            c_glow = QRadialGradient(0, 0, radius * 0.35)
            c_glow.setColorAt(0, self.c_core)
            c_glow.setColorAt(0.15, QColor(255, 240, 150, 255))
            c_glow.setColorAt(0.4, QColor(255, 120, 0, 180))
            c_glow.setColorAt(1, QColor(255, 50, 0, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(c_glow))
            painter.drawEllipse(QPointF(0, 0), radius * 0.35, radius * 0.35)
            
            # Concentric lens rings around the core
            painter.setBrush(Qt.NoBrush)
            for i in range(4):
                r_ring = radius * 0.07 * (i + 1)
                if i == 3:
                    painter.setPen(QPen(self.c_secondary, 2.0))
                    painter.drawEllipse(QPointF(0, 0), r_ring, r_ring)
                    # Nodes on the outer eye ring
                    painter.save()
                    painter.rotate(t * 40)
                    painter.setBrush(self.c_core)
                    painter.setPen(Qt.NoPen)
                    for j in range(3):
                        painter.rotate(120)
                        painter.drawEllipse(QPointF(0, -r_ring), 2.5, 2.5)
                    painter.restore()
                elif i == 1:
                    painter.setPen(QPen(self.c_primary, 1.0))
                    painter.drawEllipse(QPointF(0, 0), r_ring, r_ring)
                else:
                    pen = QPen(QColor(255, 200, 0, 150), 0.5)
                    pen.setDashPattern([2, 2])
                    painter.setPen(pen)
                    painter.drawEllipse(QPointF(0, 0), r_ring, r_ring)

        else:
            # --- CLOSED BASE DORMANT ORB ---
            pulse = (math.sin(t * 3) + 1) / 2
            
            # Ambient faint glow
            glow = QRadialGradient(0, 0, radius * 0.9)
            glow.setColorAt(0, QColor(255, 100, 0, int(30 + 20 * pulse)))
            glow.setColorAt(1, QColor(0, 0, 0, 0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(QPointF(0, 0), radius * 0.9, radius * 0.9)
            
            # Dark dormant shell
            shell = QRadialGradient(-radius*0.2, -radius*0.2, radius * 1.2)
            shell.setColorAt(0, QColor(50, 15, 0))
            shell.setColorAt(1, QColor(10, 2, 0))
            painter.setPen(QPen(QColor(80, 30, 0), 2))
            painter.setBrush(QBrush(shell))
            r_base = radius * 0.6
            painter.drawEllipse(QPointF(0, 0), r_base, r_base)
            
            # Subtle data scanning lines on surface
            painter.save()
            painter.rotate(t * 10)
            painter.setPen(QPen(QColor(255, 100, 0, 60), 1))
            painter.drawArc(QRectF(-r_base+4, -r_base+4, r_base*2-8, r_base*2-8), 0, 120 * 16)
            painter.drawArc(QRectF(-r_base+4, -r_base+4, r_base*2-8, r_base*2-8), 180 * 16, 60 * 16)
            painter.restore()
            
            # Sleeping core
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 120, 0, int(150 + 50*pulse)))
            painter.drawEllipse(QPointF(0, 0), 3 + pulse*2, 3 + pulse*2)

        painter.restore()
