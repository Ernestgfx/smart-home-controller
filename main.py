import flet as ft
import asyncio
import random
from datetime import datetime
from typing import Dict, List, Any
import time

# ============================================================================
# STEP 1 & 2: Project Structure & Device Dictionary
# ============================================================================

DEVICES = {
    "light1": {
        "id": "light1",
        "name": "Living Room Light",
        "type": "light",
        "icon": ft.Icons.LIGHTBULB,
        "state": "OFF",
        "color": "#FFF8DC",
        "power": 60  # watts
    },
    "door1": {
        "id": "door1",
        "name": "Front Door",
        "type": "door",
        "icon": ft.Icons.DOOR_SLIDING,
        "state": "LOCKED",
        "color": "#E3F2FD",
        "power": 5  # watts for electronic lock
    },
    "thermostat1": {
        "id": "thermostat1",
        "name": "Thermostat",
        "type": "thermostat",
        "icon": ft.Icons.THERMOSTAT,
        "setpoint": 22.0,
        "min": 15,
        "max": 30,
        "color": "#FFE4E1",
        "power": 150  # watts when heating
    },
    "fan1": {
        "id": "fan1",
        "name": "Ceiling Fan",
        "type": "fan",
        "icon": ft.Icons.AIR,
        "speed": 0,
        "min": 0,
        "max": 3,
        "color": "#E0F7FA",
        "power": 75  # watts at max speed
    }
}

# ============================================================================
# STEP 6: Pub/Sub Logging System
# ============================================================================

class EventBus:
    """Simple pub/sub event system for logging device actions"""
    def __init__(self):
        self.subscribers: List[callable] = []
        self.action_log: List[Dict[str, Any]] = []
    
    def subscribe(self, callback):
        """Subscribe to device events"""
        self.subscribers.append(callback)
    
    def publish(self, device_id: str, action: str, user: str = "User"):
        """Publish a device action event"""
        event = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "device": device_id,
            "action": action,
            "user": user
        }
        self.action_log.append(event)
        
        # Notify all subscribers
        for callback in self.subscribers:
            callback(event)
    
    def get_logs(self) -> List[Dict[str, Any]]:
        """Get all logged events"""
        return self.action_log.copy()

# Global event bus
event_bus = EventBus()

# ============================================================================
# STEP 3 & 4: Device Cards with Logic
# ============================================================================

class DeviceCard(ft.Container):
    """Base class for device cards"""
    def __init__(self, device_data: Dict, on_details_click):
        super().__init__()
        self.device_data = device_data
        self.on_details_click = on_details_click
        
        self.padding = 20
        self.border_radius = 10
        self.bgcolor = device_data["color"]
        self.expand = True

