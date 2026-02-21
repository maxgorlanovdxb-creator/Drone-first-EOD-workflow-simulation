"""
EOD System - Consolidated module for Explosive Ordnance Disposal simulation
Contains: Device, Beacon, Police, Barricades, and Workflow management
"""

import random
import math
import heapq
import pybullet as p
from config import WORLD_SIZE, BLOCK_SIZE, ROAD_WIDTH


# =============================================================================
# CONFIGURATION
# =============================================================================

# Device settings
BACKPACK_COLOR = [0.2, 0.15, 0.1, 1]
BACKPACK_STRAP_COLOR = [0.1, 0.1, 0.1, 1]
DETECTION_RADIUS = 10.0

# Beacon settings (visual marker above device)
BEACON_HEIGHT = 25.0  # How tall the beacon extends
BEACON_POLE_COLOR = [0.8, 0.1, 0.1, 0.6]  # Semi-transparent red
BEACON_RING_COLOR = [1.0, 0.2, 0.2, 0.8]  # Bright red rings
BEACON_TOP_COLOR = [1.0, 0.3, 0.3, 1.0]  # Solid red top

# Barricade settings
BARRICADE_COLOR = [1.0, 0.5, 0.0, 1]
BARRICADE_STRIPE_COLOR = [1.0, 1.0, 1.0, 1]
BARRICADE_LEG_COLOR = [0.3, 0.3, 0.3, 1]
SEAL_RADIUS = 30.0

# Police settings
POLICE_CAR_SPEED = 12.0
POLICE_CAR_LENGTH = 4.0
POLICE_CAR_WIDTH = 1.8
LANE_OFFSET = ROAD_WIDTH / 4


# =============================================================================
# SUSPICIOUS DEVICE
# =============================================================================

class SuspiciousDevice:
    """A suspicious backpack-shaped device placed in the city"""

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.reported = False
        self.reporter_id = None
        self.body_id = self._create_visual()
        self.beacon = DeviceBeacon(x, y)

    def _create_visual(self):
        """Create a backpack shape using compound body"""
        main_visual = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.25, 0.15, 0.35],
            rgbaColor=BACKPACK_COLOR
        )

        link_visuals = []
        link_positions = []
        link_orientations = []

        # Top flap/pocket
        link_visuals.append(p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.22, 0.12, 0.08],
            rgbaColor=[c * 0.85 for c in BACKPACK_COLOR[:3]] + [1]
        ))
        link_positions.append([0, 0, 0.4])
        link_orientations.append([0, 0, 0, 1])

        # Front pocket
        link_visuals.append(p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.18, 0.05, 0.15],
            rgbaColor=[c * 0.9 for c in BACKPACK_COLOR[:3]] + [1]
        ))
        link_positions.append([0, 0.18, -0.1])
        link_orientations.append([0, 0, 0, 1])

        # Left strap
        link_visuals.append(p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.03, 0.02, 0.25],
            rgbaColor=BACKPACK_STRAP_COLOR
        ))
        link_positions.append([-0.15, -0.14, 0.1])
        link_orientations.append(p.getQuaternionFromEuler([0.2, 0, 0]))

        # Right strap
        link_visuals.append(p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.03, 0.02, 0.25],
            rgbaColor=BACKPACK_STRAP_COLOR
        ))
        link_positions.append([0.15, -0.14, 0.1])
        link_orientations.append(p.getQuaternionFromEuler([0.2, 0, 0]))

        n_links = len(link_visuals)
        rotation = random.uniform(0, 2 * math.pi)

        body_id = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=main_visual,
            basePosition=[self.x, self.y, 0.35],
            baseOrientation=p.getQuaternionFromEuler([0, 0, rotation]),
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

    def get_position(self):
        return (self.x, self.y)

    def is_reported(self):
        return self.reported

    def mark_reported(self, car_id):
        self.reported = True
        self.reporter_id = car_id

    def update(self, camera_pos):
        """Update beacon to face camera"""
        if self.beacon:
            self.beacon.update(camera_pos)

    def destroy(self):
        if self.beacon:
            self.beacon.destroy()
        try:
            p.removeBody(self.body_id)
        except:
            pass


