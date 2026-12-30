"""firmware/tests/check_built_limits.py: what it reads out of built files, with each limit broken once. The files here are made by the test."""
import hashlib
import importlib.util
import struct

import pytest

import release

SPEC = importlib.util.spec_from_file_location("check_built_limits", release.ROOT / "firmware/tests/check_built_limits.py")
bl = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bl)


def u32(*n):
    return struct.pack(f">{len(n)}I", *n)


def pin_group(handle, pins, function, drive, **more):
    return {"pins": pins.replace(" ", "\0").encode() + b"\0", "function": function.encode() + b"\0", "drive-strength": u32(drive), "bias-pull-up": b"", "phandle": u32(handle)} | more


def nodes(cap=1008000000, slow=70000, stop=105000, cpus=4, maps=4, kind=b"passive\0", sensor=b"okay\0", full=bl.NO_LIMIT, sdio=None, group=None, card=None, volts=3300000, pins=None):
    """`group` replaces the group of PG1 to PG5, `pins` changes or adds pin groups by name, None takes one away."""
    out = {"/": {}, "/cpus": {}, "/opp": {"compatible": b"allwinner,sun50i-h616-operating-points\0"}, "/sensor": {"phandle": u32(9), "status": sensor}, "/thermal-zones": {}}
    for hz in (480000000, cap):
        out[f"/opp/opp-{hz}"] = {"opp-hz": struct.pack(">Q", hz)}
    for i in range(cpus):
        out[f"/cpus/cpu@{i}"] = {"phandle": u32(20 + i)}
    for z in ("cpu", "gpu", "ve", "ddr"):
        base = f"/thermal-zones/{z}-thermal"
        out |= {base: {"thermal-sensors": u32(9, 0)}, f"{base}/trips": {}, f"{base}/trips/crit": {"type": b"critical\0", "temperature": u32(stop)}}
    base = "/thermal-zones/cpu-thermal"
    out |= {f"{base}/trips/alert": {"type": kind, "temperature": u32(slow), "phandle": u32(30)}, f"{base}/cooling-maps": {},
            f"{base}/cooling-maps/map0": {"trip": u32(30), "cooling-device": b"".join(u32(20 + i, full, full) for i in range(maps))}}
    out |= {"/soc": {}, "/soc/pinctrl": {}, "/soc/pinctrl/bare": {"pins": b"PG4\0", "phandle": u32(41)}}
    groups = {"mmc0-clk": pin_group(42, "PF2", "mmc0", 40), "mmc0-data": pin_group(43, "PF0 PF1 PF3 PF4 PF5", "mmc0", 10), "mmc1-clk": pin_group(44, "PG0", "mmc1", 40),
              "mmc1-data": pin_group(40, "PG1 PG2 PG3 PG4 PG5", "mmc1", 10) if group is None else group} | (pins or {})
    out |= {f"/soc/pinctrl/{name}": g for name, g in groups.items() if g is not None}
    out |= {
            bl.SDIO: {"status": b"okay\0", "pinctrl-names": b"default\0", "pinctrl-0": u32(44, 40), "vqmmc-supply": u32(50), "max-frequency": u32(40000000)} | (sdio or {}),
            "/io": {"phandle": u32(50), "regulator-min-microvolt": u32(3300000), "regulator-max-microvolt": u32(volts)},
            bl.PORTS["card"]: {"status": b"okay\0", "no-1-8-v": b"", "pinctrl-names": b"default\0", "pinctrl-0": u32(42, 43), "max-frequency": u32(40000000), "mmc-ddr-3_3v": b""} | (card or {})}
    return out


ALL = b"PG1\0PG2\0PG3\0PG4\0PG5\0"


