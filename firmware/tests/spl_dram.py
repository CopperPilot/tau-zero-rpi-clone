"""Reads the DRAM settings out of the built SPL: runs the machine code of the DRAM set-up on a small model of the CPU and records what it writes to the
registers of the DRAM controller and its PHY. Used by check_built_limits.py. Needs nothing but Python.

The SPL holds the settings of boot0 for several modes and picks one while it runs (DRAM type, TPR2), so searching for constants is not enough. The model
starts the function that sends the mode registers, with the parameters stored in the SPL, and stops after the fourth one (MR3). It knows no hardware:
what a register returns is unknown, and an unknown value that decides a jump, or an instruction the model does not know, is an error, never a guess.
Functions that do not touch the controller (delays, waiting for a bit) are passed over.
"""
import struct

CTL, PHY, REGISTERS = 0x047fb000, 0x04800000, range(0x01000000, 0x10000000)
MRCTRL0, MRCTRL1 = CTL + 0x10, CTL + 0x14
LOAD = 0x20000                                    # SRAM address of the SPL file on the H616
CONFIG_AT, STACK = 0x800000000, 0x900000000       # places of the model, no real addresses
X, W32 = (1 << 64) - 1, (1 << 32) - 1
STEPS = 100000


class Unreadable(ValueError):
    pass


def signed(value, bits):
    return value - (1 << bits) if value >> bits - 1 & 1 else value


def ones(n, immr, imms, size):
    """The constant of a logical instruction."""
    length = (n << 6 | ~imms & 63).bit_length() - 1
    if length < 1:
        raise Unreadable("damaged constant")
    unit = 1 << length
    s, r = imms & unit - 1, immr & unit - 1
    part = (1 << s + 1) - 1
    part = (part >> r | part << unit - r) & (1 << unit) - 1
    return sum(part << i for i in range(0, size, unit))


