#!/usr/bin/env python3
"""check_pins.py: compare the Tau Zero device tree and U-Boot defconfig with the schematic netlist.

It exports the netlist from the KiCad schematic (kicad-cli), decodes the compiled device tree(s)
with dtc, and checks pin by pin:

  1. every pin the device tree uses (pinmux groups, *-gpios, interrupts) sits on the net the
     schematic says it should, and that net really reaches the peripheral pin (UW1 SDIO_CLK,
     TF1 CLK, U61 DI, ...), looking through series resistors where the schematic has them;
  2. the pin function exists in the pinctrl driver of the pinned Linux tree, with the same
     signal name where the driver documents one (TX/RX/SCK/...);
  3. no U1 GPIO net is left without a device-tree binding unless it is listed in UNBOUND_OK with a
     reason (so a new schematic net cannot be forgotten);
  4. dedicated pads (USB, HDMI, DDC/CEC/HPD) reach their connectors;
  5. PMIC rails: AXP313A output pins, device-tree regulator ranges, defconfig voltages (rounded to
     the AXP313A step table), DRAM voltage window, pin-bank supplies;
  6. DDR3 wiring: every H616 DRAM ball goes to the same DRAM ball as in a working reference design;
  7. defconfig-implied pins (R_I2C PMIC bus, UART0 console, SPL SPI NOR and SD pins);
  8. the 5 V tree: every fixed regulator has the input its chip has on the board, and the accessory
     pins of J1 and the 40-pin header are on the output of their limiter U9. Every supply and ground contact
     of both connectors, the voltages, enable pins, current limit resistors and feedback dividers;
     The 1.8 V supplies: every pin of the AVCC regulator U10, the 1.8 V balls of U1, the load and the pull-down;
  9. the power limits of the device tree: highest CPU clock 1008 MHz, shutdown at 105 C, GPU off;
 10. HDMI in the Linux device tree (--linux-dtb): the whole path from the display engine to the connector
     HDMI1 is switched on and linked, and the HDMI supply is the net on U1 VCC_HDMI.

Exit status 0 only if every check passes. Warnings do not fail the run.
"""
import argparse
import csv
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict

errors = []
warnings = []


def fail(msg):
    errors.append(msg)
    print("FAIL  " + msg)


def warn(msg):
    warnings.append(msg)
    print("WARN  " + msg)


def ok(msg):
    print("ok    " + msg)


# ----------------------------------------------------------------------------- netlist
class Netlist:
    def __init__(self, xml_path):
        root = ET.parse(xml_path).getroot()
        self.comps = {}
        self.dnp = {c.get("ref") for c in root.find("components") if any(p.get("name") == "dnp" for p in c.findall("property"))}
        for c in root.find("components"):
            self.comps[c.get("ref")] = c.findtext("value") or ""
        self.pins = {}  # (ref, pin) -> (net, pinfunction)
        self.nets = defaultdict(list)  # net -> [(ref, pin, pinfunction)]
        for n in root.find("nets"):
            name = n.get("name")
            for nd in n:
                self.pins[(nd.get("ref"), nd.get("pin"))] = (name, nd.get("pinfunction") or "")
                self.nets[name].append((nd.get("ref"), nd.get("pin"), nd.get("pinfunction") or ""))
        # U1 pin name (PG18, SDQ0, USB0_DM, ...) -> (ball, net)
        self.soc = {}
        for (ref, pin), (net, fn) in self.pins.items():
            if ref == "U1" and fn:
                self.soc[fn.rsplit("_", 1)[0]] = (pin, net)

    @staticmethod
    def ohms(value):
        m = re.fullmatch(r"([0-9.]+)\s*([RkKMm]?)(\d*)", value.strip())
        if not m:
            return None
        num, unit, tail = m.groups()
        try:
            v = float(num + ("." + tail if tail and unit else ""))
        except ValueError:
            return None
        return v * {"": 1, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6, "m": 1e6}[unit]

    def two_pin_parts(self):
        cnt = defaultdict(list)
        for (ref, pin), (net, _) in self.pins.items():
            cnt[ref].append(net)
        return {r: n for r, n in cnt.items() if len(n) == 2}

    def reach(self, net, max_ohm=1000.0, fet_hops=()):
        """Nets reachable from `net` through series resistors <= max_ohm (and listed FET S-D pairs)."""
        two = self.two_pin_parts()
        seen = {net}
        todo = [net]
        while todo:
            cur = todo.pop()
            for ref, pin, fn in self.nets[cur]:
                other = None
                if ref in two and ref[0] == "R":
                    o = self.ohms(self.comps[ref])
                    if o is not None and o <= max_ohm:
                        other = [x for x in two[ref] if x != cur] or [cur]
                        other = other[0]
                elif ref in fet_hops:
                    if fn.startswith("S_") or fn.startswith("D_"):
                        want = "D_" if fn.startswith("S_") else "S_"
                        for (r3, p3), (n3, f3) in self.pins.items():
                            if r3 == ref and f3.startswith(want):
                                other = n3
                if other and other not in seen and other != "GND" and not other.startswith("unconnected"):
                    seen.add(other)
                    todo.append(other)
        return seen

    def pin_on(self, nets, ref, pin, fn_prefix=None):
        if (ref, pin) not in self.pins:
            return False
        net, fn = self.pins[(ref, pin)]
        if fn_prefix and not fn.startswith(fn_prefix):
            return False
        return net in nets

    def resistor_between(self, net, other_net_pred, lo, hi):
        for ref, pin, fn in self.nets[net]:
            if ref[0] == "R" and ref not in self.dnp and ref in self.two_pin_parts():
                o = self.ohms(self.comps[ref])
                if o is None or not (lo <= o <= hi):
                    continue
                for n2 in self.two_pin_parts()[ref]:
                    if n2 != net and other_net_pred(n2):
                        return ref, o
        return None


def export_netlist(sch, workdir):
    out = os.path.join(workdir, "tau-netlist.xml")
    env = dict(os.environ, TMPDIR=workdir)
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, sch],
                   check=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return out


# ----------------------------------------------------------------------------- device tree
class Node:
    def __init__(self, name, parent):
        self.name, self.parent, self.props, self.children = name, parent, {}, []

    @property
    def path(self):
        if self.parent is None:
            return "/"
        p = self.parent.path
        return (p if p != "/" else "") + "/" + self.name


def tokenize(text):
    i, n = 0, len(text)
    cur = []
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            cur.append(text[i:j + 1])
            i = j + 1
        elif c in "{};":
            s = "".join(cur).strip()
            if s:
                yield ("stmt", s)
            cur = []
            yield (c, None)
            i += 1
        elif c == "/" and text.startswith("/*", i):
            i = text.index("*/", i) + 2
        else:
            cur.append(c)
            i += 1


def parse_dts(text):
    root = Node("", None)
    stack = [root]
    pending = None
    started = False
    for kind, val in tokenize(text):
        if kind == "stmt":
            pending = val
        elif kind == "{":
            if pending == "/":
                node = root
            else:
                node = Node(pending, stack[-1])
                stack[-1].children.append(node)
            stack.append(node)
            pending = None
        elif kind == "}":
            stack.pop()
            pending = None
        elif kind == ";":
            if pending is not None and pending not in ("/dts-v1/",) and not pending.startswith("/memreserve/"):
                m = re.match(r"([^\s=]+)\s*=\s*(.*)$", pending, re.S)
                if m:
                    stack[-1].props[m.group(1)] = m.group(2)
                else:
                    stack[-1].props[pending] = True
            pending = None
    return root


def strings(v):
    return re.findall(r'"((?:[^"\\]|\\.)*)"', v) if isinstance(v, str) else []


def cells(v):
    out = []
    if isinstance(v, str):
        for grp in re.findall(r"<([^>]*)>", v):
            for t in grp.split():
                if t.startswith("/bits/"):
                    continue
                try:
                    out.append(int(t, 0))
                except ValueError:
                    pass
    return out


class DT:
    def __init__(self, dtb, dtc):
        text = subprocess.run([dtc, "-I", "dtb", "-O", "dts", "-qq", dtb], check=True,
                              stdout=subprocess.PIPE, text=True).stdout
        self.root = parse_dts(text)
        self.nodes = []
        self.ph = {}

        def walk(n):
            self.nodes.append(n)
            for p in ("phandle", "linux,phandle"):
                if p in n.props:
                    c = cells(n.props[p])
                    if c:
                        self.ph[c[0]] = n
            for ch in n.children:
                walk(ch)
        walk(self.root)

    def enabled(self, n):
        while n is not None:
            st = strings(n.props.get("status", ""))
            if st and st[0] not in ("okay", "ok"):
                return False
            n = n.parent
        return True

    def find(self, pred):
        return [n for n in self.nodes if pred(n)]

    def is_pio(self, n):
        comp = " ".join(strings(n.props.get("compatible", "")))
        return "sun50i-h616-pinctrl" in comp or "sun50i-h616-r-pinctrl" in comp

    def pin_letter(self, pio, bank):
        comp = " ".join(strings(pio.props.get("compatible", "")))
        return "L" if "-r-pinctrl" in comp else chr(ord("A") + bank)

    def uses(self):
        """Yield dict(kind, pin, label, path) for every pin the enabled device tree touches."""
        out = []
        for n in self.nodes:
            if n.parent is None or not self.enabled(n) or self.is_pio(n) or (n.parent and self.is_pio(n.parent)):
                continue
            for pname, pval in n.props.items():
                if re.fullmatch(r"pinctrl-\d+", pname):
                    for h in cells(pval):
                        g = self.ph.get(h)
                        if g is None:
                            continue
                        func = (strings(g.props.get("function", "")) or [None])[0]
                        for pin in strings(g.props.get("pins", "")):
                            out.append(dict(kind="mux", pin=pin, label=func, path=n.path))
                elif re.search(r"(^|-)gpios?$", pname) and pname not in ("gpio-controller",):
                    c = cells(pval)
                    k = 0
                    while k < len(c):
                        tgt = self.ph.get(c[k])
                        if tgt is None:
                            break
                        ncell = (cells(tgt.props.get("#gpio-cells", "")) or [0])[0]
                        spec = c[k + 1:k + 1 + ncell]
                        if self.is_pio(tgt) and len(spec) >= 2:
                            out.append(dict(kind="gpio", pin="P%s%d" % (self.pin_letter(tgt, spec[0]), spec[1]),
                                            label=pname, path=n.path))
                        k += 1 + ncell
                elif pname == "interrupts":
                    par = n
                    ip = None
                    while par is not None and ip is None:
                        if "interrupt-parent" in par.props:
                            ip = self.ph.get((cells(par.props["interrupt-parent"]) or [None])[0])
                        par = par.parent
                    if ip is not None and self.is_pio(ip):
                        c = cells(pval)
                        for k in range(0, len(c) - 2, 3):
                            out.append(dict(kind="irq", pin="P%s%d" % (self.pin_letter(ip, c[k]), c[k + 1]),
                                            label="interrupts", path=n.path))
        return out

    def regulators(self):
        d = {}
        for n in self.nodes:
            if "regulator-name" in n.props and self.enabled(n):
                nm = strings(n.props["regulator-name"])[0]
                mn = (cells(n.props.get("regulator-min-microvolt", "")) or [None])[0]
                mx = (cells(n.props.get("regulator-max-microvolt", "")) or [None])[0]
                d[nm] = dict(node=n, min=mn, max=mx)
        return d