def blob(tree):
    """A flattened device tree with these nodes."""
    text, body = b"", b""

    def emit(path):
        nonlocal text, body
        name = path.rsplit("/", 1)[1].encode() + b"\0"
        body += u32(1) + name.ljust(len(name) + 3 & ~3, b"\0")
        for key, value in tree[path].items():
            body += u32(3, len(value), len(text)) + value.ljust(len(value) + 3 & ~3, b"\0")
            text += key.encode() + b"\0"
        for sub in tree:
            if sub != "/" and sub.rpartition("/")[0] == path.rstrip("/"):
                emit(sub)
        body += u32(2)
    emit("/")
    body += u32(9)
    return u32(0xd00dfeed, 0, 40, 40 + len(body), 0, 17, 16, 0, len(text), len(body)) + body + text


def spl(value=0x1d0054, times=1, address=bl.RFSHTMG):
    """The instructions of the real SPL: the address in x0 less 160, the value in w1."""
    top = address + 160
    one = [0xd2800000 | (top & 0xffff) << 5, 0xf2a00000 | (top >> 16) << 5, 0xd5033fbf, 0x52800001 | (value & 0xffff) << 5, 0x72a00001 | (value >> 16) << 5, 0xb8160001, 0xd65f03c0]
    return struct.pack(f"<{7 * times}I", *(one * times))


CTL, PHY = bl.CTL, bl.PHY
AT_480 = {CTL + 0xd0: 0x200eb, CTL + 0x100: 0x090c080a, CTL + 0x104: 0x3020d, CTL + 0x108: 0x03040407, CTL + 0x110: 0x04020404, CTL + 0x120: 0x04041003, CTL + 0xdc: 0x19400004,
          CTL + 0xe0: 0x80000, CTL + 0x190: 0x02848002, "MR0": 0x1940, "MR1": 4, "MR2": 8, "MR3": 0} | {PHY + r: 8 for r in (0x14, 0x35c, 0x368, 0x374)} \
         | {PHY + r: 6 for r in (0x1c, 0x364, 0x370, 0x37c)}                     # what the built SPL writes at 480 MHz
AT_648_CL13 = AT_480 | {CTL + 0xd0: 0x2013d, CTL + 0x100: 0x0e110a0d, CTL + 0x104: 0x30312, CTL + 0x108: 0x0507050a, CTL + 0x110: 0x05020405, CTL + 0xdc: 0x1f140004, CTL + 0xe0: 0x200000,
                        CTL + 0x190: 0x02898005, "MR0": 0x1f14, "MR2": 0x20} | {PHY + r: 13 for r in (0x14, 0x35c, 0x368, 0x374)} \
    | {PHY + r: 9 for r in (0x1c, 0x364, 0x370, 0x37c)}                          # what the image of 28 December writes
AT_648_CL9 = AT_648_CL13 | {CTL + 0x100: 0x0b110a0d, CTL + 0x108: 0x04050409, CTL + 0x190: 0x02858003, "MR0": 0x1b50, "MR2": 0x10} \
    | {PHY + r: 9 for r in (0x14, 0x35c, 0x368, 0x374)} | {PHY + r: 7 for r in (0x1c, 0x364, 0x370, 0x37c)}


def move(register, value, wide=0):
    """MOVZ and MOVK of a 32-bit constant."""
    return [(0xd2800000 if wide else 0x52800000) | (value & 0xffff) << 5 | register, (0xf2a00000 if wide else 0x72a00000) | (value >> 16) << 5 | register]


def dram(values, clk, inner=()):
    """A function that writes these DRAM settings, a call to it, and the DRAM parameters it is started with. `inner`: instructions before the first one."""
    body = list(inner)
    for at, value in sorted(values.items(), key=lambda v: str(v[0])):            # the mode registers come last: MR... sorts after the numbers
        todo = [(at, value)] if isinstance(at, int) else [(CTL + 0x14, value), (CTL + 0x10, 0x80000030 | int(at[2]) << 12)]
        for a, v in todo:
            body += move(9, a, 1) + move(10, v) + [0xb900012a]                    # str w10, [x9]
    body.append(0xd65f03c0)
    return struct.pack(f"<{len(body) + 1}I5I", 0x94000001, *body, clk, 3, 0x08080808, 0x0e0e0e0e, 0x0e0e)


