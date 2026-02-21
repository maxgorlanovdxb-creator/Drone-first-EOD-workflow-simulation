"""
Configuration constants for the city simulation
"""

# ======================
# WORLD SETTINGS
# ======================
WORLD_SIZE = 120
ROAD_WIDTH = 6
BLOCK_SIZE = 20
BUILDING_MIN_HEIGHT = 4
BUILDING_MAX_HEIGHT = 25

# ======================
# CAMERA/FLIGHT SETTINGS
# ======================
FLY_SPEED = 0.5
VERTICAL_SPEED = 0.3
ROTATE_SPEED = 2

# Initial camera position
INITIAL_CAMERA_POS = [WORLD_SIZE/2, WORLD_SIZE/2, 15]
INITIAL_CAMERA_YAW = 45
INITIAL_CAMERA_PITCH = -30

# ======================
# KEY CODES
# ======================
KEY_LEFT_ARROW = 65295
KEY_RIGHT_ARROW = 65296
KEY_DOWN_ARROW = 65297
KEY_UP_ARROW = 65298
KEY_SHIFT = 65306
KEY_SPACE = 32

# ======================
# COLORS
# ======================
GROUND_COLOR = [0.25, 0.45, 0.2, 1]  # Green grass
ROAD_COLOR = [0.2, 0.2, 0.2, 1]
SIDEWALK_COLOR = [0.6, 0.6, 0.55, 1]  # Kept for compatibility
LINE_COLOR = [0.9, 0.9, 0.2, 1]
PARK_COLOR = [0.2, 0.55, 0.25, 1]
URBAN_GROUND_COLOR = [0.45, 0.43, 0.4, 1]  # Concrete/pavement gray

POLE_COLOR = [0.25, 0.25, 0.25, 1]
LIGHT_COLOR = [1.0, 0.95, 0.7, 1]
HYDRANT_COLOR = [0.75, 0.1, 0.1, 1]
BENCH_COLOR = [0.4, 0.25, 0.1, 1]

HOSPITAL_COLOR = [0.9, 0.9, 0.95, 1]
POLICE_COLOR = [0.3, 0.4, 0.6, 1]

DOWNTOWN_COLORS = [
    [0.4, 0.4, 0.5, 1],
    [0.3, 0.3, 0.35, 1],
    [0.5, 0.55, 0.6, 1],
    [0.25, 0.3, 0.35, 1],
    [0.45, 0.5, 0.55, 1],
]

RESIDENTIAL_COLORS = [
    [0.85, 0.8, 0.7, 1],
    [0.7, 0.5, 0.4, 1],
    [0.8, 0.75, 0.65, 1],
    [0.6, 0.55, 0.5, 1],
    [0.75, 0.7, 0.6, 1],
    [0.5, 0.45, 0.4, 1],
]

HILL_COLORS = [
    [0.25, 0.5, 0.2, 1],
    [0.3, 0.55, 0.25, 1],
    [0.2, 0.45, 0.18, 1],
]