"""Public static analysis API for DjangoVista."""
from .graph import build_graph
from .schemas import GraphSchema

__version__ = '0.1.1'
__all__ = ['build_graph', 'GraphSchema', '__version__']