def uboot_config(clk, cpu=1008000000):
    return f"CONFIG_SYS_CLK_FREQ={cpu}\nCONFIG_DRAM_CLK={clk}\nCONFIG_DRAM_SUNXI_DX_ODT=0x08080808\nCONFIG_DRAM_SUNXI_DX_DRI=0x0e0e0e0e\nCONFIG_DRAM_SUNXI_CA_DRI=0x0e0e\n"


def card(drive=0x30, hz=40000000, config=0x222222, pull=0x555, keep=None, least=400000):
    """A function that sets PF0 to PF5 and stores the slowest and the fastest clock of the card. `keep`: bits of the drive register it leaves alone."""
    body = []
    for at, value in ((0x300b0b4, config), (0x300b0d0, pull), (0x4ff80088, least), (0x4ff8008c, hz)):
        body += move(9, at, 1) + move(10, value) + [0xb900012a]
    body += move(9, 0x300b0c8, 1) + move(10, drive)
    if keep is not None:
        body += [0xb940012b, *move(12, keep), 0x0a0c016b, 0x2a0b014a]            # ldr w11, [x9]; and w11, w11, w12; orr w10, w10, w11
    body += [0xb900012a, 0xd65f03c0]
    return struct.pack(f"<{len(body) + 1}I", 0x94000001, *body)


RET = 0xd65f03c0


def cpu_clock(first=17, then=1008000000, keep=0xffc000f0, into=None):
    """As in the real SPL: a function that starts the CPU PLL with the factor `first`, one that turns Hz into the factor, a jump to it with `then`, and the
    function that writes the PLL with the factor in w0. `keep`: bits of the PLL register that one leaves alone. `into`: x0 of the jump is not a constant."""
    code = [0x94000000, RET, 0xb940c260, *move(0, first)]                        # ldr w0, [x19, #192] as in the real one. The call makes it a function
    code += [("bl", "set"), RET, "hz", *move(1, 24000000), 0x1ac10800, ("b", "set"), "main", *(into or move(0, then)), ("b", "hz"), "set"]
    code += [0xd2820013, 0xf2a06013, 0xb9400261, *move(2, keep), 0x0a020021, 0x51000400, 0x2a002021, 0xb9000261, 0xb9400262, 0x36e7ffe2, RET]
    # x19 = 0x03001000; ldr w1; and w1, w1, w2; sub w0, w0, #1; orr w1, w1, w0, lsl #8; str w1; wait for the lock bit 28 of w2
    places, words = {}, []
    for c in code:
        if isinstance(c, str):
            places[c] = len(words)
        else:
            words.append(c)
    words[0] |= 2                                                                # word 2 is the first function
    return struct.pack(f"<{len(words)}I", *((0x94000000 if w[0] == "bl" else 0x14000000) | places[w[1]] - i & 0x3ffffff if isinstance(w, tuple) else w for i, w in enumerate(words)))


GOOD = spl() + dram(AT_480, 480) + card() + cpu_clock()


def kernel_image(khz=148500, name=bl.HDMI_PARAM):
    """The name at 100, struct kernel_param at 200, the variable at 300, two relocations."""
    out = bytearray(400)
    out[100:100 + len(name)], out[300:304] = name, struct.pack("<I", khz)
    return bytes(out) + struct.pack("<9Q", 0, 0, 0, bl.KERNEL_AT + 200, bl.RELATIVE, bl.KERNEL_AT + 100, bl.KERNEL_AT + 232, bl.RELATIVE, bl.KERNEL_AT + 300)


SCRIPT = b"# sun8i_drm_hdmi.max_clock=297000 would raise it\nsetenv bootargs \"console=tty0 video=HDMI-A-1:1920x1080@60\"\n"