class OnOffDeviceCard(DeviceCard):
    """Card for on/off devices (lights, doors)"""
    def __init__(self, device_data: Dict, on_details_click):
        super().__init__(device_data, on_details_click)
        
        self.status_text = ft.Text(
            self._get_status_text(),
            size=12,
            color=ft.Colors.GREY_700
        )
        
        self.description_text = ft.Text(
            self._get_description(),
            size=11,
            color=ft.Colors.GREY_600
        )
        
        self.action_button = ft.TextButton(
            self._get_button_text(),
            on_click=self._toggle_device
        )
        
        self.content = ft.Column([
            ft.Row([
                ft.Icon(device_data["icon"], size=20),
                ft.Text(device_data["name"], weight=ft.FontWeight.BOLD, size=14)
            ]),
            self.status_text,
            self.description_text,
            ft.Row([
                ft.TextButton("Details", on_click=lambda _: on_details_click(device_data["id"])),
                self.action_button
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        ], spacing=5)
    
    def _get_status_text(self):
        if self.device_data["type"] == "light":
            return f"Status: {self.device_data['state']}"
        else:  # door
            return f"Door: {self.device_data['state']}"
    
    def _get_description(self):
        if self.device_data["type"] == "light":
            return "Tap to switch the light."
        else:  # door
            return "Tap to lock / unlock the door."
    
    def _get_button_text(self):
        if self.device_data["type"] == "light":
            return "Turn ON" if self.device_data["state"] == "OFF" else "Turn OFF"
        else:  # door
            return "Unlock" if self.device_data["state"] == "LOCKED" else "Lock"
    
    def _toggle_device(self, e):
        if self.device_data["type"] == "light":
            new_state = "ON" if self.device_data["state"] == "OFF" else "OFF"
            action = f"Turn {new_state}"
            self.device_data["state"] = new_state
        else:  # door
            new_state = "UNLOCKED" if self.device_data["state"] == "LOCKED" else "LOCKED"
            action = "Unlock" if new_state == "UNLOCKED" else "Lock"
            self.device_data["state"] = new_state
        
        # Update UI
        self.status_text.value = self._get_status_text()
        self.action_button.text = self._get_button_text()
        
        # Log the action
        event_bus.publish(self.device_data["id"], action)
        
        self.update()

class SliderDeviceCard(DeviceCard):
    """Card for slider-controlled devices (thermostat, fan)"""
    def __init__(self, device_data: Dict, on_details_click):
        super().__init__(device_data, on_details_click)
        
        if device_data["type"] == "thermostat":
            current_value = device_data["setpoint"]
            value_suffix = "°C"
            description = "Use slider to change temperature."
        else:  # fan
            current_value = device_data["speed"]
            value_suffix = ""
            description = f"{device_data['min']} = OFF, {device_data['max']} = MAX."
        
        self.value_text = ft.Text(
            f"{'Set point' if device_data['type'] == 'thermostat' else 'Fan speed'}: {current_value}{value_suffix}",
            size=12,
            color=ft.Colors.GREY_700
        )
        
        self.slider = ft.Slider(
            min=device_data["min"],
            max=device_data["max"],
            value=current_value,
            divisions=device_data["max"] - device_data["min"],
            on_change=self._on_slider_change
        )
        
        self.content = ft.Column([
            ft.Row([
                ft.Icon(device_data["icon"], size=20),
                ft.Text(device_data["name"], weight=ft.FontWeight.BOLD, size=14)
            ]),
            self.value_text,
            ft.Text(description, size=11, color=ft.Colors.GREY_600),
            self.slider,
            ft.Row([
                ft.TextButton("Details", on_click=lambda _: on_details_click(device_data["id"]))
            ])
        ], spacing=5)
    
    def _on_slider_change(self, e):
        value = round(e.control.value, 1)
        
        if self.device_data["type"] == "thermostat":
            old_value = self.device_data["setpoint"]
            self.device_data["setpoint"] = value
            self.value_text.value = f"Set point: {value}°C"
            action = f"Set temperature to {value}°C"
        else:  # fan
            old_value = self.device_data["speed"]
            self.device_data["speed"] = int(value)
            self.value_text.value = f"Fan speed: {int(value)}"
            action = f"Set speed to {int(value)}"
        
        # Only log if value actually changed
        if value != old_value:
            event_bus.publish(self.device_data["id"], action)
        
        self.update()

# ============================================================================
# STEP 8: Statistics Page
# ============================================================================

class StatisticsPage(ft.Container):
    """Statistics page showing power consumption and action log"""
    def __init__(self, on_back):
        super().__init__()
        self.on_back = on_back
        self.power_data = []
        self.max_data_points = 50
        
        # Power consumption chart
        self.power_chart = ft.LineChart(
            data_series=[
                ft.LineChartData(
                    data_points=[],
                    stroke_width=2,
                    color=ft.Colors.CYAN,
                    curved=True,
                    stroke_cap_round=True,
                )
            ],
            border=ft.border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.ON_SURFACE)),
            horizontal_grid_lines=ft.ChartGridLines(
                interval=50, color=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE), width=1
            ),
            vertical_grid_lines=ft.ChartGridLines(
                interval=5, color=ft.Colors.with_opacity(0.1, ft.Colors.ON_SURFACE), width=1
            ),
            left_axis=ft.ChartAxis(
                labels_size=40,
            ),
            bottom_axis=ft.ChartAxis(
                labels_size=30,
            ),
            tooltip_bgcolor=ft.Colors.with_opacity(0.8, ft.Colors.BLUE_GREY),
            min_y=0,
            max_y=300,
            min_x=0,
            max_x=50,
            expand=True,
        )
        
        # Action log table
        self.log_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Time", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Device", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("Action", weight=ft.FontWeight.BOLD)),
                ft.DataColumn(ft.Text("User", weight=ft.FontWeight.BOLD)),
            ],
            rows=[],
            border=ft.border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            heading_row_color=ft.Colors.GREY_200,
        )
        
        # Container for the log table with fixed height and scroll
        self.log_container = ft.Container(
            content=self.log_table,
            border=ft.border.all(1, ft.Colors.GREY_300),
            border_radius=10,
            padding=10,
            height=300,
            expand=False,
        )
        
        self.content = ft.Column([
            ft.Row([
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    on_click=lambda _: on_back(),
                    tooltip="Back to overview"
                ),
                ft.Text("Smart Home Controller", size=20, weight=ft.FontWeight.BOLD),
            ]),
            ft.Divider(),
            ft.Text("Power consumption (simulated)", size=16, weight=ft.FontWeight.BOLD),
            ft.Container(
                content=self.power_chart,
                height=250,
                border=ft.border.all(1, ft.Colors.GREY_300),
                border_radius=10,
                padding=10,
            ),
            ft.Text("Action log", size=16, weight=ft.FontWeight.BOLD),
            self.log_container,
        ], expand=True, spacing=10, scroll=ft.ScrollMode.AUTO)
        
        self.padding = 20
        self.expand = True
        
        # Load existing logs
        self._load_existing_logs()
        
        # Subscribe to events
        event_bus.subscribe(self._on_new_event)
    
    def _load_existing_logs(self):
        """Load existing logs from event bus"""
        existing_logs = event_bus.get_logs()
        # Add in reverse order so most recent is first
        for log in reversed(existing_logs):
            self.log_table.rows.append(ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(log["time"], size=12)),
                    ft.DataCell(ft.Text(log["device"], size=12)),
                    ft.DataCell(ft.Text(log["action"], size=12)),
                    ft.DataCell(ft.Text(log["user"], size=12)),
                ]
            ))
        
        # Keep only last 20 entries
        if len(self.log_table.rows) > 20:
            self.log_table.rows = self.log_table.rows[:20]
    
    def _on_new_event(self, event):
        """Handle new events from the event bus"""
        # Add to log table
        self.log_table.rows.insert(0, ft.DataRow(
            cells=[
                ft.DataCell(ft.Text(event["time"], size=12)),
                ft.DataCell(ft.Text(event["device"], size=12)),
                ft.DataCell(ft.Text(event["action"], size=12)),
                ft.DataCell(ft.Text(event["user"], size=12)),
            ]
        ))
        
        # Keep only last 20 entries
        if len(self.log_table.rows) > 20:
            self.log_table.rows = self.log_table.rows[:20]
        
        # Update the table and container
        self.log_table.update()
        self.log_container.update()
    
    def update_power_data(self, power_value: float):
        """Update power consumption chart"""
        self.power_data.append(power_value)
        
        # Keep only last N data points
        if len(self.power_data) > self.max_data_points:
            self.power_data.pop(0)
        
        # Update chart
        data_points = [
            ft.LineChartDataPoint(i, value)
            for i, value in enumerate(self.power_data)
        ]
        
        self.power_chart.data_series[0].data_points = data_points
        self.update()

