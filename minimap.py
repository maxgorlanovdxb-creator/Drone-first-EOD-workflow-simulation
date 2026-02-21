"""
Minimap System - Shows overhead view of city with buildings, roads, and vehicles
Respects merged zones where roads have been removed
"""

import tkinter as tk
import math
from config import WORLD_SIZE, BLOCK_SIZE, ROAD_WIDTH

# Minimap settings
MINIMAP_SIZE = 200  # Pixels
MINIMAP_PADDING = 8  # Padding inside minimap for edges
MINIMAP_INNER = MINIMAP_SIZE - (MINIMAP_PADDING * 2)
MINIMAP_SCALE = MINIMAP_INNER / WORLD_SIZE
MINIMAP_MARGIN = 20  # Distance from screen edge


class MinimapData:
    """Stores data about what to draw on minimap"""
    
    def __init__(self):
        self.buildings = []  # (x, y, width, height, color)
        self.roads = []  # (x1, y1, x2, y2)
        self.parks = []  # (x, y, width, height)
        self.park_blocks = set()  # Set of (bx, by) for park blocks
        self.special_buildings = []  # (x, y, width, height, type)
        self.downtown_blocks = set()  # Set of (bx, by) for downtown blocks
        
    def add_building(self, x, y, width, height, color):
        """Add a building to minimap data"""
        self.buildings.append((x, y, width, height, color))
        
    def add_special_building(self, x, y, width, height, building_type):
        """Add hospital or police station"""
        self.special_buildings.append((x, y, width, height, building_type))
        
    def add_park_block(self, bx, by):
        """Add a park block"""
        self.park_blocks.add((bx, by))
        x = bx * BLOCK_SIZE + BLOCK_SIZE / 2
        y = by * BLOCK_SIZE + BLOCK_SIZE / 2
        self.parks.append((x, y, BLOCK_SIZE - ROAD_WIDTH, BLOCK_SIZE - ROAD_WIDTH))
        
    def add_downtown_block(self, bx, by):
        """Add a downtown block (for merged zone tracking)"""
        self.downtown_blocks.add((bx, by))
        
    def are_blocks_merged(self, bx1, by1, bx2, by2):
        """Check if two blocks are in the same merged zone (both park or both downtown)"""
        # Check if both are parks
        if (bx1, by1) in self.park_blocks and (bx2, by2) in self.park_blocks:
            return True
        # Check if both are downtown (and adjacent in a merged zone)
        if (bx1, by1) in self.downtown_blocks and (bx2, by2) in self.downtown_blocks:
            return True
        return False


# Global minimap data instance
minimap_data = MinimapData()


def get_minimap_data():
    """Get the global minimap data instance"""
    return minimap_data


