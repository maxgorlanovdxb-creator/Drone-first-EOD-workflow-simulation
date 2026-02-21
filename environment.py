"""
Environment setup - ground, roads
"""

import random
import pybullet as p
from config import (
    WORLD_SIZE, BLOCK_SIZE, ROAD_WIDTH,
    GROUND_COLOR, ROAD_COLOR, LINE_COLOR
)
from utils import are_blocks_in_same_merged_zone


def create_ground():
    """Create the ground plane"""
    # Make ground larger than city to ensure full coverage
    # Roads extend from 0 to WORLD_SIZE but have width, so add margin
    margin = ROAD_WIDTH + 5
    ground_half = WORLD_SIZE/2 + margin
    ground_collision = p.createCollisionShape(
        p.GEOM_BOX,
        halfExtents=[ground_half, ground_half, 0.1]
    )
    ground_visual = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[ground_half, ground_half, 0.1],
        rgbaColor=GROUND_COLOR
    )
    p.createMultiBody(
        baseMass=0,
        baseCollisionShapeIndex=ground_collision,
        baseVisualShapeIndex=ground_visual,
        basePosition=[WORLD_SIZE/2, WORLD_SIZE/2, -0.1]
    )


def create_roads():
    """Create all roads, intersections, and sidewalks, respecting merged zones"""
    road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
    num_blocks = WORLD_SIZE // BLOCK_SIZE
    
    def should_draw_intersection(xi, yi):
        """Check if intersection should be drawn (not inside merged zone)"""
        # An intersection at index (xi, yi) is blocked if all 4 surrounding blocks
        # are in the same merged zone
        blocks = []
        for dx, dy in [(-1, -1), (-1, 0), (0, -1), (0, 0)]:
            bx, by = xi + dx, yi + dy
            if 0 <= bx < num_blocks and 0 <= by < num_blocks:
                blocks.append((bx, by))
        
        if len(blocks) < 2:
            return True
        
        # Check if all valid blocks are in same merged zone
        first = blocks[0]
        for other in blocks[1:]:
            if not are_blocks_in_same_merged_zone(first[0], first[1], other[0], other[1]):
                return True  # Different zones or not merged, draw intersection
        
        return False  # All in same merged zone, skip
    
    def should_draw_road_segment(road_idx, seg_idx, is_horizontal):
        """
        Check if a road segment should be drawn.
        Road segment separates two adjacent blocks.
        """
        if is_horizontal:
            # Horizontal road at y = road_positions[road_idx]
            # Segment seg_idx is between intersections at x indices seg_idx and seg_idx+1
            # This segment separates blocks (seg_idx, road_idx-1) and (seg_idx, road_idx)
            block_below = (seg_idx, road_idx - 1)
            block_above = (seg_idx, road_idx)
        else:
            # Vertical road at x = road_positions[road_idx]
            # Segment seg_idx separates blocks (road_idx-1, seg_idx) and (road_idx, seg_idx)
            block_left = (road_idx - 1, seg_idx)
            block_right = (road_idx, seg_idx)
            block_below = block_left
            block_above = block_right
        
        # Check bounds
        if block_below[0] < 0 or block_below[1] < 0:
            return True
        if block_above[0] >= num_blocks or block_above[1] >= num_blocks:
            return True
        
        # Draw road unless both blocks are in same merged zone
        return not are_blocks_in_same_merged_zone(
            block_below[0], block_below[1],
            block_above[0], block_above[1]
        )
    
    # Create intersections (only where not blocked by merged zones)
    for xi, x in enumerate(road_positions):
        for yi, y in enumerate(road_positions):
            if not should_draw_intersection(xi, yi):
                continue
            
            # Intersection square
            int_visual = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[ROAD_WIDTH/2, ROAD_WIDTH/2, 0.05],
                rgbaColor=ROAD_COLOR
            )
            p.createMultiBody(
                baseMass=0,
                baseVisualShapeIndex=int_visual,
                basePosition=[x, y, 0.02]
            )
    
    # Create road segments between intersections
    for i in range(len(road_positions)):
        for j in range(len(road_positions) - 1):
            # Calculate segment center (between two intersections)
            seg_start = road_positions[j] + ROAD_WIDTH/2
            seg_end = road_positions[j + 1] - ROAD_WIDTH/2
            seg_center = (seg_start + seg_end) / 2
            seg_half_len = (seg_end - seg_start) / 2
            
            if seg_half_len <= 0:
                continue
            
            pos = road_positions[i]
            
            # Horizontal road segment (along X axis, at Y = pos)
            if should_draw_road_segment(i, j, is_horizontal=True):
                road_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[seg_half_len, ROAD_WIDTH/2, 0.05],
                    rgbaColor=ROAD_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=road_visual,
                    basePosition=[seg_center, pos, 0.02]
                )
                
                # Center line for horizontal segment
                line_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[seg_half_len, 0.08, 0.06],
                    rgbaColor=LINE_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=line_visual,
                    basePosition=[seg_center, pos, 0.03]
                )
            
            # Vertical road segment (along Y axis, at X = pos)
            if should_draw_road_segment(i, j, is_horizontal=False):
                road_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[ROAD_WIDTH/2, seg_half_len, 0.05],
                    rgbaColor=ROAD_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=road_visual,
                    basePosition=[pos, seg_center, 0.02]
                )
                
                # Center line for vertical segment
                line_visual = p.createVisualShape(
                    p.GEOM_BOX,
                    halfExtents=[0.08, seg_half_len, 0.06],
                    rgbaColor=LINE_COLOR
                )
                p.createMultiBody(
                    baseMass=0,
                    baseVisualShapeIndex=line_visual,
                    basePosition=[pos, seg_center, 0.03]
                )
    
    # Add full outer edge roads (always drawn, no gaps)
    # These cover the 4 boundary roads completely
    outer_road_length = WORLD_SIZE + ROAD_WIDTH  # Full length including corners
    
    # Bottom edge road (y = 0)
    outer_road_visual_h = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[outer_road_length/2, ROAD_WIDTH/2, 0.05],
        rgbaColor=ROAD_COLOR
    )
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_road_visual_h,
        basePosition=[WORLD_SIZE/2, 0, 0.01]
    )
    
    # Top edge road (y = WORLD_SIZE)
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_road_visual_h,
        basePosition=[WORLD_SIZE/2, WORLD_SIZE, 0.01]
    )
    
    # Left edge road (x = 0)
    outer_road_visual_v = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[ROAD_WIDTH/2, outer_road_length/2, 0.05],
        rgbaColor=ROAD_COLOR
    )
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_road_visual_v,
        basePosition=[0, WORLD_SIZE/2, 0.01]
    )
    
    # Right edge road (x = WORLD_SIZE)
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_road_visual_v,
        basePosition=[WORLD_SIZE, WORLD_SIZE/2, 0.01]
    )
    
    # Center lines for outer roads
    outer_line_visual_h = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[outer_road_length/2, 0.08, 0.06],
        rgbaColor=LINE_COLOR
    )
    # Bottom line
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_line_visual_h,
        basePosition=[WORLD_SIZE/2, 0, 0.02]
    )
    # Top line
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_line_visual_h,
        basePosition=[WORLD_SIZE/2, WORLD_SIZE, 0.02]
    )
    
    outer_line_visual_v = p.createVisualShape(
        p.GEOM_BOX,
        halfExtents=[0.08, outer_road_length/2, 0.06],
        rgbaColor=LINE_COLOR
    )
    # Left line
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_line_visual_v,
        basePosition=[0, WORLD_SIZE/2, 0.02]
    )
    # Right line
    p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=outer_line_visual_v,
        basePosition=[WORLD_SIZE, WORLD_SIZE/2, 0.02]
    )
    
    # Create crosswalks on road segments (skip where roads are blocked)
    crosswalk_color = [0.9, 0.9, 0.9, 1]
    stripe_width = 0.4
    stripe_length = min(ROAD_WIDTH - 1.0, 4.0)
    stripe_spacing = 0.8
    num_stripes = 5
    
    used_segments = set()
    
    for xi in range(1, len(road_positions) - 1):
        for yi in range(1, len(road_positions) - 1):
            # Crosswalk crossing a horizontal road
            if xi < len(road_positions) - 2 and random.random() > 0.8:
                if not should_draw_road_segment(yi, xi, is_horizontal=True):
                    continue
                    
                segment_key = ('H', xi, yi)
                if segment_key not in used_segments:
                    used_segments.add(segment_key)
                    
                    cw_x = (road_positions[xi] + road_positions[xi + 1]) / 2
                    cw_y = road_positions[yi]
                    
                    for i in range(num_stripes):
                        stripe_y = cw_y - (num_stripes - 1) * stripe_spacing / 2 + i * stripe_spacing
                        
                        stripe_visual = p.createVisualShape(
                            p.GEOM_BOX,
                            halfExtents=[stripe_length/2, stripe_width/2, 0.07],
                            rgbaColor=crosswalk_color
                        )
                        p.createMultiBody(
                            baseMass=0,
                            baseVisualShapeIndex=stripe_visual,
                            basePosition=[cw_x, stripe_y, 0.04]
                        )
            
            # Crosswalk crossing a vertical road
            if yi < len(road_positions) - 2 and random.random() > 0.8:
                if not should_draw_road_segment(xi, yi, is_horizontal=False):
                    continue
                    
                segment_key = ('V', xi, yi)
                if segment_key not in used_segments:
                    used_segments.add(segment_key)
                    
                    cw_x = road_positions[xi]
                    cw_y = (road_positions[yi] + road_positions[yi + 1]) / 2
                    
                    for i in range(num_stripes):
                        stripe_x = cw_x - (num_stripes - 1) * stripe_spacing / 2 + i * stripe_spacing
                        
                        stripe_visual = p.createVisualShape(
                            p.GEOM_BOX,
                            halfExtents=[stripe_width/2, stripe_length/2, 0.07],
                            rgbaColor=crosswalk_color
                        )
                        p.createMultiBody(
                            baseMass=0,
                            baseVisualShapeIndex=stripe_visual,
                            basePosition=[stripe_x, cw_y, 0.04]
                        )


def setup_environment():
    """Set up the complete environment"""
    create_ground()
    create_roads()