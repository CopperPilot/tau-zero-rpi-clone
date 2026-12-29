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
  4. in both device trees: the ports of the card (mmc0) and the radio (mmc1) stay at 3.3 V and at most 50 MHz. The clock in the trees is 150 MHz, but only the UHS modes
     use more than 50, and they need a property that must not be there. The track lengths of control_paths.py rest on this;
  5. the kernel has the drivers that act on it built in;
  6. in the machine code of the SPL: the refresh register of the DRAM controller is written once, with at most 3.9 us at the built DRAM clock.
It does not run the code. Whether the board really slows down in time is measured on the first board (BRINGUP.md section 11).
Exit status 0 only if everything is confirmed.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

CPU_HZ, SLOW_MC, STOP_MC = 1008000000, 70000, 105000
REFRESH_NS, TRFC_NS = 3900, 260                  # DDR3L from 85 to 95 C case, 4 Gb part (K4B4G1646E Rev 1.1 p44)
RFSHTMG = 0x047fb000 + 0x64                      # SUNXI_DRAM_CTL0_BASE of the H616, struct sunxi_mctl_ctl_reg
KERNEL = ("THERMAL", "THERMAL_OF", "SUN8I_THERMAL", "CPU_THERMAL", "CPU_FREQ_THERMAL", "CPU_FREQ", "CPUFREQ_DT", "ARM_ALLWINNER_SUN50I_CPUFREQ_NVMEM",
          "THERMAL_GOV_STEP_WISE")
NO_LIMIT = 0xffffffff
SDIO, SDIO_PULLED = "/soc/mmc@4021000", {"PG1", "PG2", "PG3", "PG4", "PG5"}   # CMD and D0 to D3 of the AP6212. PG0 is the clock
PORTS, SD_HZ = {"card": "/soc/mmc@4020000", "radio": SDIO}, 50000000                          # SD Physical Layer 2.00 table 6-6, High Speed
SPL, BOOT, UBOOT, CARD = "sunxi-spl.bin", "u-boot-sunxi-with-spl.bin", "u-boot.bin", "tau-zero-sd.img"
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
        # mmc-ddr-3_3v and max-frequency stay: they act on eMMC only, or are capped by the mode
        if fast := sorted(k for k in port if k.startswith(("sd-uhs-", "mmc-hs200", "mmc-hs400")) or k.endswith(("-1_8v", "-1_2v"))):
            yield f"{name}: {', '.join(fast)} allows more than High Speed at 3.3 V"
        if "max-sd-hs-hz" in port and cells(port["max-sd-hs-hz"])[0] > SD_HZ:
            yield f"{name}: High Speed at {cells(port['max-sd-hs-hz'])[0] / 1e6:.0f} MHz, wanted at most {SD_HZ / 1e6:.0f}"
        supply = nodes.get(handle.get(cells(port["vqmmc-supply"])[0]), {}) if "vqmmc-supply" in port else None
        fixed = supply is not None and all(cells(supply.get(f"regulator-{end}-microvolt", b"\0" * 4))[0] == 3300000 for end in ("min", "max"))
        if supply is not None and not fixed or supply is None and "no-1-8-v" not in port:
            yield f"{name}: its lines are not tied to 3.3 V, by no-1-8-v or a fixed vqmmc-supply"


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


# ---------------------------------------------------------------- files
def config(text):
    return dict(line.split("=", 1) for line in text.splitlines() if line.startswith("CONFIG_"))


def problems(out, sums):
    rows = dict(reversed(line.split()) for line in Path(sums).read_text().splitlines() if line.strip())
    need = [SPL, BOOT, UBOOT, CARD, *TREES.values(), "u-boot.config", "linux.config"]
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
                         (data[TREES["u-boot"]] in boot, "the boot file has another U-Boot device tree"), (data[TREES["linux"]] in card, "the card image has another Linux device tree")):
        if not good:
            yield words_
    for label, name in TREES.items():
        try:
            nodes = tree(data[name])
            bad = [*tree_problems(nodes), *pull_problems(nodes), *speed_problems(nodes)]
        except (ValueError, KeyError, IndexError, struct.error) as exc:
            bad = [f"cannot be read: {exc}"]
        if not bad:
            print(f"{name}: CPU at most 1008 MHz, slows down from 70 C, off at 105 C. SDIO pull-ups of PG1 to PG5 on. Card and radio at most 50 MHz, 3.3 V")
        yield from (f"{label} device tree: {b}" for b in bad)
    kernel = config(data["linux.config"].decode())
    if lost := [k for k in KERNEL if kernel.get(f"CONFIG_{k}") != "y"]:
        yield f"not built into the kernel: {', '.join(lost)}"
    yield from refresh_problems(data[SPL], int(config(data["u-boot.config"].decode()).get("CONFIG_DRAM_CLK", 0)) or 1)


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