class DeviceBeacon:
    """Visual beacon marker above a device - floating arrow that faces player"""

    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.body_ids = []
        self.arrow_body_id = None
        self.arrow_height = 30.0  # Above tallest buildings (max 25)
        self._create_beacon()

    def _create_beacon(self):
        """Create ground marker and floating arrow"""
        # Raised ground ring - above any floor tiles
        ground_ring = p.createVisualShape(
            p.GEOM_CYLINDER,
            radius=2.0,
            length=0.1,
            rgbaColor=[1.0, 0.15, 0.15, 0.7]
        )
        body = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=ground_ring,
            basePosition=[self.x, self.y, 0.15]
        )
        self.body_ids.append(body)

        # Inner raised ring
        inner_ring = p.createVisualShape(
            p.GEOM_CYLINDER,
            radius=1.2,
            length=0.12,
            rgbaColor=[1.0, 0.3, 0.1, 0.85]
        )
        body = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=inner_ring,
            basePosition=[self.x, self.y, 0.18]
        )
        self.body_ids.append(body)

        # Center dot
        center_dot = p.createVisualShape(
            p.GEOM_CYLINDER,
            radius=0.5,
            length=0.15,
            rgbaColor=[1.0, 1.0, 0.3, 1.0]
        )
        body = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=center_dot,
            basePosition=[self.x, self.y, 0.2]
        )
        self.body_ids.append(body)

        # Create the floating arrow (billboard style)
        # Arrow made of: triangular pointer + shaft
        # Using boxes to approximate arrow shape
        
        # Main arrow body (pointing down)
        arrow_shaft = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.3, 0.08, 1.5],
            rgbaColor=[1.0, 0.2, 0.2, 1.0]
        )
        
        # Arrow head (wider triangle approximated with box)
        arrow_head = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.8, 0.08, 0.6],
            rgbaColor=[1.0, 0.3, 0.1, 1.0]
        )
        
        # Arrow head tip
        arrow_tip = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.5, 0.08, 0.4],
            rgbaColor=[1.0, 0.3, 0.1, 1.0]
        )
        
        # Arrow head point
        arrow_point = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.25, 0.08, 0.3],
            rgbaColor=[1.0, 0.4, 0.1, 1.0]
        )

        # Create multi-body arrow
        link_visuals = [arrow_head, arrow_tip, arrow_point]
        link_positions = [
            [0, 0, -1.8],   # Arrow head base
            [0, 0, -2.3],   # Arrow head middle
            [0, 0, -2.6],   # Arrow head tip
        ]
        link_orientations = [[0, 0, 0, 1]] * 3
        
        n_links = len(link_visuals)
        
        self.arrow_body_id = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=arrow_shaft,
            basePosition=[self.x, self.y, self.arrow_height],
            baseOrientation=p.getQuaternionFromEuler([0, 0, 0]),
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

    def update(self, camera_pos):
        """Update arrow to face the camera (billboard effect)"""
        if self.arrow_body_id is None:
            return
        
        # Calculate angle from arrow to camera
        dx = camera_pos[0] - self.x
        dy = camera_pos[1] - self.y
        angle = math.atan2(dy, dx)
        
        # Rotate arrow around Z axis so flat face always faces camera
        # The arrow boxes have thin Y dimension, so rotate to point Y toward camera
        p.resetBasePositionAndOrientation(
            self.arrow_body_id,
            [self.x, self.y, self.arrow_height],
            p.getQuaternionFromEuler([0, 0, angle - math.pi/2])
        )

    def destroy(self):
        for body_id in self.body_ids:
            try:
                p.removeBody(body_id)
            except:
                pass
        self.body_ids.clear()
        
        if self.arrow_body_id is not None:
            try:
                p.removeBody(self.arrow_body_id)
            except:
                pass
            self.arrow_body_id = None


def find_valid_device_location():
    """Find a valid non-road location for device placement"""
    from utils import is_on_road, check_overlap, register_object, is_inside_merged_zone

    max_attempts = 200
    best_location = None
    best_score = -1

    for _ in range(max_attempts):
        x = random.uniform(ROAD_WIDTH + 2, WORLD_SIZE - ROAD_WIDTH - 2)
        y = random.uniform(ROAD_WIDTH + 2, WORLD_SIZE - ROAD_WIDTH - 2)

        if is_on_road(x, y):
            continue
        if is_inside_merged_zone(x, y):
            continue
        if check_overlap(x, y, 0.5):
            continue

        min_road_dist = float('inf')
        for road_pos in range(0, WORLD_SIZE + 1, BLOCK_SIZE):
            dist_x = abs(x - road_pos)
            dist_y = abs(y - road_pos)
            min_road_dist = min(min_road_dist, dist_x, dist_y)

        if 3 <= min_road_dist <= 8:
            score = 10 - abs(min_road_dist - 5)
            if score > best_score:
                best_score = score
                best_location = (x, y)
        elif min_road_dist < 3:
            if best_location is None:
                best_location = (x, y)
                best_score = 0

    if best_location:
        register_object(best_location[0], best_location[1], 0.5)
        return best_location

    for _ in range(100):
        x = random.uniform(ROAD_WIDTH + 5, WORLD_SIZE - ROAD_WIDTH - 5)
        y = random.uniform(ROAD_WIDTH + 5, WORLD_SIZE - ROAD_WIDTH - 5)
        if not is_on_road(x, y):
            register_object(x, y, 0.5)
            return (x, y)

    return (WORLD_SIZE / 2 + 5, WORLD_SIZE / 2 + 5)


