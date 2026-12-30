"""Reads the pin settings and the highest clock of the SD card out of the built SPL. It runs the machine code on the model of spl_dram.py. Used by
check_built_limits.py. Needs nothing but Python.

The SPL takes nothing about the card from a device tree: it sets PF0 to PF5 and its clock in code (board/sunxi/board.c, drivers/mmc/sunxi_mmc.c).
Both come before the first access to the card, there the model stops. Each function is run twice, with the registers of port F all 0 and all 1 at the start. A field that differs afterwards was never set.
"""
import struct

import spl_dram

PORT_F = 0x0300b000 + 5 * 0x24                    # H616 manual p703: configuration at 0, drive at 0x14, pulls at 0x1c
CONFIG, DRIVE, PULL = PORT_F, PORT_F + 0x14, PORT_F + 0x1c
F_MIN = 400000                                    # struct mmc_config: f_min and behind it f_max, 32 bits each


class Pins(spl_dram.Cpu):
    """Follows every call, and a register of port F gives back what was written."""
    start = 0

    def names(self, first, end, base):
        return True

    def load(self, at, size):
        if at in (CONFIG, DRIVE, PULL) and size == 4:
            return self.regs.get(at, self.start)
        return super().load(at, size)

    def step(self, w, here):
        if w & 0xff600000 != 0x9b200000:
            return super().step(w, here)
        a, b, c = self.get(w >> 5 & 31, 0), self.get(w >> 16 & 31, 0), self.get(w >> 10 & 31)      # SMADDL, SMSUBL, UMADDL, UMSUBL (SMULL, UMULL)
        if None in (a, b, c):
            return self.put(w & 31, None)
        if not w >> 23 & 1:
            a, b = spl_dram.signed(a, 32), spl_dram.signed(b, 32)
        self.put(w & 31, c + (-a * b if w >> 15 & 1 else a * b))


def clocks(memory):
    """Every f_max that stands behind an f_min of 400 kHz."""
    low = struct.pack("<I", F_MIN)
    for at, byte in memory.items():
        if byte == low[0] and all(memory.get(at + i) == b for i, b in enumerate(low)):
            high = [memory.get(at + 4 + i) for i in range(4)]
            yield None if None in high else int.from_bytes(bytes(high), "little")


def settings(code):
    """({pin: (function, level, pull)}, highest clock in Hz). Raises Unreadable if the SPL does not set them all, or sets them in two ways."""
    found, cpu = set(), Pins(code)
    for first, _ in cpu.bodies():
        ends = []
        for start in (0, 0xffffffff):
            cpu.start = start
            try:
                cpu.run(first, (), {})
            except spl_dram.Unreadable:                                                  # the driver goes on with what the model does not know (heap, timers)
                pass                                                                     # what was set up to there counts, if it is all there
            hz = set(clocks(cpu.memory))
            if len(hz) != 1 or None in hz or not {CONFIG, DRIVE, PULL} <= cpu.regs.keys() or None in (cpu.regs[r] for r in (CONFIG, DRIVE, PULL)):
                break
            ends.append((tuple((cpu.regs[CONFIG] >> 4 * n & 15, cpu.regs[DRIVE] >> 2 * n & 3, cpu.regs[PULL] >> 2 * n & 3) for n in range(6)), *hz))
        if len(ends) == 2:
            if ends[0] != ends[1]:
                raise spl_dram.Unreadable("it does not set all of PF0 to PF5")
            found.add(ends[0])
    if len(found) != 1:
        raise spl_dram.Unreadable(f"{len(found)} ways to set the port of the card found, wanted 1")
    (pins, hz), = found
    return {f"PF{n}": p for n, p in enumerate(pins)}, hz
