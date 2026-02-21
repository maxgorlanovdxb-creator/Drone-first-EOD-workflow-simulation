"""
Utility functions for city generation
"""

import math
from config import ROAD_WIDTH, BLOCK_SIZE, WORLD_SIZE


# Track placed objects to avoid overlap
placed_objects = []

# Track building bounds for collision detection
building_colliders = []

# Track reserved blocks (for special buildings like hospital/police)
reserved_blocks = set()

# Store merged zones - list of (zone_type, set of (bx, by) blocks)
merged_zones = []


def reserve_block(bx, by):
    """Reserve a block for special building (no other buildings allowed)"""
    reserved_blocks.add((bx, by))


def is_block_reserved(bx, by):
    """Check if a block is reserved for special buildings"""
    return (bx, by) in reserved_blocks


def clear_reserved_blocks():
    """Clear reserved blocks"""
    reserved_blocks.clear()


def clear_merged_zones():
    """Clear merged zones"""
    merged_zones.clear()


def add_merged_zone(min_bx, min_by, max_bx, max_by, zone_type, blocks=None):
    """Register a merged zone. If blocks provided, use actual block set."""
    if blocks:
        merged_zones.append((zone_type, set(blocks)))
    else:
        # Legacy: create block set from bounding box
        block_set = set()
        for bx in range(min_bx, max_bx + 1):
            for by in range(min_by, max_by + 1):
                block_set.add((bx, by))
        merged_zones.append((zone_type, block_set))


def get_merged_zones():
    """Get all merged zones as (zone_type, block_set) tuples"""
    return merged_zones


def is_block_in_downtown(bx, by):
    """Check if a block is in a downtown zone (merged or single)"""
    for zone_type, block_set in merged_zones:
        if zone_type == 'downtown' and (bx, by) in block_set:
            return True
    return False


def is_block_in_any_merged_zone(bx, by):
    """Check if a specific block is part of any merged zone"""
    for zone_type, block_set in merged_zones:
        if (bx, by) in block_set:
            return True
    return False


def are_blocks_in_same_merged_zone(bx1, by1, bx2, by2):
    """Check if two blocks are in the same merged zone"""
    for zone_type, block_set in merged_zones:
        if (bx1, by1) in block_set and (bx2, by2) in block_set:
            return True
    return False


def get_merged_zones():
    """Get all merged zones"""
    return merged_zones


def is_road_blocked(road_pos, is_horizontal, seg_start_block, seg_end_block):
    """
    Check if a road segment should be skipped because it's inside a merged zone.
    A road is blocked if both blocks on either side are in the same merged zone.
    """
    road_block = road_pos // BLOCK_SIZE
    
    # For a road at position road_pos:
    # - Horizontal road (along X) at Y=road_pos separates blocks at by=road_block-1 and by=road_block
    # - Vertical road (along Y) at X=road_pos separates blocks at bx=road_block-1 and bx=road_block
    
    if is_horizontal:
        # Check each segment along this horizontal road
        for seg_bx in range(seg_start_block, seg_end_block + 1):
            block_below = (seg_bx, road_block - 1)
            block_above = (seg_bx, road_block)
            if are_blocks_in_same_merged_zone(block_below[0], block_below[1], 
                                               block_above[0], block_above[1]):
                return True, None
    else:
        # Vertical road
        for seg_by in range(seg_start_block, seg_end_block + 1):
            block_left = (road_block - 1, seg_by)
            block_right = (road_block, seg_by)
            if are_blocks_in_same_merged_zone(block_left[0], block_left[1],
                                               block_right[0], block_right[1]):
                return True, None
    
    return False, None


def is_in_sidewalk(x, y, radius=0):
    """Check if a position overlaps with sidewalk area.
    Returns False for positions inside merged zones (no sidewalks there)."""
    # First check if inside a merged zone - no sidewalks there
    if is_inside_merged_zone(x, y):
        return False
    
    for road_pos in range(0, WORLD_SIZE + 1, BLOCK_SIZE):
        dist_to_road_y = abs(y - road_pos)
        if dist_to_road_y > ROAD_WIDTH/2 and dist_to_road_y < ROAD_WIDTH/2 + SIDEWALK_WIDTH + radius:
            return True
        
        dist_to_road_x = abs(x - road_pos)
        if dist_to_road_x > ROAD_WIDTH/2 and dist_to_road_x < ROAD_WIDTH/2 + SIDEWALK_WIDTH + radius:
            return True
    
    return False