def build(folder, uboot=None, linux=None, code=None, clk=480, kernel=bl.KERNEL, ram=None, port=None, cpu=None, cpu_config=1008000000, **damage):
    code = (code or spl()) + dram(ram or AT_480, clk) + (card() if port is None else port) + (cpu_clock() if cpu is None else cpu)
    one, two = blob(uboot or nodes()), blob(linux or nodes())
    boot = code + b"BL31" + one
    files = {bl.SPL: code, bl.BOOT: boot, bl.UBOOT: b"x" + one, bl.CARD: bytes(8192) + boot + bytes(100) + two + SCRIPT, bl.IMAGE: kernel_image(), bl.SCRIPT: SCRIPT, bl.TREES["u-boot"]: one, bl.TREES["linux"]: two,
             "u-boot.config": uboot_config(clk, cpu_config).encode(), "linux.config": "".join(f"CONFIG_{k}=y\n" for k in kernel).encode()}
    files |= {k: v for k, v in damage.get("files", {}).items()}
    for name, data in files.items():
        (folder / name).write_bytes(data)
    (folder / "SUMS").write_text("".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in files.items()))
    return list(bl.problems(folder, folder / "SUMS"))


def test_a_good_build_passes(tmp_path):
    assert build(tmp_path) == []


@pytest.mark.parametrize("change, words", [
    (dict(cap=1032000000), "highest CPU clock 1032"), (dict(cap=600000000), "highest CPU clock 600"), (dict(slow=75000), "slows down from 75"), (dict(slow=60000), "slows down from 60"),
    (dict(stop=110000), "shuts down at [110]"), (dict(maps=3), "3 of 4 CPUs"), (dict(maps=0), "0 of 4 CPUs"), (dict(kind=b"active\0"), "0 of 4 CPUs"), (dict(full=1), "0 of 4 CPUs"),
    (dict(sensor=b"disabled\0"), "sensor is off"),
    # the SDIO pull-ups inside U1: RW1 to RW5 are gone, so nothing else holds these lines
    (dict(group={"pins": ALL, "phandle": u32(40)}), "no bias-pull-up on PG1, PG2, PG3, PG4, PG5"), (dict(group={"pins": ALL, "bias-disable": b"", "phandle": u32(40)}), "no bias-pull-up on PG1"),
    (dict(group={"pins": ALL, "bias-pull-down": b"", "phandle": u32(40)}), "no bias-pull-up on PG1"),
    (dict(group={"pins": ALL.replace(b"PG4\0", b""), "bias-pull-up": b"", "phandle": u32(40)}), "no bias-pull-up on PG4"),
    (dict(sdio={"pinctrl-0": u32(44)}), "no bias-pull-up on PG1"), (dict(sdio={"pinctrl-0": u32(44, 40, 41)}), "no bias-pull-up on PG4"),
    (dict(sdio={"pinctrl-names": b"default\0sleep\0", "pinctrl-1": u32(41)}), "pin state sleep: no bias-pull-up on PG4"),
    (dict(sdio={"pinctrl-names": b"idle\0"}), "no default pin state"), (dict(sdio={"status": b"disabled\0"}), "missing or off"),
    # the card and radio lines are matched for 50 MHz at 3.3 V only
    *((dict(card={mode: b""}), f"card: {mode} allows more") for mode in ("sd-uhs-sdr12", "sd-uhs-sdr50", "sd-uhs-sdr104", "sd-uhs-ddr50", "mmc-hs200-1_8v", "mmc-ddr-1_8v")),
    (dict(sdio={"sd-uhs-sdr104": b""}), "radio: sd-uhs-sdr104 allows more"), (dict(card={"max-sd-hs-hz": u32(75000000)}), "card: High Speed at 75 MHz"),
    (dict(volts=1800000), "radio: its lines are not tied"), (dict(sdio={"vqmmc-supply": u32(77)}), "radio: its lines are not tied"),
    (dict(card={"vqmmc-supply": u32(77)}), "card: its lines are not tied"), (dict(card={"status": b"disabled\0"}), "(card) is missing or off")])
@pytest.mark.parametrize("which", ["uboot", "linux"])
def test_each_limit_of_the_device_tree(tmp_path, change, words, which):
    bad = build(tmp_path, **{which: nodes(**change)})
    assert any(words in b for b in bad)


FULL = "PF0 PF1 PF2 PF3 PF4 PF5"


