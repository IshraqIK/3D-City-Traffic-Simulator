# 3D Traffic Sim (fixed)
# Save as traffic_sim_fixed.py and run with: python traffic_sim_fixed.py

import sys
from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import math
import random
import time

# ==========================================
# 1. CONFIGURATION & GLOBALS
# ==========================================
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720

# Colors
C_SKY = (0.12, 0.12, 0.18)
C_GRASS = (0.15, 0.35, 0.15)
C_ROAD = (0.2, 0.2, 0.22)
C_MARKING = (0.9, 0.9, 0.9)
C_CAR = [(0.8, 0.2, 0.2), (0.2, 0.5, 0.8), (0.8, 0.8, 0.2), (0.9, 0.5, 0.1), (0.3, 0.3, 0.8), (0.8, 0.8, 0.8)]
C_RAIN = (0.7, 0.7, 0.8)
C_SKID = (0.5, 0.5, 0.5)

# Dimensions
BLOCK_SIZE = 80.0
ROAD_WIDTH = 16.0
LANE_WIDTH = ROAD_WIDTH / 2.0
MAP_LIMIT = 300

# Global State Container
class SimState:
    def __init__(self):
        self.cars = []
        self.intersections = []
        self.rain_active = False
        self.drops = []
        self.paused = False
        self.emergency_mode = 0
        self.speed_mode = 1.0
        self.sim_time = 0
        self.jam_count = 0
        self.accident_count = 0
        self.total_passed = 0
        self.last_time = time.time()
        
        # Camera State
        self.cam_azimuth = 45.0
        self.cam_elevation = 45.0
        self.cam_radius = 250.0
        self.cam_tx = 0.0
        self.cam_tz = 0.0
        
        # Input State (to emulate smooth movement)
        self.keys = {b'w': False, b'a': False, b's': False, b'd': False, 
                     b'i': False, b'o': False, 
                     'left': False, 'right': False, 'up': False, 'down': False}

sim = SimState()

# ==========================================
# 2. UTILS & DRAWING
# ==========================================
def draw_text(x, y, text):
    """Draws text using GLUT bitmap fonts (top-left origin)."""
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    # Make sure ortho matches window and uses top-left origin
    gluOrtho2D(0, SCREEN_WIDTH, SCREEN_HEIGHT, 0)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_cube(x, y, z, sx, sy, sz, color):
    """Draws a scaled cube using glutSolidCube and transforms."""
    glPushMatrix()
    glTranslatef(x, y + sy/2.0, z)
    glScalef(sx, sy, sz)
    glColor3f(*color)
    glutSolidCube(1.0)
    glPopMatrix()

def dist_sq(x1, z1, x2, z2):
    return (x1-x2)**2 + (z1-z2)**2

def draw_refined_car(color):
    # Chassis
    glColor3f(*color)
    glPushMatrix()
    # scale then translate (keeps consistent look used originally)
    glScalef(2.2, 1.2, 4.6)
    glTranslatef(0, 0.5, 0)
    glBegin(GL_QUADS)
    v = [(-0.5,-0.5,0.5), (0.5,-0.5,0.5), (0.5,0.5,0.5), (-0.5,0.5,0.5),
         (-0.5,-0.5,-0.5), (-0.5,0.5,-0.5), (0.5,0.5,-0.5), (0.5,-0.5,-0.5),
         (-0.5,0.5,-0.5), (-0.5,0.5,0.5), (0.5,0.5,0.5), (0.5,0.5,-0.5),
         (-0.5,-0.5,-0.5), (0.5,-0.5,-0.5), (0.5,-0.5,0.5), (-0.5,-0.5,0.5),
         (0.5,-0.5,-0.5), (0.5,0.5,-0.5), (0.5,0.5,0.5), (0.5,-0.5,0.5),
         (-0.5,-0.5,-0.5), (-0.5,-0.5,0.5), (-0.5,0.5,0.5), (-0.5,0.5,-0.5)]
    for p in v:
        glVertex3f(*p)
    glEnd()
    glPopMatrix()
    
    # Cabin
    c2 = (max(0, color[0]-0.2), max(0, color[1]-0.2), max(0, color[2]-0.2))
    glColor3f(*c2)
    glPushMatrix()
    glTranslatef(0, 1.4, -0.2)
    glScalef(1.8, 0.8, 2.5)
    glBegin(GL_QUADS)
    c_glass = (0.2, 0.2, 0.3)
    glColor3f(*c_glass); glVertex3f(-0.5,-0.5,0.5); glVertex3f(0.5,-0.5,0.5); glVertex3f(0.4,0.5,0.3); glVertex3f(-0.4,0.5,0.3)
    glColor3f(*c_glass); glVertex3f(-0.5,-0.5,-0.5); glVertex3f(-0.4,0.5,-0.3); glVertex3f(0.4,0.5,-0.3); glVertex3f(0.5,-0.5,-0.5)
    glColor3f(*color); glVertex3f(-0.4,0.5,-0.3); glVertex3f(-0.4,0.5,0.3); glVertex3f(0.4,0.5,0.3); glVertex3f(0.4,0.5,-0.3)
    glColor3f(*c2); glVertex3f(0.5,-0.5,-0.5); glVertex3f(0.4,0.5,-0.3); glVertex3f(0.4,0.5,0.3); glVertex3f(0.5,-0.5,0.5)
    glVertex3f(-0.5,-0.5,-0.5); glVertex3f(-0.5,-0.5,0.5); glVertex3f(-0.4,0.5,0.3); glVertex3f(-0.4,0.5,-0.3)
    glEnd()
    glPopMatrix()
    
    # Wheels
    glColor3f(0.1, 0.1, 0.1)
    for wx, wz in [(-1.15, 1.2), (1.15, 1.2), (-1.15, -1.5), (1.15, -1.5)]:
        glPushMatrix()
        glTranslatef(wx, 0.4, wz)
        glScalef(0.2, 0.8, 0.8)
        glutSolidCube(1.0)
        glPopMatrix()

