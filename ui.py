"""
UI System - Modern tkinter menu + PyBullet simulation
"""

import tkinter as tk
from tkinter import ttk
import math
import pybullet as p
from config import WORLD_SIZE

# Mode constants
MODE_HUMAN_FIRST = 'human_first'
MODE_DRONE_FIRST = 'drone_first'


class ModernMenu:
    """Modern dark-themed menu window"""
    
    def __init__(self):
        self.selected_mode = None
        self.root = None
        
    def show(self):
        """Display the menu and wait for selection"""
        self.root = tk.Tk()
        self.root.title("EOD Simulation")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        # Dark theme colors
        bg_color = "#1a1a2e"
        card_color = "#16213e"
        accent_color = "#0f3460"
        text_color = "#eaeaea"
        highlight_color = "#00d9ff"
        secondary_color = "#e94560"
        
        self.root.configure(bg=bg_color)
        
        # Center window on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 500) // 2
        y = (self.root.winfo_screenheight() - 400) // 2
        self.root.geometry(f"500x400+{x}+{y}")
        
        # Main container
        main_frame = tk.Frame(self.root, bg=bg_color)
        main_frame.pack(expand=True, fill='both', padx=30, pady=20)
        
        # Title
        title_label = tk.Label(
            main_frame,
            text="HUMAN vs DRONE",
            font=("Segoe UI", 28, "bold"),
            fg=highlight_color,
            bg=bg_color
        )
        title_label.pack(pady=(10, 0))
        
        # Subtitle
        subtitle_label = tk.Label(
            main_frame,
            text="EOD WORKFLOW SIMULATION",
            font=("Segoe UI", 14),
            fg=secondary_color,
            bg=bg_color
        )
        subtitle_label.pack(pady=(0, 30))
        
        # Selection label
        select_label = tk.Label(
            main_frame,
            text="Select Workflow Mode",
            font=("Segoe UI", 11),
            fg="#888888",
            bg=bg_color
        )
        select_label.pack()
        
        # Button container
        btn_frame = tk.Frame(main_frame, bg=bg_color)
        btn_frame.pack(pady=20)
        
        # Style for buttons
        button_style = {
            'font': ("Segoe UI", 13),
            'width': 25,
            'height': 2,
            'cursor': 'hand2',
            'relief': 'flat',
            'borderwidth': 0
        }
        
        # Human-First button
        self.human_btn = tk.Button(
            btn_frame,
            text="ðŸš¶  HUMAN-FIRST APPROACH",
            bg=accent_color,
            fg=text_color,
            activebackground=highlight_color,
            activeforeground="#000000",
            command=lambda: self._select_mode(MODE_HUMAN_FIRST),
            **button_style
        )
        self.human_btn.pack(pady=8)
        
        # Drone-First button
        self.drone_btn = tk.Button(
            btn_frame,
            text="ðŸ›¸  DRONE-FIRST APPROACH",
            bg=accent_color,
            fg=text_color,
            activebackground=highlight_color,
            activeforeground="#000000",
            command=lambda: self._select_mode(MODE_DRONE_FIRST),
            **button_style
        )
        self.drone_btn.pack(pady=8)
        
        # Hover effects
        def on_enter(e, btn):
            btn.configure(bg=highlight_color, fg="#000000")
        
        def on_leave(e, btn):
            btn.configure(bg=accent_color, fg=text_color)
        
        self.human_btn.bind("<Enter>", lambda e: on_enter(e, self.human_btn))
        self.human_btn.bind("<Leave>", lambda e: on_leave(e, self.human_btn))
        self.drone_btn.bind("<Enter>", lambda e: on_enter(e, self.drone_btn))
        self.drone_btn.bind("<Leave>", lambda e: on_leave(e, self.drone_btn))
        
        # Footer text
        footer = tk.Label(
            main_frame,
            text="Click a mode to begin simulation",
            font=("Segoe UI", 9),
            fg="#555555",
            bg=bg_color
        )
        footer.pack(side='bottom', pady=10)
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        
        # Run
        self.root.mainloop()
        
        return self.selected_mode
    
    def _select_mode(self, mode):
        """Handle mode selection"""
        self.selected_mode = mode
        self.root.destroy()
        
    def _on_close(self):
        """Handle window close"""
        self.selected_mode = None
        self.root.destroy()


class LoadingWindow:
    """Modern loading window"""
    
    def __init__(self):
        self.root = None
        self.progress_var = None
        self.status_var = None
        
    def show(self):
        """Show loading window"""
        self.root = tk.Tk()
        self.root.title("Loading...")
        self.root.geometry("400x200")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)  # No title bar
        
        # Dark theme
        bg_color = "#1a1a2e"
        text_color = "#eaeaea"
        accent_color = "#00d9ff"
        
        self.root.configure(bg=bg_color)
        
        # Center on screen
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - 400) // 2
        y = (self.root.winfo_screenheight() - 200) // 2
        self.root.geometry(f"400x200+{x}+{y}")
        
        # Content
        frame = tk.Frame(self.root, bg=bg_color)
        frame.pack(expand=True, fill='both', padx=30, pady=30)
        
        # Title
        title = tk.Label(
            frame,
            text="GENERATING CITY",
            font=("Segoe UI", 18, "bold"),
            fg=accent_color,
            bg=bg_color
        )
        title.pack(pady=(10, 20))
        
        # Status text
        self.status_var = tk.StringVar(value="Initializing...")
        status = tk.Label(
            frame,
            textvariable=self.status_var,
            font=("Segoe UI", 10),
            fg=text_color,
            bg=bg_color
        )
        status.pack(pady=5)
        
        # Progress bar
        style = ttk.Style()
        style.theme_use('default')
        style.configure(
            "Custom.Horizontal.TProgressbar",
            background=accent_color,
            troughcolor="#16213e",
            borderwidth=0,
            lightcolor=accent_color,
            darkcolor=accent_color
        )
        
        self.progress_var = tk.DoubleVar(value=0)
        progress = ttk.Progressbar(
            frame,
            variable=self.progress_var,
            maximum=100,
            length=300,
            mode='determinate',
            style="Custom.Horizontal.TProgressbar"
        )
        progress.pack(pady=15)
        
        self.root.update()
        
    def update(self, message, progress):
        """Update loading status"""
        if self.root:
            self.status_var.set(message)
            self.progress_var.set(progress)
            self.root.update()
            
    def close(self):
        """Close loading window"""
        if self.root:
            self.root.destroy()
            self.root = None