# ----------------------------------------------------------------------------- pinctrl driver
def parse_pinctrl(paths):
    funcs = defaultdict(dict)  # "PG6" -> {"uart1": "TX"}
    for p in paths:
        txt = open(p).read()
        for m in re.finditer(r"SUNXI_PIN\(SUNXI_PINCTRL_PIN\((\w), (\d+)\),(.*?)(?=SUNXI_PIN\(|\n\};)", txt, re.S):
            pin = "P%s%s" % (m.group(1), m.group(2))
            for f in re.finditer(r'SUNXI_FUNCTION\((0x[0-9a-fA-F]+), "([\w]+)"\)\s*,?\s*(?:/\*\s*(.*?)\s*\*/)?',
                                 m.group(3)):
                funcs[pin][f.group(2)] = (f.group(3) or "").strip()
    return funcs


# ----------------------------------------------------------------------------- the rules
# (pin, expected net, peers (ref, pin number, pinfunction prefix), signal name documented by the driver or None)
MUX_RULES = {
    "mmc0": dict(series=1000, pins=[
        ("PF0", "SDC0_D1", [("TF1", "8", "DAT1")], "D1"),
        ("PF1", "SDC0_D0", [("TF1", "7", "DAT0")], "D0"),
        ("PF2", "SDC0_CLK", [("TF1", "5", "CLK")], "CLK"),
        ("PF3", "SDC0_CMD", [("TF1", "3", "CMD")], "CMD"),
        ("PF4", "SDC0_D3", [("TF1", "2", "CD/DAT3")], "D3"),
        ("PF5", "SDC0_D2", [("TF1", "1", "DAT2")], "D2")]),
    "mmc1": dict(series=1000, pins=[
        ("PG0", "WL_SDIO_CLK", [("UW1", "17", "SDIO_CLK")], "CLK"),
        ("PG1", "WL_SDIO_CMD", [("UW1", "16", "SDIO_CMD")], "CMD"),
        ("PG2", "WL_SDIO_D0", [("UW1", "18", "SDIO_D0")], "D0"),
        ("PG3", "WL_SDIO_D1", [("UW1", "19", "SDIO_D1")], "D1"),
        ("PG4", "WL_SDIO_D2", [("UW1", "14", "SDIO_D2")], "D2"),
        ("PG5", "WL_SDIO_D3", [("UW1", "15", "SDIO_D3")], "D3")]),
    # SoC TX goes to module RXD, SoC RTS to module CTS_N (cross-over checked by the peers)
    "uart1": dict(series=1000, pins=[
        ("PG6", "BT_UART_RX", [("UW1", "43", "UART_RXD")], "TX"),
        ("PG7", "BT_UART_TX", [("UW1", "42", "UART_TXD")], "RX"),
        ("PG8", "BT_UART_CTS_N", [("UW1", "44", "UART_CTS_N")], "RTS"),
        ("PG9", "BT_UART_RTS_N", [("UW1", "41", "UART_RTS_N")], "CTS")]),
    "uart0": dict(series=1000, pins=[
        ("PH0", "UART0_TX_PH0", [("DP40", "8", "Pin_8")], "TX"),
        ("PH1", "UART0_RX_PH1", [("DP40", "10", "Pin_10")], "RX")]),
    "uart5": dict(series=1000, pins=[
        ("PH2", "UART5_TX_PH2", [("DP40", "11", "Pin_11")], "TX"),
        ("PH3", "UART5_RX_PH3", [("DP40", "13", "Pin_13")], "RX")]),
    "i2c0": dict(series=1000, pins=[
        ("PI5", "I2C0_SCL_PI5", [("DP40", "15", "Pin_15")], "SCK"),
        ("PI6", "I2C0_SDA_PI6", [("DP40", "22", "Pin_22")], "SDA")]),
    "i2c1": dict(series=1000, pins=[
        ("PI7", "I2C1_SCL_PI7", [("DP40", "5", "Pin_5")], "SCK"),
        ("PI8", "I2C1_SDA_PI8", [("DP40", "3", "Pin_3")], "SDA")]),
    "i2c2": dict(series=1000, pins=[
        ("PI9", "I2C2_SCL_PI9", [("DP40", "28", "Pin_28")], "SCK"),
        ("PI10", "I2C2_SDA_PI10", [("DP40", "27", "Pin_27")], "SDA")]),
    "spi1": dict(series=1000, pins=[
        ("PH5", "SPI1_CS0_N", [("DP40", "24", "Pin_24")], "CS0"),
        ("PH6", "SPI1_CLK", [("DP40", "23", "Pin_23")], "CLK"),
        ("PH7", "SPI1_MOSI", [("DP40", "19", "Pin_19")], "MOSI"),
        ("PH8", "SPI1_MISO", [("DP40", "21", "Pin_21")], "MISO"),
        ("PH9", "SPI1_CS1_N", [("DP40", "26", "Pin_26")], "CS1")]),
    "spi0": dict(series=1000, pins=[
        ("PC0", "/Allwinner H616 SoC Core, 24MHz Clock & SPI0 NOR Boot Flash/SPI0_CLK", [("U61", "6", "CLK")], "CLK"),
        ("PC2", "/Allwinner H616 SoC Core, 24MHz Clock & SPI0 NOR Boot Flash/SPI0_MOSI", [("U61", "5", "DI")], "MOSI"),
        ("PC3", "/Allwinner H616 SoC Core, 24MHz Clock & SPI0 NOR Boot Flash/SPI0_CS0_N", [("U61", "1", "~{CS}")], "CS0"),
        ("PC4", "/Allwinner H616 SoC Core, 24MHz Clock & SPI0 NOR Boot Flash/SPI0_MISO", [("U61", "2", "DO")], "MISO")]),
    "ir_rx": dict(series=1000, pins=[("PH10", "PH10_IR_RX", [("J1", "17", "IR_RX")], None)]),
    "s_i2c": dict(series=1000, pins=[
        ("PL0", "PMU_SCK", [("U2", "6", "SCL")], "SCK"),
        ("PL1", "PMU_SDA", [("U2", "5", "SDA")], "SDA")]),
}

# (pin, kind, property regexp, node path regexp, expected net, peers, series ohm limit)
GPIO_RULES = [
    ("PF6", "gpio", r"^cd-gpios$", r"mmc@", "SDC0_DET_N", [("TF1", "9", "SW_B")], 1000),
    ("PG18", "gpio", r"^reset-gpios$", r"pwrseq", "WL_REG_ON", [("UW1", "12", "WL_REG_ON")], 1000),
    ("PG15", "irq", r"^interrupts$", r"wifi@1", "WL_WAKE_AP", [("UW1", "13", "WL_HOST_WAKE")], 1000),
    ("PG19", "gpio", r"^shutdown-gpios$", r"bluetooth", "BT_REG_ON", [("UW1", "34", "BT_RST_N")], 1000),
    ("PG17", "gpio", r"^device-wakeup-gpios$", r"bluetooth", "AP_WAKE_BT", [("UW1", "6", "BT_WAKE")], 1000),
    ("PG16", "gpio", r"^host-wakeup-gpios$", r"bluetooth", "BT_WAKE_AP", [("UW1", "7", "BT_HOST_WAKE")], 1000),
    ("PC13", "gpio", r"^gpios$", r"leds/led-0", "STATUS_LED", [("D2", "2", "A")], 5000),
    ("PC9", "irq", r"^interrupts$", r"pmic@36", "PMU_IRQ_N", [("U2", "11", "~{IRQ}")], 1000),
]

