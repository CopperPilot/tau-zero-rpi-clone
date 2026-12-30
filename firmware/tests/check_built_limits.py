#!/usr/bin/env python3
"""Reads the thermal limits and the SDIO pull-ups back from the BUILT firmware, not from its sources (owner decision 3 in docs/BRIEF.md, checklist R7.01
and R7.04; docs/fab/electrical/TABLES.md section 6a).

    python3 firmware/tests/check_built_limits.py [OUT_DIR] [--sums firmware/SHA256SUMS]

OUT_DIR is the output directory of build.sh. Needs nothing but Python. It confirms:
  1. the files are the recorded ones (SHA256SUMS), and the parts sit in the images: SPL and U-Boot with its device tree in the boot file, the boot
     file at 8 KiB of the card image, the checked Linux device tree in the card image;
  2. in both device trees: highest CPU clock 1008 MHz, all four CPUs slow down from 70 C through a cooling map, every thermal zone shuts down at 105 C;
  3. in both device trees: the pins of the radio's SDIO port (mmc1) have the pull-ups inside U1 on for CMD and D0 to D3. The board has none (RW1 to RW5
     are gone), and D2 low when the radio starts would switch it to gSPI;
  4. in both device trees: the ports of the card (mmc0) and the radio (mmc1) stay at 3.3 V, with no UHS mode and at most 40 MHz.
     Each of their pins is in one group of its port, with the right function, its pull-up and its drive level: the clocks at level 3, the data lines and CMD at
     level 0. TABLES.md section 9 calculates the timing with these values, the track lengths of control_paths.py rest on 50 MHz;
  5. the kernel has the drivers that act on it built in;
  6. in the machine code of the SPL: the refresh register of the DRAM controller is written once, with at most 3.9 us at the built DRAM clock;
  7. in the machine code of the SPL (spl_dram.py): the CAS latency CL and the CAS write latency CWL sent to the DRAM are a pair that its data sheet
     allows at the built DRAM clock, the controller and the PHY count with the same pair, the other DRAM timings are long enough, and CKE waits 500 us after RESET;
  8. in the machine code of the SPL (spl_card.py): the same for the card, which the SPL sets up without a device tree;
  9. in the kernel image: the HDMI driver has the parameter max_clock (linux/patches/0018) with 148.5 MHz, and the boot script does not raise it;
  10. in the U-Boot configuration and in the machine code of the SPL (spl_cpu.py): the CPU starts at 408 MHz at most and never gets more than 1008 MHz. The
     SPL sets its clock without a device tree, and it is the same SPL from card, SPI flash and USB.
It does not run the code. Whether the board really slows down in time is measured on the first board (BRINGUP.md section 11).
Exit status 0 only if everything is confirmed.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spl_card                                                                # noqa: E402
import spl_cpu                                                                 # noqa: E402
import spl_dram                                                                # noqa: E402  (python3 -I does not add this directory)

CPU_HZ, SLOW_MC, STOP_MC = 1008000000, 70000, 105000
START_HZ = 408000000                             # clock_init_safe() of U-Boot, before the core voltage is set. The SPL stays there if the AXP313A does not answer
CKE_US = 500                                     # JESD79-3, start: CKE low this long after RESET goes high (u-boot/patches/0003)
REFRESH_NS, TRFC_NS = 3900, 260                  # DDR3L from 85 to 95 C case, 4 Gb part (K4B4G1646E Rev 1.1 p44)
RFSHTMG = 0x047fb000 + 0x64                      # SUNXI_DRAM_CTL0_BASE of the H616, struct sunxi_mctl_ctl_reg
# K4B4G1646E Rev 1.1 p47, table 51 (DDR3-1866 bin), every pair that is not "Reserved": tCK in ns, from, to (below). Note 4: a reserved pair is not allowed
CL_CWL = {(5, 5): (3.0, 3.3), (6, 5): (2.5, 3.3), (7, 6): (1.875, 2.5), (8, 6): (1.875, 2.5), (9, 7): (1.5, 1.875), (10, 7): (1.5, 1.875), (11, 8): (1.25, 1.5),
          (13, 9): (1.071, 1.25)}
TAA_NS, TAA_DOWN_NS, DOWN_BINNED = 13.91, 13.125, (7, 9, 11)                   # same table, note 12: 13.125 ns for the CL of the slower bins; p4 note 3
CTL, PHY = spl_dram.CTL, spl_dram.PHY
KERNEL = ("THERMAL", "THERMAL_OF", "SUN8I_THERMAL", "CPU_THERMAL", "CPU_FREQ_THERMAL", "CPU_FREQ", "CPUFREQ_DT", "ARM_ALLWINNER_SUN50I_CPUFREQ_NVMEM",
          "THERMAL_GOV_STEP_WISE")
NO_LIMIT = 0xffffffff
HDMI_KHZ, HDMI_PARAM = 148500, b"sun8i_drm_hdmi.max_clock"                      # 1080p60, what the HDMI lines are designed for
KERNEL_AT, RELATIVE = 0xffff800080000000, 0x403                                # KIMAGE_VADDR of arm64, R_AARCH64_RELATIVE
SDIO, SDIO_PULLED = "/soc/mmc@4021000", {"PG1", "PG2", "PG3", "PG4", "PG5"}   # CMD and D0 to D3 of the AP6212. PG0 is the clock
PORTS, SD_HZ = {"card": "/soc/mmc@4020000", "radio": SDIO}, 50000000                          # SD Physical Layer 2.00 table 6-6, High Speed
PORT_HZ = 40000000                                                             # 600 MHz / 15. At 50 MHz the clock is low for less than 7 ns (TABLES.md section 9)
# function and drive-strength of each pin: 10, 20, 30, 40 in the device tree are level 0 to 3 of the H616. PF2 and PG0 are the clocks
PINS = {"card": {"PF2": ("mmc0", 40)} | {f"PF{n}": ("mmc0", 10) for n in (0, 1, 3, 4, 5)}, "radio": {"PG0": ("mmc1", 40)} | {f"PG{n}": ("mmc1", 10) for n in range(1, 6)}}
PF_SDC0, PF_UP = 2, 1                                                          # function and pull-up in the registers of port F, H616 manual p703 to 705
SPL, BOOT, UBOOT, CARD = "sunxi-spl.bin", "u-boot-sunxi-with-spl.bin", "u-boot.bin", "tau-zero-sd.img"
IMAGE, SCRIPT = "Image", "boot.scr"
TREES = {"u-boot": "sun50i-h616-tau-zero.uboot.dtb", "linux": "sun50i-h616-tau-zero.linux.dtb"}


# ---------------------------------------------------------------- device tree
def tree(blob):
    """{path: {property: bytes}} of a flattened device tree."""
    magic, _, struct_at, text_at = struct.unpack(">4I", blob[:16])
    if magic != 0xd00dfeed:
        raise ValueError("no device tree")
    def text(at):
        return blob[at:blob.index(b"\0", at)].decode()
    nodes, path, at = {}, [], struct_at
    while True:
        token, = struct.unpack_from(">I", blob, at)
        at += 4
        if token == 1:
            name = text(at)
            at += (len(name) + 4) & ~3
            path.append(name)
            nodes["/".join(path) or "/"] = {}
        elif token == 2:
            path.pop()
        elif token == 3:
            size, name = struct.unpack_from(">2I", blob, at)
            nodes["/".join(path) or "/"][text(text_at + name)] = blob[at + 8:at + 8 + size]
            at += 8 + ((size + 3) & ~3)
        elif token == 9:
            return nodes
        elif token != 4:
            raise ValueError("damaged device tree")


def cells(value):
    return list(struct.unpack(f">{len(value) // 4}I", value[:len(value) // 4 * 4]))


def words(value):
    return value.decode().rstrip("\0").split("\0")


def off(nodes, path):
    """Is this node or one above it disabled?"""
    parts = path.split("/")
    return any(words(nodes["/".join(parts[:i]) or "/"].get("status", b"okay\0"))[0] not in ("okay", "ok") for i in range(1, len(parts) + 1))


def tree_problems(nodes):
    handle = {cells(p["phandle"])[0]: path for path, p in nodes.items() if "phandle" in p}
    clocks = [struct.unpack(">Q", p["opp-hz"][:8])[0] for path, p in nodes.items()
              if "opp-hz" in p and "operating-points" in " ".join(words(nodes[path.rsplit("/", 1)[0]].get("compatible", b"\0")))]
    if max(clocks, default=0) != CPU_HZ:
        yield f"highest CPU clock {max(clocks, default=0) / 1e6:.0f} MHz, wanted {CPU_HZ / 1e6:.0f}"
    cpus = {path for path in nodes if path.startswith("/cpus/cpu@") and path.count("/") == 2}
    slow = {}
    for path, p in nodes.items():
        if not path.startswith("/thermal-zones/cpu-thermal/cooling-maps/"):
            continue
        trip = nodes.get(handle.get(cells(p.get("trip", b"\0" * 4))[0]), {})
        ways = cells(p.get("cooling-device", b""))
        for cpu, low, high in zip(ways[::3], ways[1::3], ways[2::3]):
            if words(trip.get("type", b"\0")) == ["passive"] and (low, high) == (NO_LIMIT, NO_LIMIT) and handle.get(cpu) in cpus:
                slow.setdefault(handle[cpu], []).append(cells(trip["temperature"])[0])
    if len(cpus) != 4 or set(slow) != cpus:
        yield f"{len(slow)} of {len(cpus)} CPUs are in a cooling map, wanted 4 of 4"
    for cpu, temps in sorted(slow.items()):
        if min(temps) != SLOW_MC:
            yield f"{cpu} slows down from {min(temps) / 1000:.0f} C, wanted {SLOW_MC // 1000}"
    zones = [path for path in nodes if path.startswith("/thermal-zones/") and path.count("/") == 2]
    if len(zones) < 4 or "/thermal-zones/cpu-thermal" not in zones:
        yield f"{len(zones)} thermal zones, wanted CPU, GPU, VE and DDR"
    for zone in zones:
        stop = [cells(p["temperature"])[0] for path, p in nodes.items() if path.startswith(zone + "/") and words(p.get("type", b"\0")) == ["critical"]]
        if stop != [STOP_MC]:
            yield f"{zone} shuts down at {[t // 1000 for t in stop]} C, wanted {STOP_MC // 1000}"
        sensor = handle.get(cells(nodes[zone].get("thermal-sensors", b"\0" * 4))[0])
        if off(nodes, zone) or not sensor or off(nodes, sensor):
            yield f"{zone} or its sensor is off"


def pull_problems(nodes):
    """Every pin state of mmc1 must keep the pull-ups of PG1 to PG5 on, the default state must name all five."""
    port = nodes.get(SDIO, {})
    if not port or off(nodes, SDIO):
        yield f"{SDIO} (radio) is missing or off, so nothing switches the SDIO pull-ups on"
        return
    handle = {cells(p["phandle"])[0]: path for path, p in nodes.items() if "phandle" in p}
    names = words(port.get("pinctrl-names", b"\0"))
    if "default" not in names:
        yield "mmc1 has no default pin state"
    for i, state in enumerate(names):
        pulled, bare = set(), set()
        for ref in cells(port.get(f"pinctrl-{i}", b"")):
            group = nodes.get(handle.get(ref), {})
            mine = SDIO_PULLED & set(words(group.get("pins", b"\0")))
            good = "bias-pull-up" in group and not {"bias-disable", "bias-pull-down"} & group.keys()
            (pulled if good else bare).update(mine)
        if state == "default":
            bare |= SDIO_PULLED - pulled
        if bare:
            yield f"mmc1, pin state {state}: no bias-pull-up on {', '.join(sorted(bare))}"


def speed_problems(nodes):
    """Neither SD port may be offered a UHS mode, 1.8 or 1.2 V, or a High Speed clock over 50 MHz."""
    handle = {cells(p["phandle"])[0]: path for path, p in nodes.items() if "phandle" in p}
    for name, path in PORTS.items():
        port = nodes.get(path, {})
        if not port or off(nodes, path):
            yield f"{path} ({name}) is missing or off"
            continue
        # mmc-ddr-3_3v stays, it acts on eMMC only. max-frequency under 50 MHz does slow High Speed down, see port_problems
        if fast := sorted(k for k in port if k.startswith(("sd-uhs-", "mmc-hs200", "mmc-hs400")) or k.endswith(("-1_8v", "-1_2v"))):
            yield f"{name}: {', '.join(fast)} allows more than High Speed at 3.3 V"
        if "max-sd-hs-hz" in port and cells(port["max-sd-hs-hz"])[0] > SD_HZ:
            yield f"{name}: High Speed at {cells(port['max-sd-hs-hz'])[0] / 1e6:.0f} MHz, wanted at most {SD_HZ / 1e6:.0f}"
        supply = nodes.get(handle.get(cells(port["vqmmc-supply"])[0]), {}) if "vqmmc-supply" in port else None
        fixed = supply is not None and all(cells(supply.get(f"regulator-{end}-microvolt", b"\0" * 4))[0] == 3300000 for end in ("min", "max"))
        if supply is not None and not fixed or supply is None and "no-1-8-v" not in port:
            yield f"{name}: its lines are not tied to 3.3 V, by no-1-8-v or a fixed vqmmc-supply"


def port_problems(nodes):
    """Clock limit of both SD ports, and function, pull-up and drive level of all their pins, in every pin state that the port really uses."""
    handle = {cells(p["phandle"])[0]: path for path, p in nodes.items() if "phandle" in p}
    for name, path in PORTS.items():
        port = nodes.get(path, {})
        hz = cells(port.get("max-frequency", b""))
        if len(hz) != 1:
            yield f"{name}: no max-frequency, so High Speed runs at 50 MHz"
        elif not 0 < hz[0] <= PORT_HZ:
            yield f"{name}: max-frequency {hz[0] / 1e6:.2f} MHz, wanted at most {PORT_HZ / 1e6:.0f}"
        states = words(port.get("pinctrl-names", b"\0"))
        if "default" not in states:
            yield f"{name}: no default pin state"
        for i, state in enumerate(states):
            groups = [nodes.get(handle.get(ref), {}) for ref in cells(port.get(f"pinctrl-{i}", b""))]
            bad = {}
            for pin, (function, drive) in PINS[name].items():
                mine = [g for g in groups if pin in words(g.get("pins", b"\0"))]
                if len(mine) != 1:
                    bad.setdefault(f"is in {len(mine)} of its pin groups, wanted 1", []).append(pin)
                    continue
                g, = mine
                if (got := words(g.get("function", b"\0"))) != [function]:
                    bad.setdefault(f"has function {' '.join(got) or 'none'}, wanted {function}", []).append(pin)
                if "bias-pull-up" not in g or {"bias-disable", "bias-pull-down"} & g.keys():
                    bad.setdefault("has no pull-up", []).append(pin)
                if (got := cells(g.get("drive-strength", b""))) != [drive]:
                    bad.setdefault(f"has drive-strength {got[0] if got else None}, wanted {drive}", []).append(pin)
            for what, pins in bad.items():
                yield f"{name}{'' if state == 'default' else f', pin state {state}'}: {', '.join(sorted(pins))} {what}"


# ---------------------------------------------------------------- machine code
def writes(code, address):
    """Values of all 32-bit stores to a fixed address, None for one that is not a constant. Follows constants in straight-line AArch64 code: MOVZ,
    MOVN, MOVK, MOV, ADD and SUB with a constant, STR. Any other instruction makes its results unknown, a jump makes everything unknown."""
    known, out = {}, []
    for word, in struct.iter_unpack("<I", code[:len(code) // 4 * 4]):
        d, n, m, wide = word & 31, word >> 5 & 31, word >> 16 & 31, word >> 31
        mask = 0xffffffffffffffff if wide else 0xffffffff
        if word >> 23 & 63 == 0b100101 and word >> 29 & 3 != 1:                            # MOVN, MOVZ, MOVK
            kind, shift, value = word >> 29 & 3, 16 * (word >> 21 & 3), word >> 5 & 0xffff
            if kind == 3:
                known[d] = None if known.get(d) is None else (known[d] & ~(0xffff << shift) | value << shift) & mask
            else:
                known[d] = (value << shift if kind == 2 else ~(value << shift)) & mask
        elif word & 0x7fe0ffe0 == 0x2a0003e0:                                              # MOV register
            known[d] = 0 if m == 31 else None if known.get(m) is None else known[m] & mask
        elif word >> 24 & 31 == 0b10001 and not word >> 29 & 1 and d != 31 and n != 31:    # ADD, SUB with a constant
            step = (word >> 10 & 0xfff) << (12 if word >> 22 & 1 else 0)
            known[d] = None if known.get(n) is None else (known[n] + (-step if word >> 30 & 1 else step)) & mask
        elif word & 0xffc00000 == 0xb9000000 or word & 0xffe00000 == 0xb8000000 and word >> 10 & 3 != 2:   # STR of 32 bits
            unsigned, form = word & 0xffc00000 == 0xb9000000, word >> 10 & 3
            step = (word >> 10 & 0xfff) * 4 if unsigned else (word >> 12 & 0x1ff) - (0x200 if word >> 20 & 1 else 0)
            base = known.get(n)
            if base is not None and base + (0 if form == 1 and not unsigned else step) == address:
                out.append(0 if d == 31 else known.get(d))
            if not unsigned and form in (1, 3):
                known[n] = None if base is None else base + step
        elif word & 0xffc00000 == 0xb9400000 or word & 0xffe00c00 == 0xb8400000:           # LDR of 32 bits without write-back
            known[d] = None
        elif word & 0xfffff000 == 0xd5033000 or word & 0xff000010 == 0x54000000 or word >> 26 & 31 == 0b01101:
            pass                                                                           # barriers, and jumps that may be passed by
        elif word & 0x7c000000 == 0x14000000 or word & 0xfe000000 == 0xd6000000:           # B, BL, BR, BLR, RET
            known = {}
        else:
            for r in (d, n, m, word >> 10 & 31) if word >> 27 & 1 and not word >> 25 & 1 else (d,):   # other loads and stores may change more
                known[r] = None
    return out


def refresh_problems(code, mhz):
    found = writes(code, RFSHTMG)
    if len(found) != 1 or found[0] is None:
        yield f"the refresh register is written {len(found)} times with {found}, wanted one constant"
        return
    ticks, trfc, ctrl = found[0] >> 16 & 0xfff, found[0] & 0x3ff, mhz / 2         # the controller runs at half the DRAM clock
    every, takes = ticks * 32 * 1000 / ctrl, trfc * 1000 / ctrl
    print(f"SPL: refresh register 0x{found[0]:08x}: every {every:.0f} ns, {takes:.0f} ns long, at {mhz} MHz")
    if not 0 < every <= REFRESH_NS:
        yield f"refresh every {every:.0f} ns, wanted at most {REFRESH_NS}"
    if takes < TRFC_NS:
        yield f"refresh lasts {takes:.0f} ns, wanted at least {TRFC_NS}"


def dram_problems(code, cfg):
    """CL and CWL against the data sheet, and every place that must agree with them. The controller runs at half the DRAM clock."""
    try:
        regs, modes = spl_dram.settings(code, cfg)
        mr0, mr2 = modes[0], modes[2]
        part = lambda offset, low, bits: regs[CTL + offset] >> low & (1 << bits) - 1
        cl = {2: 5, 4: 6, 6: 7, 8: 8, 10: 9, 12: 10, 14: 11, 1: 12, 3: 13, 5: 14}.get(mr0 >> 3 & 14 | mr0 >> 2 & 1, 0)     # DDR3 MR0: A6 A5 A4 A2, 0 is no CL
        wr, cwl = (16, 5, 6, 7, 8, 10, 12, 14)[mr0 >> 9 & 7], 5 + (mr2 >> 3 & 7)
        in_ctl = {"tCL": part(0x108, 16, 6), "tCWL": part(0x108, 24, 6), "read data": part(0x190, 16, 7), "write data": part(0x190, 0, 6)}
        in_phy = [regs[PHY + r] for r in (0x14, 0x35c, 0x368, 0x374, 0x1c, 0x364, 0x370, 0x37c)]
        start = part(0xd0, 0, 32)
        first = regs[CTL + 0xdc] >> 16, regs[CTL + 0xe0] >> 16
        ticks = {"tWR + write": part(0x100, 24, 7), "tFAW": part(0x100, 16, 6), "tRAS": part(0x100, 0, 6), "tRC": part(0x104, 0, 7), "tRTP": part(0x104, 8, 5),
                 "write to read": part(0x108, 0, 6), "read to write": part(0x108, 8, 6), "tRCD": part(0x110, 24, 5), "tRRD": part(0x110, 8, 4), "tRP": part(0x110, 0, 5),
                 "tXS": part(0x120, 0, 7) * 32, "tXSDLL": part(0x120, 8, 7) * 32}
    except KeyError as exc:
        yield f"the DRAM settings in the SPL cannot be read: register {exc.args[0]:#x} is not set, or not to a known value"
        return
    except (spl_dram.Unreadable, TypeError) as exc:
        yield f"the DRAM settings in the SPL cannot be read: {exc}"
        return
    mhz = int(cfg["CONFIG_DRAM_CLK"])
    tck = 1000 / mhz
    print(f"SPL: DRAM at {mhz} MHz (tCK {tck:.3f} ns) with CL{cl}, CWL{cwl}, WR{wr}; tAA {cl * tck:.2f} ns")
    low, high = CL_CWL.get((cl, cwl), (0, 0))
    if not high:
        yield f"CL{cl} with CWL{cwl} is reserved in the DRAM data sheet"
    elif not low <= tck < high:
        good = [f"CL{a}/CWL{b}" for (a, b), (lo, hi) in CL_CWL.items() if lo <= tck < hi]
        yield f"CL{cl} with CWL{cwl} is allowed from {1000 / high:.0f} to {1000 / low:.0f} MHz only, the DRAM runs at {mhz} MHz; allowed there: {' or '.join(good) or 'nothing'}"
    need = TAA_DOWN_NS if cl in DOWN_BINNED else TAA_NS
    if cl * tck < need:
        yield f"tAA {cl * tck:.2f} ns, wanted at least {need}"
    elif cl * tck < TAA_NS:
        print(f"note: tAA {cl * tck:.2f} ns is below {TAA_NS} ns, so it needs the down binning to {TAA_DOWN_NS} ns (data sheet p4 note 3)")
    wait = (start & 0xfff) * 1024 / mhz                                          # counted in DRAM clocks. In controller clocks it is twice as long
    if start >> 30 or wait < CKE_US:
        yield f"CKE waits {wait:.0f} us after RESET, or the controller skips the start (register {start:#x}), wanted at least {CKE_US} us"
    if first != (mr0, mr2):
        print(f"note: the controller starts the DRAM with MR0 {first[0]:#x} and MR2 {first[1]:#x}, before the SPL sends {mr0:#x} and {mr2:#x}")
    if in_ctl != (want := {"tCL": -(-cl // 2), "tCWL": -(-cwl // 2), "read data": cl - 4, "write data": cwl - 4}):
        yield f"the DRAM controller counts with {in_ctl}, CL{cl} and CWL{cwl} need {want}"
    if in_phy != [cl] * 4 + [cwl] * 4:
        yield f"the DRAM PHY counts with {in_phy}, wanted four times {cl} and four times {cwl}"
    clocks = lambda ns, least=0: max(-(-ns * mhz // 1000), least)              # DRAM clocks for a time. All limits: DDR3-1866 columns of tables 51 and 52, x16
    wtr, fast = clocks(7.5, 4), TAA_DOWN_NS if cl in DOWN_BINNED else TAA_NS
    if wr < clocks(15):
        yield f"MR0 gives a write recovery of {wr * tck:.1f} ns, wanted at least 15"
    least = {"tWR + write": cwl + 4 + wr, "tFAW": clocks(35), "tRAS": clocks(34), "tRC": clocks(34 + fast), "tRTP": clocks(7.5, 4), "write to read": cwl + 4 + wtr,
             "read to write": cl + 4 + 2 - cwl, "tRCD": clocks(fast), "tRRD": clocks(6, 4), "tRP": clocks(fast), "tXS": clocks(TRFC_NS + 10, 5), "tXSDLL": 512}
    for name, value in ticks.items():
        if 2 * value < least[name]:
            yield f"{name} is {2 * value} DRAM clocks ({2 * value * tck:.1f} ns), wanted at least {least[name]:.0f}"


def card_problems(code):
    """The SPL loads U-Boot from the card with settings of its own."""
    try:
        pins, hz = spl_card.settings(code)
    except spl_dram.Unreadable as exc:
        yield f"SPL, card: cannot be read: {exc}"
        return
    print(f"SPL: card at most {hz / 1e6:.0f} MHz, drive levels {', '.join(f'{pin} {level}' for pin, (_, level, _) in pins.items())}")
    if not 0 < hz <= PORT_HZ:
        yield f"SPL, card: up to {hz / 1e6:.2f} MHz, wanted at most {PORT_HZ / 1e6:.0f}"
    bad = {}
    for pin, (function, level, pull) in pins.items():
        for what, got, want in (("function", function, PF_SDC0), ("pull", pull, PF_UP), ("drive level", level, PINS["card"][pin][1] // 10 - 1)):
            if got != want:
                bad.setdefault(f"has {what} {got}, wanted {want}", []).append(pin)
    for what, which in bad.items():
        yield f"SPL, card: {', '.join(which)} {what}"


def cpu_problems(code, uboot):
    """The SPL sets the CPU clock before any device tree is read."""
    setting = uboot.get("CONFIG_SYS_CLK_FREQ", "")
    want = int(setting) if setting.isdecimal() else None
    if want is None or not 0 < want <= CPU_HZ:
        yield f"CONFIG_SYS_CLK_FREQ is {'not set' if want is None else f'{want / 1e6:.0f} MHz'}, wanted at most {CPU_HZ / 1e6:.0f} MHz"
    try:
        found = spl_cpu.clocks(code)
    except spl_dram.Unreadable as exc:
        yield f"SPL, CPU: cannot be read: {exc}"
        return
    print(f"SPL: CPU starts at {found[0] / 1e6:.0f} MHz, then at most {found[-1] / 1e6:.0f} MHz")
    if found[0] > START_HZ:
        yield f"SPL, CPU: starts at {found[0] / 1e6:.0f} MHz, wanted at most {START_HZ / 1e6:.0f}"
    if found[-1] > CPU_HZ:
        yield f"SPL, CPU: up to {found[-1] / 1e6:.0f} MHz, wanted at most {CPU_HZ / 1e6:.0f}"
    elif want is not None and want <= CPU_HZ and found[-1] != want:
        yield f"SPL, CPU: up to {found[-1] / 1e6:.0f} MHz, CONFIG_SYS_CLK_FREQ is {want / 1e6:.0f} MHz"


# ---------------------------------------------------------------- kernel
def parameter(image, name):
    """Built-in value of an unsigned integer parameter of the kernel, None without it. The kernel relocates itself, so the pointers of struct kernel_param
    (name at 0, address of the variable at 32) are in its table of relocations: place, type, target."""
    at = image.find(b"\0" + name + b"\0") + 1
    entry = image.find(struct.pack("<QQ", RELATIVE, KERNEL_AT + at)) - 8 if at else -1
    if entry < 0:
        return None
    place, = struct.unpack_from("<Q", image, entry)
    entry = image.find(struct.pack("<QQ", place + 32, RELATIVE))
    if entry < 0:
        return None
    target = struct.unpack_from("<Q", image, entry + 16)[0] - KERNEL_AT
    return struct.unpack_from("<I", image, target)[0] if 0 <= target <= len(image) - 4 else None


def hdmi_problems(image, script):
    khz = parameter(image, HDMI_PARAM)
    if khz != HDMI_KHZ:
        yield "the kernel has no limit for the HDMI pixel clock (0018)" if khz is None else f"the kernel allows an HDMI pixel clock of {khz} kHz, wanted {HDMI_KHZ}"
    else:
        print(f"Image: HDMI pixel clock at most {khz / 1000} MHz")
    if any(b"max_clock" in line for line in script.splitlines() if not line.lstrip().startswith(b"#")):
        yield "the boot script changes the limit of the HDMI pixel clock"


# ---------------------------------------------------------------- files
def config(text):
    return dict(line.split("=", 1) for line in text.splitlines() if line.startswith("CONFIG_"))


def problems(out, sums):
    rows = dict(reversed(line.split()) for line in Path(sums).read_text().splitlines() if line.strip())
    need = [SPL, BOOT, UBOOT, CARD, IMAGE, SCRIPT, *TREES.values(), "u-boot.config", "linux.config"]
    data = {}
    for name in need:
        if not (out / name).is_file():
            yield f"{name} is missing"
            continue
        data[name] = (out / name).read_bytes()
        if hashlib.sha256(data[name]).hexdigest() != rows.get(name):
            yield f"{name} is not the recorded one"
    if len(data) != len(need):
        return
    boot, card = data[BOOT], data[CARD]
    for good, words_ in ((boot.startswith(data[SPL]), "the boot file does not start with the SPL"), (card[8192:8192 + len(boot)] == boot, "the card image has another boot file"),
                         (data[TREES["u-boot"]] in boot, "the boot file has another U-Boot device tree"), (data[TREES["linux"]] in card, "the card image has another Linux device tree"),
                         (data[SCRIPT] in card, "the card image has another boot script")):
        if not good:
            yield words_
    for label, name in TREES.items():
        try:
            nodes = tree(data[name])
            bad = [*tree_problems(nodes), *pull_problems(nodes), *speed_problems(nodes), *port_problems(nodes)]
        except (ValueError, KeyError, IndexError, struct.error) as exc:
            bad = [f"cannot be read: {exc}"]
        if not bad:
            print(f"{name}: CPU at most 1008 MHz, slows down from 70 C, off at 105 C. SDIO pull-ups of PG1 to PG5 on. Card and radio at most 40 MHz, 3.3 V, drive level 3 for the clocks, 0 for the rest")
        yield from (f"{label} device tree: {b}" for b in bad)
    kernel = config(data["linux.config"].decode())
    if lost := [k for k in KERNEL if kernel.get(f"CONFIG_{k}") != "y"]:
        yield f"not built into the kernel: {', '.join(lost)}"
    uboot = config(data["u-boot.config"].decode())
    yield from refresh_problems(data[SPL], int(uboot.get("CONFIG_DRAM_CLK", 0)) or 1)
    yield from dram_problems(data[SPL], uboot)
    yield from card_problems(data[SPL])
    yield from cpu_problems(data[SPL], uboot)
    yield from hdmi_problems(data[IMAGE], data[SCRIPT])


def main():
    here = Path(__file__).resolve().parents[1]
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("out", nargs="?", type=Path, default=here / "out")
    cli.add_argument("--sums", type=Path, default=here / "SHA256SUMS")
    args = cli.parse_args()
    bad = list(problems(args.out, args.sums))
    print("FAIL " + "; ".join(bad) if bad else "PASS")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
