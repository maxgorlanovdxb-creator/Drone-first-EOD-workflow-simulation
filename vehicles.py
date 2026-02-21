"""
Vehicle system - Realistic cars using compound shapes (single body)
"""

import random
import math
import pybullet as p
from config import WORLD_SIZE, BLOCK_SIZE, ROAD_WIDTH


# Vehicle configuration
CAR_LENGTH = 4.0
CAR_WIDTH = 1.8
CAR_SPEED = 9.0
CAR_SPEED_VARIANCE = 2.0
FOLLOW_DISTANCE = 6.0
SPAWN_INTERVAL = 2.0
MAX_CARS = 10

INTERSECTION_CLEAR_RADIUS = 5.0
INTERSECTION_WAIT_TIME = 0.1
LANE_OFFSET = ROAD_WIDTH / 4

CAR_COLORS = [
    [0.65, 0.05, 0.05, 1],   # Red
    [0.05, 0.15, 0.5, 1],    # Blue
    [0.92, 0.92, 0.92, 1],   # White
    [0.08, 0.08, 0.08, 1],   # Black
    [0.08, 0.35, 0.12, 1],   # Green
    [0.55, 0.45, 0.08, 1],   # Gold
    [0.3, 0.3, 0.32, 1],     # Gray
    [0.6, 0.3, 0.05, 1],     # Orange
]