@pytest.mark.parametrize("which", ["uboot", "linux"])
@pytest.mark.parametrize("change, words", [
    (dict(card={"max-frequency": b""}), "card: no max-frequency"), (dict(card={"max-frequency": u32(50000000)}), "card: max-frequency 50.00 MHz, wanted at most 40"),
    (dict(card={"max-frequency": u32(150000000)}), "card: max-frequency 150.00"), (dict(sdio={"max-frequency": u32(50000000)}), "radio: max-frequency 50.00"),
    (dict(card={"max-frequency": u32(40000001)}), "card: max-frequency 40.00"),
    (dict(pins={"mmc0-clk": pin_group(42, "PF2", "mmc0", 30)}), "card: PF2 has drive-strength 30, wanted 40"),
    (dict(pins={"mmc0-data": pin_group(43, "PF0 PF1 PF3 PF4 PF5", "mmc0", 30)}), "card: PF0, PF1, PF3, PF4, PF5 has drive-strength 30, wanted 10"),
    (dict(pins={"mmc1-clk": pin_group(44, "PG0", "mmc1", 30)}), "radio: PG0 has drive-strength 30, wanted 40"),
    (dict(pins={"mmc1-data": pin_group(40, "PG1 PG2 PG3 PG4 PG5", "mmc1", 30)}), "radio: PG1, PG2, PG3, PG4, PG5 has drive-strength 30, wanted 10"),
    (dict(pins={"mmc0-clk": pin_group(42, FULL, "mmc0", 40)}, card={"pinctrl-0": u32(42)}), "card: PF0, PF1, PF3, PF4, PF5 has drive-strength 40, wanted"),      # raised with the clock
    (dict(pins={"mmc0-clk": pin_group(42, FULL, "mmc0", 30)}, card={"pinctrl-0": u32(42)}), "card: PF2 has drive-strength 30"),                                 # the group of the dtsi
    (dict(pins={"old": pin_group(60, FULL, "mmc0", 30)}, card={"pinctrl-0": u32(60)}), "card: PF2 has drive-strength 30"),                                      # the right ones are there, not used
    (dict(pins={"old": pin_group(60, FULL, "mmc0", 30)}, card={"pinctrl-0": u32(42, 60)}), "card: PF2 is in 2 of its pin groups"),
    (dict(card={"pinctrl-0": u32(43)}), "card: PF2 is in 0 of its pin groups"), (dict(sdio={"pinctrl-0": u32(40)}), "radio: PG0 is in 0 of its pin groups"),
    (dict(card={"pinctrl-0": u32(42, 99)}), "card: PF0, PF1, PF3, PF4, PF5 is in 0 of its pin groups"), (dict(pins={"mmc0-data": None}), "card: PF0, PF1, PF3, PF4, PF5 is in 0 of its pin groups"),
    (dict(card={"pinctrl-names": b"idle\0"}), "card: no default pin state"),
    (dict(card={"pinctrl-names": b"default\0sleep\0", "pinctrl-1": u32(43)}), "card, pin state sleep: PF2 is in 0"),
    (dict(pins={"mmc0-clk": {"pins": b"PF2\0", "function": b"mmc0\0", "bias-pull-up": b"", "phandle": u32(42)}}), "card: PF2 has drive-strength None"),
    (dict(pins={"mmc0-clk": pin_group(42, "PF2", "uart0", 40)}), "card: PF2 has function uart0"), (dict(pins={"mmc1-clk": pin_group(44, "PG0", "gpio_out", 40)}), "radio: PG0 has function gpio_out"),
    (dict(pins={"mmc0-clk": pin_group(42, "PF2", "mmc0", 40, **{"bias-disable": b""})}), "card: PF2 has no pull-up"),
    (dict(pins={"mmc0-data": {k: v for k, v in pin_group(43, "PF0 PF1 PF3 PF4 PF5", "mmc0", 10).items() if k != "bias-pull-up"}}), "card: PF0, PF1, PF3, PF4, PF5 has no pull-up")])
def test_clock_and_levels_of_the_two_sd_ports(tmp_path, change, words, which):
    bad = build(tmp_path, **{which: nodes(**change)})
    label = {"uboot": "u-boot", "linux": "linux"}[which]
    assert any(words in b for b in bad) and all(b.startswith(f"{label} device tree") for b in bad), bad


