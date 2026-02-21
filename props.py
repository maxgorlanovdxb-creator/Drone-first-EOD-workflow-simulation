"""
Props generation - trees, benches, light poles, fire hydrants
"""

import random
import pybullet as p
from config import (
    WORLD_SIZE, BLOCK_SIZE, ROAD_WIDTH, PARK_COLOR, URBAN_GROUND_COLOR,
    POLE_COLOR, LIGHT_COLOR, HYDRANT_COLOR, BENCH_COLOR
)
from shapes import create_cylinder, create_sphere, create_box
from utils import is_on_road, check_overlap, register_object, is_block_reserved, is_block_in_downtown


def create_tree(x, y, is_park=False):
    """Create a tree at the given position"""
    if is_park:
        trunk_height = random.uniform(3, 6)
        canopy_radius = random.uniform(1.5, 3)
    else:
        trunk_height = random.uniform(2, 4)
        canopy_radius = random.uniform(1.2, 2)
    
    trunk_color = [0.35 if not is_park else 0.3, 0.2 if not is_park else 0.18, 0.1 if not is_park else 0.08, 1]
    leaf_color = [
        random.uniform(0.08, 0.2),
        random.uniform(0.45, 0.65),
        random.uniform(0.08, 0.2),
        1
    ]
    
    create_cylinder([x, y], 0.15 if not is_park else 0.2, trunk_height, trunk_color)
    create_sphere([x, y, trunk_height + canopy_radius * (0.6 if not is_park else 0.5)], canopy_radius, leaf_color)
    register_object(x, y, canopy_radius)


def create_urban_ground(blocks):
    """Create concrete/pavement ground for merged urban areas, including road gaps"""
    if not blocks:
        return
    
    block_set = set(blocks)
    road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
    
    # Fill each block's interior (all the way to road edge)
    for (bx, by) in blocks:
        left = road_positions[bx] + ROAD_WIDTH/2
        right = road_positions[bx + 1] - ROAD_WIDTH/2
        bottom = road_positions[by] + ROAD_WIDTH/2
        top = road_positions[by + 1] - ROAD_WIDTH/2
        
        cell_width = right - left
        cell_height = top - bottom
        
        if cell_width > 0 and cell_height > 0:
            center_x = (left + right) / 2
            center_y = (bottom + top) / 2
            
            ground_visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[cell_width/2, cell_height/2, 0.08],
                rgbaColor=URBAN_GROUND_COLOR
            )
            p.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=ground_visual,
                basePosition=[center_x, center_y, 0.04]
            )
    
    # Fill horizontal road gaps (between vertically adjacent blocks)
    for (bx, by) in blocks:
        if (bx, by + 1) in block_set:
            left = road_positions[bx] + ROAD_WIDTH/2
            right = road_positions[bx + 1] - ROAD_WIDTH/2
            gap_y = road_positions[by + 1]
            gap_width = right - left
            
            if gap_width > 0:
                gap_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[gap_width/2, ROAD_WIDTH/2, 0.08],
                    rgbaColor=URBAN_GROUND_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=gap_visual,
                    basePosition=[(left + right)/2, gap_y, 0.04]
                )
    
    # Fill vertical road gaps (between horizontally adjacent blocks)
    for (bx, by) in blocks:
        if (bx + 1, by) in block_set:
            bottom = road_positions[by] + ROAD_WIDTH/2
            top = road_positions[by + 1] - ROAD_WIDTH/2
            gap_x = road_positions[bx + 1]
            gap_height = top - bottom
            
            if gap_height > 0:
                gap_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[ROAD_WIDTH/2, gap_height/2, 0.08],
                    rgbaColor=URBAN_GROUND_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=gap_visual,
                    basePosition=[gap_x, (bottom + top)/2, 0.04]
                )
    
    # Fill intersection gaps (where 4 blocks meet)
    for (bx, by) in blocks:
        if (bx + 1, by) in block_set and (bx, by + 1) in block_set and (bx + 1, by + 1) in block_set:
            int_x = road_positions[bx + 1]
            int_y = road_positions[by + 1]
            
            int_visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[ROAD_WIDTH/2, ROAD_WIDTH/2, 0.08],
                rgbaColor=URBAN_GROUND_COLOR
            )
            p.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=int_visual,
                basePosition=[int_x, int_y, 0.04]
            )


