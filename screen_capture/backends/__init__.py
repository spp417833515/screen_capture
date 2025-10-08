"""
Screen capture backends
"""

from .dxgi import DXGIBackend
from .gdi import GDIBackend

__all__ = ['DXGIBackend', 'GDIBackend']