def check_device_detection(device, cars):
    """Check if any car is within detection radius of the device"""
    if device.is_reported():
        return None

    device_x, device_y = device.get_position()

    for car in cars:
        if not car.active:
            continue

        dx = car.x - device_x
        dy = car.y - device_y
        distance = math.sqrt(dx * dx + dy * dy)

        if distance <= DETECTION_RADIUS:
            return car

    return None


# =============================================================================
# BARRICADE SYSTEM
# =============================================================================

class Barricade:
    """A single barricade/sawhorse blocking a road"""

    def __init__(self, x, y, orientation):
        self.x = x
        self.y = y
        self.orientation = orientation
        self.body_id = self._create_visual()

    def _create_visual(self):
        if self.orientation == 'horizontal':
            rotation = 0
        else:
            rotation = math.pi / 2

        beam_extents = [2.5, 0.08, 0.15]
        main_visual = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=beam_extents,
            rgbaColor=BARRICADE_COLOR
        )

        link_visuals = []
        link_positions = []
        link_orientations = []

        stripe_width = 0.4
        for i in range(-2, 3):
            if i % 2 == 0:
                link_visuals.append(p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[stripe_width, 0.09, 0.16],
                    rgbaColor=BARRICADE_STRIPE_COLOR
                ))
                link_positions.append([i * stripe_width * 2, 0, 0])
                link_orientations.append([0, 0, 0, 1])

        # Legs
        for lx in [-1.8, 1.8]:
            for ly, angle in [(0.15, 0.2), (-0.15, -0.2)]:
                link_visuals.append(p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[0.05, 0.03, 0.35],
                    rgbaColor=BARRICADE_LEG_COLOR
                ))
                link_positions.append([lx, ly, -0.3])
                link_orientations.append(p.getQuaternionFromEuler([angle, 0, 0]))

        n_links = len(link_visuals)

        body_id = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=main_visual,
            basePosition=[self.x, self.y, 0.7],
            baseOrientation=p.getQuaternionFromEuler([0, 0, rotation]),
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

    def get_position(self):
        return (self.x, self.y)

    def destroy(self):
        try:
            p.removeBody(self.body_id)
        except:
            pass


class BarricadeManager:
    """Manages barricades for sealing off an area"""

    def __init__(self):
        self.barricades = []
        self.blocked_positions = set()

    def seal_area(self, center_x, center_y, radius=None):
        if radius is None:
            radius = SEAL_RADIUS

        road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
        placed = set()

        for road_x in road_positions:
            for road_y in road_positions:
                dist = math.sqrt((road_x - center_x)**2 + (road_y - center_y)**2)

                if radius - 8 < dist < radius + 8:
                    dx = road_x - center_x
                    dy = road_y - center_y

                    if road_x > 0 and road_x < WORLD_SIZE:
                        if abs(dy) > abs(dx) * 0.5:
                            key = (road_x, road_y, 'horizontal')
                            if key not in placed:
                                self._place_barricade(road_x, road_y, 'horizontal')
                                placed.add(key)

                    if road_y > 0 and road_y < WORLD_SIZE:
                        if abs(dx) > abs(dy) * 0.5:
                            key = (road_x, road_y, 'vertical')
                            if key not in placed:
                                self._place_barricade(road_x, road_y, 'vertical')
                                placed.add(key)

        print(f"[BARRICADE] Placed {len(self.barricades)} barricades")

    def _place_barricade(self, x, y, orientation):
        barricade = Barricade(x, y, orientation)
        self.barricades.append(barricade)
        self.blocked_positions.add((round(x), round(y), orientation))

    def is_road_blocked(self, car_x, car_y, direction):
        for bx, by, orientation in self.blocked_positions:
            dist = math.sqrt((car_x - bx)**2 + (car_y - by)**2)

            if dist < 15:
                dx = bx - car_x
                dy = by - car_y

                if direction == 'north' and dy > 0 and abs(dx) < ROAD_WIDTH:
                    if orientation == 'horizontal':
                        return True
                elif direction == 'south' and dy < 0 and abs(dx) < ROAD_WIDTH:
                    if orientation == 'horizontal':
                        return True
                elif direction == 'east' and dx > 0 and abs(dy) < ROAD_WIDTH:
                    if orientation == 'vertical':
                        return True
                elif direction == 'west' and dx < 0 and abs(dy) < ROAD_WIDTH:
                    if orientation == 'vertical':
                        return True

        return False

    def is_position_blocked(self, x, y, check_radius=5.0):
        for barricade in self.barricades:
            bx, by = barricade.get_position()
            dist = math.sqrt((x - bx)**2 + (y - by)**2)
            if dist < check_radius:
                return True
        return False

    def get_barricade_positions(self):
        return [(b.x, b.y, b.orientation) for b in self.barricades]

    def cleanup(self):
        for barricade in self.barricades:
            barricade.destroy()
        self.barricades.clear()
        self.blocked_positions.clear()


