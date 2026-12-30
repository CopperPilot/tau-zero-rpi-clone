"""More time for the KiCad process that reads which pads are joined.

rea_hardware.rail_islands stops it after 120 s. On a loaded computer a refill with one thread takes longer: in the release run of layout h9 this
stopped test_sd_lengths_of_the_soc_layout_guide and the local routes of board.prototype ("local_power not measured").
The 120 s say nothing about the board. A process that also passes SECONDS is stopped as before, and the check fails.
"""
import subprocess

from rea_hardware import rail_islands

SECONDS = 1800  # as release.py gives each of its commands


class _Subprocess:
    def __getattr__(self, name):
        return getattr(subprocess, name)

    @staticmethod
    def run(*args, timeout=None, **options):
        return subprocess.run(*args, timeout=max(timeout or 0, SECONDS), **options)


def use():
    """From here on, in this Python process. A second call changes nothing."""
    if rail_islands.subprocess is subprocess:
        rail_islands.subprocess = _Subprocess()
