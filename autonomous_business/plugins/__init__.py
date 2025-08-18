"""
Plugin-Based Self-Improvement system for autonomous system enhancement.
"""

from .manager import PluginManager
from .validator import PluginValidator, SecurityChecker
from .registry import PluginRegistry
from .executor import PluginExecutor

__all__ = ['PluginManager', 'PluginValidator', 'SecurityChecker', 'PluginRegistry', 'PluginExecutor']