# =============================================================================
# POLICE PATHFINDING
# =============================================================================

class PathFinder:
    """A* pathfinder using road network graph"""

    def __init__(self, road_network):
        self.network = road_network
        self.nodes = set()
        self.edges = {}
        self._build_graph()

    def _build_graph(self):
        for start, end, direction in self.network.road_segments:
            self.nodes.add(start)
            self.nodes.add(end)
            cost = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)

            if start not in self.edges:
                self.edges[start] = []
            self.edges[start].append((end, direction, cost))

    def _find_nearest_node(self, pos):
        x, y = pos[0], pos[1]
        min_dist = float('inf')
        nearest = None

        for node in self.nodes:
            dist = math.sqrt((node[0] - x)**2 + (node[1] - y)**2)
            if dist < min_dist:
                min_dist = dist
                nearest = node

        return nearest

    def _heuristic(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def find_path(self, start, goal):
        start_node = self._find_nearest_node(start)
        goal_node = self._find_nearest_node(goal)

        if start_node is None or goal_node is None:
            return []

        open_set = [(0, start_node)]
        came_from = {}
        g_score = {start_node: 0}
        f_score = {start_node: self._heuristic(start_node, goal_node)}
        visited = set()

        while open_set:
            _, current = heapq.heappop(open_set)

            if current in visited:
                continue
            visited.add(current)

            if current == goal_node:
                return self._reconstruct_path(came_from, current)

            for neighbor, direction, cost in self.edges.get(current, []):
                if neighbor in visited:
                    continue

                tentative_g = g_score[current] + cost

                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = (current, direction)
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, goal_node)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

        return []

    def _reconstruct_path(self, came_from, current):
        path = [current]
        while current in came_from:
            current, _ = came_from[current]
            path.append(current)
        path.reverse()
        return path


# =============================================================================
# POLICE CAR
# =============================================================================

def create_police_car_body(x, y, heading):
    """Create a police car with light bar"""
    body_color = [0.1, 0.1, 0.1, 1]
    hood_color = [0.95, 0.95, 0.95, 1]
    cabin_color = [0.08, 0.08, 0.08, 1]
    wheel_color = [0.15, 0.15, 0.15, 1]
    glass_color = [0.1, 0.12, 0.18, 0.9]
    light_color = [1.0, 0.95, 0.8, 1]
    tail_color = [0.7, 0.1, 0.1, 1]
    red_light = [0.9, 0.1, 0.1, 1]
    blue_light = [0.1, 0.2, 0.9, 1]

    base_visual = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[POLICE_CAR_LENGTH * 0.42, POLICE_CAR_WIDTH * 0.42, 0.22],
        rgbaColor=body_color
    )

    link_visuals = []
    link_positions = []
    link_orientations = []

    # Cabin
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[POLICE_CAR_LENGTH * 0.2, POLICE_CAR_WIDTH * 0.38, 0.22],
        rgbaColor=cabin_color
    ))
    link_positions.append([-POLICE_CAR_LENGTH * 0.05, 0, 0.38])
    link_orientations.append([0, 0, 0, 1])

    # Hood
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[POLICE_CAR_LENGTH * 0.15, POLICE_CAR_WIDTH * 0.4, 0.08],
        rgbaColor=hood_color
    ))
    link_positions.append([POLICE_CAR_LENGTH * 0.28, 0, 0.12])
    link_orientations.append([0, 0, 0, 1])

    # Trunk
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[POLICE_CAR_LENGTH * 0.1, POLICE_CAR_WIDTH * 0.38, 0.1],
        rgbaColor=hood_color
    ))
    link_positions.append([-POLICE_CAR_LENGTH * 0.35, 0, 0.08])
    link_orientations.append([0, 0, 0, 1])

    # Windshields
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.02, POLICE_CAR_WIDTH * 0.34, 0.18],
        rgbaColor=glass_color
    ))
    link_positions.append([POLICE_CAR_LENGTH * 0.12, 0, 0.42])
    link_orientations.append(p.getQuaternionFromEuler([0, -0.4, 0]))

    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.02, POLICE_CAR_WIDTH * 0.32, 0.16],
        rgbaColor=glass_color
    ))
    link_positions.append([-POLICE_CAR_LENGTH * 0.22, 0, 0.38])
    link_orientations.append(p.getQuaternionFromEuler([0, 0.45, 0]))

    # Wheels
    wheel_orn = p.getQuaternionFromEuler([math.pi / 2, 0, 0])
    for wx, wy in [(0.28, 0.42), (0.28, -0.42), (-0.28, 0.42), (-0.28, -0.42)]:
        link_visuals.append(p.createVisualShape(
            p.GEOM_CYLINDER,
            radius=0.28, length=0.18,
            rgbaColor=wheel_color
        ))
        link_positions.append([POLICE_CAR_LENGTH * wx, POLICE_CAR_WIDTH * wy, -0.12])
        link_orientations.append(wheel_orn)

    # Headlights
    for hy in [0.28, -0.28]:
        link_visuals.append(p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.03, 0.1, 0.045],
            rgbaColor=light_color
        ))
        link_positions.append([POLICE_CAR_LENGTH * 0.44, POLICE_CAR_WIDTH * hy, 0.02])
        link_orientations.append([0, 0, 0, 1])

    # Taillights
    for ty in [0.3, -0.3]:
        link_visuals.append(p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[0.025, 0.08, 0.04],
            rgbaColor=tail_color
        ))
        link_positions.append([-POLICE_CAR_LENGTH * 0.46, POLICE_CAR_WIDTH * ty, 0.05])
        link_orientations.append([0, 0, 0, 1])

    # Light bar base
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.4, 0.12, 0.06],
        rgbaColor=[0.2, 0.2, 0.2, 1]
    ))
    link_positions.append([0, 0, 0.68])
    link_orientations.append([0, 0, 0, 1])

    # Red lights
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.15, 0.08, 0.05],
        rgbaColor=red_light
    ))
    link_positions.append([-0.18, 0, 0.76])
    link_orientations.append([0, 0, 0, 1])

    # Blue lights
    link_visuals.append(p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.15, 0.08, 0.05],
        rgbaColor=blue_light
    ))
    link_positions.append([0.18, 0, 0.76])
    link_orientations.append([0, 0, 0, 1])

    n_links = len(link_visuals)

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


