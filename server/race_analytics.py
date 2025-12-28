"""
Real-time race analytics and statistics.
"""

import time
import logging
from collections import defaultdict, deque
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass, field


@dataclass
class LapTime:
    """Represents a completed lap time."""
    player_id: int
    lap_number: int
    time: float
    checkpoints_time: List[float] = field(default_factory=list)
    average_speed: float = 0.0
    max_speed: float = 0.0


@dataclass
class RaceEvent:
    """Represents a race event."""
    timestamp: float
    event_type: str  # 'checkpoint', 'collision', 'lap_complete', 'race_start', 'race_finish'
    player_id: int
    data: Dict[str, Any] = field(default_factory=dict)


class RaceAnalytics:
    """Real-time race analytics system."""

    def __init__(self):
        self.race_start_time = None
        self.race_events: List[RaceEvent] = []
        self.player_lap_times: Dict[int, List[LapTime]] = defaultdict(list)
        self.player_speeds: Dict[int, deque] = defaultdict(
            lambda: deque(maxlen=100))
        self.checkpoint_times: Dict[int, Dict[int, float]] = defaultdict(dict)
        self.collision_count: Dict[int, int] = defaultdict(int)

        # Performance tracking
        self.best_lap_time = float('inf')
        self.best_lap_player = None
        self.fastest_speed = 0.0
        self.fastest_speed_player = None

    def start_race(self):
        """Start race analytics tracking."""
        self.race_start_time = time.time()
        self._add_event('race_start', 0, {'timestamp': self.race_start_time})
        logging.info("🏁 Race analytics started")

    def end_race(self):
        """End race analytics tracking."""
        if self.race_start_time:
            race_duration = time.time() - self.race_start_time
            self._add_event('race_finish', 0, {'duration': race_duration})
            logging.info(
                f"🏁 Race analytics ended - Duration: {race_duration:.2f}s")

    def record_checkpoint(self, player_id: int, checkpoint_id: int):
        """Record checkpoint passage."""
        current_time = time.time()
        if self.race_start_time:
            race_time = current_time - self.race_start_time
            self.checkpoint_times[player_id][checkpoint_id] = race_time

            self._add_event('checkpoint', player_id, {
                'checkpoint_id': checkpoint_id,
                'race_time': race_time
            })

    def record_lap_completion(self, player_id: int, lap_number: int, lap_time: float):
        """Record lap completion."""
        # Calculate checkpoint times for this lap
        checkpoint_times = []
        for i in range(8):  # Assuming 8 checkpoints
            if i in self.checkpoint_times[player_id]:
                checkpoint_times.append(self.checkpoint_times[player_id][i])

        # Calculate speeds
        speeds = list(self.player_speeds[player_id])
        avg_speed = sum(speeds) / len(speeds) if speeds else 0
        max_speed = max(speeds) if speeds else 0

        lap_time_obj = LapTime(
            player_id=player_id,
            lap_number=lap_number,
            time=lap_time,
            checkpoints_time=checkpoint_times.copy(),
            average_speed=avg_speed,
            max_speed=max_speed
        )

        self.player_lap_times[player_id].append(lap_time_obj)

        # Update best lap
        if lap_time < self.best_lap_time:
            self.best_lap_time = lap_time
            self.best_lap_player = player_id

        self._add_event('lap_complete', player_id, {
            'lap_number': lap_number,
            'lap_time': lap_time,
            'avg_speed': avg_speed,
            'max_speed': max_speed
        })

        # Clear checkpoint times for next lap
        self.checkpoint_times[player_id].clear()

    def record_collision(self, player_id: int):
        """Record collision event."""
        self.collision_count[player_id] += 1
        self._add_event('collision', player_id, {
            'total_collisions': self.collision_count[player_id]
        })

    def update_player_speed(self, player_id: int, speed: float):
        """Update player speed tracking."""
        self.player_speeds[player_id].append(speed)

        if speed > self.fastest_speed:
            self.fastest_speed = speed
            self.fastest_speed_player = player_id

    def get_leaderboard(self) -> List[Tuple[int, float]]:
        """Get current leaderboard based on best lap times."""
        leaderboard = []
        for player_id, lap_times in self.player_lap_times.items():
            if lap_times:
                best_lap = min(lap_times, key=lambda x: x.time)
                leaderboard.append((player_id, best_lap.time))

        return sorted(leaderboard, key=lambda x: x[1])

    def get_player_stats(self, player_id: int) -> Dict[str, Any]:
        """Get comprehensive stats for a player."""
        lap_times = self.player_lap_times[player_id]
        speeds = list(self.player_speeds[player_id])

        stats = {
            'total_laps': len(lap_times),
            'best_lap': min(lap_times, key=lambda x: x.time).time if lap_times else None,
            'average_lap': sum(lt.time for lt in lap_times) / len(lap_times) if lap_times else None,
            'total_collisions': self.collision_count[player_id],
            'average_speed': sum(speeds) / len(speeds) if speeds else 0,
            'max_speed': max(speeds) if speeds else 0,
            'consistency': self._calculate_consistency(lap_times)
        }

        return stats

    def get_race_summary(self) -> Dict[str, Any]:
        """Get comprehensive race summary."""
        if not self.race_start_time:
            return {}

        current_time = time.time()
        race_duration = current_time - self.race_start_time

        summary = {
            'race_duration': race_duration,
            'total_events': len(self.race_events),
            'participating_players': len(self.player_lap_times),
            'best_lap_time': self.best_lap_time if self.best_lap_time != float('inf') else None,
            'best_lap_player': self.best_lap_player,
            'fastest_speed': self.fastest_speed,
            'fastest_speed_player': self.fastest_speed_player,
            'total_collisions': sum(self.collision_count.values()),
            'leaderboard': self.get_leaderboard()
        }

        return summary

    def _add_event(self, event_type: str, player_id: int, data: Dict[str, Any]):
        """Add an event to the analytics log."""
        event = RaceEvent(
            timestamp=time.time(),
            event_type=event_type,
            player_id=player_id,
            data=data
        )
        self.race_events.append(event)

    def _calculate_consistency(self, lap_times: List[LapTime]) -> float:
        """Calculate consistency score (lower is more consistent)."""
        if len(lap_times) < 2:
            return 0.0

        times = [lt.time for lt in lap_times]
        avg_time = sum(times) / len(times)
        variance = sum((t - avg_time) ** 2 for t in times) / len(times)

        return variance ** 0.5  # Standard deviation