def create_residential_trees(center_x, center_y):
    """Add trees to residential area"""
    # Check if this block is reserved or in downtown
    bx = int(center_x // BLOCK_SIZE)
    by = int(center_y // BLOCK_SIZE)
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    bx = max(0, min(bx, num_blocks - 1))
    by = max(0, min(by, num_blocks - 1))
    if is_block_reserved(bx, by) or is_block_in_downtown(bx, by):
        return
    
    num_trees = random.randint(1, 3)
    
    for _ in range(num_trees):
        for attempt in range(10):
            offset_x = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            offset_y = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            tree_x = center_x + offset_x
            tree_y = center_y + offset_y
            
            if is_on_road(tree_x, tree_y) or check_overlap(tree_x, tree_y, 1.5):
                continue
            
            create_tree(tree_x, tree_y, is_park=False)
            break


def create_park(center_x, center_y):
    """Create a park with trees and benches"""
    sidewalk_width = 1.2
    park_half_size = (BLOCK_SIZE - ROAD_WIDTH) / 2 - sidewalk_width
    
    park_visual = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[park_half_size, park_half_size, 0.08],
        rgbaColor=PARK_COLOR
    )
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=park_visual,
        basePosition=[center_x, center_y, 0.04]
    )
    
    num_trees = random.randint(6, 12)
    for _ in range(num_trees):
        for attempt in range(15):
            offset_x = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            offset_y = random.uniform(-BLOCK_SIZE/3, BLOCK_SIZE/3)
            tree_x = center_x + offset_x
            tree_y = center_y + offset_y
            
            if is_on_road(tree_x, tree_y) or check_overlap(tree_x, tree_y, 2):
                continue
            
            create_tree(tree_x, tree_y, is_park=True)
            break
    
    for _ in range(random.randint(2, 4)):
        for attempt in range(10):
            offset_x = random.uniform(-BLOCK_SIZE/4, BLOCK_SIZE/4)
            offset_y = random.uniform(-BLOCK_SIZE/4, BLOCK_SIZE/4)
            bench_x = center_x + offset_x
            bench_y = center_y + offset_y
            
            if check_overlap(bench_x, bench_y, 1):
                continue
            
            create_box([bench_x, bench_y], 1.5, 0.5, 0.5, BENCH_COLOR)
            register_object(bench_x, bench_y, 1)
            break