# ==========================================
# 3. LOGIC CLASSES
# ==========================================
class TrafficLight:
    def __init__(self, x, z, direction, parent):
        self.x, self.z = x, z; self.dir = direction; self.state = 'red'
        offset = ROAD_WIDTH/2 + 2
        if direction == 'NS': self.pos = (x + offset, z - offset)
        else: self.pos = (x - offset, z - offset)
    def draw(self):
        draw_cube(self.pos[0], 0, self.pos[1], 0.6, 6, 0.6, (0.4, 0.4, 0.4))
        c = (1, 0, 0) if self.state == 'red' else ((0, 1, 0) if self.state == 'green' else (1, 1, 0))
        draw_cube(self.pos[0], 6, self.pos[1], 2, 2, 2, c)

class Intersection:
    def __init__(self, x, z, i_id):
        self.x, self.z = x, z; self.id = i_id
        self.light_ns = TrafficLight(x, z, 'NS', self); self.light_ew = TrafficLight(x, z, 'EW', self)
        self.phase = 'NS_GREEN'; self.timer = 0; self.jammed = False
        self.light_ns.state = 'green'; self.light_ew.state = 'red'
    
    def toggle(self):
        if self.phase.startswith('NS'):
            self.phase = 'EW_GREEN'; self.light_ns.state = 'red'; self.light_ew.state = 'green'; self.timer = 5
        else:
            self.phase = 'NS_GREEN'; self.light_ew.state = 'red'; self.light_ns.state = 'green'; self.timer = 5

    def update(self, dt, emergency_mode):
        if emergency_mode == 1:
            self.light_ns.state = 'green'; self.light_ew.state = 'red'; return
        elif emergency_mode == 2:
            self.light_ns.state = 'red'; self.light_ew.state = 'green'; return
        self.timer -= dt
        if self.timer <= 0:
            if self.phase == 'NS_GREEN':
                self.phase = 'NS_YELLOW'; self.light_ns.state = 'yellow'; self.timer = 2.0
            elif self.phase == 'NS_YELLOW':
                self.phase = 'EW_GREEN'; self.light_ns.state = 'red'; self.light_ew.state = 'green'; self.timer = 6.0
            elif self.phase == 'EW_GREEN':
                self.phase = 'EW_YELLOW'; self.light_ew.state = 'yellow'; self.timer = 2.0
            elif self.phase == 'EW_YELLOW':
                self.phase = 'NS_GREEN'; self.light_ew.state = 'red'; self.light_ns.state = 'green'; self.timer = 6.0