# U1 GPIO nets that are connected on the board but deliberately have no device-tree binding.
UNBOUND_OK = {
    "PC5": "SDC2 CLK strap (R19 10k pull-down): keeps the boot ROM from seeing an eMMC; no consumer",
    "PC6": "SDC2 CMD strap (R20 10k pull-up): keeps the boot ROM from seeing an eMMC; no consumer",
    "PC12": "40-pin header GPIO (pin 36), left to userspace",
    "PC15": "24-pin FPC GPIO (J1 pin 15)",
    "PC1": "24-pin FPC GPIO (J1 pin 16)",
    "PC10": "40-pin header GPIO (pin 31)", "PC14": "40-pin header GPIO (pin 18)",
    "PH4": "40-pin header GPIO (pin 37)",
    "PI1": "40-pin header GPIO (pin 12)",
    "PI2": "40-pin header GPIO (pin 35)", "PI3": "40-pin header GPIO (pin 40)",
    "PI4": "40-pin header GPIO (pin 38)",
    "PI16": "40-pin header GPIO (pin 29)",
    "PI11": "header PWM1 (pin 7): no PWM node in upstream H616 dtsi, usable as GPIO",
    "PI12": "header PWM2 (pin 33): no PWM node in upstream H616 dtsi, usable as GPIO",
    "PI13": "header PWM3 (pin 32): no PWM node in upstream H616 dtsi, usable as GPIO",
    "PI14": "header PWM4 (pin 16): no PWM node in upstream H616 dtsi, usable as GPIO",
}

# Dedicated (non-muxable) U1 pads and the connector pin they must reach: (pad, [(ref, pin, fn)], series, fets)
DEDICATED = [
    ("USB0_DM", [("TYPEC1", "A7", "DN1"), ("TYPEC1", "B7", "DN2")], 1000, ()),
    ("USB0_DP", [("TYPEC1", "A6", "DP1"), ("TYPEC1", "B6", "DP2")], 1000, ()),
    ("USB1_DM", [("TYPEC2", "A7", "DN1"), ("TYPEC2", "B7", "DN2")], 1000, ()),
    ("USB1_DP", [("TYPEC2", "A6", "DP1"), ("TYPEC2", "B6", "DP2")], 1000, ()),
    ("USB2_DM", [("J1", "5", "USB2_DM")], 1000, ()),
    ("USB2_DP", [("J1", "6", "USB2_DP")], 1000, ()),
    ("USB3_DM", [("J1", "3", "USB3_DM")], 1000, ()),
    ("USB3_DP", [("J1", "4", "USB3_DP")], 1000, ()),
    ("HTX0P", [("HDMI1", "8", "TMDS_DATA0+")], 1000, ()),
    ("HTX0N", [("HDMI1", "9", "TMDS_DATA0-")], 1000, ()),
    ("HTX1P", [("HDMI1", "5", "TMDS_DATA1+")], 1000, ()),
    ("HTX1N", [("HDMI1", "6", "TMDS_DATA1-")], 1000, ()),
    ("HTX2P", [("HDMI1", "2", "TMDS_DATA2+")], 1000, ()),
    ("HTX2N", [("HDMI1", "3", "TMDS_DATA2-")], 1000, ()),
    ("HTXCP", [("HDMI1", "11", "TMDS_CLOCK+")], 1000, ()),
    ("HTXCN", [("HDMI1", "12", "TMDS_CLOCK-")], 1000, ()),
    ("HSCL", [("HDMI1", "15", "SCL")], 1000, ("Q4",)),
    ("HSDA", [("HDMI1", "16", "SDA")], 1000, ("Q5",)),
    ("HCEC", [("HDMI1", "14", "CEC")], 1000, ()),
    ("HHPD", [("HDMI1", "19", "HP_DETECT")], 10000, ()),
]

# DT regulator-name -> schematic net it drives
REG_NETS = {
    "vcc-5v": "+5V", "vcc-5v1": "+5V1", "acc-5v": "ACC_5V", "vcc-3v3": "+3V3", "vcc3v3-io": "+3V3_VCC_IO", "vcc1v8": "+1V8",
    "vdd-gpu-sys": "+0V9_VDD_SYS", "vdd-cpu": "+0V9_VDD_CPU", "vdd-dram": "+1V35_VCC_DRAM",
    "usb1-vbus": "/Dual USB-C Power and Data, Status LEDs/USB1_VBUS",
    "hdmi-5v": "/Mini-HDMI, MicroSD Slot, 40-Pin GPIO & 24-Pin FPC/HDMI_5V",
}
# DT regulator-name -> chip, its input pin, its output pin (None: the output is behind an inductor)
REG_CHIPS = {
    "vcc-3v3": ("U3", ("4", "IN"), None),
    "vcc-5v1": ("U8", ("10", "VIN"), ("6", "VOUT")),
    "acc-5v": ("U9", ("B1", "VIN"), ("B2", "VOUT")),
    "usb1-vbus": ("U4", ("B1", "VIN"), ("B2", "VOUT")),
    "hdmi-5v": ("U5", ("B1", "VIN"), ("B2", "VOUT")),
}
# DT regulator-name -> volts it must have, exactly, as minimum and maximum
REG_VOLTS = {"vcc-5v": 5.0, "vcc-5v1": 5.05, "acc-5v": 5.0, "vcc-3v3": 3.3, "usb1-vbus": 5.0, "hdmi-5v": 5.0}
# Feedback divider of the adjustable converters: DT regulator, feedback pin, reference voltage, output net
FEEDBACK = [("vcc-5v1", ("U8", "4"), 0.5, "+5V1"), ("vcc-3v3", ("U3", "5"), 0.6, "+3V3")]
# Enable pins that no software controls: directly on a net, or on a divider (net above, ohms up, ohms to GND).
# U4 waits for the USB-C controller U7, see check_dedicated().
ENABLES = [("U9", "A1", "+5V1"), ("U5", "A1", "+3V3_VCC_IO"),
           ("U8", "1", ("+5V", 27e3, 10e3)), ("U3", "1", ("+3V3_VCC_IO", 10e3, 100e3))]
# Current limits: resistor from the ILIM pin to GND
CURRENT_LIMITS = [("U9", "C2", 1500), ("U5", "C2", 4700), ("U4", "C2", 1500), ("U6", "9", 1270)]
# Fixed-voltage parts: the last two digits are the output voltage. The second one is the second source in docs/fab/parts-audit.md.
REGULATOR_PARTS = {"U10": ("TLV76718DRVR", "TLV75718PDRVR")}
# The 1.8 V supplies: U10 (TI TLV767 SLVSE84D, table 5-1) makes +1V8_AVCC out of +5V while +1V8 (VCC_PLL) is up.
REGULATOR_PINS = {"U10": {"1": "+1V8_AVCC", "2": "+1V8_AVCC", "3": "GND", "4": "+1V8", "5": "GND", "6": "+5V", "7": "GND"}}
# The 1.8 V supply balls of U1 (H616 datasheet, ball table). No other ball of U1 may be on these nets.
SOC_SUPPLY = {"+1V8": "D11 D12 F18 L14", "+1V8_AVCC": "D18 H17 H20"}
# Resistors to GND: R55 is the 1 mA from which U10 holds 1 %, R56 keeps EN of U10 low against its internal pull-up while the PMIC is off
PULL_DOWNS = [("+1V8_AVCC", 1500), ("+1V8", 10e3)]
# Capacitors to GND that U10 needs: net, least nominal uF (TLV767 section 6.3: 1 uF at the output; C56 and C57 with 4.7 uF each are fitted)
REGULATOR_CAPS = [("+5V", 2.2), ("+1V8_AVCC", 4.4)]
# Supply and ground contacts of the accessory connectors. Every other contact is a signal or open.
CONNECTOR_POWER = {
    "J1": {"ACC_5V": "1 12 23", "+3V3": "9", "GND": "2 7 8 10 13 19 21 22 24 25 26"},
    "DP40": {"ACC_5V": "2 4", "+3V3": "1 17", "GND": "6 9 14 20 25 30 34 39"},
}
# PMIC output pin -> DT regulator node name -> net
PMIC_OUT = {"DCDC1": ("dcdc1", "+0V9_VDD_SYS"), "DCDC2": ("dcdc2", "+0V9_VDD_CPU"),
            "DCDC3": ("dcdc3", "+1V35_VCC_DRAM"), "ALDO1": ("aldo1", "+1V8"), "DLDO1": ("dldo1", "+3V3_VCC_IO")}
# AXP313A DCDC register model, from U-Boot drivers/power/axp_spl.c (AXP313 block): min, max, step, split
AXP313_DCDC = {1: (500, 1540, 10, 70), 2: (500, 1540, 10, 70), 3: (500, 1840, 10, 70)}

NC_DRAM_BALLS = {"J1", "J9", "L1", "L9"}


def nominal(net):
    m = re.search(r"\+(\d)V(\d+)", net)
    return float("%s.%s" % m.groups()) if m else None


def axp_actual_mv(dcdc, mv):
    mn, mx, step, split = AXP313_DCDC[dcdc]
    mv = max(mn, min(mx, mv))
    v = mv - mn
    if v <= split * step:
        cfg = v // step
    else:
        cfg = split + (v - split * step) // (step * 2)
    if cfg <= split:
        return mn + cfg * step, cfg
    return mn + split * step + (cfg - split) * 2 * step, cfg