def create_car_body(x, y, heading, color):
    """Create a realistic car as a single multi-link body"""
    
    # Darker shade for cabin
    cabin_color = [c * 0.75 if i < 3 else c for i, c in enumerate(color)]
    wheel_color = [0.15, 0.15, 0.15, 1]
    glass_color = [0.1, 0.12, 0.18, 0.9]
    light_color = [1.0, 0.95, 0.8, 1]
    tail_color = [0.7, 0.1, 0.1, 1]
    
    # Base body (main chassis)
    base_visual = p.createVisualShape(p.GEOM_BOX,
        halfExtents=[CAR_LENGTH * 0.42, CAR_WIDTH * 0.42, 0.22],
        rgbaColor=color)
    
    # All other parts as links
    link_visuals = []
    link_positions = []  # Relative to parent
    link_orientations = []
    
    # Cabin
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[CAR_LENGTH * 0.2, CAR_WIDTH * 0.38, 0.22],
        rgbaColor=cabin_color))
    link_positions.append([-CAR_LENGTH * 0.05, 0, 0.38])
    link_orientations.append([0, 0, 0, 1])
    
    # Hood
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[CAR_LENGTH * 0.15, CAR_WIDTH * 0.4, 0.08],
        rgbaColor=color))
    link_positions.append([CAR_LENGTH * 0.28, 0, 0.12])
    link_orientations.append([0, 0, 0, 1])
    
    # Trunk
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[CAR_LENGTH * 0.1, CAR_WIDTH * 0.38, 0.1],
        rgbaColor=color))
    link_positions.append([-CAR_LENGTH * 0.35, 0, 0.08])
    link_orientations.append([0, 0, 0, 1])
    
    # Front windshield
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[0.02, CAR_WIDTH * 0.34, 0.18],
        rgbaColor=glass_color))
    link_positions.append([CAR_LENGTH * 0.12, 0, 0.42])
    link_orientations.append(p.getQuaternionFromEuler([0, -0.4, 0]))
    
    # Rear windshield
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[0.02, CAR_WIDTH * 0.32, 0.16],
        rgbaColor=glass_color))
    link_positions.append([-CAR_LENGTH * 0.22, 0, 0.38])
    link_orientations.append(p.getQuaternionFromEuler([0, 0.45, 0]))
    
    # Wheels - front left
    wheel_orn = p.getQuaternionFromEuler([math.pi/2, 0, 0])
    link_visuals.append(p.createVisualShape(p.GEOM_CYLINDER,
        radius=0.28, length=0.18, rgbaColor=wheel_color))
    link_positions.append([CAR_LENGTH * 0.28, CAR_WIDTH * 0.42, -0.12])
    link_orientations.append(wheel_orn)
    
    # Wheels - front right
    link_visuals.append(p.createVisualShape(p.GEOM_CYLINDER,
        radius=0.28, length=0.18, rgbaColor=wheel_color))
    link_positions.append([CAR_LENGTH * 0.28, -CAR_WIDTH * 0.42, -0.12])
    link_orientations.append(wheel_orn)
    
    # Wheels - rear left
    link_visuals.append(p.createVisualShape(p.GEOM_CYLINDER,
        radius=0.28, length=0.18, rgbaColor=wheel_color))
    link_positions.append([-CAR_LENGTH * 0.28, CAR_WIDTH * 0.42, -0.12])
    link_orientations.append(wheel_orn)
    
    # Wheels - rear right
    link_visuals.append(p.createVisualShape(p.GEOM_CYLINDER,
        radius=0.28, length=0.18, rgbaColor=wheel_color))
    link_positions.append([-CAR_LENGTH * 0.28, -CAR_WIDTH * 0.42, -0.12])
    link_orientations.append(wheel_orn)
    
    # Headlights
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[0.03, 0.1, 0.045],
        rgbaColor=light_color))
    link_positions.append([CAR_LENGTH * 0.44, CAR_WIDTH * 0.28, 0.02])
    link_orientations.append([0, 0, 0, 1])
    
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[0.03, 0.1, 0.045],
        rgbaColor=light_color))
    link_positions.append([CAR_LENGTH * 0.44, -CAR_WIDTH * 0.28, 0.02])
    link_orientations.append([0, 0, 0, 1])
    
    # Taillights
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[0.025, 0.08, 0.04],
        rgbaColor=tail_color))
    link_positions.append([-CAR_LENGTH * 0.46, CAR_WIDTH * 0.3, 0.05])
    link_orientations.append([0, 0, 0, 1])
    
    link_visuals.append(p.createVisualShape(p.GEOM_BOX,
        halfExtents=[0.025, 0.08, 0.04],
        rgbaColor=tail_color))
    link_positions.append([-CAR_LENGTH * 0.46, -CAR_WIDTH * 0.3, 0.05])
    link_orientations.append([0, 0, 0, 1])
    
    n_links = len(link_visuals)
    
    # Create multi-body with fixed joints
    body_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=base_visual,
        basePosition=[x, y, 0.5],
        baseOrientation=p.getQuaternionFromEuler([0, 0, heading]),
        linkMasses=[0] * n_links,
        linkCollisionShapeIndices=[-1] * n_links,
        linkVisualShapeIndices=link_visuals,
        linkPositions=link_positions,
        linkOrientations=link_orientations,
        linkInertialFramePositions=[[0, 0, 0]] * n_links,
        linkInertialFrameOrientations=[[0, 0, 0, 1]] * n_links,
        linkParentIndices=[0] * n_links,
        linkJointTypes=[p.JOINT_FIXED] * n_links,
        linkJointAxis=[[0, 0, 1]] * n_links
    )
    
    return body_id


class RoadNetwork:
    def __init__(self):
        self.road_segments = []
        self._build()
    
    def _build(self):
        from utils import are_blocks_in_same_merged_zone
        road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
        num_blocks = WORLD_SIZE // BLOCK_SIZE
        
        for i, x in enumerate(road_positions):
            for j, y in enumerate(road_positions):
                if i < len(road_positions) - 1:
                    next_x = road_positions[i + 1]
                    blocked = False
                    if 0 <= j - 1 < num_blocks and 0 <= j < num_blocks:
                        blocked = are_blocks_in_same_merged_zone(i, j - 1, i, j)
                    if not blocked:
                        self.road_segments.append(((x, y), (next_x, y), 'east'))
                        self.road_segments.append(((next_x, y), (x, y), 'west'))
                
                if j < len(road_positions) - 1:
                    next_y = road_positions[j + 1]
                    blocked = False
                    if 0 <= i - 1 < num_blocks and 0 <= i < num_blocks:
                        blocked = are_blocks_in_same_merged_zone(i - 1, j, i, j)
                    if not blocked:
                        self.road_segments.append(((x, y), (x, next_y), 'north'))
                        self.road_segments.append(((x, next_y), (x, y), 'south'))
    
    def get_spawn_points(self):
        spawn = []
        for start, end, d in self.road_segments:
            if (start[0] == 0 and d == 'east') or (start[0] == WORLD_SIZE and d == 'west') or \
               (start[1] == 0 and d == 'north') or (start[1] == WORLD_SIZE and d == 'south'):
                spawn.append((start, d))
        return spawn
    
    def get_next(self, pos, direction):
        opp = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
        result = []
        for start, end, d in self.road_segments:
            if abs(start[0] - pos[0]) < ROAD_WIDTH and abs(start[1] - pos[1]) < ROAD_WIDTH:
                if d != opp.get(direction):
                    result.append((start, end, d))
        return result