@pytest.mark.parametrize("hz", [40000000, 25000000])
def test_a_slower_card_or_radio_passes(tmp_path, hz):
    assert build(tmp_path, uboot=nodes(card={"max-frequency": u32(hz)}, sdio={"max-frequency": u32(hz)})) == []


@pytest.mark.parametrize("value, words", [(0x3a0054, "every 7733 ns"), (0x1e0054, "every 4000 ns"), (0x54, "every 0 ns"), (0x1d0030, "lasts 200 ns")])
def test_the_refresh_in_the_machine_code(tmp_path, value, words):
    bad = build(tmp_path, code=spl(value))
    assert len(bad) == 1 and words in bad[0]


def test_a_refresh_that_cannot_be_read_fails(tmp_path):
    assert "0 times" in build(tmp_path, code=spl(address=0x047fb068))[0]
    assert "2 times" in build(tmp_path, code=spl(times=2))[0]
    known = struct.unpack("<7I", spl())
    unknown = struct.pack("<8I", *known[:5], 0xb9400001, *known[5:])         # the value is loaded from memory before it is written
    assert bl.writes(unknown, bl.RFSHTMG) == [None] and build(tmp_path, code=unknown)
    jump = struct.pack("<8I", *known[:5], 0x94000010, *known[5:])            # after a call no register is known
    assert bl.writes(jump, bl.RFSHTMG) == []


def test_the_clock_counts(tmp_path):
    assert "every" in build(tmp_path, clk=456)[0]                            # the same ticks last longer


def ram_problems(values, clk=480, inner=()):
    return list(bl.dram_problems(dram(values, clk, inner), bl.config(uboot_config(clk))))


def test_cl_and_cwl_of_the_dram(capsys):
    assert ram_problems(AT_480) == []
    assert "CL8, CWL6, WR8; tAA 16.67 ns" in capsys.readouterr().out
    assert ram_problems(AT_648_CL9, 648) == []
    assert "needs the down binning" in capsys.readouterr().out
    bad = ram_problems(AT_648_CL13, 648)                                      # the image of 28 December
    assert len(bad) == 1 and bad[0].startswith("CL13 with CWL9 is allowed from 800 to 934 MHz only, the DRAM runs at 648 MHz; allowed there: CL9/CWL7 or CL10/CWL7")
    for clk, values in ((648, AT_480), (480, AT_648_CL13), (480, AT_648_CL9), (384, AT_480), (552, AT_480), (528, AT_648_CL9), (672, AT_648_CL9)):
        assert "MHz only" in ram_problems(values, clk)[0], clk


@pytest.mark.parametrize("change, words", [
    ({"MR0": 0x1950}, "CL9 with CWL6 is reserved"), ({"MR0": 0x1904}, "CL12 with CWL6 is reserved"), ({"MR0": 0x1900}, "CL0 with CWL6 is reserved"), ({"MR2": 0x10}, "CL8 with CWL7 is reserved"), ({"MR0": 0x1930}, "controller counts with"), ({"MR0": 0x1740}, "write recovery of 14.6 ns"),
    ({CTL + 0x108: 0x03050407}, "controller counts with"), ({CTL + 0x108: 0x04040407}, "controller counts with"), ({CTL + 0x190: 0x02858002}, "controller counts with"),
    ({CTL + 0x190: 0x02848003}, "controller counts with"), ({PHY + 0x14: 9}, "PHY counts with"), ({PHY + 0x374: 13}, "PHY counts with"), ({PHY + 0x37c: 9}, "PHY counts with"),
    ({CTL + 0x100: 0x080c080a}, "tWR + write is 16"), ({CTL + 0x100: 0x0908080a}, "tFAW is 16"), ({CTL + 0x100: 0x090c0808}, "tRAS is 16"), ({CTL + 0x104: 0x3020b}, "tRC is 22"),
    ({CTL + 0x104: 0x3010d}, "tRTP is 2"), ({CTL + 0x108: 0x03040406}, "write to read is 12"), ({CTL + 0x108: 0x03040307}, "read to write is 6"), ({CTL + 0x110: 0x03020404}, "tRCD is 6"),
    ({CTL + 0x110: 0x04020104}, "tRRD is 2"), ({CTL + 0x110: 0x04020403}, "tRP is 6"), ({CTL + 0x120: 0x04041002}, "tXS is 128 DRAM clocks (266.7 ns)"), ({CTL + 0x120: 0x04040703}, "tXSDLL is 448"),
    ({CTL + 0xd0: 0x200ea}, "CKE waits 499 us"), ({CTL + 0xd0: 0x2004e}, "CKE waits 166 us"), ({CTL + 0xd0: 0x400200eb}, "skips the start")])