# ----------------------------------------------------------------------------- checks
def check_dt(nl, dt, label, funcs):
    print("\n--- device tree: %s" % label)
    uses = dt.uses()
    seen_pins = defaultdict(list)
    bound = set()
    for u in uses:
        seen_pins[u["pin"]].append(u)
        bound.add(u["pin"])

    def net_of(pin):
        return nl.soc.get(pin)

    def verify(pin, expect_net, peers, series, tag, fets=()):
        ball, net = net_of(pin) or (None, None)
        if net is None:
            fail("%s: %s is not a U1 pin in the netlist" % (tag, pin))
            return
        if net.startswith("unconnected"):
            fail("%s: %s (ball %s) is unconnected in the schematic" % (tag, pin, ball))
            return
        r = nl.reach(net, series, fets)
        if expect_net not in r:
            fail("%s: %s (ball %s) is on net %r, expected %r (reachable: %s)" % (tag, pin, ball, net, expect_net, sorted(r)))
            return
        for ref, pn, fn in peers:
            if not nl.pin_on(r, ref, pn, fn):
                got = nl.pins.get((ref, pn), ("-", "-"))
                fail("%s: %s net %r does not reach %s.%s (%s); that pin is on %r (%s)" % (
                    tag, pin, net, ref, pn, fn, got[0], got[1]))
                return
        ok("%s: %s (ball %s) net %s -> %s" % (tag, pin, ball, net, ", ".join("%s.%s(%s)" % p for p in peers)))

    # pinmux groups
    mux_used = defaultdict(dict)  # function -> {pin: path}
    for u in uses:
        if u["kind"] == "mux":
            mux_used[u["label"]][u["pin"]] = u["path"]
            if u["label"] not in funcs.get(u["pin"], {}):
                fail("%s: pinctrl driver has no function %r on %s (it offers %s)" % (
                    label, u["label"], u["pin"], sorted(funcs.get(u["pin"], {})) or "nothing"))
    for func, pins in sorted(mux_used.items()):
        rule = MUX_RULES.get(func)
        if rule is None:
            for p in pins:
                fail("%s: pin %s muxed to %r has no rule in check_pins.py MUX_RULES" % (label, p, func))
            continue
        expected = {r[0]: r for r in rule["pins"]}
        for p, path in sorted(pins.items()):
            if p not in expected:
                fail("%s: device tree muxes %s to %s (node %s) but the schematic table has no such %s pin" % (
                    label, p, func, path, func))
                continue
            pin, net, peers, sig = expected[p]
            drv_sig = funcs.get(p, {}).get(func, "")
            if sig and drv_sig and drv_sig != sig:
                fail("%s: %s function %s is signal %r in the pinctrl driver, schematic table wants %r" % (
                    label, p, func, drv_sig, sig))
            verify(p, net, peers, rule["series"], "%s mux %s" % (label, func))
        for p in expected:
            if p not in pins:
                fail("%s: schematic pin %s (%s) is wired for %s but the device tree does not mux it" % (
                    label, p, expected[p][1], func))

    # gpio / irq rules
    for pin, kind, prop_re, path_re, net, peers, series in GPIO_RULES:
        hits = [u for u in seen_pins.get(pin, []) if u["kind"] == kind and re.search(prop_re, u["label"])
                and re.search(path_re, u["path"])]
        if not hits:
            fail("%s: expected a %s on %s (%s, net %s) in a node matching %r, none found; uses of that pin: %s" % (
                label, kind, pin, prop_re, net, path_re, [(x["kind"], x["label"], x["path"]) for x in seen_pins.get(pin, [])]))
            continue
        verify(pin, net, peers, series, "%s %s %s" % (label, kind, hits[0]["path"].split("/")[-1] + ":" + hits[0]["label"]))
    expected_gpio_pins = {r[0] for r in GPIO_RULES}
    for u in uses:
        if u["kind"] in ("gpio", "irq") and u["pin"] not in expected_gpio_pins:
            fail("%s: %s %s=%s in %s has no rule in check_pins.py GPIO_RULES" % (label, u["kind"], u["label"], u["pin"], u["path"]))
    # one pin, one owner (mux groups may legitimately be listed together with gpio only if not both)
    for pin, lst in seen_pins.items():
        kinds = {(x["kind"], x["label"]) for x in lst if x["kind"] != "irq"}
        if len({k for k, _ in kinds}) > 1:
            fail("%s: pin %s is used both as mux and gpio: %s" % (label, pin, sorted(kinds)))
        if len({x["path"] + x["label"] for x in lst if x["kind"] == "mux"}) > 1 and \
                len({x["label"] for x in lst if x["kind"] == "mux"}) > 1:
            fail("%s: pin %s is muxed to two functions: %s" % (label, pin, sorted({x["label"] for x in lst})))

    # completeness: connected GPIO nets without binding
    for pin, (ball, net) in sorted(nl.soc.items()):
        if re.fullmatch(r"P[A-L]\d+", pin) and not net.startswith("unconnected"):
            if pin in bound:
                continue
            if pin in UNBOUND_OK:
                continue
            fail("%s: U1 %s (ball %s, net %s) is connected but has no device-tree binding and is not in UNBOUND_OK" % (
                label, pin, ball, net))
    for pin in UNBOUND_OK:
        if pin in bound:
            warn("%s: %s is listed in UNBOUND_OK but the device tree uses it" % (label, pin))
        elif pin not in nl.soc or nl.soc[pin][1].startswith("unconnected"):
            warn("%s: %s is in UNBOUND_OK but unconnected/absent in the netlist (stale entry)" % (label, pin))

    # regulators
    regs = dt.regulators()
    for name, net in REG_NETS.items():
        if name not in regs:
            fail("%s: device tree has no regulator named %r (schematic net %s)" % (label, name, net))
    for name in regs:
        if name not in REG_NETS:
            fail("%s: regulator %r is not mapped to a schematic net in REG_NETS" % (label, name))
    for pin, (rname, net) in PMIC_OUT.items():
        u2 = [(p, n) for (r, p), (n, fn) in nl.pins.items() if r == "U2" and fn.startswith(pin + "_")]
        if not u2 or u2[0][1] != net:
            fail("%s: AXP313A %s is on net %s, expected %s" % (label, pin, u2[0][1] if u2 else None, net))
            continue
        nm = [k for k, v in REG_NETS.items() if v == net][0]
        r = regs.get(nm)
        if not r:
            continue
        nom = nominal(net)
        mn, mx = r["min"] / 1e6, r["max"] / 1e6
        if mn == mx:
            good = abs(mn - nom) / nom <= 0.01
        else:
            good = mn <= nom <= mx
        if good:
            ok("%s: PMIC %s -> net %s (nominal %.2f V) DT range %.2f..%.2f V" % (label, pin, net, nom, mn, mx))
        else:
            fail("%s: PMIC %s drives %s (nominal %.2f V) but DT regulator %r allows %.3f..%.3f V" % (
                label, pin, net, nom, nm, mn, mx))
        parent_ok = r["node"].parent and r["node"].parent.parent and "x-powers,axp313a" in " ".join(
            strings(r["node"].parent.parent.props.get("compatible", "")))
        if not parent_ok:
            fail("%s: regulator %r is not under the x-powers,axp313a node" % (label, nm))
    # fixed regulators: same input and output net as the chip on the board
    byid = {id(v["node"]): k for k, v in regs.items()}
    for name, (ref, vin, vout) in REG_CHIPS.items():
        if name not in regs:
            continue    # already reported above
        tgt = dt.ph.get((cells(regs[name]["node"].props.get("vin-supply", "")) or [None])[0])
        src = byid.get(id(tgt)) if tgt is not None else None
        ends = [("vin-supply", src, vin)] + ([("output", name, vout)] if vout else [])
        bad = [(what, reg, pn, fn) for what, reg, (pn, fn) in ends
               if reg is None or not nl.pin_on({REG_NETS.get(reg)}, ref, pn, fn)]
        for what, reg, pn, fn in bad:
            fail("%s: regulator %s %s is %s (net %s) but %s.%s (%s) is on %s" % (
                label, name, what, reg, REG_NETS.get(reg), ref, pn, fn, nl.pins.get((ref, pn), ("nothing",))[0]))
        if not bad:
            ok("%s: regulator %s = %s, input net %s" % (label, name, ref, REG_NETS[src]))
    for name, volts in REG_VOLTS.items():
        if name in regs:
            lo, hi = [(regs[name][k] or 0) / 1e6 for k in ("min", "max")]
            if lo != hi or abs(lo - volts) > 1e-6:
                fail("%s: regulator %s is %s V, expected %.3f V" % (label, name, "%.3f" % lo if lo == hi else "%.3f..%.3f" % (lo, hi), volts))
            else:
                ok("%s: regulator %s is %.3f V" % (label, name, lo))
    # pin-bank supplies
    pio = [n for n in dt.nodes if n.props.get("compatible") and "sun50i-h616-pinctrl" in " ".join(strings(n.props["compatible"]))]
    bank_pin = {"pc": "VCC_PC", "pf": "VCC_IO", "pg": "VCC_PG", "ph": "VCC_IO", "pi": "VCC_PI"}
    rev = {id(v["node"]): k for k, v in regs.items()}
    if pio:
        for bank, ballfn in bank_pin.items():
            prop = "vcc-%s-supply" % bank
            h = (cells(pio[0].props.get(prop, "")) or [None])[0]
            tgt = dt.ph.get(h)
            want = [n for (r, p), (n, fn) in nl.pins.items() if r == "U1" and fn.startswith(ballfn + "_")]
            if tgt is None or id(tgt) not in rev:
                fail("%s: pio %s missing or not a named regulator" % (label, prop))
            elif REG_NETS.get(rev[id(tgt)]) not in want:
                fail("%s: pio %s = %r (net %s) but U1 %s is on net %s" % (
                    label, prop, rev[id(tgt)], REG_NETS.get(rev[id(tgt)]), ballfn, want))
            else:
                ok("%s: pio %s -> %s == U1 %s net %s" % (label, prop, rev[id(tgt)], ballfn, want[0]))

    # supplies of peripherals
    def supply(node_re, prop, peer_ref, peer_pins, nm):
        for n in dt.nodes:
            if re.search(node_re, n.path) and prop in n.props and dt.enabled(n):
                h = (cells(n.props[prop]) or [None])[0]
                tgt = dt.ph.get(h)
                if tgt is None or id(tgt) not in rev:
                    fail("%s: %s %s is not a named regulator" % (label, n.path, prop))
                    return
                net = REG_NETS[rev[id(tgt)]]
                for pn, fnp in peer_pins:
                    pnet = nl.pins.get((peer_ref, pn), ("?", ""))[0]
                    if pnet != net:
                        fail("%s: %s %s -> %s (net %s) but %s.%s (%s) is on %s" % (
                            label, nm, prop, rev[id(tgt)], net, peer_ref, pn, fnp, pnet))
                        return
                ok("%s: %s %s -> %s == %s" % (label, nm, prop, rev[id(tgt)], net))
                return
        fail("%s: no node %r with %s" % (label, node_re, prop))
    supply(r"/mmc@4020000$", "vmmc-supply", "TF1", [("4", "VDD")], "SD card")
    supply(r"/mmc@4021000$", "vmmc-supply", "UW1", [("9", "VBAT")], "AP6212")
    supply(r"/mmc@4021000$", "vqmmc-supply", "UW1", [("22", "VDDIO")], "AP6212")
    supply(r"/bluetooth$", "vbat-supply", "UW1", [("9", "VBAT")], "AP6212 BT")
    supply(r"/bluetooth$", "vddio-supply", "UW1", [("22", "VDDIO")], "AP6212 BT")
    supply(r"phy@5100400$", "usb1_vbus-supply", "TYPEC2", [("A4B9", "VBUS"), ("B4A9", "VBUS")], "USB1")
    # the netlist's pin name is "+5V"; the net is ACC_5V
    supply(r"phy@5100400$", "usb2_vbus-supply", "J1", [("1", "+5V"), ("12", "+5V"), ("23", "+5V")], "USB2 (FPC)")
    supply(r"phy@5100400$", "usb3_vbus-supply", "J1", [("1", "+5V"), ("12", "+5V"), ("23", "+5V")], "USB3 (FPC)")
    supply(r"hdmi-connector$", "hdmi-pwr-supply", "HDMI1", [("18", "+5V")], "HDMI")
    return bound


