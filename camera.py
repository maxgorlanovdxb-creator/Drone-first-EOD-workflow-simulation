"""
Camera state and flight controls
"""

import math
import pybullet as p
from config import (
    FLY_SPEED, VERTICAL_SPEED, ROTATE_SPEED,
    INITIAL_CAMERA_POS, INITIAL_CAMERA_YAW, INITIAL_CAMERA_PITCH,
    KEY_SPACE, KEY_SHIFT,
    KEY_LEFT_ARROW, KEY_RIGHT_ARROW, KEY_UP_ARROW, KEY_DOWN_ARROW
)
from utils import get_valid_position


class Camera:
    def __init__(self):
        self.pos = list(INITIAL_CAMERA_POS)
        self.yaw = INITIAL_CAMERA_YAW
        self.pitch = INITIAL_CAMERA_PITCH
    
    def handle_input(self, keys):
        """Process keyboard input and update camera state. Returns False if quit requested."""
        # Calculate direction vectors
        yaw_rad = math.radians(self.yaw)
        forward = [-math.cos(yaw_rad), -math.sin(yaw_rad), 0]
        right = [-math.sin(yaw_rad), math.cos(yaw_rad), 0]
        
        # Calculate desired new position
        new_pos = list(self.pos)
        
        # WASD movement (rebound keys)
        if ord('w') in keys and keys[ord('w')] & p.KEY_IS_DOWN:
            new_pos[0] += right[0] * FLY_SPEED
            new_pos[1] += right[1] * FLY_SPEED
        if ord('s') in keys and keys[ord('s')] & p.KEY_IS_DOWN:
            new_pos[0] -= right[0] * FLY_SPEED
            new_pos[1] -= right[1] * FLY_SPEED
        if ord('a') in keys and keys[ord('a')] & p.KEY_IS_DOWN:
            new_pos[0] += forward[0] * FLY_SPEED
            new_pos[1] += forward[1] * FLY_SPEED
        if ord('d') in keys and keys[ord('d')] & p.KEY_IS_DOWN:
            new_pos[0] -= forward[0] * FLY_SPEED
            new_pos[1] -= forward[1] * FLY_SPEED
        
        # Vertical movement
        if KEY_SPACE in keys and keys[KEY_SPACE] & p.KEY_IS_DOWN:
            new_pos[2] += VERTICAL_SPEED
        if KEY_SHIFT in keys and keys[KEY_SHIFT] & p.KEY_IS_DOWN:
            new_pos[2] -= VERTICAL_SPEED
            new_pos[2] = max(1, new_pos[2])
        
        # Apply collision detection
        self.pos = get_valid_position(self.pos, new_pos)
        
        # Arrow keys for looking
        if KEY_LEFT_ARROW in keys and keys[KEY_LEFT_ARROW] & p.KEY_IS_DOWN:
            self.yaw += ROTATE_SPEED
        if KEY_RIGHT_ARROW in keys and keys[KEY_RIGHT_ARROW] & p.KEY_IS_DOWN:
            self.yaw -= ROTATE_SPEED
        if KEY_UP_ARROW in keys and keys[KEY_UP_ARROW] & p.KEY_IS_DOWN:
            self.pitch += ROTATE_SPEED
            self.pitch = min(89, self.pitch)
        if KEY_DOWN_ARROW in keys and keys[KEY_DOWN_ARROW] & p.KEY_IS_DOWN:
            self.pitch -= ROTATE_SPEED
            self.pitch = max(-89, self.pitch)
        
        # Check for quit
        if ord('q') in keys and keys[ord('q')] & p.KEY_WAS_TRIGGERED:
            return False
        
        return True
    
    def update(self):
        """Update the PyBullet camera view"""
        p.resetDebugVisualizerCamera(
            cameraDistance=0.1,
            cameraYaw=self.yaw,
            cameraPitch=self.pitch,
            cameraTargetPosition=self.pos
        )