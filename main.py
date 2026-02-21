"""
EOD Simulation - City Environment
Main entry point with modern UI
"""

import time
import pybullet as p
import pybullet_data


def init_pybullet():
    """Initialize PyBullet with proper settings"""
    physics_client = p.connect(p.GUI)
    p.setAdditionalSearchPath(pybullet_data.getDataPath())
    p.setGravity(0, 0, -10)
    p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)
    p.configureDebugVisualizer(p.COV_ENABLE_SHADOWS, 1)
    p.configureDebugVisualizer(p.COV_ENABLE_KEYBOARD_SHORTCUTS, 0)
    return physics_client


def print_controls(mode):
    """Print control instructions"""
    mode_name = "HUMAN-FIRST" if mode == "human_first" else "DRONE-FIRST"
    print("\n" + "=" * 45)
    print(f"  {mode_name} SIMULATION STARTED")
    print("=" * 45)
    print("  W/S     - Forward/Backward")
    print("  A/D     - Strafe Left/Right")
    print("  SPACE   - Up  |  SHIFT - Down")
    print("  ARROWS  - Look around")
    print("  Q       - Quit")
    print("=" * 45)


def main():
    """Main function"""
    # Show modern menu FIRST (before PyBullet)
    from ui import show_menu, create_loading_window, create_status_panel
    
    selected_mode = show_menu()
    
    # User closed the window
    if selected_mode is None:
        print("Cancelled.")
        return
    
    # Show loading window
    loading = create_loading_window()
    loading.show()
    loading.update("Starting PyBullet...", 5)
    
    # Initialize PyBullet
    physics_client = init_pybullet()
    
    # Import modules
    loading.update("Loading modules...", 15)
    from environment import setup_environment
    from city_generator import init_zones, generate_city, get_police_station_position
    from camera import Camera
    from vehicles import TrafficManager
    from minimap import Minimap
    from eod import HumanFirstWorkflow
    
    # Generate city with progress updates
    loading.update("Initializing zones...", 25)
    init_zones()
    
    loading.update("Creating roads...", 40)
    setup_environment()
    
    loading.update("Generating buildings...", 60)
    generate_city()
    
    loading.update("Spawning traffic...", 80)
    traffic_manager = TrafficManager()

    # Initialize workflow for Human-First mode
    workflow = None
    if selected_mode == "human_first":
        loading.update("Initializing workflow...", 85)
        police_pos = get_police_station_position()
        workflow = HumanFirstWorkflow(traffic_manager, police_pos)
        workflow.start()

    loading.update("Creating minimap...", 90)
    
    loading.update("Finalizing...", 95)
    time.sleep(0.2)
    
    loading.update("Ready!", 100)
    time.sleep(0.2)
    
    # Close loading window
    loading.close()
    
    # Create minimap (after loading closes so tkinter is clean)
    # Need a root window for the Toplevel minimap
    import tkinter as tk
    minimap_root = tk.Tk()
    minimap_root.withdraw()  # Hide the root window
    
    minimap = Minimap(traffic_manager)
    minimap.show()
    
    # Create status panel for workflow events
    status_panel = None
    if workflow:
        status_panel = create_status_panel()
        status_panel.show()
    
    # Print controls
    print_controls(selected_mode)
    print(f"  Traffic: {traffic_manager.get_car_count()} cars")
    
    # Create camera
    camera = Camera()
    
    # Timing
    last_time = time.time()
    minimap_update_timer = 0
    
    # Main simulation loop
    running = True
    while running:
        current_time = time.time()
        dt = min(current_time - last_time, 0.1)
        last_time = current_time
        
        # Handle camera input
        keys = p.getKeyboardEvents()
        running = camera.handle_input(keys)
        camera.update()
        
        # Update traffic
        traffic_manager.update(dt)

        # Update workflow if active (pass camera pos for billboard arrow)
        if workflow:
            workflow.update(dt, camera.pos)

        # Update minimap periodically (every ~50ms for smooth car updates)
        minimap_update_timer += dt
        if minimap_update_timer >= 0.05:
            minimap_update_timer = 0
            try:
                # Update player position on minimap
                minimap.set_player_position(camera.pos, camera.yaw)

                # Update workflow elements on minimap
                if workflow:
                    device = workflow.get_device()
                    if device:
                        minimap.set_device_position(device.get_position())
                    
                    police_car = workflow.get_police_car()
                    if police_car and police_car.active:
                        minimap.set_police_position(police_car.get_position())
                    else:
                        minimap.set_police_position(None)

                minimap.update()
                
                # Update status panel with workflow events
                if status_panel and workflow:
                    status_panel.set_events(workflow.get_events())
                    status_panel.update()
                    
            except tk.TclError:
                # Minimap window was closed
                pass
        
        # Physics step
        p.stepSimulation()
        time.sleep(1/60)
    
    # Cleanup
    if workflow:
        workflow.cleanup()
    if status_panel:
        status_panel.close()
    minimap.close()
    minimap_root.destroy()
    traffic_manager.cleanup()
    p.disconnect()


if __name__ == "__main__":
    main()