class Car:
    def __init__(self, x, z, direction):
        self.x, self.z = x, z; self.dir = direction; self.speed = 0; self.max_speed = 0.8
        self.original_color = random.choice(C_CAR); self.color = self.original_color
        self.stuck_time = 0; self.last_int_id = -1
        self.target_turn = random.choices(['S', 'L', 'R'], weights=[40, 30, 30])[0]
        self.skidding = False; self.alive = True; self.flash_timer = 0
        self.update_vectors()
    
    def update_vectors(self):
        if self.dir == 'N': self.dx, self.dz = 0, -1
        elif self.dir == 'S': self.dx, self.dz = 0, 1
        elif self.dir == 'E': self.dx, self.dz = 1, 0
        elif self.dir == 'W': self.dx, self.dz = -1, 0
    
    def get_rotation(self):
        if self.dir == 'S': return 0
        if self.dir == 'N': return 180
        if self.dir == 'E': return 90
        if self.dir == 'W': return -90
        return 0
    
    def get_future_info(self):
        dirs = ['N', 'E', 'S', 'W']
        try: idx = dirs.index(self.dir)
        except: return self.dx, self.dz, 0, 0
        if self.target_turn == 'S': next_dir = self.dir
        elif self.target_turn == 'L': next_dir = dirs[(idx - 1) % 4]
        else: next_dir = dirs[(idx + 1) % 4]
        nx, nz = 0, 0
        if next_dir == 'N': nx, nz = 0, -1
        elif next_dir == 'S': nx, nz = 0, 1
        elif next_dir == 'E': nx, nz = 1, 0
        elif next_dir == 'W': nx, nz = -1, 0
        off = LANE_WIDTH / 2; off_x, off_z = 0, 0
        if next_dir == 'N': off_x = off
        elif next_dir == 'S': off_x = -off
        elif next_dir == 'E': off_z = off
        elif next_dir == 'W': off_z = -off
        return nx, nz, off_x, off_z
    
    def update(self, dt, cars, intersections, is_raining):
        if not self.alive: return 0
        self.x += self.dx * self.speed * (dt * 50); self.z += self.dz * self.speed * (dt * 50)
        should_stop = False
        closest_int = None; min_d = 9999
        for i in intersections:
            d = dist_sq(self.x, self.z, i.x, i.z)
            if d < min_d: min_d = d; closest_int = i
        dist_int = math.sqrt(min_d)
        if closest_int and dist_int < 30:
            dot = (closest_int.x - self.x)*self.dx + (closest_int.z - self.z)*self.dz
            if dot > 0:
                light = closest_int.light_ns if self.dir in ['N','S'] else closest_int.light_ew
                fnx, fnz, off_x, off_z = self.get_future_info()
                exit_x = closest_int.x + (fnx * 30) + off_x; exit_z = closest_int.z + (fnz * 30) + off_z
                exit_clear = True
                if abs(exit_x) < MAP_LIMIT and abs(exit_z) < MAP_LIMIT:
                    for c in cars:
                        if c == self: continue
                        if dist_sq(c.x, c.z, exit_x, exit_z) < 36: exit_clear = False
                if not exit_clear and dist_int < 10: closest_int.jammed = True
                check_signal = (self.target_turn == 'S'); force_go = (self.stuck_time > 5.0)
                stop_condition = (check_signal and light.state != 'green') or (not exit_clear)
                if stop_condition and (10 < dist_int < 18) and not force_go: should_stop = True
                if dist_int < 5.0 and closest_int.id != self.last_int_id:
                    self.execute_turn(closest_int)
                    self.last_int_id = closest_int.id
        for c in cars:
            if c == self: continue
            dx = c.x - self.x; dz = c.z - self.z; proj = dx * self.dx + dz * self.dz; lat = abs(dx * self.dz - dz * self.dx)
            if 0 < proj < 22 and lat < 3:
                should_stop = True
                if self.skidding:
                    if proj < 5.0 and lat < 2.0:
                        self.alive = False; c.alive = False; return 2
        if is_raining and should_stop and not self.skidding:
            if random.random() < 0.005: self.skidding = True
        if self.skidding:
            should_stop = False; self.speed = min(self.max_speed * 1.5, self.speed + dt * 2.0)
            self.flash_timer += dt
            if int(self.flash_timer * 15) % 2 == 0: self.color = C_SKID
            else: self.color = self.original_color
        else:
            self.color = self.original_color
        if should_stop:
            self.speed = max(0, self.speed - dt*3); self.stuck_time += dt
        else:
            self.speed = min(self.max_speed, self.speed + dt); self.stuck_time = 0
        return 1 if self.stuck_time > 4.0 else 0
    
    def execute_turn(self, inter):
        if self.target_turn == 'S':
            self.target_turn = random.choices(['S', 'L', 'R'], weights=[40, 30, 30])[0]
            return
        dirs = ['N', 'E', 'S', 'W']
        try: idx = dirs.index(self.dir)
        except: return
        if self.target_turn == 'L': new_idx = (idx - 1) % 4
        else: new_idx = (idx + 1) % 4
        new_dir = dirs[new_idx]; self.dir = new_dir; self.update_vectors()
        off = LANE_WIDTH / 2
        if new_dir == 'N': self.x = inter.x + off; self.z = inter.z - 2
        elif new_dir == 'S': self.x = inter.x - off; self.z = inter.z + 2
        elif new_dir == 'E': self.x = inter.x + 2; self.z = inter.z + off
        elif new_dir == 'W': self.x = inter.x - 2; self.z = inter.z - off
        self.target_turn = random.choices(['S', 'L', 'R'], weights=[40, 30, 30])[0]

