"""Reads the CPU clocks out of the built SPL. It runs the machine code on the model of spl_dram.py. Used by check_built_limits.py. Needs nothing but Python.

The SPL starts the CPU PLL at a low clock, sets the core voltage and then goes to CONFIG_SYS_CLK_FREQ (arch/arm/mach-sunxi/clock_sun50i_h6.c, board/sunxi/board.c).
If the supply chip does not answer, it stays at the low clock. One function writes the PLL, with the factor in w0. Every jump to it is followed back to the
constant it brings. A jump whose value is no constant is an error, never a guess. Not seen: a jump through a pointer (the real SPL has none to this function).
The order of the clocks is not read, only which there are.
Not seen either: a second function that writes the PLL behind a point where the model stops, such as an instruction it does not know or a jump that an unknown
value decides. Most functions of the SPL stop early, so that is no error here.
"""
import spl_dram

PLL_CPUX, LOCK, OSC_HZ = 0x03001000, 1 << 28, 24000000      # U-Boot: CCU_H6_PLL1_CFG. N - 1 is in bits 8 to 15
FACTOR, DIVIDERS = 0xff00, 0x3f0003                         # M in bits 0 and 1, P in bits 16 and 17; U-Boot clears 16 to 21
RET = 0xd65f03c0


class Pll(spl_dram.Cpu):
    """The PLL register gives back what was written, and that the PLL has locked."""
    start = 0

    def load(self, at, size):
        if at == PLL_CPUX and size == 4:
            value = self.regs.get(at, self.start)
            return None if value is None else value | LOCK
        return super().load(at, size)

    def targets(self):
        """{word: [(jump, does it always jump)]}"""
        found = {}
        for i, w in enumerate(self.words):
            if w >> 26 in (0b100101, 0b000101):                                            # BL, B
                off = w & 0x3ffffff, 26
            elif w & 0xff000010 == 0x54000000 or w >> 25 & 63 == 0b011010:                 # B.cond, CBZ, CBNZ
                off = w >> 5 & 0x7ffff, 19
            elif w >> 25 & 63 == 0b011011:                                                 # TBZ, TBNZ
                off = w >> 5 & 0x3fff, 14
            else:
                continue
            found.setdefault(i + spl_dram.signed(*off), []).append((i, w >> 26 in (0b100101, 0b000101)))
        return found

    def ends(self, i):
        """Is this word a jump of any kind?"""
        w = self.words[i]
        return w >> 26 in (0b100101, 0b000101) or w & 0xff000010 == 0x54000000 or w >> 26 & 31 == 0b01101 or w >> 25 & 127 == 0b1101011

    def first_argument(self, begin, end, value):
        """w0 after the instructions from begin up to end, started with this w0."""
        self.x, self.sp, self.flags, self.memory, self.regs, self.modes = [None] * 31, spl_dram.STACK, None, {}, {}, []
        self.x[0] = value
        for i in range(begin, end):
            try:
                self.step(self.words[i], i)
            except spl_dram.Unreadable:                                                    # reads or writes at an unknown address: then nothing is known
                self.x, self.sp, self.flags, self.memory = [None] * 31, None, None, {}
        return self.get(0, 0)

    def values(self, function, targets, seen=()):
        """w0 at every jump to this function."""
        jumps = targets.get(function, [])
        if function in seen or not jumps or not all(always for _, always in jumps):
            raise spl_dram.Unreadable("a jump to the CPU clock cannot be followed")
        if self.words[function - 1] != RET and self.words[function - 1] >> 26 != 0b000101:
            raise spl_dram.Unreadable("the code before a jump to the CPU clock runs on into it")
        for jump, _ in jumps:
            begin = jump
            while begin and begin not in targets and not self.ends(begin - 1):
                begin -= 1
            value = self.first_argument(begin, jump, None)
            if value is not None:
                yield value
            else:
                for given in self.values(begin, targets, (*seen, function)):
                    value = self.first_argument(begin, jump, given)
                    if value is None:
                        raise spl_dram.Unreadable("a CPU clock is not a constant")
                    yield value

    def clock(self, function, factor):
        """Hz after the function was called with this factor, whatever stood in the register."""
        ends = set()
        for self.start in (0, 0xffffffff):
            self.run(function, (factor,), {})
            ends.add(None if (value := self.regs.get(PLL_CPUX)) is None else value & (FACTOR | DIVIDERS))
        value = ends.pop()
        if ends or value is None or value & DIVIDERS:
            raise spl_dram.Unreadable("the PLL of the CPU is not set in full")
        return ((value >> 8) + 1) * OSC_HZ


def clocks(code):
    """Every CPU clock in Hz the SPL sets, lowest first. Raises Unreadable if that is not certain."""
    cpu, setters = Pll(code), []
    for first, _ in cpu.bodies():
        try:
            cpu.run(first, (), {})
        except spl_dram.Unreadable:                                                        # what it wrote up to there counts
            pass
        if PLL_CPUX in cpu.regs:
            setters.append(first)
    if len(setters) != 1:
        raise spl_dram.Unreadable(f"{len(setters)} functions that set the PLL of the CPU found, wanted 1")
    return sorted({cpu.clock(setters[0], factor) for factor in cpu.values(setters[0], cpu.targets())})
