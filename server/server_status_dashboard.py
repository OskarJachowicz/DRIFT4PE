"""
Enhanced server status dashboard with real-time metrics.
"""

import pygame
import time
import logging
from typing import Dict, List, Any
from collections import deque


class ServerStatusDashboard:
    """Advanced server status dashboard with metrics and graphs."""

    def __init__(self, screen_width: int = 400, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height

        # Performance metrics
        self.fps_history = deque(maxlen=60)  # Last 60 FPS samples
        self.player_count_history = deque(maxlen=120)  # Last 2 minutes
        self.collision_count = 0
        self.checkpoint_passes = 0

        # Server statistics
        self.server_start_time = time.time()
        self.total_connections = 0
        self.peak_players = 0

        # Font setup
        self.setup_fonts()

    def setup_fonts(self):
        """Initialize fonts for the dashboard."""
        try:
            import os
            font_path = os.path.join(os.path.dirname(os.path.dirname(
                __file__)), "assets/fonts/VCR_OSD_MONO_1.001.ttf")
            self.font_large = pygame.font.Font(font_path, 24)
            self.font_medium = pygame.font.Font(font_path, 18)
            self.font_small = pygame.font.Font(font_path, 14)
        except:
            self.font_large = pygame.font.Font(None, 24)
            self.font_medium = pygame.font.Font(None, 18)
            self.font_small = pygame.font.Font(None, 14)

    def update_metrics(self, fps: float, player_count: int):
        """Update performance metrics."""
        self.fps_history.append(fps)
        self.player_count_history.append(player_count)

        if player_count > self.peak_players:
            self.peak_players = player_count

    def render_dashboard(self, surface: pygame.Surface, players: List[Any]):
        """Render the complete dashboard."""
        # Background
        dashboard_rect = pygame.Rect(
            10, 10, self.screen_width - 20, self.screen_height - 20)
        pygame.draw.rect(surface, (0, 0, 0, 180), dashboard_rect)
        pygame.draw.rect(surface, (100, 100, 100), dashboard_rect, 2)

        y_pos = 25

        # Server header
        y_pos = self._render_server_header(surface, y_pos)
        y_pos += 20

        # Performance metrics
        y_pos = self._render_performance_metrics(surface, y_pos)
        y_pos += 20

        # Player statistics
        y_pos = self._render_player_stats(surface, y_pos, players)
        y_pos += 20

        # Live graphs
        y_pos = self._render_graphs(surface, y_pos)

    def _render_server_header(self, surface: pygame.Surface, y_pos: int) -> int:
        """Render server header information."""
        uptime = time.time() - self.server_start_time
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)

        header_text = self.font_large.render(
            "🚀 DRIFT4PE SERVER", True, (0, 255, 255))
        surface.blit(header_text, (20, y_pos))
        y_pos += 30

        uptime_text = self.font_medium.render(
            f"Uptime: {hours:02d}:{minutes:02d}:{seconds:02d}", True, (255, 255, 255))
        surface.blit(uptime_text, (20, y_pos))
        y_pos += 25

        status_text = self.font_medium.render(
            "Status: ✅ ONLINE", True, (0, 255, 0))
        surface.blit(status_text, (20, y_pos))

        return y_pos + 25

    def _render_performance_metrics(self, surface: pygame.Surface, y_pos: int) -> int:
        """Render performance metrics section."""
        section_title = self.font_medium.render(
            "📊 PERFORMANCE", True, (255, 255, 0))
        surface.blit(section_title, (20, y_pos))
        y_pos += 25

        # Current FPS
        current_fps = self.fps_history[-1] if self.fps_history else 0
        avg_fps = sum(self.fps_history) / \
            len(self.fps_history) if self.fps_history else 0

        fps_color = (0, 255, 0) if current_fps >= 50 else (
            255, 255, 0) if current_fps >= 30 else (255, 0, 0)
        fps_text = self.font_small.render(
            f"FPS: {current_fps:.1f} (avg: {avg_fps:.1f})", True, fps_color)
        surface.blit(fps_text, (30, y_pos))
        y_pos += 20

        # Server load indicators
        collision_text = self.font_small.render(
            f"Collisions: {self.collision_count}", True, (255, 255, 255))
        surface.blit(collision_text, (30, y_pos))
        y_pos += 20

        checkpoint_text = self.font_small.render(
            f"Checkpoint passes: {self.checkpoint_passes}", True, (255, 255, 255))
        surface.blit(checkpoint_text, (30, y_pos))

        return y_pos + 20

    def _render_player_stats(self, surface: pygame.Surface, y_pos: int, players: List[Any]) -> int:
        """Render player statistics section."""
        section_title = self.font_medium.render(
            "👥 PLAYERS", True, (255, 255, 0))
        surface.blit(section_title, (20, y_pos))
        y_pos += 25

        current_players = len(players)
        stats_text = self.font_small.render(
            f"Current: {current_players} | Peak: {self.peak_players}", True, (255, 255, 255))
        surface.blit(stats_text, (30, y_pos))
        y_pos += 20

        total_text = self.font_small.render(
            f"Total connections: {self.total_connections}", True, (255, 255, 255))
        surface.blit(total_text, (30, y_pos))
        y_pos += 25

        # Top performers
        if players:
            top_player = max(players, key=lambda p: getattr(p, 'track_pos', 0))
            leader_text = self.font_small.render(
                f"Leader: Player {top_player.id} ({getattr(top_player, 'track_pos', 0):.1f}m)", True, (0, 255, 0))
            surface.blit(leader_text, (30, y_pos))
            y_pos += 20

        return y_pos

    def _render_graphs(self, surface: pygame.Surface, y_pos: int) -> int:
        """Render live performance graphs."""
        if len(self.fps_history) < 2:
            return y_pos

        section_title = self.font_medium.render(
            "📈 LIVE GRAPHS", True, (255, 255, 0))
        surface.blit(section_title, (20, y_pos))
        y_pos += 25

        # FPS graph
        graph_rect = pygame.Rect(30, y_pos, self.screen_width - 60, 80)
        pygame.draw.rect(surface, (20, 20, 20), graph_rect)
        pygame.draw.rect(surface, (100, 100, 100), graph_rect, 1)

        # Draw FPS line
        if len(self.fps_history) > 1:
            max_fps = max(self.fps_history) if self.fps_history else 60
            points = []
            for i, fps in enumerate(self.fps_history):
                x = graph_rect.left + \
                    (i / len(self.fps_history)) * graph_rect.width
                y = graph_rect.bottom - (fps / max_fps) * graph_rect.height
                points.append((x, y))

            if len(points) > 1:
                pygame.draw.lines(surface, (0, 255, 0), False, points, 2)

        # Graph labels
        fps_label = self.font_small.render(
            "FPS History", True, (255, 255, 255))
        surface.blit(fps_label, (35, y_pos + 5))

        return y_pos + 90

    def on_collision(self):
        """Called when a collision occurs."""
        self.collision_count += 1

    def on_checkpoint_pass(self):
        """Called when a player passes a checkpoint."""
        self.checkpoint_passes += 1

    def on_player_connect(self):
        """Called when a player connects."""
        self.total_connections += 1
