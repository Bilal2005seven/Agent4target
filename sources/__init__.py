from .base import BaseCollector
from .open_targets import OpenTargetsCollector
from .string_db import StringDBCollector
from .dgidb import DGIdbCollector
from .pharos import PharosCollector
from .depmap import DepMapCollector

__all__ = [
    "BaseCollector",
    "OpenTargetsCollector",
    "StringDBCollector",
    "DGIdbCollector",
    "PharosCollector",
    "DepMapCollector",
]
