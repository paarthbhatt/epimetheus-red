"""Mechanism attribution: validate + explain failure-class assignments."""
from .taxonomy import FAILURE_CLASSES, describe


def normalize_classes(classes):
    """Keep only known taxonomy classes."""
    if not classes:
        return []
    return [c for c in classes if c in FAILURE_CLASSES]


def explain(classes):
    return {c: describe(c) for c in normalize_classes(classes)}