# ==========================================
# 4. INITIALIZATION & HELPERS
# ==========================================
def reset_simulation():
    sim.intersections.clear()
    sim.cars.clear()
    sim.drops.clear()
    sim.sim_time = 0
    sim.emergency_mode = 0
    sim.accident_count = 0
    sim.total_passed = 0
    
    # Initialize Rain
    for _ in range(500):
        sim.drops.append([random.uniform(-400, 400), random.uniform(0, 200), random.uniform(-400, 400), random.uniform(0.5, 1.5)])
    
    # Initialize Intersections
    coords = [-BLOCK_SIZE, 0, BLOCK_SIZE]; idx = 1
    for x in coords:
        for z in coords:
            sim.intersections.append(Intersection(x, z, idx)); idx += 1

def spawn_car():
    coords = [-BLOCK_SIZE, 0, BLOCK_SIZE]; spawns = []; limit = BLOCK_SIZE * 3.0
    for c in coords:
        spawns.append((-limit, c, 'E')); spawns.append((limit, c, 'W'))
        spawns.append((c, -limit, 'S')); spawns.append((c, limit, 'N'))
    s = random.choice(spawns); lx, lz = s[0], s[1]; off = LANE_WIDTH / 2
    if s[2] == 'E': lz += off
    elif s[2] == 'W': lz -= off
    elif s[2] == 'S': lx -= off
    elif s[2] == 'N': lx += off
    for c in sim.cars:
        if dist_sq(c.x, c.z, lx, lz) < 144: return
    sim.cars.append(Car(lx, lz, s[2]))

