"""
Server configuration management with live updates.
"""

import pygame
import json
import os
import logging
from typing import Dict, Any, Callable


class ServerConfigManager:
    """Manages server configuration with live updates."""

    def __init__(self):
        self.config_file = "server_config.json"
        self.config = self.load_config()
        self.callbacks = {}

        # UI state
        self.selected_option = 0
        self.editing = False
        self.edit_value = ""

        self.setup_fonts()

    def setup_fonts(self):
        """Initialize fonts."""
        try:
            import os
            font_path = os.path.join(os.path.dirname(os.path.dirname(
                __file__)), "assets/fonts/VCR_OSD_MONO_1.001.ttf")
            self.font_large = pygame.font.Font(font_path, 20)
            self.font_medium = pygame.font.Font(font_path, 16)
            self.font_small = pygame.font.Font(font_path, 14)
        except:
            self.font_large = pygame.font.Font(None, 20)
            self.font_medium = pygame.font.Font(None, 16)
            self.font_small = pygame.font.Font(None, 14)

    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file."""
        default_config = {
            "max_players": 8,
            "server_name": "Drift4PE Server",
            "password": "",
            "total_laps": 3,
            "port": 12345,
            "discovery_port": 8889,
            "broadcast_fps": 60,
            "physics_enabled": True,
            "checkpoints_enabled": True,
            "debug_mode": False,
            "auto_start_race": True
        }

        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    loaded_config = json.load(f)
                    default_config.update(loaded_config)
        except Exception as e:
            logging.warning(f"Could not load config: {e}")

        return default_config

    def save_config(self):
        """Save configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=2)
            logging.info("Configuration saved successfully")
        except Exception as e:
            logging.error(f"Could not save config: {e}")

    def register_callback(self, key: str, callback: Callable):
        """Register callback for configuration changes."""
        self.callbacks[key] = callback

    def update_config(self, key: str, value: Any):
        """Update configuration value and trigger callback."""
        old_value = self.config.get(key)
        self.config[key] = value

        if key in self.callbacks:
            self.callbacks[key](old_value, value)

        self.save_config()
        logging.info(f"Config updated: {key} = {value}")

    def handle_input(self, event: pygame.event.Event) -> bool:
        """Handle keyboard input for configuration editing."""
        if event.type == pygame.KEYDOWN:
            if self.editing:
                if event.key == pygame.K_RETURN:
                    self._apply_edit()
                    return True
                elif event.key == pygame.K_ESCAPE:
                    self.editing = False
                    self.edit_value = ""
                    return True
                elif event.key == pygame.K_BACKSPACE:
                    self.edit_value = self.edit_value[:-1]
                    return True
                else:
                    self.edit_value += event.unicode
                    return True
            else:
                if event.key == pygame.K_UP:
                    self.selected_option = max(0, self.selected_option - 1)
                    return True
                elif event.key == pygame.K_DOWN:
                    self.selected_option = min(
                        len(self.config) - 1, self.selected_option + 1)
                    return True
                elif event.key == pygame.K_RETURN:
                    self._start_edit()
                    return True

        return False

    def _start_edit(self):
        """Start editing selected configuration option."""
        keys = list(self.config.keys())
        if self.selected_option < len(keys):
            key = keys[self.selected_option]
            self.editing = True
            self.edit_value = str(self.config[key])

    def _apply_edit(self):
        """Apply the edited value."""
        keys = list(self.config.keys())
        if self.selected_option < len(keys):
            key = keys[self.selected_option]

            try:
                # Try to convert to appropriate type
                original_type = type(self.config[key])
                if original_type == bool:
                    new_value = self.edit_value.lower() in ('true', '1', 'yes', 'on')
                elif original_type == int:
                    new_value = int(self.edit_value)
                elif original_type == float:
                    new_value = float(self.edit_value)
                else:
                    new_value = self.edit_value

                self.update_config(key, new_value)

            except ValueError:
                logging.warning(f"Invalid value for {key}: {self.edit_value}")

        self.editing = False
        self.edit_value = ""

    def render_config_panel(self, surface: pygame.Surface, x: int, y: int, width: int, height: int):
        """Render configuration panel."""
        # Background
        panel_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(surface, (0, 0, 0, 180), panel_rect)
        pygame.draw.rect(surface, (100, 100, 100), panel_rect, 2)

        # Title
        title_text = self.font_large.render(
            "⚙️ SERVER CONFIG", True, (255, 255, 0))
        surface.blit(title_text, (x + 10, y + 10))

        current_y = y + 40

        # Configuration options
        for i, (key, value) in enumerate(self.config.items()):
            # Highlight selected option
            if i == self.selected_option:
                highlight_rect = pygame.Rect(
                    x + 5, current_y - 2, width - 10, 20)
                pygame.draw.rect(surface, (50, 50, 100), highlight_rect)

            # Display key
            key_text = self.font_medium.render(
                f"{key}:", True, (255, 255, 255))
            surface.blit(key_text, (x + 10, current_y))

            # Display value (or edit field)
            if self.editing and i == self.selected_option:
                value_str = self.edit_value + "|"  # Cursor
                color = (255, 255, 0)
            else:
                value_str = str(value)
                color = (200, 200, 200)

            value_text = self.font_medium.render(value_str, True, color)
            surface.blit(value_text, (x + 150, current_y))

            current_y += 25

        # Instructions
        if self.editing:
            instruction = "ENTER: Apply | ESC: Cancel"
        else:
            instruction = "↑↓: Navigate | ENTER: Edit"

        instruction_text = self.font_small.render(
            instruction, True, (150, 150, 150))
        surface.blit(instruction_text, (x + 10, y + height - 25))