def register_building(x, y, size_x, size_y, height):
    """Register a building for collision detection"""
    building_colliders.append((x, y, size_x / 2, size_y / 2, height))


def check_building_collision(x, y, z, radius=1.2):
    """Check if a position collides with any building"""
    for (bx, by, half_sx, half_sy, height) in building_colliders:
        # Check if within horizontal bounds of building
        if (abs(x - bx) < half_sx + radius and 
            abs(y - by) < half_sy + radius):
            # Collides if we're below the building top + radius
            if z < height + radius:
                return True
    return False


def get_valid_position(old_pos, new_pos, radius=1.2):
    """Get a valid position, with sub-step collision checking"""
    # Calculate movement delta
    dx = new_pos[0] - old_pos[0]
    dy = new_pos[1] - old_pos[1]
    dz = new_pos[2] - old_pos[2]
    
    # If no movement, just return new pos
    if abs(dx) < 0.001 and abs(dy) < 0.001 and abs(dz) < 0.001:
        return new_pos
    
    # Check final position first (fast path)
    if not check_building_collision(new_pos[0], new_pos[1], new_pos[2], radius):
        return new_pos
    
    # Sub-step check to find where collision occurs
    steps = 5
    last_valid = list(old_pos)
    
    for i in range(1, steps + 1):
        t = i / steps
        test_x = old_pos[0] + dx * t
        test_y = old_pos[1] + dy * t
        test_z = old_pos[2] + dz * t
        
        if check_building_collision(test_x, test_y, test_z, radius):
            break
        last_valid = [test_x, test_y, test_z]
    
    # Try wall sliding from last valid position
    # Try X movement only
    if not check_building_collision(new_pos[0], last_valid[1], last_valid[2], radius):
        return [new_pos[0], last_valid[1], last_valid[2]]
    
    # Try Y movement only
    if not check_building_collision(last_valid[0], new_pos[1], last_valid[2], radius):
        return [last_valid[0], new_pos[1], last_valid[2]]
    
    # Try Z movement only
    if not check_building_collision(last_valid[0], last_valid[1], new_pos[2], radius):
        return [last_valid[0], last_valid[1], new_pos[2]]
    
    # Can't move at all
    return last_valid


def is_on_road(x, y):
    """Check if a position is on a road"""
    for road_pos in range(0, WORLD_SIZE + 1, BLOCK_SIZE):
        if abs(x - road_pos) < ROAD_WIDTH/2 + 1 or abs(y - road_pos) < ROAD_WIDTH/2 + 1:
            return True
    return False


def is_inside_merged_zone(x, y):
    """Check if position is inside a merged zone (where roads are removed)"""
    # Find which block this position is in
    bx = int(x // BLOCK_SIZE)
    by = int(y // BLOCK_SIZE)
    
    # Check if this block is part of any merged zone
    return is_block_in_any_merged_zone(bx, by)


def check_overlap(x, y, radius):
    """Check if a position overlaps with existing objects"""
    for (ox, oy, oradius) in placed_objects:
        dist = math.sqrt((x - ox)**2 + (y - oy)**2)
        if dist < radius + oradius + 0.5:
            return True
    return False


def register_object(x, y, radius):
    """Register an object's position to prevent future overlaps"""
    placed_objects.append((x, y, radius))


def clear_objects():
    """Clear all registered objects"""
    placed_objects.clear()


def get_block_center(block_x, block_y):
    """Get the center coordinates of a city block"""
    return (block_x * BLOCK_SIZE + BLOCK_SIZE/2, block_y * BLOCK_SIZE + BLOCK_SIZE/2)


def get_zone_type(block_x, block_y, num_blocks):
    """Determine the zone type for a given block"""
    center_dist = math.sqrt((block_x - num_blocks/2)**2 + (block_y - num_blocks/2)**2)
    
    if center_dist < num_blocks/4:
        return "downtown"
    elif (block_x + block_y) % 5 == 0:
        return "park"
    else:
        return "residential"