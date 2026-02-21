"""
City generation - coordinates building and props placement across blocks
Automatically merges adjacent zones of the same type
"""

import random
from config import WORLD_SIZE, BLOCK_SIZE, ROAD_WIDTH
from utils import get_block_center, add_merged_zone, clear_merged_zones, reserve_block
from buildings import create_downtown_buildings, create_residential_buildings, create_special_building
from props import (
    create_residential_trees, create_park, create_large_park, create_urban_ground,
    create_perimeter_sidewalks, create_light_poles, create_fire_hydrants
)
from minimap import get_minimap_data


def generate_base_zone_map():
    """Generate initial zone assignments for each block"""
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    # Initialize with None
    zone_map = [[None for _ in range(num_blocks)] for _ in range(num_blocks)]
    
    # Assign zones based on position and randomness
    for bx in range(num_blocks):
        for by in range(num_blocks):
            center_dist = ((bx - num_blocks/2)**2 + (by - num_blocks/2)**2)**0.5
            
            # Downtown in center
            if center_dist < num_blocks/4:
                zone_map[bx][by] = 'downtown'
            # Parks scattered around (higher chance, will merge)
            elif random.random() < 0.25:
                zone_map[bx][by] = 'park'
            # Some additional downtown clusters outside center
            elif random.random() < 0.15:
                zone_map[bx][by] = 'downtown'
            else:
                zone_map[bx][by] = 'residential'
    
    # Add some park clusters - seed a few parks and grow them
    num_park_seeds = random.randint(3, 6)
    for _ in range(num_park_seeds):
        seed_x = random.randint(1, num_blocks - 2)
        seed_y = random.randint(1, num_blocks - 2)
        # Grow park in a blob around seed
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                nx, ny = seed_x + dx, seed_y + dy
                if 0 <= nx < num_blocks and 0 <= ny < num_blocks:
                    # Higher chance closer to seed
                    dist = abs(dx) + abs(dy)
                    if random.random() < 0.8 - dist * 0.15:
                        zone_map[nx][ny] = 'park'
    
    # Add some downtown clusters outside center
    num_downtown_seeds = random.randint(2, 4)
    for _ in range(num_downtown_seeds):
        seed_x = random.randint(1, num_blocks - 2)
        seed_y = random.randint(1, num_blocks - 2)
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                nx, ny = seed_x + dx, seed_y + dy
                if 0 <= nx < num_blocks and 0 <= ny < num_blocks:
                    if random.random() < 0.7:
                        zone_map[nx][ny] = 'downtown'
    
    return zone_map, num_blocks


def flood_fill_regions(zone_map, num_blocks):
    """Find connected regions of same zone type using flood fill"""
    visited = [[False for _ in range(num_blocks)] for _ in range(num_blocks)]
    regions = []  # List of (zone_type, list of (bx, by))
    
    def flood_fill(start_x, start_y, zone_type):
        """Flood fill to find all connected blocks of same type"""
        stack = [(start_x, start_y)]
        blocks = []
        
        while stack:
            x, y = stack.pop()
            if x < 0 or x >= num_blocks or y < 0 or y >= num_blocks:
                continue
            if visited[x][y]:
                continue
            if zone_map[x][y] != zone_type:
                continue
            
            visited[x][y] = True
            blocks.append((x, y))
            
            # Add 4-connected neighbors
            stack.append((x + 1, y))
            stack.append((x - 1, y))
            stack.append((x, y + 1))
            stack.append((x, y - 1))
        
        return blocks
    
    # Find all regions
    for bx in range(num_blocks):
        for by in range(num_blocks):
            if not visited[bx][by]:
                zone_type = zone_map[bx][by]
                blocks = flood_fill(bx, by, zone_type)
                if blocks:
                    regions.append((zone_type, blocks))
    
    return regions


def register_merged_regions(regions):
    """Register regions as zones. All downtown zones are registered (for tree blocking)."""
    clear_merged_zones()
    
    for zone_type, blocks in regions:
        if len(blocks) >= 2:
            # Get bounding box
            min_bx = min(b[0] for b in blocks)
            max_bx = max(b[0] for b in blocks)
            min_by = min(b[1] for b in blocks)
            max_by = max(b[1] for b in blocks)
            
            # Register with actual blocks for proper irregular shape handling
            add_merged_zone(min_bx, min_by, max_bx, max_by, zone_type, blocks=blocks)
        elif zone_type == 'downtown' and len(blocks) == 1:
            # Register single-block downtown zones too (to prevent trees)
            bx, by = blocks[0]
            add_merged_zone(bx, by, bx, by, zone_type, blocks=blocks)


# Store zone data between init and generate phases
_zone_data = {
    'regions': None,
    'police_station_pos': None,
    'hospital_pos': None
}


def init_zones():
    """Initialize zones and register merged areas BEFORE roads are created."""
    zone_map, num_blocks = generate_base_zone_map()
    regions = flood_fill_regions(zone_map, num_blocks)
    
    # Register merged regions so roads know where to skip
    register_merged_regions(regions)
    
    # Store for later use
    _zone_data['regions'] = regions
    
    # Print stats
    merged_count = sum(1 for _, blocks in regions if len(blocks) >= 2)
    large_count = sum(1 for _, blocks in regions if len(blocks) >= 4)
    print(f"Generated {len(regions)} zones ({merged_count} merged, {large_count} large 4+ blocks)")