class Cpu:
    def __init__(self, code):
        self.code, self.words = code, struct.unpack(f"<{len(code) // 4}I", code[:len(code) // 4 * 4])
        starts = {i + signed(w & 0x3ffffff, 26) for i, w in enumerate(self.words) if w >> 26 == 0b100101}
        self.starts = sorted(s for s in starts if 0 <= s < len(self.words))

    def bodies(self):
        """(first, end) of every function that is called, in words."""
        return zip(self.starts, [*self.starts[1:], len(self.words)])

    def names(self, first, end, base):
        """Does the function form addresses of this register block? (MOVK Xn, #base >> 16, LSL #16)"""
        return any(w & 0xffffffe0 == 0xf2a00000 | base >> 16 << 5 for w in self.words[first:end])

    def run(self, first, args, memory):
        """Runs one function: self.regs = {register: last value}, self.modes = [(mode register, value)]."""
        self.x, self.sp, self.flags = [None] * 31, STACK, None
        self.x[:len(args)] = args
        self.memory, self.regs, self.modes, self.pc = dict(memory), {}, [], first
        inside = {s: self.names(s, e, CTL & ~0xffff) for s, e in self.bodies()}
        back = []
        for _ in range(STEPS):
            if not 0 <= self.pc < len(self.words):
                raise Unreadable("left the SPL")
            word, here = self.words[self.pc], self.pc
            self.pc += 1
            if word >> 26 == 0b100101:                                                     # BL
                target = here + signed(word & 0x3ffffff, 26)
                if inside.get(target):
                    back.append(self.pc)
                    self.pc = target
                else:
                    self.x[:19], self.x[30], self.flags = [None] * 19, None, None          # a call keeps x19 to x29
            elif word == 0xd65f03c0:                                                       # RET
                if not back:
                    return
                self.pc = back.pop()
            else:
                self.step(word, here)
            if len(self.modes) == 4:
                return
        raise Unreadable("does not end")

    def get(self, n, wide=1, stack=False):
        value = (self.sp if stack else 0) if n == 31 else self.x[n]
        return value if value is None or wide else value & W32

    def put(self, n, value, wide=1, stack=False):
        value = None if value is None else value & (X if wide else W32)
        if n != 31:
            self.x[n] = value
        elif stack:
            self.sp = value

    def load(self, at, size):
        if at is None:
            raise Unreadable("reads from an unknown address")
        if at in REGISTERS:
            return None
        found = [self.memory.get(at + i, self.code[at - LOAD + i] if 0 <= at - LOAD + i < len(self.code) else None) for i in range(size)]
        return None if None in found else int.from_bytes(bytes(found), "little")

    def store(self, at, size, value):
        if at is None:
            raise Unreadable("writes to an unknown address")
        if at in REGISTERS:
            self.regs[at] = value if size == 4 else None
            if at == MRCTRL0:
                if value is None:
                    raise Unreadable("unknown command to the DRAM")
                self.modes.append((value >> 12 & 15, self.regs.get(MRCTRL1)))
            return
        for i in range(size):
            self.memory[at + i] = None if value is None else value >> 8 * i & 255

    def holds(self, cond):
        if cond >= 14:
            return True
        if self.flags is None:
            raise Unreadable("an unknown value decides the way")
        n, z, c, v = self.flags
        return [z, c, n, v, c and not z, n == v, n == v and not z][cond >> 1] != (cond & 1)

    def add(self, a, b, carry, wide, set_flags):
        if a is None or b is None:
            if set_flags:
                self.flags = None
            return None
        bits = 64 if wide else 32
        mask = (1 << bits) - 1
        total = (a & mask) + (b & mask) + carry
        if set_flags:
            exact = signed(a & mask, bits) + signed(b & mask, bits) + carry
            self.flags = (bool(total >> bits - 1 & 1), not total & mask, bool(total >> bits), signed(total & mask, bits) != exact)
        return total & mask

    @staticmethod
    def shift(value, kind, by, wide):
        bits = 64 if wide else 32
        if value is None or by is None:
            return None
        by %= bits
        return (value << by, value >> by, signed(value, bits) >> by, value >> by | value << bits - by)[kind] & (1 << bits) - 1

    def step(self, w, here):
        d, n, m, wide = w & 31, w >> 5 & 31, w >> 16 & 31, w >> 31
        bits, get, put = 64 if wide else 32, self.get, self.put
        jump = lambda off: setattr(self, "pc", here + off)
        if w & 0xfffff000 in (0xd5033000, 0xd5032000):                                     # barriers, NOP
            return
        if w >> 26 == 0b000101:                                                            # B
            return jump(signed(w & 0x3ffffff, 26))
        if w & 0xff000010 == 0x54000000:                                                   # B.cond
            return jump(signed(w >> 5 & 0x7ffff, 19)) if self.holds(w & 15) else None
        if w >> 25 & 63 in (0b011010, 0b011011):                                           # CBZ, CBNZ, TBZ, TBNZ
            value, bit = get(d, wide if w >> 25 & 1 == 0 else 1), w >> 24 & 1
            if value is None:
                raise Unreadable("an unknown value decides the way")
            if w >> 25 & 1:
                value, off = value >> (wide << 5 | w >> 19 & 31) & 1, signed(w >> 5 & 0x3fff, 14)
            else:
                off = signed(w >> 5 & 0x7ffff, 19)
            return jump(off) if bool(value) == bool(bit) else None
        if w >> 24 & 31 == 0b10000:                                                        # ADR, ADRP
            off = signed((w >> 5 & 0x7ffff) << 2 | w >> 29 & 3, 21)
            at = LOAD + 4 * here
            return put(d, (at & ~0xfff) + (off << 12) if wide else at + off)
        if w >> 23 & 63 == 0b100101 and w >> 29 & 3 != 1:                                  # MOVN, MOVZ, MOVK
            kind, by, value = w >> 29 & 3, 16 * (w >> 21 & 3), w >> 5 & 0xffff
            old = get(d, wide)
            return put(d, ~(value << by) if kind == 0 else value << by if kind == 2 else None if old is None else old & ~(0xffff << by) | value << by, wide)
        if w >> 24 & 31 in (0b10001, 0b01011):                                             # ADD, SUB
            minus, flags = w >> 30 & 1, w >> 29 & 1
            if w >> 24 & 31 == 0b10001:
                a, b, plain = get(n, wide, True), (w >> 10 & 0xfff) << (12 if w >> 22 & 1 else 0), True
            elif w >> 21 & 1:
                part, b = w >> 13 & 7, get(m)
                if b is not None:
                    size = 8 << (part & 3)
                    b = (signed(b & (1 << size) - 1, size) if part & 4 else b & (1 << size) - 1) << (w >> 10 & 7)
                a, plain = get(n, wide, True), True
            else:
                a, b, plain = get(n, wide), self.shift(get(m, wide), w >> 22 & 3, w >> 10 & 63, wide), False
            return put(d, self.add(a, None if b is None else ~b if minus else b, minus, wide, flags), wide, plain and not flags)
        if w >> 23 & 63 == 0b100100 or w >> 24 & 31 == 0b01010:                            # AND, ORR, EOR, ANDS
            kind, a = w >> 29 & 3, get(n, wide)
            if w >> 28 & 1:
                b = ones(w >> 22 & 1, w >> 16 & 63, w >> 10 & 63, bits)
            else:
                b = self.shift(get(m, wide), w >> 22 & 3, w >> 10 & 63, wide)
                b = None if b is None else ~b & (1 << bits) - 1 if w >> 21 & 1 else b
            value = 0 if kind in (0, 3) and 0 in (a, b) else None if a is None or b is None else (a & b, a | b, a ^ b, a & b)[kind]
            if kind == 3:
                self.flags = None if value is None else (bool(value >> bits - 1), not value, False, False)
            return put(d, value, wide, bool(w >> 28 & 1) and kind != 3)
        if w >> 23 & 63 == 0b100110:                                                       # SBFM, BFM, UBFM
            kind, r, s, a, old = w >> 29 & 3, w >> 16 & 63, w >> 10 & 63, get(n, wide), get(d, wide)
            if a is None or kind == 1 and old is None:
                return put(d, None)
            size, at = (s - r + 1, 0) if s >= r else (s + 1, bits - r)
            part = (a >> (r if s >= r else 0)) & (1 << size) - 1
            if kind == 1:
                return put(d, old & ~((1 << size) - 1 << at) | part << at, wide)
            return put(d, (signed(part, size) if kind == 0 else part) << at, wide)
        if w & 0x7fa00000 == 0x13800000:                                                   # EXTR
            a, b, by = get(n, wide), get(m, wide), w >> 10 & 63
            return put(d, None if a is None or b is None else (a << bits | b) >> by, wide)
        if w >> 21 & 255 == 0b11010100 and not w >> 29 & 1:                                # CSEL, CSINC, CSINV, CSNEG
            if self.holds(w >> 12 & 15):
                return put(d, get(n, wide), wide)
            value = get(m, wide)
            if value is not None:
                value = (~value if w >> 30 & 1 else value) + (w >> 10 & 1)
            return put(d, value, wide)
        if w >> 21 & 255 == 0b11010010 and w >> 29 & 1:                                    # CCMN, CCMP
            if not self.holds(w >> 12 & 15):
                self.flags = tuple(bool(w >> i & 1) for i in (3, 2, 1, 0))
                return
            b, minus = m if w >> 11 & 1 else get(m, wide), w >> 30 & 1
            self.add(get(n, wide), None if b is None else ~b if minus else b, minus, wide, True)
            return
        if w & 0x7fe00000 == 0x1ac00000 and w >> 10 & 63 in (2, 3, 8, 9, 10, 11):          # UDIV, SDIV, shifts by a register
            a, b, kind = get(n, wide), get(m, wide), w >> 10 & 63
            if kind >= 8:
                return put(d, self.shift(a, kind - 8, b, wide), wide)
            if a is None or b is None:
                return put(d, None)
            if kind == 3:
                a, b = signed(a, bits), signed(b, bits)
            return put(d, 0 if not b else abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1), wide)
        if w & 0x7fe00000 == 0x1b000000:                                                   # MADD, MSUB
            a, b, c = get(n, wide), get(m, wide), get(w >> 10 & 31, wide)
            return put(d, None if None in (a, b, c) else c + (-a * b if w >> 15 & 1 else a * b), wide)
        if w >> 25 & 31 == 0b10100 and w >> 30 in (0, 2):                                  # LDP, STP
            size, form, off, other = 8 if wide else 4, w >> 23 & 3, signed(w >> 15 & 127, 7), w >> 10 & 31
            base = get(n, 1, True)
            if base is None:
                raise Unreadable("uses an unknown address")
            moved = base + off * size
            for i, r in enumerate((d, other)):
                at = (base if form == 1 else moved) + i * size
                put(r, self.load(at, size), wide) if w >> 22 & 1 else self.store(at, size, get(r, wide))
            return put(n, moved, 1, True) if form & 1 else None
        if w >> 27 & 7 == 0b111 and not w >> 26 & 1:                                       # LDR, STR and the like
            size, kind, base = 1 << (w >> 30), w >> 22 & 3, get(n, 1, True)
            if w >> 30 == 3 and kind >= 2:
                raise Unreadable("unknown instruction")
            after = None
            if w >> 24 & 1:
                at = None if base is None else base + (w >> 10 & 0xfff) * size
            elif w >> 24 & 3 == 0 and w >> 21 & 1 == 0 and w >> 10 & 3 != 2:
                form = w >> 10 & 3
                moved = None if base is None else base + signed(w >> 12 & 511, 9)
                at, after = base if form == 1 else moved, moved if form else None
            elif w >> 21 & 1 and w >> 10 & 3 == 2:
                off, part = get(m), w >> 13 & 7
                if off is not None and part in (2, 6):
                    off = signed(off & W32, 32) if part == 6 else off & W32
                at = None if base is None or off is None else base + (off << (w >> 30 if w >> 12 & 1 else 0)) & X
            else:
                raise Unreadable("unknown instruction")
            if kind == 0:
                self.store(at, size, get(d))
            else:
                value = self.load(at, size)
                put(d, signed(value, 8 * size) if kind >= 2 and value is not None else value, kind != 3)
            if after is not None:
                put(n, after, 1, True)
            return
        raise Unreadable(f"unknown instruction {w:08x} at {4 * here:#x}")


def parameters(code, cfg):
    """Address of struct dram_para: clock, type, DX ODT, DX drive and CA drive as in the configuration."""
    want = struct.pack("<5I", *(int(cfg.get(f"CONFIG_{k}", "0"), 0) if isinstance(k, str) else k for k in
                                ("DRAM_CLK", 3, "DRAM_SUNXI_DX_ODT", "DRAM_SUNXI_DX_DRI", "DRAM_SUNXI_CA_DRI")))
    if code.count(want) != 1:
        raise Unreadable(f"the DRAM parameters of the configuration are in it {code.count(want)} times")
    return LOAD + code.index(want)


def settings(code, cfg):
    """{register: value} and {mode register: value} as the SPL sets them for one 4 Gb x16 part."""
    chip = {CONFIG_AT + i: b for i, b in enumerate((10, 15, 1, 0))}          # struct dram_config: columns, rows, ranks, 32 bits wide
    para, cpu, found, why = parameters(code, cfg), Cpu(code), [], []
    for first, end in cpu.bodies():
        if not cpu.names(first, end, PHY) or not cpu.names(first, end, CTL & ~0xffff):
            continue
        try:
            cpu.run(first, (para, CONFIG_AT), chip)
        except Unreadable as exc:
            why.append(str(exc))
            continue
        if len(cpu.modes) == 4:
            found.append((cpu.regs, dict(cpu.modes)))
    if len(found) != 1:
        raise Unreadable(f"{len(found)} functions send the four mode registers" + "".join(f"; {w}" for w in why))
    return found[0]