def test_each_dram_setting(change, words):
    bad = ram_problems(AT_480 | change)
    assert bad and words in bad[0]


def test_dram_settings_that_cannot_be_read_fail():
    assert "unknown value decides" in ram_problems(AT_480, inner=[*move(9, CTL + 0x24, 1), 0xb9400129, 0x34000049])[0]      # cbz on what a register returns
    assert "unknown instruction" in ram_problems(AT_480, inner=[0x4e080c00])[0]                                             # a vector instruction
    assert "0x4800014 is not set" in ram_problems({k: v for k, v in AT_480.items() if k != PHY + 0x14})[0]
    assert "0x47fb0d0 is not set" in ram_problems({k: v for k, v in AT_480.items() if k != CTL + 0xd0})[0]                  # as before patch 0003
    assert "0 functions" in ram_problems({k: v for k, v in AT_480.items() if k != "MR3"})[0]
    code = dram(AT_480, 480)
    assert "2 times" in list(bl.dram_problems(code + code[-20:], bl.config(uboot_config(480))))[0]
    assert "0 times" in list(bl.dram_problems(code, bl.config(uboot_config(504))))[0]


def test_the_model_takes_the_way_the_parameters_give():
    """Loads the DRAM type from the parameters: only for DDR3 (3) it goes on to the settings, as in the SPL."""
    inner = [0xb9400408, 0x71000d1f, 0x54000040, 0xd65f03c0]                                                                # ldr w8, [x0, #4]; cmp w8, #3; b.eq; ret
    assert ram_problems(AT_480, inner=inner) == []
    inner[1] = 0x71001d1f                                                                                                   # cmp w8, #7
    assert "0 functions" in ram_problems(AT_480, inner=inner)[0]


def test_files_that_are_not_the_recorded_or_not_in_the_image(tmp_path):
    assert build(tmp_path, files={bl.CARD: bytes(8192) + GOOD + b"BL31" + blob(nodes()) + bytes(9) + SCRIPT}) == [] # both trees are the same here
    other = blob(nodes(cap=600000000))
    assert build(tmp_path, files={bl.BOOT: GOOD + other})[0].endswith("another boot file")
    assert any("another Linux device tree" in b for b in build(tmp_path, files={bl.CARD: bytes(8192) + GOOD + b"BL31"}))
    build(tmp_path)
    (tmp_path / bl.SPL).write_bytes(b"new")
    assert any(b == f"{bl.SPL} is not the recorded one" for b in bl.problems(tmp_path, tmp_path / "SUMS"))
    (tmp_path / bl.SPL).unlink()
    assert list(bl.problems(tmp_path, tmp_path / "SUMS")) == [f"{bl.SPL} is missing"]


def test_a_kernel_without_the_drivers_fails(tmp_path):
    assert "SUN8I_THERMAL" in build(tmp_path, kernel=[k for k in bl.KERNEL if k != "SUN8I_THERMAL"])[0]


def test_the_limit_of_the_hdmi_pixel_clock(tmp_path):
    assert "no limit for the HDMI" in build(tmp_path, files={bl.IMAGE: kernel_image(name=b"other.max_clock")})[0]
    assert "no limit for the HDMI" in build(tmp_path, files={bl.IMAGE: kernel_image()[:-24]})[0]
    assert "clock of 594000 kHz" in build(tmp_path, files={bl.IMAGE: kernel_image(594000)})[0]
    raised = SCRIPT.replace(b"tty0", b"tty0 sun8i_drm_hdmi.max_clock=297000")
    assert any("boot script changes" in b for b in build(tmp_path, files={bl.SCRIPT: raised}))