class Minimap:
    """Minimap overlay window"""
    
    def __init__(self, traffic_manager=None):
        self.traffic_manager = traffic_manager
        self.root = None
        self.canvas = None
        self.car_items = []  # Canvas item IDs for cars
        self.player_items = []  # Canvas item IDs for player
        self.workflow_items = []  # Canvas item IDs for workflow elements
        self.player_pos = [WORLD_SIZE/2, WORLD_SIZE/2, 15]
        self.player_yaw = 45

        # Workflow element positions
        self.device_pos = None
        self.police_pos = None
        self.barricades = []
        
    def show(self):
        """Create and show minimap window"""
        self.root = tk.Toplevel()
        self.root.title("")
        self.root.geometry(f"{MINIMAP_SIZE + 4}x{MINIMAP_SIZE + 4}")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)  # No title bar
        self.root.attributes('-topmost', True)  # Always on top
        
        # Position at bottom-right of screen
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = screen_w - MINIMAP_SIZE - MINIMAP_MARGIN - 4
        y = screen_h - MINIMAP_SIZE - MINIMAP_MARGIN - 60  # Account for taskbar
        self.root.geometry(f"+{x}+{y}")
        
        # Create canvas with border
        self.root.configure(bg="#00d9ff")
        self.canvas = tk.Canvas(
            self.root,
            width=MINIMAP_SIZE,
            height=MINIMAP_SIZE,
            bg="#1a1a2e",
            highlightthickness=2,
            highlightbackground="#00d9ff"
        )
        self.canvas.pack(padx=2, pady=2)
        
        # Draw static elements
        self._draw_base()
        
    def _world_to_minimap(self, x, y):
        """Convert world coordinates to minimap coordinates"""
        mx = MINIMAP_PADDING + x * MINIMAP_SCALE
        # Flip Y axis (world Y+ is up, canvas Y+ is down)
        my = MINIMAP_PADDING + MINIMAP_INNER - (y * MINIMAP_SCALE)
        return mx, my
    
    def _should_draw_road_segment(self, road_idx, seg_idx, is_horizontal, num_blocks):
        """Check if a road segment should be drawn (not inside merged zone)"""
        from utils import are_blocks_in_same_merged_zone
        
        if is_horizontal:
            # Horizontal road at index road_idx separates blocks at by=road_idx-1 and by=road_idx
            block_below = (seg_idx, road_idx - 1)
            block_above = (seg_idx, road_idx)
        else:
            # Vertical road at index road_idx separates blocks at bx=road_idx-1 and bx=road_idx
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
    
    def _should_draw_intersection(self, xi, yi, num_blocks):
        """Check if intersection should be drawn"""
        from utils import are_blocks_in_same_merged_zone
        
        # Collect surrounding blocks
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
                return True
        
        return False
    
    def _draw_base(self):
        """Draw static elements (roads, buildings, parks)"""
        if not self.canvas:
            return
            
        # Clear canvas
        self.canvas.delete("all")
        
        num_blocks = WORLD_SIZE // BLOCK_SIZE
        road_positions = list(range(0, WORLD_SIZE + 1, BLOCK_SIZE))
        
        # Draw ground
        self.canvas.create_rectangle(
            0, 0, MINIMAP_SIZE, MINIMAP_SIZE,
            fill="#2d4a2d", outline=""
        )
        
        # Draw parks first (below roads) - fill entire merged park areas
        for (x, y, w, h) in minimap_data.parks:
            mx, my = self._world_to_minimap(x, y)
            hw = w * MINIMAP_SCALE / 2
            hh = h * MINIMAP_SCALE / 2
            self.canvas.create_rectangle(
                mx - hw, my - hh, mx + hw, my + hh,
                fill="#2d5a2d", outline=""
            )
        
        # Fill gaps between merged park blocks
        for (bx, by) in minimap_data.park_blocks:
            # Check right neighbor
            if (bx + 1, by) in minimap_data.park_blocks:
                gap_x = (bx + 1) * BLOCK_SIZE
                gap_y = by * BLOCK_SIZE + BLOCK_SIZE / 2
                mx, my = self._world_to_minimap(gap_x, gap_y)
                gw = ROAD_WIDTH * MINIMAP_SCALE / 2
                gh = (BLOCK_SIZE - ROAD_WIDTH) * MINIMAP_SCALE / 2
                self.canvas.create_rectangle(
                    mx - gw, my - gh, mx + gw, my + gh,
                    fill="#2d5a2d", outline=""
                )
            # Check top neighbor
            if (bx, by + 1) in minimap_data.park_blocks:
                gap_x = bx * BLOCK_SIZE + BLOCK_SIZE / 2
                gap_y = (by + 1) * BLOCK_SIZE
                mx, my = self._world_to_minimap(gap_x, gap_y)
                gw = (BLOCK_SIZE - ROAD_WIDTH) * MINIMAP_SCALE / 2
                gh = ROAD_WIDTH * MINIMAP_SCALE / 2
                self.canvas.create_rectangle(
                    mx - gw, my - gh, mx + gw, my + gh,
                    fill="#2d5a2d", outline=""
                )
            # Check diagonal (intersection fill)
            if (bx + 1, by) in minimap_data.park_blocks and \
               (bx, by + 1) in minimap_data.park_blocks and \
               (bx + 1, by + 1) in minimap_data.park_blocks:
                int_x = (bx + 1) * BLOCK_SIZE
                int_y = (by + 1) * BLOCK_SIZE
                mx, my = self._world_to_minimap(int_x, int_y)
                gw = ROAD_WIDTH * MINIMAP_SCALE / 2
                self.canvas.create_rectangle(
                    mx - gw, my - gw, mx + gw, my + gw,
                    fill="#2d5a2d", outline=""
                )
        
        # Draw downtown merged zones (gray ground)
        for (bx, by) in minimap_data.downtown_blocks:
            x = bx * BLOCK_SIZE + BLOCK_SIZE / 2
            y = by * BLOCK_SIZE + BLOCK_SIZE / 2
            mx, my = self._world_to_minimap(x, y)
            hw = (BLOCK_SIZE - ROAD_WIDTH) * MINIMAP_SCALE / 2
            self.canvas.create_rectangle(
                mx - hw, my - hw, mx + hw, my + hw,
                fill="#3a3835", outline=""
            )
            # Fill gaps for downtown too
            if (bx + 1, by) in minimap_data.downtown_blocks:
                gap_x = (bx + 1) * BLOCK_SIZE
                gap_y = by * BLOCK_SIZE + BLOCK_SIZE / 2
                gmx, gmy = self._world_to_minimap(gap_x, gap_y)
                gw = ROAD_WIDTH * MINIMAP_SCALE / 2
                gh = (BLOCK_SIZE - ROAD_WIDTH) * MINIMAP_SCALE / 2
                self.canvas.create_rectangle(
                    gmx - gw, gmy - gh, gmx + gw, gmy + gh,
                    fill="#3a3835", outline=""
                )
            if (bx, by + 1) in minimap_data.downtown_blocks:
                gap_x = bx * BLOCK_SIZE + BLOCK_SIZE / 2
                gap_y = (by + 1) * BLOCK_SIZE
                gmx, gmy = self._world_to_minimap(gap_x, gap_y)
                gw = (BLOCK_SIZE - ROAD_WIDTH) * MINIMAP_SCALE / 2
                gh = ROAD_WIDTH * MINIMAP_SCALE / 2
                self.canvas.create_rectangle(
                    gmx - gw, gmy - gh, gmx + gw, gmy + gh,
                    fill="#3a3835", outline=""
                )
            if (bx + 1, by) in minimap_data.downtown_blocks and \
               (bx, by + 1) in minimap_data.downtown_blocks and \
               (bx + 1, by + 1) in minimap_data.downtown_blocks:
                int_x = (bx + 1) * BLOCK_SIZE
                int_y = (by + 1) * BLOCK_SIZE
                gmx, gmy = self._world_to_minimap(int_x, int_y)
                gw = ROAD_WIDTH * MINIMAP_SCALE / 2
                self.canvas.create_rectangle(
                    gmx - gw, gmy - gw, gmx + gw, gmy + gw,
                    fill="#3a3835", outline=""
                )
        
        # Draw roads - only where they actually exist
        road_color = "#333333"
        road_w = ROAD_WIDTH * MINIMAP_SCALE
        
        # Draw intersections (only where not blocked by merged zones)
        for xi, x in enumerate(road_positions):
            for yi, y in enumerate(road_positions):
                if self._should_draw_intersection(xi, yi, num_blocks):
                    mx, my = self._world_to_minimap(x, y)
                    self.canvas.create_rectangle(
                        mx - road_w/2, my - road_w/2,
                        mx + road_w/2, my + road_w/2,
                        fill=road_color, outline=""
                    )
        
        # Draw road segments between intersections
        for i, pos in enumerate(road_positions):
            for j in range(len(road_positions) - 1):
                seg_start = road_positions[j] + ROAD_WIDTH/2
                seg_end = road_positions[j + 1] - ROAD_WIDTH/2
                seg_center = (seg_start + seg_end) / 2
                seg_half_len = (seg_end - seg_start) / 2
                
                if seg_half_len <= 0:
                    continue
                
                # Horizontal road segment
                if self._should_draw_road_segment(i, j, is_horizontal=True, num_blocks=num_blocks):
                    mx, my = self._world_to_minimap(seg_center, pos)
                    hw = seg_half_len * MINIMAP_SCALE
                    hh = road_w / 2
                    self.canvas.create_rectangle(
                        mx - hw, my - hh, mx + hw, my + hh,
                        fill=road_color, outline=""
                    )
                
                # Vertical road segment
                if self._should_draw_road_segment(i, j, is_horizontal=False, num_blocks=num_blocks):
                    mx, my = self._world_to_minimap(pos, seg_center)
                    hw = road_w / 2
                    hh = seg_half_len * MINIMAP_SCALE
                    self.canvas.create_rectangle(
                        mx - hw, my - hh, mx + hw, my + hh,
                        fill=road_color, outline=""
                    )
        
        # Draw regular buildings
        for (x, y, w, h, color) in minimap_data.buildings:
            mx, my = self._world_to_minimap(x, y)
            hw = max(w * MINIMAP_SCALE / 2, 1.5)
            hh = max(h * MINIMAP_SCALE / 2, 1.5)
            
            # Convert color from [r,g,b,a] to hex
            r = int(color[0] * 255)
            g = int(color[1] * 255)
            b = int(color[2] * 255)
            hex_color = f"#{r:02x}{g:02x}{b:02x}"
            
            self.canvas.create_rectangle(
                mx - hw, my - hh, mx + hw, my + hh,
                fill=hex_color, outline=""
            )
        
        # Draw special buildings with distinct colors
        for (x, y, w, h, building_type) in minimap_data.special_buildings:
            mx, my = self._world_to_minimap(x, y)
            hw = max(w * MINIMAP_SCALE / 2, 3)
            hh = max(h * MINIMAP_SCALE / 2, 3)
            
            if building_type == 'hospital':
                fill_color = "#ff4444"  # Red for hospital
                # Draw cross shape
                self.canvas.create_rectangle(
                    mx - hw, my - hh, mx + hw, my + hh,
                    fill="#ffffff", outline="#ff4444", width=1
                )
                # Red cross
                cross_size = min(hw, hh) * 0.6
                self.canvas.create_rectangle(
                    mx - cross_size/3, my - cross_size,
                    mx + cross_size/3, my + cross_size,
                    fill="#ff4444", outline=""
                )
                self.canvas.create_rectangle(
                    mx - cross_size, my - cross_size/3,
                    mx + cross_size, my + cross_size/3,
                    fill="#ff4444", outline=""
                )
            else:  # police
                self.canvas.create_rectangle(
                    mx - hw, my - hh, mx + hw, my + hh,
                    fill="#4466aa", outline="#6688cc", width=1
                )
        
        # Draw border/frame
        self.canvas.create_rectangle(
            1, 1, MINIMAP_SIZE - 1, MINIMAP_SIZE - 1,
            fill="", outline="#00d9ff", width=1
        )
        
        # Draw "N" for north indicator
        self.canvas.create_text(
            MINIMAP_SIZE - 12, 12,
            text="N", fill="#00d9ff",
            font=("Segoe UI", 9, "bold")
        )
    
    def set_player_position(self, pos, yaw):
        """Update player position and yaw"""
        self.player_pos = pos
        self.player_yaw = yaw

    def set_device_position(self, pos):
        """Set device position for display"""
        self.device_pos = pos

    def set_police_position(self, pos):
        """Set police car position for display"""
        self.police_pos = pos

    def set_barricades(self, barricade_list):
        """Set barricade positions for display"""
        self.barricades = barricade_list
        
    def update_cars(self):
        """Update car positions on minimap"""
        if not self.canvas or not self.traffic_manager:
            return
            
        # Remove old car markers
        for item in self.car_items:
            self.canvas.delete(item)
        self.car_items = []
        
        # Draw current car positions
        for car in self.traffic_manager.cars:
            if car.active:
                mx, my = self._world_to_minimap(car.x, car.y)
                
                # Car dot with color matching the car
                r = int(car.color[0] * 255)
                g = int(car.color[1] * 255)
                b = int(car.color[2] * 255)
                hex_color = f"#{r:02x}{g:02x}{b:02x}"
                
                item = self.canvas.create_oval(
                    mx - 2, my - 2, mx + 2, my + 2,
                    fill=hex_color, outline="#ffffff", width=1
                )
                self.car_items.append(item)
    
    def update_player(self):
        """Update player marker on minimap"""
        if not self.canvas:
            return
            
        # Remove old player markers
        for item in self.player_items:
            self.canvas.delete(item)
        self.player_items = []
        
        # Get player position on minimap
        mx, my = self._world_to_minimap(self.player_pos[0], self.player_pos[1])
        
        # Draw player as a triangle pointing in facing direction
        # Subtract 90 degrees to correct for coordinate system difference
        yaw_rad = math.radians(self.player_yaw - 90)
        
        # Direction vector (pointing where player faces)
        dir_x = -math.cos(yaw_rad)
        dir_y = -math.sin(yaw_rad)
        
        # Triangle size
        size = 6
        
        # Triangle points: tip in front, two points behind
        # Tip (front)
        tip_x = mx + dir_x * size
        tip_y = my - dir_y * size  # Flip Y for canvas
        
        # Perpendicular vector for back corners
        perp_x = -dir_y
        perp_y = dir_x
        
        # Back left
        bl_x = mx - dir_x * size * 0.5 + perp_x * size * 0.5
        bl_y = my + dir_y * size * 0.5 - perp_y * size * 0.5
        
        # Back right
        br_x = mx - dir_x * size * 0.5 - perp_x * size * 0.5
        br_y = my + dir_y * size * 0.5 + perp_y * size * 0.5
        
        # Draw triangle
        item = self.canvas.create_polygon(
            tip_x, tip_y,
            bl_x, bl_y,
            br_x, br_y,
            fill="#00ff00", outline="#ffffff", width=1
        )
        self.player_items.append(item)
        
        # Draw small circle at center for visibility
        item = self.canvas.create_oval(
            mx - 2, my - 2, mx + 2, my + 2,
            fill="#00ff00", outline=""
        )
        self.player_items.append(item)
    
    def update_workflow(self):
        """Update workflow elements (device beacon, police car) on minimap"""
        if not self.canvas:
            return

        # Remove old workflow markers
        for item in self.workflow_items:
            self.canvas.delete(item)
        self.workflow_items = []

        # Draw device as prominent red beacon
        if self.device_pos:
            mx, my = self._world_to_minimap(self.device_pos[0], self.device_pos[1])

            # Outermost ring (large glow)
            item = self.canvas.create_oval(
                mx - 12, my - 12, mx + 12, my + 12,
                fill="", outline="#ff2222", width=1
            )
            self.workflow_items.append(item)

            # Middle ring
            item = self.canvas.create_oval(
                mx - 8, my - 8, mx + 8, my + 8,
                fill="", outline="#ff4444", width=2
            )
            self.workflow_items.append(item)

            # Inner filled circle
            item = self.canvas.create_oval(
                mx - 5, my - 5, mx + 5, my + 5,
                fill="#ff0000", outline="#ffffff", width=2
            )
            self.workflow_items.append(item)

            # Center bright dot
            item = self.canvas.create_oval(
                mx - 2, my - 2, mx + 2, my + 2,
                fill="#ffffff", outline=""
            )
            self.workflow_items.append(item)

        # Draw police car as blue/white marker
        if self.police_pos:
            mx, my = self._world_to_minimap(self.police_pos[0], self.police_pos[1])

            # Outer glow
            item = self.canvas.create_oval(
                mx - 8, my - 8, mx + 8, my + 8,
                fill="", outline="#4488ff", width=1
            )
            self.workflow_items.append(item)

            # Police car body (blue rectangle-ish)
            item = self.canvas.create_oval(
                mx - 5, my - 5, mx + 5, my + 5,
                fill="#2244aa", outline="#ffffff", width=2
            )
            self.workflow_items.append(item)

            # Center light (alternating effect simulated with white)
            item = self.canvas.create_oval(
                mx - 2, my - 2, mx + 2, my + 2,
                fill="#aaccff", outline=""
            )
            self.workflow_items.append(item)

    def update(self):
        """Update minimap (call each frame)"""
        if self.root:
            self.update_cars()
            self.update_workflow()
            self.update_player()
            self.root.update()
            
    def close(self):
        """Close minimap window"""
        if self.root:
            self.root.destroy()
            self.root = None