# ============================================================================
# STEP 5 & 7: Overview Page with Navigation
# ============================================================================

class OverviewPage(ft.Container):
    """Main overview page with device cards"""
    def __init__(self, on_details_click, on_statistics_click):
        super().__init__()
        
        # Create device cards
        light_card = OnOffDeviceCard(DEVICES["light1"], on_details_click)
        door_card = OnOffDeviceCard(DEVICES["door1"], on_details_click)
        thermostat_card = SliderDeviceCard(DEVICES["thermostat1"], on_details_click)
        fan_card = SliderDeviceCard(DEVICES["fan1"], on_details_click)
        
        self.content = ft.Column([
            ft.Row([
                ft.Text("Smart Home Controller", size=20, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.TextButton("Overview", disabled=True),
                    ft.TextButton("Statistic", on_click=lambda _: on_statistics_click()),
                ])
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Divider(),
            ft.Text("On/Off devices", size=16, weight=ft.FontWeight.BOLD),
            ft.Row([
                light_card,
                door_card,
            ], spacing=10),
            ft.Text("Slider controlled devices", size=16, weight=ft.FontWeight.BOLD),
            ft.Row([
                thermostat_card,
                fan_card,
            ], spacing=10),
        ], expand=True, spacing=15, scroll=ft.ScrollMode.AUTO)
        
        self.padding = 20
        self.expand = True

# ============================================================================
# STEP 3: Details Page
# ============================================================================

class DetailsPage(ft.Container):
    """Device details page"""
    def __init__(self, device_id: str, on_back):
        super().__init__()
        device = DEVICES[device_id]
        
        # Get recent actions for this device
        recent_actions = [
            log for log in event_bus.get_logs() 
            if log["device"] == device_id
        ][-5:]  # Last 5 actions
        
        recent_actions_list = ft.Column([
            ft.Text(
                f"{action['time']} - {action['action']} ({action['user']})",
                size=12
            )
            for action in reversed(recent_actions)
        ]) if recent_actions else ft.Text("No recent actions", size=12, italic=True)
        
        # Device state information
        if device["type"] in ["light", "door"]:
            state_info = ft.Text(f"State: {device['state']}", size=14)
        elif device["type"] == "thermostat":
            state_info = ft.Text(f"Set point: {device['setpoint']}°C", size=14)
        else:  # fan
            state_info = ft.Text(f"Speed: {device['speed']}", size=14)
        
        self.content = ft.Column([
            ft.Row([
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    on_click=lambda _: on_back(),
                    tooltip="Back to overview"
                ),
                ft.Text("Smart Home Controller", size=20, weight=ft.FontWeight.BOLD),
            ]),
            ft.Divider(),
            ft.Container(
                content=ft.Column([
                    ft.Text(f"{device['name']} details", size=18, weight=ft.FontWeight.BOLD),
                    ft.Divider(),
                    ft.Text(f"ID: {device['id']}", size=14),
                    ft.Text(f"Type: {device['type']}", size=14),
                    state_info,
                    ft.Divider(),
                    ft.Text("Recent actions", size=16, weight=ft.FontWeight.BOLD),
                    recent_actions_list,
                    ft.Container(height=20),
                    ft.ElevatedButton("Back to overview", on_click=lambda _: on_back()),
                ], spacing=10),
                bgcolor=ft.Colors.GREY_100,
                padding=20,
                border_radius=10,
            )
        ], expand=True, scroll=ft.ScrollMode.AUTO)
        
        self.padding = 20
        self.expand = True