class CinematicCamera:
    """Smooth orbiting camera for in-sim viewing"""
    
    def __init__(self):
        self.angle = 45.0
        self.target = [WORLD_SIZE/2, WORLD_SIZE/2, 8]
        self.distance = 110
        self.pitch = -20
        self.orbit_speed = 5.0
        
    def update(self, dt):
        """Update camera orbit"""
        self.angle += self.orbit_speed * dt
        if self.angle >= 360:
            self.angle -= 360
            
        p.resetDebugVisualizerCamera(
            cameraDistance=self.distance,
            cameraYaw=self.angle,
            cameraPitch=self.pitch,
            cameraTargetPosition=self.target
        )


class StatusPanel:
    """Side panel showing workflow status and events"""
    
    PANEL_WIDTH = 280
    PANEL_HEIGHT = 200
    MARGIN = 20
    
    def __init__(self):
        self.root = None
        self.canvas = None
        self.events = []
        self.displayed_count = 0
        
    def show(self):
        """Create and show status panel window"""
        self.root = tk.Toplevel()
        self.root.title("")
        self.root.geometry(f"{self.PANEL_WIDTH + 4}x{self.PANEL_HEIGHT + 4}")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)  # No title bar
        self.root.attributes('-topmost', True)  # Always on top
        
        # Position at top-left of screen
        x = self.MARGIN
        y = self.MARGIN + 40  # Below potential title bar area
        self.root.geometry(f"+{x}+{y}")
        
        # Dark theme colors
        bg_color = "#1a1a2e"
        accent_color = "#00d9ff"
        
        self.root.configure(bg=accent_color)
        
        # Main frame
        main_frame = tk.Frame(self.root, bg=bg_color)
        main_frame.pack(expand=True, fill='both', padx=2, pady=2)
        
        # Title
        title_frame = tk.Frame(main_frame, bg="#16213e")
        title_frame.pack(fill='x', padx=1, pady=1)
        
        title_label = tk.Label(
            title_frame,
            text="📋 EOD STATUS",
            font=("Segoe UI", 11, "bold"),
            fg=accent_color,
            bg="#16213e",
            pady=5
        )
        title_label.pack()
        
        # Events container
        self.events_frame = tk.Frame(main_frame, bg=bg_color)
        self.events_frame.pack(expand=True, fill='both', padx=8, pady=8)
        
        # Initial "waiting" message
        self.waiting_label = tk.Label(
            self.events_frame,
            text="Monitoring area...",
            font=("Segoe UI", 9),
            fg="#666666",
            bg=bg_color,
            anchor='w'
        )
        self.waiting_label.pack(anchor='w', pady=2)
        
        self.root.update()
        
    def set_events(self, events):
        """Update the events list"""
        self.events = events
        
    def update(self):
        """Refresh the panel display"""
        if not self.root or not self.events_frame:
            return
            
        # Check if we have new events to display
        if len(self.events) > self.displayed_count:
            # Hide waiting message if we have events
            if self.waiting_label:
                self.waiting_label.destroy()
                self.waiting_label = None
            
            # Add new events
            for i in range(self.displayed_count, len(self.events)):
                event = self.events[i]
                self._add_event_widget(event)
            
            self.displayed_count = len(self.events)
        
        try:
            self.root.update()
        except tk.TclError:
            pass
    
    def _add_event_widget(self, event):
        """Add an event widget to the panel"""
        bg_color = "#1a1a2e"
        
        # Color based on event type
        if event['type'] == 'warning':
            text_color = "#ffaa00"
            bg = "#2a2a1e"
        elif event['type'] == 'alert':
            text_color = "#ff4444"
            bg = "#2a1a1e"
        else:
            text_color = "#00d9ff"
            bg = "#1a2a2e"
        
        # Event frame
        event_frame = tk.Frame(self.events_frame, bg=bg, padx=6, pady=4)
        event_frame.pack(fill='x', pady=2)
        
        # Event text
        label = tk.Label(
            event_frame,
            text=event['message'],
            font=("Segoe UI", 9),
            fg=text_color,
            bg=bg,
            anchor='w',
            wraplength=self.PANEL_WIDTH - 40
        )
        label.pack(anchor='w')
        
    def close(self):
        """Close the panel"""
        if self.root:
            try:
                self.root.destroy()
            except:
                pass
            self.root = None


def show_menu():
    """Show menu and return selected mode"""
    menu = ModernMenu()
    return menu.show()


def create_loading_window():
    """Create and return a loading window"""
    return LoadingWindow()


def create_status_panel():
    """Create and return a status panel"""
    return StatusPanel()