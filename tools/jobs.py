"""Bound concurrent font jobs on developer machines and smaller CI runners."""
import os


def workers():
    available = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    return min(6, available)
