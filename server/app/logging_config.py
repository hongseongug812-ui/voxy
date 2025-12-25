"""
Logging Configuration
Structured logging with timing metrics.
"""
import logging
import time
from functools import wraps
from typing import Callable, Any
from contextlib import contextmanager


# Configure logging format
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.INFO):
    """Setup logging configuration."""
    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT
    )
    
    # Reduce noise from third-party libraries
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("websockets").setLevel(logging.WARNING)


class LatencyLogger:
    """Logger for tracking event processing latency."""
    
    def __init__(self, logger: logging.Logger, session_id: str = ""):
        self.logger = logger
        self.session_id = session_id
        self.timings: dict[str, float] = {}
        self.start_time: float = 0
    
    def start(self):
        """Start timing."""
        self.start_time = time.perf_counter()
        self.timings = {}
    
    def mark(self, stage: str):
        """Mark a timing checkpoint."""
        elapsed = (time.perf_counter() - self.start_time) * 1000  # ms
        self.timings[stage] = elapsed
    
    def log_summary(self, event_type: str = "audio_chunk"):
        """Log timing summary."""
        if not self.timings:
            return
        
        total = self.timings.get("total", self.timings.get(list(self.timings.keys())[-1], 0))
        
        stages = " → ".join([f"{k}:{v:.1f}ms" for k, v in self.timings.items()])
        
        sid = self.session_id[:8] if self.session_id else "unknown"
        self.logger.info(f"[{sid}] {event_type} | {stages} | total:{total:.1f}ms")
    
    @contextmanager
    def track(self, stage: str):
        """Context manager for tracking a stage."""
        yield
        self.mark(stage)


class MetricsCollector:
    """Collects and logs metrics."""
    
    def __init__(self):
        self.logger = logging.getLogger("metrics")
        self._counters: dict[str, int] = {}
        self._timings: dict[str, list[float]] = {}
    
    def increment(self, metric: str, value: int = 1):
        """Increment a counter."""
        self._counters[metric] = self._counters.get(metric, 0) + value
    
    def record_timing(self, metric: str, value_ms: float):
        """Record a timing value."""
        if metric not in self._timings:
            self._timings[metric] = []
        self._timings[metric].append(value_ms)
        
        # Keep only last 1000 values
        if len(self._timings[metric]) > 1000:
            self._timings[metric] = self._timings[metric][-1000:]
    
    def get_avg_timing(self, metric: str) -> float:
        """Get average timing for a metric."""
        values = self._timings.get(metric, [])
        return sum(values) / len(values) if values else 0
    
    def log_stats(self):
        """Log current stats."""
        self.logger.info(f"Counters: {self._counters}")
        for metric, values in self._timings.items():
            if values:
                avg = sum(values) / len(values)
                self.logger.info(f"Timing {metric}: avg={avg:.1f}ms, count={len(values)}")


# Global metrics collector
metrics = MetricsCollector()


def log_timing(func: Callable) -> Callable:
    """Decorator to log function execution time."""
    @wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        start = time.perf_counter()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            logger = logging.getLogger(func.__module__)
            logger.debug(f"{func.__name__} took {elapsed:.1f}ms")
    return wrapper