# ============================================================================
# STEP 9 & 10: Main App with Background Simulator
# ============================================================================

def main(page: ft.Page):
    page.title = "Smart Home Controller + Simulator"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    
    # Create pages
    overview_page = None
    statistics_page = None
    details_page = None
    
    def show_overview():
        nonlocal overview_page
        overview_page = OverviewPage(show_details, show_statistics)
        page.controls.clear()
        page.add(overview_page)
        page.update()
    
    def show_statistics():
        nonlocal statistics_page
        statistics_page = StatisticsPage(show_overview)
        page.controls.clear()
        page.add(statistics_page)
        page.update()
    
    def show_details(device_id: str):
        nonlocal details_page
        details_page = DetailsPage(device_id, show_overview)
        page.controls.clear()
        page.add(details_page)
        page.update()
    
    # Background simulator task
    async def power_simulator():
        """Simulate power consumption and update chart"""
        while True:
            await asyncio.sleep(1)  # Update every second
            
            # Calculate total power consumption
            total_power = 0
            
            if DEVICES["light1"]["state"] == "ON":
                total_power += DEVICES["light1"]["power"]
            
            if DEVICES["door1"]["state"] == "UNLOCKED":
                total_power += DEVICES["door1"]["power"]
            
            # Thermostat power based on setpoint
            temp_diff = abs(DEVICES["thermostat1"]["setpoint"] - 20)
            total_power += DEVICES["thermostat1"]["power"] * (temp_diff / 10)
            
            # Fan power based on speed
            if DEVICES["fan1"]["speed"] > 0:
                total_power += DEVICES["fan1"]["power"] * (DEVICES["fan1"]["speed"] / 3)
            
            # Add some random variation
            total_power += random.uniform(-10, 10)
            total_power = max(0, total_power)
            
            # Update statistics page if it's active
            if statistics_page and page.controls and page.controls[0] == statistics_page:
                statistics_page.update_power_data(total_power)
    
    # Start background task
    page.run_task(power_simulator)
    
    # Show initial page
    show_overview()

# Run the app
ft.app(target=main)