class PoliceCar:
    """Police car that follows roads using the road network (like civilian cars)"""

    HEADING = {'east': 0, 'north': math.pi / 2, 'west': math.pi, 'south': -math.pi / 2}

    def __init__(self, spawn_x, spawn_y, initial_direction, road_network):
        self.network = road_network
        self.direction = initial_direction
        self.heading = self.HEADING.get(self.direction, 0)
        self.speed = POLICE_CAR_SPEED
        
        # Starting intersection (on road grid)
        self.start_intersection = (spawn_x, spawn_y)
        
        # Position in lane
        self.x, self.y = self._lane(spawn_x, spawn_y, self.direction)
        
        print(f"[POLICE CAR] Creating at intersection ({spawn_x}, {spawn_y})")
        print(f"[POLICE CAR] Direction: {self.direction}, Heading: {self.heading:.2f}")
        print(f"[POLICE CAR] Lane position: ({self.x:.1f}, {self.y:.1f})")
        
        # A* planned path - list of intersections to visit
        self.planned_path = []
        self.path_index = 0
        
        # Current driving state (same as civilian cars)
        self.state = 'driving'
        self.target = None  # Will be set by set_destination
        self.next_dir = None
        self.next_target = None
        self.entry_dir = self.direction
        
        self.arrived = False
        self.active = True
        
        # Turning state
        self.turn_t = 0
        self.turn_start = (0, 0)
        self.turn_end = (0, 0)
        self.turn_h0 = 0
        self.turn_h1 = 0
        
        # Siren
        self.siren_timer = 0
        self.siren_state = 0
        self.siren_body = None
        
        # Create car body
        self.body_id = create_police_car_body(self.x, self.y, self.heading)
        print(f"[POLICE CAR] Body created with ID: {self.body_id}")
        
        # Create siren
        self._create_siren()
        print(f"[POLICE CAR] Siren created with ID: {self.siren_body}")

    def _lane(self, x, y, d):
        """Get lane-adjusted position (same as civilian cars)"""
        if d == 'north': return x + LANE_OFFSET, y
        if d == 'south': return x - LANE_OFFSET, y
        if d == 'east': return x, y - LANE_OFFSET
        if d == 'west': return x, y + LANE_OFFSET
        return x, y

    def _create_siren(self):
        """Create a glowing siren sphere above car"""
        siren_visual = p.createVisualShape(
            p.GEOM_SPHERE,
            radius=0.5,
            rgbaColor=[1.0, 0.2, 0.2, 0.9]
        )
        self.siren_body = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=siren_visual,
            basePosition=[self.x, self.y, 1.5]
        )

    def _dist(self):
        """Distance to current target intersection (in lane)"""
        if not self.target:
            return 999
        tx, ty = self._lane(self.target[0], self.target[1], self.direction)
        return math.sqrt((tx - self.x)**2 + (ty - self.y)**2)

    def set_destination(self, target_x, target_y):
        """Calculate A* path to destination and set up initial target"""
        pathfinder = PathFinder(self.network)
        self.planned_path = pathfinder.find_path((self.start_intersection[0], self.start_intersection[1]), (target_x, target_y))
        self.path_index = 0
        
        if not self.planned_path:
            print("[POLICE] No path found!")
            self.arrived = True
            return
        
        print(f"[POLICE] Path found with {len(self.planned_path)} waypoints:")
        for i, wp in enumerate(self.planned_path):
            print(f"  [{i}] {wp}")
        
        # Set initial target from the path
        if len(self.planned_path) > 1:
            # First waypoint is current position, second is first target
            self.path_index = 1
            first_target = self.planned_path[1]
            
            # Calculate direction to first target
            new_dir = self._get_direction_to_point(self.start_intersection, first_target)
            
            # Update direction and target
            self.target = first_target
            self.direction = new_dir
            self.heading = self.HEADING[self.direction]
            self.x, self.y = self._lane(self.start_intersection[0], self.start_intersection[1], self.direction)
            
            print(f"[POLICE] Target: {self.target}, direction: {self.direction}")
            print(f"[POLICE] Lane position: ({self.x:.1f}, {self.y:.1f})")
            
            # Update PyBullet body position immediately
            p.resetBasePositionAndOrientation(
                self.body_id,
                [self.x, self.y, 0.5],
                p.getQuaternionFromEuler([0, 0, self.heading])
            )
            
            # Update siren position
            if self.siren_body:
                p.resetBasePositionAndOrientation(
                    self.siren_body,
                    [self.x, self.y, 1.5],
                    [0, 0, 0, 1]
                )
                
        elif len(self.planned_path) == 1:
            # Already at destination
            self.arrived = True
            print("[POLICE] Already at destination!")

    def _get_direction_to_point(self, from_pos, to_pos):
        """Get cardinal direction from one point to another"""
        dx = to_pos[0] - from_pos[0]
        dy = to_pos[1] - from_pos[1]
        
        if abs(dx) > abs(dy):
            return 'east' if dx > 0 else 'west'
        else:
            return 'north' if dy > 0 else 'south'

    def _pick_next(self):
        """Pick next road segment, guided by A* path"""
        if not self.target:
            self.arrived = True
            return
        
        # Move to next waypoint in path
        self.path_index += 1
        
        # Check if we've reached the end of the path
        if not self.planned_path or self.path_index >= len(self.planned_path):
            self.arrived = True
            print("[POLICE] Reached destination!")
            return
        
        # Get next waypoint from path
        next_waypoint = self.planned_path[self.path_index]
        
        # Calculate direction to next waypoint
        desired_dir = self._get_direction_to_point(self.target, next_waypoint)
        
        # Set next target and direction
        self.next_target = next_waypoint
        self.next_dir = desired_dir
        
        print(f"[POLICE] Next waypoint: {next_waypoint}, direction: {desired_dir}")

    def _start_turn(self):
        """Start turning maneuver (same as civilian cars)"""
        if not self.next_dir:
            self._pick_next()
        if not self.next_dir or self.arrived:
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
        
        # Calculate turn end position in new lane
        ex, ey = self._lane(self.target[0], self.target[1], self.next_dir)
        ex += math.cos(self.turn_h1) * 3
        ey += math.sin(self.turn_h1) * 3
        self.turn_end = (ex, ey)
        self.turn_t = 0
        self.state = 'turning'

    def update(self, dt):
        """Update police car position (same state machine as civilian cars)"""
        if not self.active or self.arrived:
            return self.arrived

        # Must have a target to move
        if not self.target:
            print("[POLICE] No target - stopping")
            self.arrived = True
            return True

        # Update siren
        self._update_siren(dt)

        if self.state == 'driving':
            dist = self._dist()
            
            # Pick next segment when approaching intersection
            if dist < 4 and self.next_dir is None:
                self._pick_next()
            
            # Need to turn at intersection?
            if dist < 4 and self.next_dir and self.next_dir != self.direction:
                self.state = 'stopping'
            else:
                spd = self.speed
                if dist < 4:
                    spd *= 0.7
                self.x += math.cos(self.heading) * spd * dt
                self.y += math.sin(self.heading) * spd * dt
                
                # Continue straight through intersection
                if dist < 1.5 and self.next_dir == self.direction:
                    self.target = self.next_target
                    self.next_dir = None

        elif self.state == 'stopping':
            dist = self._dist()
            if dist > 1.5:
                self.x += math.cos(self.heading) * 4 * dt
                self.y += math.sin(self.heading) * 4 * dt
            else:
                self._start_turn()

        elif self.state == 'turning':
            self.turn_t += dt / 0.5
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

        # Update PyBullet position
        p.resetBasePositionAndOrientation(
            self.body_id,
            [self.x, self.y, 0.5],
            p.getQuaternionFromEuler([0, 0, self.heading])
        )
        
        # Update siren position
        if self.siren_body is not None:
            p.resetBasePositionAndOrientation(
                self.siren_body,
                [self.x, self.y, 1.5],
                [0, 0, 0, 1]
            )

        return False

    def _update_siren(self, dt):
        """Flash siren colors"""
        self.siren_timer += dt
        if self.siren_timer >= 0.15:
            self.siren_timer = 0
            self.siren_state = 1 - self.siren_state
            
            # Remove old siren
            if self.siren_body is not None:
                try:
                    p.removeBody(self.siren_body)
                except:
                    pass
            
            # Create new siren with alternating color
            if self.siren_state == 0:
                color = [1.0, 0.1, 0.1, 0.9]  # Red
            else:
                color = [0.1, 0.3, 1.0, 0.9]  # Blue
            
            siren_visual = p.createVisualShape(
                p.GEOM_SPHERE,
                radius=0.5,
                rgbaColor=color
            )
            self.siren_body = p.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=siren_visual,
                basePosition=[self.x, self.y, 1.5]
            )

    def get_position(self):
        return (self.x, self.y)

    def destroy(self):
        self.active = False
        try:
            p.removeBody(self.body_id)
        except:
            pass
        try:
            if self.siren_body is not None:
                p.removeBody(self.siren_body)
        except:
            pass