class Car:
    HEADING = {'east': 0, 'north': math.pi/2, 'west': math.pi, 'south': -math.pi/2}

    def __init__(self, network, pos, direction, car_id):
        self.network = network
        self.id = car_id
        self.direction = direction
        self.entry_dir = direction
        self.speed = CAR_SPEED + random.uniform(-CAR_SPEED_VARIANCE, CAR_SPEED_VARIANCE)
        self.heading = self.HEADING[direction]

        # Lane offset
        self.x, self.y = self._lane(pos[0], pos[1], direction)

        self.state = 'driving'
        self.target = None
        self.next_dir = None
        self.next_target = None
        self.active = True
        self.wait_timer = 0
        self.yield_timer = 0  # Timer for yielding to police
        self.turn_t = 0
        self.turn_start = (0, 0)
        self.turn_end = (0, 0)
        self.turn_h0 = 0
        self.turn_h1 = 0

        # Flee behavior (for reporting suspicious devices)
        self.fleeing = False
        self.flee_from = None

        # Barricade awareness
        self.barricade_manager = None

        # Find initial target
        segs = [s for s in network.get_next(pos, direction) if s[2] == direction]
        if segs:
            self.target = segs[0][1]
        else:
            self.active = False
            return

        self.color = random.choice(CAR_COLORS)
        self.body_id = create_car_body(self.x, self.y, self.heading, self.color)

    def start_flee(self, flee_x, flee_y):
        """Start fleeing from a location (called when reporting a device)"""
        self.fleeing = True
        self.flee_from = (flee_x, flee_y)
        self.speed = CAR_SPEED * 1.3  # Speed up when fleeing
    
    def _lane(self, x, y, d):
        if d == 'north': return x + LANE_OFFSET, y
        if d == 'south': return x - LANE_OFFSET, y
        if d == 'east': return x, y - LANE_OFFSET
        if d == 'west': return x, y + LANE_OFFSET
        return x, y
    
    def _dist(self):
        if not self.target:
            return 999
        tx, ty = self._lane(self.target[0], self.target[1], self.direction)
        return math.sqrt((tx - self.x)**2 + (ty - self.y)**2)
    
    def update(self, dt, cars, police_car=None):
        if not self.active:
            return

        # Check if should yield to police - complete stop
        if police_car and police_car.active and not police_car.arrived:
            dx = police_car.x - self.x
            dy = police_car.y - self.y
            dist = math.sqrt(dx * dx + dy * dy)
            
            # All cars within 25 units of police stop completely
            if dist < 25:
                self.state = 'yielding'
                # Just update position (stay in place)
                p.resetBasePositionAndOrientation(
                    self.body_id, [self.x, self.y, 0.5],
                    p.getQuaternionFromEuler([0, 0, self.heading]))
                return

        # If was yielding but police passed, resume driving
        if self.state == 'yielding':
            self.state = 'driving'

        # Check if stopped at barricade
        if self.state == 'stopped_at_barricade':
            # Stay stopped, but periodically check if we can reroute
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                self.wait_timer = 2.0  # Check every 2 seconds
                self._try_reroute()
            return

        if self.state == 'driving':
            dist = self._dist()
            spd = self.speed * self._check_traffic(cars)
            
            if dist < 4 and self.next_dir is None:
                self._pick_next()
            
            if dist < 4 and self.next_dir and self.next_dir != self.direction:
                self.state = 'stopping'
            else:
                if dist < 4:
                    spd *= 0.8
                self.x += math.cos(self.heading) * spd * dt
                self.y += math.sin(self.heading) * spd * dt
                if dist < 1.5 and self.next_dir == self.direction:
                    self.target = self.next_target
                    self.next_dir = None
        
        elif self.state == 'stopping':
            dist = self._dist()
            if dist > 1.5:
                self.x += math.cos(self.heading) * 3 * dt
                self.y += math.sin(self.heading) * 3 * dt
            else:
                self.state = 'waiting'
                self.wait_timer = INTERSECTION_WAIT_TIME
        
        elif self.state == 'waiting':
            self.wait_timer -= dt
            if self.wait_timer <= 0:
                if self._clear(cars):
                    self._start_turn()
                else:
                    self.wait_timer = 0.08
        
        elif self.state == 'turning':
            self.turn_t += dt / 0.55
            if self.turn_t >= 1:
                self.x, self.y = self.turn_end
                self.heading = self.turn_h1
                self.direction = self.next_dir
                self.entry_dir = self.next_dir
                self.target = self.next_target
                self.next_dir = None
                self.state = 'driving'
            else:
                t = self.turn_t * self.turn_t * (3 - 2 * self.turn_t)
                self.x = self.turn_start[0] + (self.turn_end[0] - self.turn_start[0]) * t
                self.y = self.turn_start[1] + (self.turn_end[1] - self.turn_start[1]) * t
                dh = self.turn_h1 - self.turn_h0
                while dh > math.pi: dh -= 2 * math.pi
                while dh < -math.pi: dh += 2 * math.pi
                self.heading = self.turn_h0 + dh * t
        
        # Update position
        p.resetBasePositionAndOrientation(
            self.body_id, [self.x, self.y, 0.5],
            p.getQuaternionFromEuler([0, 0, self.heading]))
        
        if self.x < -20 or self.x > WORLD_SIZE + 20 or self.y < -20 or self.y > WORLD_SIZE + 20:
            self.active = False
    
    def _check_traffic(self, cars):
        for c in cars:
            if c.id == self.id or not c.active:
                continue
            dx, dy = c.x - self.x, c.y - self.y
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > FOLLOW_DISTANCE * 1.5:
                continue
            fwd = dx * math.cos(self.heading) + dy * math.sin(self.heading)
            lat = abs(-dx * math.sin(self.heading) + dy * math.cos(self.heading))
            if fwd > 0 and lat < CAR_WIDTH:
                if fwd < FOLLOW_DISTANCE * 0.5:
                    return 0.1
                if fwd < FOLLOW_DISTANCE:
                    return 0.4
        return 1.0
    
    def _pick_next(self):
        if not self.target:
            self.active = False
            return
        segs = self.network.get_next(self.target, self.direction)
        if not segs:
            self.active = False
            return

        # Filter out blocked roads if barricade manager is set
        if self.barricade_manager:
            original_count = len(segs)
            segs = [s for s in segs
                    if not self.barricade_manager.is_road_blocked(self.target[0], self.target[1], s[2])]
            if not segs:
                # All routes blocked - stop at barricade
                self.state = 'stopped_at_barricade'
                self.wait_timer = 2.0
                return

        # Calculate weights
        if self.fleeing and self.flee_from:
            # When fleeing, prefer directions away from the threat
            w = []
            for s in segs:
                # Calculate how much this direction moves away from flee_from
                end = s[1]
                dx = end[0] - self.flee_from[0]
                dy = end[1] - self.flee_from[1]
                flee_dist = math.sqrt(dx * dx + dy * dy)

                current_dx = self.x - self.flee_from[0]
                current_dy = self.y - self.flee_from[1]
                current_dist = math.sqrt(current_dx * current_dx + current_dy * current_dy)

                if flee_dist > current_dist:
                    # This direction moves away - high weight
                    w.append(10)
                elif s[2] == self.direction:
                    # Continue straight has medium weight
                    w.append(5)
                else:
                    # Other directions have low weight
                    w.append(1)
        else:
            # Normal behavior - prefer continuing straight
            w = [8 if s[2] == self.direction else 1 for s in segs]

        r = random.uniform(0, sum(w))
        c = 0
        for s, wt in zip(segs, w):
            c += wt
            if r <= c:
                self.next_dir = s[2]
                self.next_target = s[1]
                return

    def _try_reroute(self):
        """Try to find an alternative route when stopped at barricade"""
        if not self.target:
            return

        segs = self.network.get_next(self.target, self.direction)
        if self.barricade_manager:
            segs = [s for s in segs
                    if not self.barricade_manager.is_road_blocked(self.target[0], self.target[1], s[2])]

        if segs:
            # Found an alternative route
            self.state = 'driving'
            self._pick_next()
    
    def _clear(self, cars):
        if not self.target:
            return True
        ix, iy = self.target
        opp = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
        for c in cars:
            if c.id == self.id or not c.active:
                continue
            d = math.sqrt((c.x - ix)**2 + (c.y - iy)**2)
            if d < INTERSECTION_CLEAR_RADIUS and c.state == 'turning':
                if opp.get(self.direction) == c.entry_dir:
                    continue
                if self.next_dir and c.next_dir and opp.get(self.next_dir) == c.next_dir:
                    continue
                return False
        return True
    
    def _start_turn(self):
        if not self.next_dir:
            self._pick_next()
        if not self.next_dir:
            self.active = False
            return
        if self.next_dir == self.direction:
            self.target = self.next_target
            self.next_dir = None
            self.state = 'driving'
            return
        
        self.entry_dir = self.direction
        self.turn_start = (self.x, self.y)
        self.turn_h0 = self.heading
        self.turn_h1 = self.HEADING[self.next_dir]
        ex, ey = self._lane(self.target[0], self.target[1], self.next_dir)
        ex += math.cos(self.turn_h1) * 3
        ey += math.sin(self.turn_h1) * 3
        self.turn_end = (ex, ey)
        self.turn_t = 0
        self.state = 'turning'
    
    def destroy(self):
        try:
            p.removeBody(self.body_id)
        except:
            pass