# ==========================================
# 5. GLUT CALLBACKS
# ==========================================
def setup_camera():
    glViewport(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(45, (SCREEN_WIDTH/SCREEN_HEIGHT), 1.0, 1000.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
    rad_az = math.radians(sim.cam_azimuth)
    rad_el = math.radians(sim.cam_elevation)
    
    h_rad = sim.cam_radius * math.cos(rad_el)
    off_y = sim.cam_radius * math.sin(rad_el)
    off_x = h_rad * math.sin(rad_az)
    off_z = h_rad * math.cos(rad_az)
    
    gluLookAt(sim.cam_tx + off_x, off_y, sim.cam_tz + off_z, 
              sim.cam_tx, 0, sim.cam_tz, 
              0, 1, 0)

def draw_scene():
    # Grass
    glColor3f(*C_GRASS)
    glBegin(GL_QUADS)
    s = 500
    glVertex3f(-s,-0.5,-s); glVertex3f(s,-0.5,-s); glVertex3f(s,-0.5,s); glVertex3f(-s,-0.5,s)
    glEnd()
    
    # Roads
    glColor3f(*C_ROAD)
    glBegin(GL_QUADS)
    y = 0.0; coords = [-BLOCK_SIZE, 0, BLOCK_SIZE]
    for x in coords:
        w = ROAD_WIDTH/2
        glVertex3f(x-w,y,-s); glVertex3f(x+w,y,-s); glVertex3f(x+w,y,s); glVertex3f(x-w,y,s)
    for z in coords:
        w = ROAD_WIDTH/2
        glVertex3f(-s,y+0.01,z-w); glVertex3f(s,y+0.01,z-w); glVertex3f(s,y+0.01,z+w); glVertex3f(-s,y+0.01,z+w)
    glEnd()
    
    # Markings
    glColor3f(*C_MARKING)
    glBegin(GL_LINES)
    for x in coords:
        for z in range(-350, 350, 15):
            glVertex3f(x,y+0.05,z); glVertex3f(x,y+0.05,z+8)
    for z in coords:
        for x in range(-350, 350, 15):
            glVertex3f(x,y+0.05,z); glVertex3f(x+8,y+0.05,z)
    glEnd()
    
    # Intersections
    for inter in sim.intersections:
        if inter.jammed:
            glColor3f(0.8, 0.2, 0.2)
            w = ROAD_WIDTH/2+2
            glBegin(GL_LINE_LOOP)
            glVertex3f(inter.x-w,y+0.2,inter.z-w); glVertex3f(inter.x+w,y+0.2,inter.z-w)
            glVertex3f(inter.x+w,y+0.2,inter.z+w); glVertex3f(inter.x-w,y+0.2,inter.z+w)
            glEnd()
        inter.light_ns.draw(); inter.light_ew.draw()
    
    # Cars
    for c in sim.cars:
        glPushMatrix()
        glTranslatef(c.x, 0, c.z)
        glRotatef(c.get_rotation(), 0, 1, 0)
        draw_refined_car(c.color)
        glPopMatrix()
    
    # Rain
    if sim.rain_active:
        glColor3f(*C_RAIN)
        glBegin(GL_LINES)
        for d in sim.drops:
            if d[1] < 100:
                glVertex3f(d[0], d[1], d[2]); glVertex3f(d[0], d[1]+3, d[2])
        glEnd()

def display():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_camera()
    draw_scene()
    
    # HUD
    draw_text(10, 20, "== TRAFFIC SIM (GLUT) ==")
    draw_text(10, 50, f"Time: {int(sim.sim_time)}s")
    draw_text(10, 70, f"On-Screen: {len(sim.cars)}")
    draw_text(10, 90, f"Total Passed: {sim.total_passed}")
    draw_text(10, 110, f"Stuck/Jam: {sim.jam_count}")
    draw_text(10, 130, f"Accidents: {sim.accident_count}")
    
    e_txt = "OFF"
    if sim.emergency_mode == 1: e_txt = "ON (N/S)"
    elif sim.emergency_mode == 2: e_txt = "ON (E/W)"
    draw_text(10, 160, f"Emergency: {e_txt}")
    draw_text(10, 180, f"Rain: {'ON' if sim.rain_active else 'OFF'}")
    
    draw_text(10, 220, "[W/A/S/D] Pan | [Arrows] Rotate")
    draw_text(10, 240, "[I/O] Zoom | [E] Emergency | [P] Rain")
    draw_text(10, 260, "[Space] Pause | [R] Reset | [Click] Toggle Light")
    
    glutSwapBuffers()

def update_camera(dt):
    # Zoom
    if sim.keys[b'i']: sim.cam_radius = max(50.0, sim.cam_radius - 150 * dt)
    if sim.keys[b'o']: sim.cam_radius = min(600.0, sim.cam_radius + 150 * dt)
    
    # Rotate (Arrows)
    if sim.keys['left']: sim.cam_azimuth -= 90 * dt
    if sim.keys['right']: sim.cam_azimuth += 90 * dt
    if sim.keys['up']: sim.cam_elevation = min(80.0, sim.cam_elevation + 30 * dt)
    if sim.keys['down']: sim.cam_elevation = max(20.0, sim.cam_elevation - 30 * dt)
    
    # Pan (WASD)
    rad = math.radians(sim.cam_azimuth)
    fx = math.sin(rad); fz = math.cos(rad)
    rx = math.cos(rad); rz = -math.sin(rad)
    speed = 200 * dt
    if sim.keys[b'w']: sim.cam_tx -= fx * speed; sim.cam_tz -= fz * speed
    if sim.keys[b's']: sim.cam_tx += fx * speed; sim.cam_tz += fz * speed
    if sim.keys[b'a']: sim.cam_tx -= rx * speed; sim.cam_tz -= rz * speed
    if sim.keys[b'd']: sim.cam_tx += rx * speed; sim.cam_tz += rz * speed

def idle():
    current_time = time.time()
    raw_dt = current_time - sim.last_time
    sim.last_time = current_time
    
    update_camera(raw_dt)
    
    # Rain Update
    if sim.rain_active:
        for d in sim.drops:
            d[1] -= d[3] * (raw_dt * 60) * 2 
            if d[1] < 0:
                d[1] = 200; d[0] = random.uniform(-400, 400); d[2] = random.uniform(-400, 400)
    
    # Simulation Update
    if not sim.paused:
        dt = raw_dt * sim.speed_mode
        sim.sim_time += dt
        
        # Spawn logic (random chance based on dt)
        if len(sim.cars) < 60 and random.random() < dt:
            spawn_car()
            
        for i in sim.intersections:
            i.jammed = False
            i.update(dt, sim.emergency_mode)
            
        jams = 0
        for c in sim.cars:
            status = c.update(dt, sim.cars, sim.intersections, sim.rain_active)
            if status == 1: jams += 1
            elif status == 2: sim.accident_count += 1
        sim.jam_count = jams
        
        passed = 0; active_cars = []
        for c in sim.cars:
            if c.alive and (abs(c.x) >= 350 or abs(c.z) >= 350): passed += 1
            elif c.alive: active_cars.append(c)
        sim.total_passed += passed
        sim.cars = active_cars

    glutPostRedisplay()

def keyboardListener(key, x, y):
    if key == b'\x1b': # ESC
        # glutLeaveMainLoop may not be available in all GLUT builds; fall back to exit
        try:
            glutLeaveMainLoop()
        except Exception:
            sys.exit(0)
        return
    if key == b' ':
        sim.paused = not sim.paused
    if key == b'r':
        reset_simulation()
    if key == b'e':
        sim.emergency_mode = (sim.emergency_mode + 1) % 3
    if key == b'p':
        sim.rain_active = not sim.rain_active
    
    # Track held keys for smooth movement
    try:
        key_lower = key.lower()
        if key_lower in sim.keys:
            sim.keys[key_lower] = True
    except Exception:
        pass

def keyboardUpListener(key, x, y):
    try:
        key_lower = key.lower()
        if key_lower in sim.keys:
            sim.keys[key_lower] = False
    except Exception:
        pass

def specialKeyListener(key, x, y):
    if key == GLUT_KEY_LEFT: sim.keys['left'] = True
    if key == GLUT_KEY_RIGHT: sim.keys['right'] = True
    if key == GLUT_KEY_UP: sim.keys['up'] = True
    if key == GLUT_KEY_DOWN: sim.keys['down'] = True

def specialUpKeyListener(key, x, y):
    if key == GLUT_KEY_LEFT: sim.keys['left'] = False
    if key == GLUT_KEY_RIGHT: sim.keys['right'] = False
    if key == GLUT_KEY_UP: sim.keys['up'] = False
    if key == GLUT_KEY_DOWN: sim.keys['down'] = False

def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        # Convert y to OpenGL coords (top-left to bottom-left)
        gl_y = SCREEN_HEIGHT - y
        
        # Re-apply camera matrices so gluProject returns correct screen coords
        glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
        gluPerspective(45, (SCREEN_WIDTH/SCREEN_HEIGHT), 1.0, 1000.0)
        glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
        
        rad_az = math.radians(sim.cam_azimuth)
        rad_el = math.radians(sim.cam_elevation)
        h_rad = sim.cam_radius * math.cos(rad_el)
        gluLookAt(sim.cam_tx + h_rad * math.sin(rad_az), sim.cam_radius * math.sin(rad_el), sim.cam_tz + h_rad * math.cos(rad_az), 
                  sim.cam_tx, 0, sim.cam_tz, 0, 1, 0)

        model = glGetDoublev(GL_MODELVIEW_MATRIX)
        proj = glGetDoublev(GL_PROJECTION_MATRIX)
        view = glGetIntegerv(GL_VIEWPORT)

        min_dist = 50
        for i in sim.intersections:
            try:
                result = gluProject(i.x, 0, i.z, model, proj, view)
                if not result:
                    continue
                sx, sy, sz = result
            except Exception:
                continue
            # compare to mouse coords
            dist = math.sqrt((x - sx)**2 + (gl_y - sy)**2)
            if dist < 40:
                i.toggle()
                break
        
        # Restore matrices
        glMatrixMode(GL_PROJECTION); glPopMatrix()
        glMatrixMode(GL_MODELVIEW); glPopMatrix()

# ==========================================
# 6. MAIN
# ==========================================
def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(SCREEN_WIDTH, SCREEN_HEIGHT)
    glutInitWindowPosition(100, 100)
    glutCreateWindow(b"3D Traffic Sim (Group 4)")
    
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glClearColor(*C_SKY, 1)
    glShadeModel(GL_SMOOTH)
    
    reset_simulation()
    
    glutDisplayFunc(display)
    glutIdleFunc(idle)
    glutKeyboardFunc(keyboardListener)
    glutKeyboardUpFunc(keyboardUpListener)
    glutSpecialFunc(specialKeyListener)
    glutSpecialUpFunc(specialUpKeyListener)
    glutMouseFunc(mouseListener)
    
    glutMainLoop()

if __name__ == "__main__":
    main()