CPU_MAX_HZ = 1008000000     # above it the board can pass the lowest eFuse limit, docs/fab/electrical/CHANGES.md
GPU_NODE = "gpu@1800000"
CRITICAL_MAX_MC = 105000    # 110 C recommended maximum less the 5 C sensor error above 100 C (H616 datasheet)


THROTTLE_MAX_MC = 75000     # the CPU must slow down well before the 105 C shutdown; sun50i-h616.dtsi has 70 C
NO_LIMIT = 0xffffffff       # THERMAL_NO_LIMIT


def check_cooling(dt, label):
    """The passive trip does nothing by itself: a cooling map must tie it to every CPU, with something to slow down to."""
    handles = {cells(n.props["phandle"])[0]: n for n in dt.nodes if "phandle" in n.props}
    cpus = [n for n in dt.nodes if re.search(r"/cpus/cpu@\d+$", n.path)]
    before = len(errors)
    covered = {}
    maps = [n for n in dt.nodes if re.search(r"/thermal-zones/cpu-thermal/cooling-maps/[^/]+$", n.path)]
    if not maps:
        fail("%s: no cooling map in cpu-thermal: nothing slows the CPU down before the shutdown" % label)
        return
    for m in maps:
        trip = handles.get(cells(m.props["trip"])[0]) if "trip" in m.props else None
        if trip is None or strings(trip.props.get("type", "")) != ["passive"] or not trip.path.startswith("/thermal-zones/cpu-thermal/trips/"):
            fail("%s: %s: %s is not a passive trip of cpu-thermal" % (label, m.path, trip.path if trip else "its trip"))
            continue
        temp = cells(trip.props["temperature"])[0]
        dev = cells(m.props.get("cooling-device", b""))
        for i in range(0, len(dev) - 2, 3):
            cpu = handles.get(dev[i])
            if (dev[i + 1], dev[i + 2]) != (NO_LIMIT, NO_LIMIT):
                fail("%s: %s: cooling states %s of %s, expected the full range" % (label, m.path, dev[i + 1:i + 3], cpu.path if cpu else dev[i]))
            elif cpu is not None:
                covered[cpu.path] = min(temp, covered.get(cpu.path, temp))
    for c in cpus:
        if "#cooling-cells" not in c.props or cells(c.props["#cooling-cells"]) != [2]:
            fail("%s: %s has no #cooling-cells = <2>, so it is not a cooling device" % (label, c.path))
        if c.path not in covered:
            fail("%s: %s is in no usable cooling map" % (label, c.path))
        elif covered[c.path] > THROTTLE_MAX_MC:
            fail("%s: %s: throttling starts at %d C, above %d C" % (label, c.path, covered[c.path] // 1000, THROTTLE_MAX_MC // 1000))
    if len(cpus) != 4:
        fail("%s: %d CPUs, expected 4" % (label, len(cpus)))
    # opp-supported-hw is a mask of speed grades (sun50i-cpufreq-nvmem.c): each grade needs a slower clock to go to
    grades = {}
    for n in dt.nodes:
        if "opp-hz" in n.props and "opp-supported-hw" in n.props:
            mask = cells(n.props["opp-supported-hw"])[0]
            for bit in range(32):
                if mask >> bit & 1:
                    grades.setdefault(bit, []).append(cells(n.props["opp-hz"])[-1])
    for bit, hz in sorted(grades.items()):
        if len(hz) < 2:
            fail("%s: speed grade %d has only %s Hz: nothing to throttle to" % (label, bit, hz))
    if not grades:
        fail("%s: no speed grade in the CPU clock table" % label)
    if len(errors) == before:
        ok("%s: CPUs 0 to 3 slow down from %d C, %d speed grades, each down to %d MHz or less" % (
            label, max(covered.values()) // 1000, len(grades), max(min(h) for h in grades.values()) // 1000000))


def check_power(dt, label):
    """The CPU cap, the shutdown temperatures and the GPU of this board, not those of the included files."""
    opps = [cells(n.props["opp-hz"])[-1] for n in dt.nodes
            if "opp-hz" in n.props and "operating-points" in " ".join(strings(n.parent.props.get("compatible", "")))]
    if not opps or max(opps) != CPU_MAX_HZ:
        fail("%s: highest CPU clock is %s, expected %d Hz" % (label, max(opps, default=None), CPU_MAX_HZ))
    else:
        ok("%s: %d CPU clocks, none above %d MHz" % (label, len(opps), CPU_MAX_HZ // 1000000))
    zones = [n for n in dt.nodes if n.parent and n.parent.path.endswith("/thermal-zones")]
    if not any(z.path.endswith("/cpu-thermal") for z in zones):
        fail("%s: no cpu-thermal zone, so nothing shuts the board down" % label)
    for z in zones:
        name = z.path.rsplit("/", 1)[1]
        if not dt.enabled(z):
            fail("%s: %s is disabled, so its trips do nothing" % (label, name))
        handle = cells(z.props["thermal-sensors"])[0] if "thermal-sensors" in z.props else None
        sensor = [n for n in dt.nodes if "phandle" in n.props and cells(n.props["phandle"])[0] == handle]
        if len(sensor) != 1 or not dt.enabled(sensor[0]):
            fail("%s: %s has no trips that work: its sensor is missing or disabled" % (label, name))
        trips = [cells(n.props["temperature"])[0] for n in dt.nodes
                 if n.path.startswith(z.path + "/") and strings(n.props.get("type", "")) == ["critical"]]
        if len(trips) != 1 or trips[0] > CRITICAL_MAX_MC:
            fail("%s: %s critical trip %s above %d" % (label, z.path, trips, CRITICAL_MAX_MC))
        else:
            ok("%s: %s shuts down at %d C" % (label, z.path, trips[0] // 1000))
    if len(zones) < 4:
        fail("%s: only %d thermal zones" % (label, len(zones)))
    gpus = [n for n in dt.nodes if n.path == "/soc/" + GPU_NODE]
    if not gpus:
        fail("%s: no GPU node /soc/%s, so its state is unknown" % (label, GPU_NODE))
    elif dt.enabled(gpus[0]):
        fail("%s: the GPU is enabled. SYS and GPU can pass the 1.5 A of DCDC1, see firmware/BRINGUP.md section 9" % label)
    else:
        ok("%s: the GPU is off" % label)


# Every link of the picture's way out, as node path patterns that must be enabled
DISPLAY_NODES = [r"/display-engine$", r"/mixer@280000$", r"/tcon-top@6510000$", r"/lcd-controller@6515000$",
                 r"/hdmi@6000000$", r"/hdmi-phy@6010000$", r"/hdmi-connector$"]


def check_display(nl, dt, label):
    """HDMI of the Linux device tree. Without one of these nodes or links the board starts with a dark screen."""
    found = {}
    for pat in DISPLAY_NODES:
        n = dt.find(lambda x: re.search(pat, x.path))
        if len(n) != 1 or not dt.enabled(n[0]):
            fail("%s: display node %s is missing or disabled" % (label, pat))
        else:
            found[pat] = n[0]
    if len(found) != len(DISPLAY_NODES):
        return

    def linked(a, b):
        """An endpoint below a points to an endpoint below b and back."""
        for e in dt.nodes:
            if e.path.startswith(a.path + "/") and "remote-endpoint" in e.props:
                r = dt.ph.get(cells(e.props["remote-endpoint"])[0])
                if r is not None and r.path.startswith(b.path + "/") and \
                        dt.ph.get((cells(r.props.get("remote-endpoint", "")) or [None])[0]) is e:
                    return True
        return False
    _, mixer, top, tcon, hdmi, phy, con = [found[p] for p in DISPLAY_NODES]
    for a, b in ((mixer, top), (top, tcon), (tcon, top), (top, hdmi), (hdmi, con)):
        (ok if linked(a, b) else fail)("%s: display link %s to %s" % (label, a.path, b.path))
    if dt.ph.get((cells(hdmi.props.get("phys", "")) or [None])[0]) is not phy:
        fail("%s: the HDMI controller does not use the HDMI PHY" % label)
    regs = {id(v["node"]): k for k, v in dt.regulators().items()}
    tgt = dt.ph.get((cells(hdmi.props.get("hvcc-supply", "")) or [None])[0])
    net = REG_NETS.get(regs.get(id(tgt)))
    want = {n for (r, p), (n, fn) in nl.pins.items() if r == "U1" and fn.startswith("VCC_HDMI")}
    (ok if want == {net} else fail)("%s: HDMI hvcc-supply is on net %s, U1 VCC_HDMI on %s" % (label, net, sorted(want)))


def check_power_wiring(nl):
    """Connector supply pins, enable pins, current limits and feedback dividers of the netlist."""
    print("\n--- accessory connectors, enables, current limits")
    supplies = set(REG_NETS.values()) | {"GND", "/Dual USB-C Power and Data, Status LEDs/TYPEC1_VBUS"}
    for ref, table in CONNECTOR_POWER.items():
        want = {pin: net for net, pins in table.items() for pin in pins.split()}
        have = {pin: net for (r, pin), (net, _) in nl.pins.items() if r == ref}
        bad = 0
        for pin in sorted(set(want) | set(have), key=int):
            got = have.get(pin, "nothing")
            if pin in want and got != want[pin]:
                fail("connector supply: %s.%s is on %s, expected %s" % (ref, pin, got, want[pin]))
                bad += 1
            elif pin not in want and got in supplies:
                fail("connector supply: %s.%s is on %s, expected a signal or nothing" % (ref, pin, got))
                bad += 1
        if not bad:
            ok("connector supply: %s has %s, and no supply on its other pins" % (
                ref, ", ".join("%s on %s" % (net, pins.replace(" ", "/")) for net, pins in table.items())))

    def on(ref, pin):
        return nl.pins.get((ref, pin), ("nothing", ""))[0]

    def resistor(net, other, ohm):
        return nl.resistor_between(net, lambda n: n == other, ohm * .99, ohm * 1.01)
    for ref, pin, how in ENABLES:
        net = on(ref, pin)
        if isinstance(how, str):
            good, text = net == how, how
        else:
            up, r_up, r_down = how
            good = net not in supplies and resistor(net, up, r_up) and resistor(net, "GND", r_down)
            text = "%g ohm to %s and %g ohm to GND" % (r_up, up, r_down)
        (ok if good else fail)("enable: %s.%s is on %s, wanted %s" % (ref, pin, net, text))
    for ref, pin, ohm in CURRENT_LIMITS:
        net = on(ref, pin)
        good = net not in supplies and resistor(net, "GND", ohm)
        (ok if good else fail)("current limit: %s.%s on net %s, wanted %d ohm to GND" % (ref, pin, net, ohm))
    for reg, (ref, pin), vref, out in FEEDBACK:
        net = on(ref, pin)
        up = nl.resistor_between(net, lambda n: n == out, 1, 1e6)
        down = nl.resistor_between(net, lambda n: n == "GND", 1, 1e6)
        volts = vref * (1 + up[1] / down[1]) if up and down else 0
        (ok if abs(volts / REG_VOLTS[reg] - 1) <= .01 else fail)("feedback: %s.%s sets %.3f V on %s, device tree %.2f V" % (
            ref, pin, volts, out, REG_VOLTS[reg]))


def farads(value):
    m = re.fullmatch(r"([0-9.]+)\s*([munp])F?", value.strip())
    return float(m[1]) * {"m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}[m[2]] if m else 0.


def check_analog_supply(nl):
    """U10 and the 1.8 V balls of U1: a wrong net here damages the SoC or starts AVCC before VCC_PLL."""
    print("\n--- 1.8 V supplies: U10 and U1")
    for ref, parts in REGULATOR_PARTS.items():
        value = nl.comps.get(ref, "")
        (ok if value in parts else fail)("regulator: %s is %s, wanted %s" % (ref, value or "without a value", " or ".join(parts)))
    for ref, table in REGULATOR_PINS.items():
        for pin, want in table.items():
            net = nl.pins.get((ref, pin), ("nothing", ""))[0]
            (ok if net == want and ref not in nl.dnp else fail)("regulator: %s.%s is on %s, wanted %s" % (ref, pin, net, want))
    for want, balls in SOC_SUPPLY.items():
        for ball in balls.split():
            net = nl.pins.get(("U1", ball), ("nothing", ""))[0]
            (ok if net == want else fail)("SoC supply: U1.%s is on %s, wanted %s" % (ball, net, want))
        for ball in sorted({pin for ref, pin, _ in nl.nets[want] if ref == "U1"} - set(balls.split())):
            fail("SoC supply: U1.%s is on %s, which is not for this ball" % (ball, want))
    for net, ohm in PULL_DOWNS:
        good = nl.resistor_between(net, lambda n: n == "GND", ohm * .99, ohm * 1.01)
        (ok if good else fail)("load: %s wants %d ohm to GND, %s" % (net, ohm, "it is %s" % good[0] if good else "none found"))
    two = nl.two_pin_parts()
    for net, least in REGULATOR_CAPS:
        # On +5V only the capacitor of U10 has this value, the others are larger and stand at other parts.
        parts = {ref: farads(nl.comps[ref]) * 1e6 for ref, _, _ in nl.nets[net]
                 if ref[0] == "C" and ref not in nl.dnp and sorted(two.get(ref, [])) == sorted((net, "GND"))}
        have = sum(uF for uF in parts.values() if net != "+5V" or abs(uF - least) < .01)
        (ok if have > least - .01 else fail)("capacitor at %s for U10: %.1f uF, wanted %.1f" % (net, have, least))


def check_dedicated(nl):
    print("\n--- dedicated pads (USB, HDMI)")
    for pad, peers, series, fets in DEDICATED:
        if pad not in nl.soc:
            fail("dedicated: U1 has no pad %s" % pad)
            continue
        ball, net = nl.soc[pad]
        r = nl.reach(net, series, fets)
        bad = [p for p in peers if not nl.pin_on(r, p[0], p[1], p[2])]
        if bad:
            fail("dedicated: U1 %s (ball %s, net %s) does not reach %s" % (pad, ball, net, bad))
        else:
            ok("dedicated: U1 %s (ball %s) net %s -> %s" % (pad, ball, net, ", ".join("%s.%s" % (p[0], p[1]) for p in peers)))
    # USB1 VBUS is hardware controlled: TUSB320 ID -> Q2 gate, Q2 drain -> U4 ON, U4 out -> TYPEC2 VBUS
    pe = lambda ref, pin: nl.pins.get((ref, pin), ("?", ""))[0]
    chain = [
        (pe("U7", "9") == pe("Q2", "1"), "TUSB320 ID (U7.9) drives Q2 gate"),
        (pe("Q2", "3") == pe("U4", "A1"), "Q2 drain drives U4 ON (USB1 VBUS switch)"),
        (pe("U4", "B2") == pe("TYPEC2", "A4B9") == pe("TYPEC2", "B4A9"), "U4 output is TYPEC2 VBUS"),
        (nl.resistor_between(pe("U7", "3"), lambda n: n == "+3V3", 1000, 100000) is not None, "TUSB320 PORT pulled to +3V3 (DFP, host only)"),
    ]
    for good, what in chain:
        (ok if good else fail)("USB1 hardware VBUS control: " + what)
    # Radio: low on SDIO_DATA_2 when WL_REG_ON rises selects gSPI (CYW43438 002-14796 table 18). The pull-ups are inside U1, so nothing else may sit on the line
    ball, net = nl.soc["PG4"]
    far = pe("UW1", "14")
    others = sorted("%s.%s" % (r, p) for n in {net, far} for r, p, _ in nl.nets[n] if (r, p) not in (("U1", ball), ("UW1", "14"), ("RW13", "1"), ("RW13", "2")))
    (fail if others else ok)("radio: WL_SDIO_D2 only joins U1, RW13 and UW1, nothing can pull it low" if not others else
                             "radio: WL_SDIO_D2 also reaches %s; low at start switches the radio to gSPI" % ", ".join(others))
    # USB0 role switch impossible: CC pull-downs only, no ID/VBUS-detect pin on U1
    for cc in ("A5", "B5"):
        cnet = pe("TYPEC1", cc)
        if nl.resistor_between(cnet, lambda n: n == "GND", 4000, 6500) is None:
            fail("USB0: TYPEC1.%s has no 5.1k pull-down, DT assumes sink-only (dr_mode peripheral)" % cc)
        else:
            ok("USB0: TYPEC1.%s 5.1k to GND (sink only, so dr_mode = peripheral)" % cc)
        if any(r == "U1" for r, _, _ in nl.nets[cnet]):
            fail("USB0: CC net %s reaches U1, role detection exists but DT assumes none" % cnet)
    vb = pe("TYPEC1", "A4B9")
    if any(r == "U1" for r, _, _ in nl.nets[vb]):
        fail("USB0: VBUS net reaches U1; DT has no usb0_vbus-det handling")
    else:
        ok("USB0: no VBUS-detect or ID line reaches U1 (net %s)" % vb)


def check_ddr(nl, ref_csv, cfg):
    print("\n--- DDR3 wiring against the reference design")
    rows = [r for r in csv.reader(l for l in open(ref_csv) if not l.startswith("#")) if r]
    nrows = 0
    for soc_ball, soc_pin, dram_ball, dram_pin in rows:
        net = nl.pins.get(("U1", soc_ball), (None, ""))[0]
        if net is None:
            fail("ddr: U1 ball %s missing" % soc_ball)
            continue
        peers = sorted({p for r, p, fn in nl.nets[net] if r == "UD1"})
        if dram_ball in NC_DRAM_BALLS:
            if peers:
                fail("ddr: U1 %s (%s) goes to UD1 %s; reference only has it on the second-rank/NC ball %s" % (
                    soc_ball, soc_pin, peers, dram_ball))
            continue
        nrows += 1
        if peers != [dram_ball]:
            fail("ddr: U1 ball %s (%s, net %s) -> UD1 %s, reference design wires it to DRAM ball %s (%s)" % (
                soc_ball, soc_pin, net, peers, dram_ball, dram_pin))
    if not errors or all(not e.startswith("ddr:") for e in errors):
        ok("ddr: all %d H616 DRAM balls reach the same DRAM balls as the reference design" % nrows)
    # DRAM reset pin proves DDR3 part; M7 (A15) is NC on the 4 Gb Samsung
    if nl.pins.get(("UD1", "T2"), ("", ""))[1].startswith("~{RESET}"):
        ok("ddr: UD1 has the DDR3 RESET# ball, defconfig DDR3 mode matches")
    else:
        fail("ddr: UD1 T2 is not RESET#")
    # ZQ resistors
    for ref, pin, label in (("UD1", "L8", "DRAM ZQ"), ("U1", None, "H616 SZQ")):
        net = nl.pins[(ref, pin)][0] if pin else nl.soc["SZQ"][1]
        r = nl.resistor_between(net, lambda n: n == "GND", 200, 300)
        if r and abs(r[1] - 240) <= 1:
            ok("ddr: %s resistor %s = %g ohm to GND" % (label, r[0], r[1]))
        else:
            fail("ddr: %s net %s has no 240 ohm resistor to GND (found %s)" % (label, net, r))
    # supplies
    u2_dcdc3 = [n for (r, p), (n, fn) in nl.pins.items() if r == "U2" and fn.startswith("DCDC3_")][0]
    ud_vdd = {nl.pins[("UD1", p)][0] for p in ("B2", "D9", "G7", "K2", "K8", "N1", "N9", "R1", "R9")}
    soc_dram = {n for (r, p), (n, fn) in nl.pins.items() if r == "U1" and fn.startswith("VCC_DRAM")}
    if ud_vdd == {u2_dcdc3} and soc_dram == {u2_dcdc3}:
        ok("ddr: DRAM VDD/VDDQ and U1 VCC_DRAM are all on %s = AXP313A DCDC3" % u2_dcdc3)
    else:
        fail("ddr: supply nets differ: UD1 VDD %s, U1 VCC_DRAM %s, DCDC3 %s" % (ud_vdd, soc_dram, u2_dcdc3))
    a18 = {n for (r, p), (n, fn) in nl.pins.items() if r == "U1" and fn.startswith("VDD18_DRAM")}
    if a18 == {"+1V8"}:
        ok("ddr: U1 VDD18_DRAM on +1V8 (AXP313A ALDO1)")
    else:
        fail("ddr: U1 VDD18_DRAM is on %s, expected +1V8" % a18)


TREFI_MAX_NS = 3900         # DDR3L between 85 and 95 C case (JESD79-3); 7800 ns holds up to 85 C only
TRFC_MIN_NS = 260           # 4 Gb DDR3


def check_refresh(path, clk):
    """Refresh timing from the U-Boot source that is compiled, computed as the driver computes it."""
    print("\n--- DRAM refresh")
    src = re.sub(r"/\*.*?\*/|//[^\n]*", "", open(path).read(), flags=re.S)
    ctrl = clk // 2                                 # MHz, ns_to_t() in dram_sun50i_h616.h
    ns_to_t = lambda ns: -(-ctrl * ns // 1000)
    refi = re.findall(r"\btrefi\s*=\s*ns_to_t\((\d+)\)\s*/\s*(\d+)\s*;", src)
    rfc = re.findall(r"\btrfc\s*=\s*ns_to_t\((\d+)\)\s*;", src)
    ras = re.findall(r"\btrasmax\s*=\s*([^;]+);", src)
    if len(refi) != 1 or len(rfc) != 1 or len(ras) != 1:
        fail("%s: cannot read trefi, trfc and trasmax" % path)
        return
    for name in ("trefi", "trfc", "trasmax"):
        if len(re.findall(r"\b%s\s*(?:[-+*/|&^]|<<|>>)?=(?!=)|\b%s\s*(?:\+\+|--)" % (name, name), src)) != 1:
            fail("%s: %s is changed again after its definition" % (path, name))
    if not re.search(r"writel\(\(trefi << 16\) \| trfc, &mctl_ctl->rfshtmg\);", src):
        fail("%s: trefi and trfc are not written to rfshtmg" % path)
    if not re.search(r"\(trasmax << 8\).*?&mctl_ctl->dramtmg\[0\]\);", src, re.S):
        fail("%s: trasmax is not written to dramtmg[0]" % path)
    trefi, trfc = ns_to_t(int(refi[0][0])) // int(refi[0][1]), ns_to_t(int(rfc[0]))
    refi_ns, rfc_ns = trefi * 32 * 1000 / ctrl, trfc * 1000 / ctrl      # rfshtmg counts trefi in 32 controller clocks
    expr = re.sub(r"\s+", " ", ras[0].strip())
    rules = {"(trefi * 9) / 32": trefi * 9 // 32, "(para->clk / 2) / 15": ctrl // 15}
    if expr not in rules:
        fail("%s: unknown rule for tRAS(max): %s" % (path, expr))
        return
    ras_ns = rules[expr] * 1024 * 1000 / ctrl       # dramtmg[0] counts tRAS(max) in 1024 controller clocks
    txt = "refresh interval %.0f ns, tRFC %.0f ns, tRAS(max) %.0f ns at %d MHz" % (refi_ns, rfc_ns, ras_ns, clk)
    before = len(errors)
    if not 0 < refi_ns <= TREFI_MAX_NS:
        fail("%s: refresh interval above %d ns, too long over 85 C case" % (txt, TREFI_MAX_NS))
    if rfc_ns < TRFC_MIN_NS:
        fail("%s: tRFC under %d ns of the 4 Gb part" % (txt, TRFC_MIN_NS))
    if not 0 < ras_ns <= 9 * TREFI_MAX_NS:
        fail("%s: tRAS(max) above 9 x tREFI" % txt)
    if len(errors) == before:
        ok("%s; refresh takes %.1f %% of the time" % (txt, 100 * rfc_ns / refi_ns))


LPO_START_S = 3             # TG-3541CE: 1 s at 25 C, 3 s over its temperature range


def check_radio_hold(path, cfg):
    """WL_REG_ON and BT_REG_ON must stay low until the 32.768 kHz oscillator runs. The mmc-pwrseq delay is counted from
    the release of WL_REG_ON and does not concern BT_REG_ON, so the wait is in the boot script, before the kernel starts."""
    print("\n--- radio enables")
    before = len(errors)
    low, waited = set(), 0
    for line in open(path):
        w = line.split("#")[0].split()
        if w[:2] in (["gpio", "set"], ["gpio", "toggle"], ["gpio", "input"]) and w[2] in ("PG18", "PG19"):
            fail("boot script: '%s' releases %s before the 32.768 kHz clock is sure to run" % (line.strip(), w[2]))
    for line in open(path):
        w = line.split("#")[0].split()
        if w[:1] in (["if"], ["load"], ["booti"]):
            break                       # only what runs every time, before the kernel
        if w[:2] == ["gpio", "clear"]:
            low.add(w[2])
        elif w[:1] == ["sleep"] and {"PG18", "PG19"} <= low:
            waited += int(w[1])
    for pin, name in (("PG18", "WL_REG_ON"), ("PG19", "BT_REG_ON")):
        if pin not in low:
            fail("boot script does not drive %s (%s) low" % (pin, name))
    if waited < LPO_START_S:
        fail("boot script holds the radio enables low for %d s; the 32.768 kHz clock needs up to %d s" % (waited, LPO_START_S))
    if cfg.get("CONFIG_MMC_PWRSEQ") == "y":
        fail("CONFIG_MMC_PWRSEQ: U-Boot could release WL_REG_ON before the wait")
    if cfg.get("CONFIG_CMD_GPIO") != "y" or cfg.get("CONFIG_CMD_SLEEP") != "y":
        fail("U-Boot has no gpio or no sleep command, so the boot script cannot hold the radio enables")
    if len(errors) == before:
        ok("boot script holds PG18 and PG19 low for %d s before the kernel starts" % waited)


def check_defconfig(nl, defconfig, dotconfig, axp_spl):
    print("\n--- defconfig / .config")
    cfg = {}
    for path in (defconfig, dotconfig):
        d = {}
        for line in open(path):
            m = re.match(r"(CONFIG_\w+)=(.*)$", line.strip())
            if m:
                d[m.group(1)] = m.group(2).strip('"')
        cfg[path] = d
    dc = cfg[defconfig]
    full = dict(cfg[dotconfig]) if dotconfig else dict(dc)
    for k, v in dc.items():
        if full.get(k) != v:
            fail(".config differs from defconfig for %s: %r vs %r" % (k, v, full.get(k)))
    if axp_spl:
        txt = open(axp_spl).read()
        blk = re.search(r"CONFIG_AXP313_POWER\)\s*/\* AXP313 \*/\s*static const struct axp_reg_desc_spl axp_spl_dcdc_regulators\[\] = \{(.*?)\};",
                        txt, re.S)
        if blk:
            rows = re.findall(r"\{\s*0x[0-9a-f]+,\s*BIT\(\d\),\s*0x[0-9a-f]+,\s*0x[0-9a-f]+,\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\}", blk.group(1))
            for i, (a, b, c, d) in enumerate(rows, 1):
                if AXP313_DCDC[i] != (int(a), int(b), int(c), int(d)):
                    fail("AXP313 DCDC%d table in check_pins.py is out of date vs U-Boot: %s" % (i, (a, b, c, d)))
            ok("AXP313 DCDC step tables match U-Boot axp_spl.c")
    # PMIC bus pins
    if full.get("CONFIG_R_I2C_ENABLE") == "y" and full.get("CONFIG_AXP313_POWER") == "y":
        for pin, sig, u2pin in (("PL0", "SCK", "6"), ("PL1", "SDA", "5")):
            net = nl.soc[pin][1]
            if nl.pin_on(nl.reach(net), "U2", u2pin):
                ok("defconfig R_I2C_ENABLE: %s (ball %s) net %s -> AXP313A pin %s" % (pin, nl.soc[pin][0], net, u2pin))
            else:
                fail("defconfig R_I2C_ENABLE: %s net %s does not reach AXP313A pin %s" % (pin, net, u2pin))
    else:
        fail("defconfig must enable R_I2C_ENABLE and AXP313_POWER")
    # PMIC voltages
    dcdc = {2: "+0V9_VDD_CPU", 3: "+1V35_VCC_DRAM"}
    for n, net in dcdc.items():
        v = full.get("CONFIG_AXP_DCDC%d_VOLT" % n)
        if v is None:
            fail("defconfig does not set CONFIG_AXP_DCDC%d_VOLT" % n)
            continue
        act, regv = axp_actual_mv(n, int(v))
        nom = nominal(net) * 1000
        msg = "DCDC%d: CONFIG %s mV -> register 0x%02x -> %d mV, net %s nominal %.0f mV" % (n, v, regv, act, net, nom)
        if n == 3:
            lo3l, hi3l, lo15, hi15 = 1283, 1450, 1425, 1575
            if act != int(v):
                fail(msg + " (config value is not an exact AXP313A step)")
            elif lo3l <= act <= hi3l:
                ok(msg + ", inside the DDR3L window 1283..1450 mV (K4B4G1646E dual-voltage)")
                if abs(act - nom) / nom > 0.02:
                    fail(msg + ": more than 2% from the net's nominal")
            elif lo15 <= act <= hi15:
                warn(msg + ": 1.5 V DDR3 window; allowed by the part, but the board rail is named +1V35: use only for first power-up")
            else:
                fail(msg + ": outside both DRAM windows")
        else:
            (ok if abs(act - int(v)) <= 10 else fail)(msg)
    # AXP313A DCDC1 is not configurable in SPL
    if "CONFIG_AXP_DCDC1_VOLT" not in full:
        warn("DCDC1 (+0V9_VDD_SYS) is not set by SPL (Kconfig has no AXP313 option): it runs at the PMIC OTP default; measure it before the first boot")
    # DRAM mode and clock
    if full.get("CONFIG_SUNXI_DRAM_H616_DDR3_1333") == "y":
        ok("defconfig DRAM type DDR3 (SUNXI_DRAM_H616_DDR3_1333) at %s MHz" % full.get("CONFIG_DRAM_CLK"))
    else:
        fail("defconfig is not DDR3")
    clk = int(full.get("CONFIG_DRAM_CLK", "0"))
    if clk % 24 or not 240 <= clk <= 792:
        fail("CONFIG_DRAM_CLK=%d must be a multiple of 24 in 240..792" % clk)
    # CL and CWL that U-Boot takes with this configuration, and the clocks for which the DRAM allows them (K4B4G1646E Rev 1.1 p47 table 51).
    # tests/check_built_limits.py reads the same out of the built SPL
    if full.get("CONFIG_SUNXI_DRAM_H616_DDR3_CL8") == "y":
        pair, low, high = "CL8/CWL6", 1.875, 2.5
    elif int(full.get("CONFIG_DRAM_SUNXI_TPR2", "0"), 0) & 0x100:
        pair, low, high = "CL9/CWL7", 1.5, 1.875
    else:
        pair, low, high = "CL13/CWL9", 1.071, 1.25
    (ok if clk and low <= 1000 / clk < high else fail)("DRAM %s at %d MHz; the data sheet allows this pair above %.0f, up to %.0f MHz" % (pair, clk, 1000 / high, 1000 / low))
    # dram_sun50i_h616.h: bits 20-23 enable write levelling, read calibration, read and write training;
    # bits 16-18 apply fixed delays from TPR10/11/12, which would belong to another board's copper
    tpr10 = int(full.get("CONFIG_DRAM_SUNXI_TPR10", "0"), 0)
    if (tpr10 >> 20) & 0xf != 0xf or (tpr10 >> 16) & 0x7:
        fail("CONFIG_DRAM_SUNXI_TPR10=%#x: DRAM training must be fully on and fixed delays off" % tpr10)
    else:
        ok("defconfig DRAM training: TPR10=%#x, all four steps on, no fixed delays" % tpr10)
    # console
    if full.get("CONFIG_CONS_INDEX") == "1" and full.get("CONFIG_UART0_PORT_F") != "y":
        for pin, sig, hdr in (("PH0", "TX", "8"), ("PH1", "RX", "10")):
            net = nl.soc[pin][1]
            if nl.pin_on(nl.reach(net), "DP40", hdr):
                ok("defconfig console UART0 (CONS_INDEX=1): %s %s -> header DP40.%s" % (pin, sig, hdr))
            else:
                fail("console UART0 %s net %s does not reach header pin %s" % (pin, net, hdr))
    else:
        fail("U-Boot console is not UART0 on PH0/PH1 (CONS_INDEX=%s)" % full.get("CONFIG_CONS_INDEX"))
    # SPL SPI NOR: pins fixed in arch/arm/mach-sunxi/spl_spi_sunxi.c (H616): PC0 PC2 PC3 PC4
    if full.get("CONFIG_SPL_SPI_SUNXI") == "y":
        want = {"PC0": ("CLK", "6"), "PC2": ("DI", "5"), "PC3": ("~{CS}", "1"), "PC4": ("DO", "2")}
        for pin, (fn, pn) in want.items():
            net = nl.soc[pin][1]
            if nl.pin_on(nl.reach(net), "U61", pn, fn):
                ok("defconfig SPL_SPI_SUNXI: %s net %s -> W25Q128 %s" % (pin, net, fn))
            else:
                fail("SPL_SPI_SUNXI: %s net %s does not reach U61 %s" % (pin, net, fn))
    # SPL SD pins PF0..PF5 are hard-coded in board/sunxi/board.c
    for i, fn in enumerate(("DAT1", "DAT0", "CLK", "CMD", "CD/DAT3", "DAT2")):
        pin = "PF%d" % i
        net = nl.soc[pin][1]
        pn = {"DAT1": "8", "DAT0": "7", "CLK": "5", "CMD": "3", "CD/DAT3": "2", "DAT2": "1"}[fn]
        if nl.pin_on(nl.reach(net), "TF1", pn, fn):
            ok("SPL SD boot (fixed PF0-PF5): %s -> TF1 %s" % (pin, fn))
        else:
            fail("SPL SD boot: %s net %s does not reach TF1 %s" % (pin, net, fn))
    return full


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sch", help="KiCad root schematic (exported with kicad-cli)")
    ap.add_argument("--netlist", help="use an already exported kicadxml netlist instead of --sch")
    ap.add_argument("--dtb", action="append", default=[], help="compiled device tree (repeatable)")
    ap.add_argument("--linux-dtb", action="append", default=[], help="compiled device tree for Linux: also checked for HDMI")
    ap.add_argument("--dtc", default="dtc")
    ap.add_argument("--defconfig", required=True)
    ap.add_argument("--dot-config", help="U-Boot build .config (checked against the defconfig)")
    ap.add_argument("--pinctrl", action="append", required=True, help="Linux pinctrl-sun50i-h616*.c (repeatable)")
    ap.add_argument("--axp-spl", help="U-Boot drivers/power/axp_spl.c, to confirm the AXP313 step table")
    ap.add_argument("--reference-ddr", required=True)
    ap.add_argument("--dram-timing", required=True, help="the h616_ddr3_1333.c that is compiled (with u-boot/patches)")
    ap.add_argument("--boot-cmd", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "boot", "boot.cmd"))
    ap.add_argument("--workdir", default=tempfile.gettempdir())
    a = ap.parse_args()

    if not (a.sch or a.netlist):
        ap.error("need --sch or --netlist")
    xml = a.netlist or export_netlist(a.sch, a.workdir)
    nl = Netlist(xml)
    print("netlist: %d components, %d nets, U1 pins named: %d" % (len(nl.comps), len(nl.nets), len(nl.soc)))
    funcs = parse_pinctrl(a.pinctrl)
    print("pinctrl driver: %d pins with functions" % len(funcs))
    if not a.dtb + a.linux_dtb:
        ap.error("need --dtb or --linux-dtb")
    for dtb in a.dtb + a.linux_dtb:
        dt = DT(dtb, a.dtc)
        check_dt(nl, dt, os.path.basename(dtb), funcs)
        check_power(dt, os.path.basename(dtb))
        check_cooling(dt, os.path.basename(dtb))
        if dtb in a.linux_dtb:
            check_display(nl, dt, os.path.basename(dtb))
    check_power_wiring(nl)
    check_analog_supply(nl)
    check_dedicated(nl)
    check_ddr(nl, a.reference_ddr, None)
    cfg = check_defconfig(nl, a.defconfig, a.dot_config or a.defconfig, a.axp_spl)
    check_refresh(a.dram_timing, int(cfg.get("CONFIG_DRAM_CLK", "0")))
    check_radio_hold(a.boot_cmd, cfg)

    print("\n%d error(s), %d warning(s)" % (len(errors), len(warnings)))
    for w in warnings:
        print("  warning: " + w)
    if errors:
        print("check_pins.py: FAILED")
        return 1
    print("check_pins.py: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