class TrafficManager:
    def __init__(self):
        self.network = RoadNetwork()
        self.cars = []
        self.next_id = 0
        self.spawn_timer = 0
        self.barricade_manager = None
        self.police_car = None  # Active police car reference
        self.spawns = self.network.get_spawn_points()
        random.shuffle(self.spawns)
        for i in range(min(MAX_CARS // 2, len(self.spawns))):
            self._spawn(self.spawns[i][0], self.spawns[i][1])

    def set_barricade_manager(self, manager):
        """Set barricade manager for traffic awareness"""
        self.barricade_manager = manager
        # Update all existing cars
        for car in self.cars:
            car.barricade_manager = manager

    def set_police_car(self, police_car):
        """Set active police car - civilians will yield to it"""
        self.police_car = police_car
    
    def _spawn(self, pos, d):
        if len(self.cars) >= MAX_CARS:
            return False
        lx, ly = pos[0], pos[1]
        if d == 'north': lx += LANE_OFFSET
        elif d == 'south': lx -= LANE_OFFSET
        elif d == 'east': ly -= LANE_OFFSET
        elif d == 'west': ly += LANE_OFFSET

        for c in self.cars:
            if c.active and math.sqrt((c.x - lx)**2 + (c.y - ly)**2) < FOLLOW_DISTANCE * 2:
                return False

        car = Car(self.network, pos, d, self.next_id)
        if car.active:
            car.barricade_manager = self.barricade_manager
            self.next_id += 1
            self.cars.append(car)
            return True
        return False
    
    def update(self, dt):
        for c in self.cars:
            c.update(dt, self.cars, self.police_car)
        
        for c in self.cars[:]:
            if not c.active:
                c.destroy()
                self.cars.remove(c)
        
        self.spawn_timer += dt
        if self.spawn_timer >= SPAWN_INTERVAL and len(self.cars) < MAX_CARS:
            self.spawn_timer = 0
            if self.spawns:
                pos, d = random.choice(self.spawns)
                self._spawn(pos, d)
    
    def get_car_count(self):
        return len(self.cars)
    
    def cleanup(self):
        for c in self.cars:
            c.destroy()
        self.cars.clear()