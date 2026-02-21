"""
Building generation for different zone types
"""

import random
import pybullet as p
from config import (
    BLOCK_SIZE, BUILDING_MAX_HEIGHT, BUILDING_MIN_HEIGHT, WORLD_SIZE, ROAD_WIDTH,
    DOWNTOWN_COLORS, RESIDENTIAL_COLORS, HOSPITAL_COLOR, POLICE_COLOR
)
from shapes import create_box
from utils import is_on_road, check_overlap, register_object, register_building, is_block_reserved
from minimap import get_minimap_data


def get_block_from_position(x, y):
    """Get block coordinates from world position"""
    bx = int(x // BLOCK_SIZE)
    by = int(y // BLOCK_SIZE)
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    bx = max(0, min(bx, num_blocks - 1))
    by = max(0, min(by, num_blocks - 1))
    return bx, by


def create_downtown_buildings(center_x, center_y):
    """Create dense, tall buildings for downtown area"""
    # Check if this block is reserved for special buildings
    bx, by = get_block_from_position(center_x, center_y)
    if is_block_reserved(bx, by):
        return
    
    num_buildings = random.randint(3, 6)
    
    for _ in range(num_buildings):
        for attempt in range(10):
            offset_x = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            offset_y = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            bld_x = center_x + offset_x
            bld_y = center_y + offset_y
            
            size_x = random.uniform(3, 6)
            size_y = random.uniform(3, 6)
            radius = max(size_x, size_y) / 2
            
            if is_on_road(bld_x, bld_y) or check_overlap(bld_x, bld_y, radius) :
                continue
            
            height = random.uniform(12, BUILDING_MAX_HEIGHT)
            color = random.choice(DOWNTOWN_COLORS)
            create_box([bld_x, bld_y], size_x, size_y, height, color)
            register_object(bld_x, bld_y, radius)
            register_building(bld_x, bld_y, size_x, size_y, height)
            
            # Record for minimap
            get_minimap_data().add_building(bld_x, bld_y, size_x, size_y, color)
            
            # Add rooftop structure
            if random.random() > 0.5:
                roof_color = [0.3, 0.3, 0.3, 1]
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=p.createVisualShape(
                        p.GEOM_BOX,
                        halfExtents=[size_x*0.2, size_y*0.2, 1],
                        rgbaColor=roof_color
                    ),
                    basePosition=[bld_x, bld_y, height + 1]
                )
            break


def create_residential_buildings(center_x, center_y):
    """Create smaller buildings for residential areas"""
    # Check if this block is reserved for special buildings
    bx, by = get_block_from_position(center_x, center_y)
    if is_block_reserved(bx, by):
        return
    
    num_buildings = random.randint(1, 3)
    
    for _ in range(num_buildings):
        for attempt in range(10):
            offset_x = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            offset_y = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            bld_x = center_x + offset_x
            bld_y = center_y + offset_y
            
            size_x = random.uniform(2, 4)
            size_y = random.uniform(2, 4)
            radius = max(size_x, size_y) / 2
            
            if is_on_road(bld_x, bld_y) or check_overlap(bld_x, bld_y, radius) :
                continue
            
            height = random.uniform(BUILDING_MIN_HEIGHT, 10)
            color = random.choice(RESIDENTIAL_COLORS)
            create_box([bld_x, bld_y], size_x, size_y, height, color)
            register_object(bld_x, bld_y, radius)
            register_building(bld_x, bld_y, size_x, size_y, height)
            
            # Record for minimap
            get_minimap_data().add_building(bld_x, bld_y, size_x, size_y, color)
            break


def create_special_building(block_x, block_y, building_type):
    """
    Create a special building (hospital or police station) on a specific block.
    The block should be reserved beforehand.
    Creates an access road from the building to an adjacent ACTUAL road.
    """
    from config import ROAD_COLOR, URBAN_GROUND_COLOR
    from utils import are_blocks_in_same_merged_zone
    
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    # Get block boundaries
    road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
    left_road = road_positions[block_x]
    right_road = road_positions[block_x + 1]
    bottom_road = road_positions[block_y]
    top_road = road_positions[block_y + 1]
    
    # Block interior (between roads)
    block_left = left_road + ROAD_WIDTH / 2
    block_right = right_road - ROAD_WIDTH / 2
    block_bottom = bottom_road + ROAD_WIDTH / 2
    block_top = top_road - ROAD_WIDTH / 2
    
    block_width = block_right - block_left
    block_height = block_top - block_bottom
    
    # Center of block
    center_x = (block_left + block_right) / 2
    center_y = (block_bottom + block_top) / 2
    
    # Create parking lot / concrete ground for entire block
    parking_color = [0.35, 0.35, 0.35, 1]  # Dark gray asphalt
    parking_visual = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[block_width / 2, block_height / 2, 0.06],
        rgbaColor=parking_color
    )
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=parking_visual,
        basePosition=[center_x, center_y, 0.05]
    )
    
    if building_type == 'hospital':
        size_x = 10
        size_y = 8
        height = 15
        color = HOSPITAL_COLOR
    else:  # police
        size_x = 8
        size_y = 6
        height = 10
        color = POLICE_COLOR
    
    # Determine which edges have ACTUAL roads (not removed for merged zones)
    # An edge has a road if the adjacent block is NOT in the same merged zone
    valid_edges = []
    
    # Bottom edge - check block below
    if block_y == 0 or not are_blocks_in_same_merged_zone(block_x, block_y, block_x, block_y - 1):
        valid_edges.append('bottom')
    
    # Top edge - check block above
    if block_y == num_blocks - 1 or not are_blocks_in_same_merged_zone(block_x, block_y, block_x, block_y + 1):
        valid_edges.append('top')
    
    # Left edge - check block to the left
    if block_x == 0 or not are_blocks_in_same_merged_zone(block_x, block_y, block_x - 1, block_y):
        valid_edges.append('left')
    
    # Right edge - check block to the right
    if block_x == num_blocks - 1 or not are_blocks_in_same_merged_zone(block_x, block_y, block_x + 1, block_y):
        valid_edges.append('right')
    
    # Pick a valid edge (prefer bottom, then right, then top, then left)
    if not valid_edges:
        # Fallback - shouldn't happen but use bottom
        chosen_edge = 'bottom'
    else:
        # Prefer in order: bottom, right, top, left
        for pref in ['bottom', 'right', 'top', 'left']:
            if pref in valid_edges:
                chosen_edge = pref
                break
    
    # Offset building away from the access road edge
    offset = 2
    access_road_width = 4
    
    if chosen_edge == 'bottom':
        # Access road on bottom
        building_y = center_y + offset
        building_x = center_x
        road_start_x = center_x
        road_start_y = block_bottom
        road_end_x = center_x
        road_end_y = building_y - size_y / 2
        road_horizontal = False
    elif chosen_edge == 'top':
        # Access road on top
        building_y = center_y - offset
        building_x = center_x
        road_start_x = center_x
        road_start_y = block_top
        road_end_x = center_x
        road_end_y = building_y + size_y / 2
        road_horizontal = False
    elif chosen_edge == 'left':
        # Access road on left
        building_x = center_x + offset
        building_y = center_y
        road_start_x = block_left
        road_start_y = center_y
        road_end_x = building_x - size_x / 2
        road_end_y = center_y
        road_horizontal = True
    else:  # right
        # Access road on right
        building_x = center_x - offset
        building_y = center_y
        road_start_x = block_right
        road_start_y = center_y
        road_end_x = building_x + size_x / 2
        road_end_y = center_y
        road_horizontal = True
    
    # Create access road (raised above parking lot)
    if road_horizontal:
        road_length = abs(road_end_x - road_start_x)
        road_center_x = (road_start_x + road_end_x) / 2
        road_center_y = road_start_y
        road_visual = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[road_length / 2, access_road_width / 2, 0.06],
            rgbaColor=ROAD_COLOR
        )
    else:
        road_length = abs(road_end_y - road_start_y)
        road_center_x = road_start_x
        road_center_y = (road_start_y + road_end_y) / 2
        road_visual = p.createVisualShape(
            p.GEOM_BOX,
            halfExtents=[access_road_width / 2, road_length / 2, 0.06],
            rgbaColor=ROAD_COLOR
        )
    
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=road_visual,
        basePosition=[road_center_x, road_center_y, 0.08]
    )
    
    # Create main building
    create_box([building_x, building_y], size_x, size_y, height, color)
    radius = max(size_x, size_y) / 2
    register_object(building_x, building_y, radius)
    register_building(building_x, building_y, size_x, size_y, height)
    
    # Record for minimap
    get_minimap_data().add_special_building(building_x, building_y, size_x, size_y, building_type)
    
    # Add building-specific decorations
    if building_type == 'hospital':
        # Red cross on top
        cross_color = [0.8, 0.1, 0.1, 1]
        # Vertical part of cross
        p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[0.3, 1.5, 0.2],
                rgbaColor=cross_color
            ),
            basePosition=[building_x, building_y, height + 0.2]
        )
        # Horizontal part of cross
        p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[1.5, 0.3, 0.2],
                rgbaColor=cross_color
            ),
            basePosition=[building_x, building_y, height + 0.2]
        )
    else:  # police
        # Blue light on top
        light_color = [0.2, 0.4, 0.9, 1]
        p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=p.createVisualShape(
                p.GEOM_CYLINDER,
                radius=0.5,
                length=1,
                rgbaColor=light_color
            ),
            basePosition=[building_x, building_y, height + 0.5]
        )