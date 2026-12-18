from .iterative import binary_search_iterative
from .recursive import binary_search_recursive

ALGORITHMS = {
    "iterative": binary_search_iterative,
    "recursive": binary_search_recursive,
}

__all__ = ["binary_search_iterative", "binary_search_recursive", "ALGORITHMS"]