def generate_city():
    """Generate city content AFTER roads are created."""
    regions = _zone_data.get('regions')
    
    if regions is None:
        print("Warning: init_zones() was not called!")
        zone_map, num_blocks = generate_base_zone_map()
        regions = flood_fill_regions(zone_map, num_blocks)
    
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    # PHASE 1: Find and reserve blocks for special buildings
    # Special buildings can ONLY spawn in DOWNTOWN zones
    # Prefer blocks on the edge of merged zones (guaranteed to have a road)
    hospital_block = None
    police_block = None
    
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    # Collect only downtown blocks, mark if they're on an edge (have at least one road)
    edge_blocks = []  # Blocks with at least one road edge
    interior_blocks = []  # Blocks completely surrounded by same zone
    
    for zone_type, blocks in regions:
        if zone_type == 'downtown':
            block_set = set(blocks)
            for bx, by in blocks:
                # Check if any edge has a road (not in same merged zone)
                has_road_edge = False
                
                # Check all 4 neighbors
                if (bx - 1, by) not in block_set:  # Left neighbor not in zone
                    has_road_edge = True
                if (bx + 1, by) not in block_set:  # Right neighbor not in zone
                    has_road_edge = True
                if (bx, by - 1) not in block_set:  # Bottom neighbor not in zone
                    has_road_edge = True
                if (bx, by + 1) not in block_set:  # Top neighbor not in zone
                    has_road_edge = True
                
                # Edge of world always has roads
                if bx == 0 or bx == num_blocks - 1 or by == 0 or by == num_blocks - 1:
                    has_road_edge = True
                
                if has_road_edge:
                    edge_blocks.append((bx, by))
                else:
                    interior_blocks.append((bx, by))
    
    # Shuffle to randomize
    random.shuffle(edge_blocks)
    random.shuffle(interior_blocks)
    
    # Prefer edge blocks, fall back to interior
    candidate_blocks = edge_blocks + interior_blocks
    
    # Find block for hospital
    for bx, by in candidate_blocks:
        if hospital_block is None:
            hospital_block = (bx, by)
            reserve_block(bx, by)
            break
    
    # Find block for police (different from hospital)
    for bx, by in candidate_blocks:
        if (bx, by) != hospital_block and police_block is None:
            police_block = (bx, by)
            reserve_block(bx, by)
            break
    
    # PHASE 2: Create zone ground fills and parks
    for zone_type, blocks in regions:
        if len(blocks) == 0:
            continue
        
        if zone_type == 'park':
            # Record park blocks for minimap
            for bx, by in blocks:
                get_minimap_data().add_park_block(bx, by)
            
            if len(blocks) >= 2:
                create_large_park(blocks)
                create_perimeter_sidewalks(blocks)
            else:
                bx, by = blocks[0]
                cx, cy = get_block_center(bx, by)
                create_park(cx, cy)
        
        elif zone_type == 'downtown':
            # Record downtown blocks for minimap (only merged ones)
            if len(blocks) >= 2:
                for bx, by in blocks:
                    get_minimap_data().add_downtown_block(bx, by)
                create_urban_ground(blocks)
                create_perimeter_sidewalks(blocks)
    
    # PHASE 3: Create special buildings (before regular buildings)
    if hospital_block:
        create_special_building(hospital_block[0], hospital_block[1], 'hospital')
        print(f"Hospital placed at block {hospital_block}")
    else:
        print("Warning: No downtown blocks available for hospital!")
    
    if police_block:
        create_special_building(police_block[0], police_block[1], 'police')
        # Store police station position for workflow
        px, py = get_block_center(police_block[0], police_block[1])
        _zone_data['police_station_pos'] = (px, py)
        print(f"Police station placed at block {police_block} (pos: {px:.1f}, {py:.1f})")
    else:
        print("Warning: No downtown blocks available for police station!")
        # Fallback position
        _zone_data['police_station_pos'] = (WORLD_SIZE / 2, WORLD_SIZE / 2)
    
    # PHASE 4: Create regular buildings (skips reserved blocks)
    for zone_type, blocks in regions:
        if len(blocks) == 0:
            continue
        
        if zone_type == 'downtown':
            for bx, by in blocks:
                cx, cy = get_block_center(bx, by)
                create_downtown_buildings(cx, cy)
        
        elif zone_type == 'residential':
            for bx, by in blocks:
                cx, cy = get_block_center(bx, by)
                create_residential_buildings(cx, cy)
                create_residential_trees(cx, cy)
    
    # PHASE 5: Street furniture
    create_light_poles()
    create_fire_hydrants()


def get_police_station_position():
    """Get the police station position for spawning police cars"""
    pos = _zone_data.get('police_station_pos')
    if pos is None:
        # Fallback if not set
        return (WORLD_SIZE / 2, WORLD_SIZE / 2)
    return pos