# =============================================================================
# WORKFLOW MANAGER
# =============================================================================

class HumanFirstWorkflow:
    """Workflow for Human-First EOD approach with state machine"""

    # Workflow states
    STATE_DEVICE_PLACED = 'device_placed'
    STATE_DEVICE_REPORTED = 'device_reported'
    STATE_POLICE_DISPATCHED = 'police_dispatched'
    STATE_POLICE_ARRIVED = 'police_arrived'

    def __init__(self, traffic_manager, police_station_pos=None):
        self.traffic_manager = traffic_manager
        self.police_station_pos = police_station_pos or (WORLD_SIZE / 2, WORLD_SIZE / 2)
        self.device = None
        self.police_car = None
        self.barricade_manager = None
        
        # State tracking
        self.state = None
        self.reporter_car = None
        self.dispatch_delay = 0
        
        # Event log for status panel
        self.events = []

    def start(self):
        """Begin the workflow by placing a device"""
        location = find_valid_device_location()
        self.device = SuspiciousDevice(location[0], location[1])
        self.state = self.STATE_DEVICE_PLACED
        
        # Log event
        self._add_event("Suspicious device appeared", "warning")
        
        print(f"[WORKFLOW] Suspicious device placed at ({location[0]:.1f}, {location[1]:.1f})")
        print(f"[WORKFLOW] Look for the RED BEACON marking the device location!")

    def _add_event(self, message, event_type="info"):
        """Add an event to the log"""
        import time
        self.events.append({
            'time': time.time(),
            'message': message,
            'type': event_type
        })

    def get_events(self):
        """Get all events for status panel"""
        return self.events

    def get_state(self):
        """Get current workflow state"""
        return self.state

    def _spawn_police_car(self):
        """Spawn police car on nearest valid road intersection to police station"""
        # Get road network from traffic manager
        road_network = self.traffic_manager.network
        
        # Police station pos is center of block
        px, py = self.police_station_pos
        print(f"[POLICE] Police station at ({px:.1f}, {py:.1f})")
        
        # Build a dictionary of intersections -> list of available directions
        # This tells us which intersections have actual roads
        intersection_directions = {}
        for start, end, direction in road_network.road_segments:
            if start not in intersection_directions:
                intersection_directions[start] = []
            if direction not in intersection_directions[start]:
                intersection_directions[start].append(direction)
        
        print(f"[POLICE] Found {len(intersection_directions)} intersections in road network")
        
        # Debug: Print a few closest intersections
        all_with_dist = []
        for intersection, directions in intersection_directions.items():
            dist = math.sqrt((intersection[0] - px)**2 + (intersection[1] - py)**2)
            all_with_dist.append((intersection, directions, dist))
        all_with_dist.sort(key=lambda x: x[2])
        
        print(f"[POLICE] Closest 5 intersections:")
        for i, (inter, dirs, dist) in enumerate(all_with_dist[:5]):
            print(f"  {i+1}. {inter} - dirs: {dirs} - dist: {dist:.1f}")
        
        # Filter to intersections with at least 1 direction (any road)
        valid_intersections = [(inter, dirs) for inter, dirs, dist in all_with_dist if len(dirs) >= 1]
        
        print(f"[POLICE] Found {len(valid_intersections)} valid intersections")
        
        if not valid_intersections:
            print("[POLICE] ERROR: No valid road intersections found!")
            return
        
        # Use the closest one
        best_intersection, best_directions = valid_intersections[0]
        best_dist = all_with_dist[0][2]
        
        spawn_x, spawn_y = best_intersection
        print(f"[POLICE] Selected intersection at ({spawn_x}, {spawn_y}), distance {best_dist:.1f}")
        print(f"[POLICE] Available directions: {best_directions}")
        
        # Pick direction that heads toward device
        device_pos = self.device.get_position()
        dx = device_pos[0] - spawn_x
        dy = device_pos[1] - spawn_y
        
        # Rank directions by how well they head toward device
        direction_scores = {}
        for d in best_directions:
            if d == 'east':
                direction_scores[d] = dx  # Positive if device is east
            elif d == 'west':
                direction_scores[d] = -dx  # Positive if device is west
            elif d == 'north':
                direction_scores[d] = dy  # Positive if device is north
            elif d == 'south':
                direction_scores[d] = -dy  # Positive if device is south
        
        # Pick best direction (highest score)
        initial_dir = max(direction_scores, key=direction_scores.get)
        
        print(f"[POLICE] Spawning at ({spawn_x}, {spawn_y}) heading {initial_dir}")
        print(f"[POLICE] Device at ({device_pos[0]:.1f}, {device_pos[1]:.1f})")
        
        # Debug: Create a bright green marker at spawn location to verify it's on a road
        debug_marker = p.createVisualShape(
            p.GEOM_CYLINDER,
            radius=2.0,
            length=50,
            rgbaColor=[0, 1, 0, 0.7]
        )
        p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=debug_marker,
            basePosition=[spawn_x, spawn_y, 25]
        )
        print(f"[POLICE] DEBUG: Green marker placed at spawn location ({spawn_x}, {spawn_y})")
        
        # Create police car at valid road intersection
        self.police_car = PoliceCar(spawn_x, spawn_y, initial_dir, road_network)
        
        # Verify car was created successfully
        if not self.police_car.active:
            print("[POLICE] ERROR: Police car creation failed!")
            return
        
        # Set destination to device location
        self.police_car.set_destination(device_pos[0], device_pos[1])
        
        # Let traffic manager know about police car so civilians yield
        self.traffic_manager.set_police_car(self.police_car)
        
        print(f"[WORKFLOW] Police dispatched from ({spawn_x:.0f}, {spawn_y:.0f})")

    def update(self, dt, camera_pos=None):
        """Update workflow state"""
        # Update beacon billboard
        if self.device and camera_pos:
            self.device.update(camera_pos)
        
        # State machine logic
        if self.state == self.STATE_DEVICE_PLACED:
            # Check if any car detects the device
            if self.device and not self.device.is_reported():
                detecting_car = check_device_detection(self.device, self.traffic_manager.cars)
                if detecting_car:
                    # Car found the device!
                    self.device.mark_reported(detecting_car.id)
                    self.reporter_car = detecting_car
                    
                    # Make car flee
                    device_pos = self.device.get_position()
                    detecting_car.start_flee(device_pos[0], device_pos[1])
                    
                    # Update state
                    self.state = self.STATE_DEVICE_REPORTED
                    self.dispatch_delay = 1.5  # Small delay before police dispatch
                    self._add_event("Civilian reported suspicious device", "alert")
                    
                    print(f"[WORKFLOW] Device reported by car #{detecting_car.id}!")
                    print(f"[WORKFLOW] Car is fleeing the scene...")

        elif self.state == self.STATE_DEVICE_REPORTED:
            # Wait a moment then dispatch police
            self.dispatch_delay -= dt
            if self.dispatch_delay <= 0:
                self._spawn_police_car()
                self.state = self.STATE_POLICE_DISPATCHED
                self._add_event("Police unit dispatched", "info")

        elif self.state == self.STATE_POLICE_DISPATCHED:
            # Update police car movement
            if self.police_car:
                arrived = self.police_car.update(dt)
                if arrived:
                    self.state = self.STATE_POLICE_ARRIVED
                    self._add_event("Police arrived at scene", "info")
                    print("[WORKFLOW] Police have arrived at the device location!")

        elif self.state == self.STATE_POLICE_ARRIVED:
            # Police on scene - workflow complete for now
            pass

    def get_device(self):
        return self.device

    def get_police_car(self):
        return self.police_car

    def get_barricade_manager(self):
        return self.barricade_manager

    def cleanup(self):
        if self.device:
            self.device.destroy()
            self.device = None
        if self.police_car:
            self.police_car.destroy()
            self.police_car = None
        if self.barricade_manager:
            self.barricade_manager.cleanup()
            self.barricade_manager = None