@pytest.mark.parametrize("port, words", [
    (card(drive=0x20), "PF2 has drive level 2, wanted 3"), (card(drive=0xaba), "PF0, PF1, PF3, PF4, PF5 has drive level 2, wanted 0"), (card(drive=0xfff), "PF0, PF1, PF3, PF4, PF5 has drive level 3, wanted"), (card(hz=52000000), "up to 52.00 MHz, wanted at most 40"),
    (card(hz=50000000), "up to 50.00 MHz"), (card(config=0x222322), "PF2 has function 3"), (card(pull=0x545), "PF2 has pull 0"),
    (card(drive=0x0, keep=0x30), "does not set all of PF0 to PF5"), (card(least=100000), "0 ways to set"), (b"", "0 ways to set"), (card() + card(hz=30000000), "2 ways to set")])
def test_the_card_in_the_machine_code_of_the_spl(tmp_path, port, words):
    bad = build(tmp_path, port=port)
    assert len(bad) == 1 and bad[0].startswith("SPL, card: ") and words in bad[0]


def test_a_slower_card_in_the_spl_passes(tmp_path):
    assert build(tmp_path, port=card(hz=25000000)) == []
    assert build(tmp_path, port=card() + card()) == []                          # the same way twice, as with a function that calls the first


@pytest.mark.parametrize("cpu, config, words", [
    (cpu_clock(then=1032000000), 1032000000, ["CONFIG_SYS_CLK_FREQ is 1032 MHz", "SPL, CPU: up to 1032 MHz, wanted at most 1008"]),
    (cpu_clock(then=1032000000), 1008000000, ["up to 1032 MHz"]),                # the setting alone does not tell what was built
    (cpu_clock(), 1032000000, ["CONFIG_SYS_CLK_FREQ is 1032 MHz"]),
    (cpu_clock(then=816000000), 1008000000, ["up to 816 MHz, CONFIG_SYS_CLK_FREQ is 1008 MHz"]),
    (cpu_clock(first=34), 1008000000, ["starts at 816 MHz, wanted at most 408"]),
    (cpu_clock(first=43), 1008000000, ["starts at 1008 MHz, wanted at most 408", "up to 1032 MHz"]),
    (cpu_clock(keep=0xffc0fff0), 1008000000, ["cannot be read"]),                # the old factor stays in the register
    (cpu_clock(keep=0xffc000f1), 1008000000, ["cannot be read"]),                # and here a divider
    (cpu_clock(into=[0xf9400260]), 1008000000, ["cannot be read"]),              # x0 from memory
    (cpu_clock(into=[0x54000040, *move(0, 1008000000)]), 1008000000, ["cannot be read"]),    # a jump past the first half of the constant
    (cpu_clock() + cpu_clock(), 1008000000, ["cannot be read"]), (b"", 1008000000, ["cannot be read"])])
def test_the_cpu_clock_of_the_spl(tmp_path, cpu, config, words):
    bad = build(tmp_path, cpu=cpu, cpu_config=config)
    assert len(bad) == len(words) and all(any(w in b for b in bad) for w in words), bad


def test_a_slower_cpu_in_the_spl_passes(tmp_path, capsys):
    assert build(tmp_path, cpu=cpu_clock(then=816000000), cpu_config=816000000) == []
    assert "SPL: CPU starts at 408 MHz, then at most 816 MHz" in capsys.readouterr().out


def test_a_u_boot_without_the_cpu_clock_setting_fails(tmp_path):
    bad = build(tmp_path, files={"u-boot.config": uboot_config(480).replace("CONFIG_SYS_CLK_FREQ", "CONFIG_X").encode()})
    assert bad == ["CONFIG_SYS_CLK_FREQ is not set, wanted at most 1008 MHz"]
