"""EmotionSim - Multi-Agent Simulation System"""
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("emotionsim")
except PackageNotFoundError:  # running from a source tree that was never installed
    __version__ = "unknown"