def create_large_park(blocks):
    """Create a large park spanning multiple blocks, filling road gaps"""
    if not blocks:
        return
    
    block_set = set(blocks)
    road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
    
    # Get bounding box for placing trees
    min_bx = min(b[0] for b in blocks)
    max_bx = max(b[0] for b in blocks)
    min_by = min(b[1] for b in blocks)
    max_by = max(b[1] for b in blocks)
    
    center_x = (min_bx + max_bx + 1) * BLOCK_SIZE / 2
    center_y = (min_by + max_by + 1) * BLOCK_SIZE / 2
    width = (max_bx - min_bx + 1) * BLOCK_SIZE
    height = (max_by - min_by + 1) * BLOCK_SIZE
    
    # Fill each block's interior with park color (all the way to road edge)
    for (bx, by) in blocks:
        left = road_positions[bx] + ROAD_WIDTH/2
        right = road_positions[bx + 1] - ROAD_WIDTH/2
        bottom = road_positions[by] + ROAD_WIDTH/2
        top = road_positions[by + 1] - ROAD_WIDTH/2
        
        cell_width = right - left
        cell_height = top - bottom
        
        if cell_width > 0 and cell_height > 0:
            cell_center_x = (left + right) / 2
            cell_center_y = (bottom + top) / 2
            
            park_visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[cell_width/2, cell_height/2, 0.08],
                rgbaColor=PARK_COLOR
            )
            p.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=park_visual,
                basePosition=[cell_center_x, cell_center_y, 0.04]
            )
    
    # Fill horizontal road gaps (between vertically adjacent blocks)
    for (bx, by) in blocks:
        if (bx, by + 1) in block_set:
            left = road_positions[bx] + ROAD_WIDTH/2
            right = road_positions[bx + 1] - ROAD_WIDTH/2
            gap_y = road_positions[by + 1]
            gap_width = right - left
            
            if gap_width > 0:
                gap_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[gap_width/2, ROAD_WIDTH/2, 0.08],
                    rgbaColor=PARK_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=gap_visual,
                    basePosition=[(left + right)/2, gap_y, 0.04]
                )
    
    # Fill vertical road gaps (between horizontally adjacent blocks)
    for (bx, by) in blocks:
        if (bx + 1, by) in block_set:
            bottom = road_positions[by] + ROAD_WIDTH/2
            top = road_positions[by + 1] - ROAD_WIDTH/2
            gap_x = road_positions[bx + 1]
            gap_height = top - bottom
            
            if gap_height > 0:
                gap_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[ROAD_WIDTH/2, gap_height/2, 0.08],
                    rgbaColor=PARK_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=gap_visual,
                    basePosition=[gap_x, (bottom + top)/2, 0.04]
                )
    
    # Fill intersection gaps (where 4 blocks meet)
    for (bx, by) in blocks:
        if (bx + 1, by) in block_set and (bx, by + 1) in block_set and (bx + 1, by + 1) in block_set:
            int_x = road_positions[bx + 1]
            int_y = road_positions[by + 1]
            
            int_visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[ROAD_WIDTH/2, ROAD_WIDTH/2, 0.08],
                rgbaColor=PARK_COLOR
            )
            p.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=int_visual,
                basePosition=[int_x, int_y, 0.04]
            )
    
    # Add trees
    num_trees = random.randint(15, 25)
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    for _ in range(num_trees):
        for attempt in range(20):
            tree_x = center_x + random.uniform(-width/2.5, width/2.5)
            tree_y = center_y + random.uniform(-height/2.5, height/2.5)
            
            # Check block isn't downtown
            tbx = max(0, min(int(tree_x // BLOCK_SIZE), num_blocks - 1))
            tby = max(0, min(int(tree_y // BLOCK_SIZE), num_blocks - 1))
            if is_block_in_downtown(tbx, tby):
                continue
            
            if is_on_road(tree_x, tree_y) or check_overlap(tree_x, tree_y, 2.5):
                continue
            
            create_tree(tree_x, tree_y, is_park=True)
            break
    
    # Add benches
    num_benches = random.randint(4, 8)
    for _ in range(num_benches):
        for attempt in range(15):
            bench_x = center_x + random.uniform(-width/3, width/3)
            bench_y = center_y + random.uniform(-height/3, height/3)
            
            if is_on_road(bench_x, bench_y) or check_overlap(bench_x, bench_y, 1.5):
                continue
            
            create_box([bench_x, bench_y], 1.5, 0.5, 0.5, BENCH_COLOR)
            register_object(bench_x, bench_y, 1)
            break


def create_perimeter_sidewalks(blocks):
    """Sidewalks removed - function kept for compatibility"""
    pass


def create_light_poles():
    """Create light poles along the roads"""
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    for road_pos in range(BLOCK_SIZE, WORLD_SIZE, BLOCK_SIZE):
        for offset in range(4, WORLD_SIZE, 12):
            if random.random() > 0.2:
                pole_x = road_pos + ROAD_WIDTH/2 + 1.2
                pole_y = offset
                # Get block coordinates
                bx = min(int(pole_x // BLOCK_SIZE), num_blocks - 1)
                by = min(int(pole_y // BLOCK_SIZE), num_blocks - 1)
                # Check not on road, overlapping, or in reserved block
                if not is_on_road(pole_x, pole_y) and not check_overlap(pole_x, pole_y, 0.5) and not is_block_reserved(bx, by):
                    create_cylinder([pole_x, pole_y], 0.08, 5, POLE_COLOR)
                    create_sphere([pole_x, pole_y, 5.3], 0.25, LIGHT_COLOR)
                    register_object(pole_x, pole_y, 0.5)
            
            if random.random() > 0.2:
                pole_x = offset
                pole_y = road_pos + ROAD_WIDTH/2 + 1.2
                # Get block coordinates
                bx = min(int(pole_x // BLOCK_SIZE), num_blocks - 1)
                by = min(int(pole_y // BLOCK_SIZE), num_blocks - 1)
                # Check not on road, overlapping, or in reserved block
                if not is_on_road(pole_x, pole_y) and not check_overlap(pole_x, pole_y, 0.5) and not is_block_reserved(bx, by):
                    create_cylinder([pole_x, pole_y], 0.08, 5, POLE_COLOR)
                    create_sphere([pole_x, pole_y, 5.3], 0.25, LIGHT_COLOR)
                    register_object(pole_x, pole_y, 0.5)


def create_fire_hydrants():
    """Create fire hydrants near roads"""
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    for _ in range(30):
        road_pos = random.choice(range(BLOCK_SIZE, WORLD_SIZE, BLOCK_SIZE))
        offset = random.uniform(8, WORLD_SIZE - 8)
        
        if random.random() > 0.5:
            hyd_x = road_pos + ROAD_WIDTH/2 + 1.0
            hyd_y = offset
        else:
            hyd_x = offset
            hyd_y = road_pos + ROAD_WIDTH/2 + 1.0
        
        # Get block coordinates
        bx = min(int(hyd_x // BLOCK_SIZE), num_blocks - 1)
        by = min(int(hyd_y // BLOCK_SIZE), num_blocks - 1)
        
        if is_on_road(hyd_x, hyd_y) or check_overlap(hyd_x, hyd_y, 0.5) or is_block_reserved(bx, by):
            continue
            
        create_cylinder([hyd_x, hyd_y], 0.18, 0.7, HYDRANT_COLOR)
        cap_visual = p.createVisualShape(
            p.GEOM_CYLINDER,
            radius=0.22,
            length=0.15,
            rgbaColor=[0.6, 0.08, 0.08, 1]
        )
        p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=cap_visual,
            basePosition=[hyd_x, hyd_y, 0.75]
        )
        register_object(hyd_x, hyd_y, 0.5)