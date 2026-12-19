"""Build and replay the illustrative 5 W board current allocation on the saved copper."""

import argparse
import json
from pathlib import Path

from rea_hardware import kicad
from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, critical, dc_drop, feedback, protection


def profile(board, *, scale=1.0):
    pins = {f"{p.ref}.{p.num}": p.net for p in board.pads if p.net}

    def share(ref, net, total, skip=()):
        names = sorted(
            k
            for k, v in pins.items()
            if v == net and k.split(".")[0] == ref and k not in skip
        )
        if not names:
            raise ValueError(f"no {ref} pins on {net}")
        return dict.fromkeys(names, total / len(names))

    # A prescribed current vector, not a measurement or a PMIC model.
    host_in, host_out, hdmi = [pins[p] for p in ("U6.5", "U4.B2", "U5.B2")]
    sys, core, dram, mem18 = [pins[p] for p in ("LP1.2", "LP2.2", "LP3.2", "RD6.1")]
    pg = pins["U1.D7"]
    if pg != pins["U60.F6"] or pg not in ("+1V8", "+3V3"):
        raise ValueError("radio I/O and PG must share the selected supply")
    shared = pg == "+3V3"
    pg_load = {"U1.D7": 0.01, "U60.F6": 0.01}
    # Fixed contact-current experiment. A 3.42 V set point needs more input
    # power than the earlier 3.327 V nominal. At 4.75 V local and 86%
    # assumed efficiency, 0.380 A provides 1.552 W (3.42 V x 0.451 A).
    u3_input = 0.380
    # Reserve for the existing 1k USB bleeder and both 2k DDC pull-ups
    # held low. At 5.3 V and -2.2% resistor error the total is below
    # 11 mA. Charge the DDC return to the HDMI ground contact.
    bleed, ddc = 0.0055, 0.00275
    usb_current = 0.5 + bleed
    hdmi_current = 0.055 + 2 * ddc
    total = 0.95 + usb_current + hdmi_current + u3_input
    # TPS22950, TI SLVSFJ2B 7.5, 54 mOhm at 5 V and 200 mA to
    # 125 C. Its application at the actual voltage/load is a scenario.
    switch_mohm = 54
    loads = {
        host_in: {"TYPEC1.A4B9": -total, "U6.5": total},
        "+5V": {
            "U6.6": -total,
            "U2.2": 0.22,
            "U2.17": 0.37,
            "U2.20": 0.36,
            "U3.4": u3_input,
            "U4.B1": usb_current,
            "U5.B1": hdmi_current,
        },
        host_out: {"U4.B2": -usb_current, "TYPEC2.A4B9": 0.5, "R49.1": bleed},
        hdmi: {"U5.B2": -hdmi_current, "HDMI1.18": 0.055, "RH2.1": ddc, "RH4.1": ddc},
        "+3V3": {
            "L2.2": -0.45 if shared else -0.43,
            "U60.B7": 0.2,
            "U60.F7": 0.12,
            "TF1.4": 0.1,
            "U61.8": 0.01,
        },
        sys: {"LP1.2": -1.1, **share("U1", sys, 1.1)},
        core: {"LP2.2": -1.65, **share("U1", core, 1.65)},
        dram: {"LP3.2": -0.7, **share("U1", dram, 0.2), **share("UD1", dram, 0.5)},
        mem18: {"RD6.1": -0.03, **share("UD1", mem18, 0.03)},
        "+1V8": {
            "U2.15": -0.06 if shared else -0.08,
            "RD6.2": 0.03,
            **share("U1", "+1V8", 0.03, ["U1.D7"]),
        },
        "+3V3_VCC_IO": {"U2.12": -0.06, **share("U1", "+3V3_VCC_IO", 0.06)},
        "GND": {
            "TYPEC1.A1B12": total,
            "TYPEC2.A1B12": -0.50,
            "HDMI1.7": -hdmi_current,
            "R49.2": -bleed,
            "U2.21": 2.62 if shared else 2.64,
            "U3.2": (0.45 if shared else 0.43) - u3_input,
            **share("U1", "GND", -3.05),
            **share("UD1", "GND", -0.53),
            **share("U60", "GND", -0.33),
            "TF1.6": -0.1,
            "U61.4": -0.01,
        },
    }
    loads[pg].update(pg_load)
    if "Y3.4" in pins:
        # Allocate 250 uA including output drive, inside the fixed U3 input scenario.
        loads["+3V3"]["L2.2"] -= 0.00025
        loads["+3V3"]["Y3.4"] = 0.00025
        loads["GND"]["Y3.2"] = -0.00025
        loads["GND"]["U3.2"] += 0.00025
    # Include the divider at nominal voltage and a 0.25 mA scenario
    # allocation for U7 including one default-current Rp. Both are
    # contained in the fixed input allocation. Exclude GPIO/FPC loads.
    for supply, ground, amps in [
        ("R40.1", "R41.2", 0.000060),
        ("U7.12", "U7.10", 0.000250),
    ]:
        loads["+3V3"]["L2.2"] -= amps
        loads["+3V3"][supply] = amps
        loads["GND"][ground] = -amps
        loads["GND"]["U3.2"] += amps
    # Tie only explicitly paired supply contacts at the mating boundary.
    common = {
        host_in: [["TYPEC1.A4B9", "TYPEC1.B4A9"]],
        host_out: [["TYPEC2.A4B9", "TYPEC2.B4A9"]],
        "GND": [["TYPEC1.A1B12", "TYPEC1.B1A12"], ["TYPEC2.A1B12", "TYPEC2.B1A12"]],
    }
    rails = {
        net: {
            "pitch_mm": round(
                (0.5 if net == "GND" else 0.35 if net == dram else 0.15) * scale, 5
            ),
            "equipotential": common.get(net, []),
        }
        for net in loads
    }
    for net, values in loads.items():
        if abs(sum(values.values())) > 1e-8 or any(pins.get(p) != net for p in values):
            raise ValueError(f"unbalanced or wrong rail {net}, {sum(values.values())}")
    budget = []

    def add(name, available, fixed, *pairs):
        path = {pins[a]: (a, b) for a, b in pairs}
        if any(pins[a] != pins[b] for a, b in pairs) or len(path) != len(pairs):
            raise ValueError(name)
        budget.append(
            {"name": name, "available_mV": available, "fixed_mV": fixed, "path": path}
        )

    # 5.000 V at the input mating contact. The optimistic screen omits cable loss.
    bus = ("TYPEC1.A4B9", "U6.5")
    add(
        "USB host 500 mA",
        250,
        total * 45 + usb_current * switch_mohm,
        bus,
        ("U6.6", "U4.B1"),
        ("U4.B2", "TYPEC2.A4B9"),
        ("TYPEC2.A1B12", "TYPEC1.A1B12"),
    )
    add(
        "HDMI 55 mA",
        200,
        total * 45 + hdmi_current * switch_mohm,
        bus,
        ("U6.6", "U5.B1"),
        ("U5.B2", "HDMI1.18"),
        ("HDMI1.7", "TYPEC1.A1B12"),
    )
    # Simple sense-to-load allocation. The feedback gate additionally
    # solves both polarities including controller-to-shunt ground error.
    upper = 47_000 * 0.999 * (1 - 60 * 25e-6)
    lower = 10_000 * 1.001 * (1 + 60 * 25e-6)
    low = 0.588 * (1 + upper / lower) - 50e-9 * upper
    for supply, ground in (("B7", "B6"), ("F7", "G2")):
        add(
            "CYW RF " + supply,
            1000 * (low - 3.2),
            0,
            ("R40.1", "U60." + supply),
            ("U60." + ground, "R41.2"),
        )
    if shared:
        for name, dst, gnd, vmin in [
            ("H616 PG", "U1.D7", "U1.J12", 2.97),
            ("CYW IO", "U60.F6", "U60.G2", 1.71),
            ("LPO", "Y3.4", "Y3.2", 1.62),
        ]:
            add(name, 1000 * (low - vmin), 0, ("R40.1", dst), (gnd, "R41.2"))
    # Provisional DC trace allocations. PMIC accuracy, transients, package
    # drop and RD6 resistance are additional terms.
    for name, src, ref, allow in [
        ("CPU", "U2.1", "U1", 27),
        ("SYS", "U2.16", "U1", 27),
        ("DRAM", "U2.4", "UD1", 33),
        ("IO", "U2.12", "U1", 99),
        ("ALDO", "U2.15", "U1", 54),
    ]:
        for dst in share(ref, pins[src], 1):
            add(
                name + " " + dst,
                allow,
                0,
                (src, dst),
                ("UD1.G1" if ref == "UD1" else "U1.J12", "U2.9"),
            )
    for dst in share("UD1", mem18, 1):
        add(
            "VDD1 " + dst, 54, 0, ("U2.15", "RD6.2"), ("RD6.1", dst), ("UD1.G1", "U2.9")
        )
    cases = [
        {
            "name": "Simultaneous load",
            "role": "required",
            "copper_C": 85,
            "wall_um": 20,
            "currents_A": loads,
            "budgets": budget,
        }
    ]
    return dc_drop.Profile(rails=rails, cases=cases)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--replay", action="store_true")
    parser.add_argument(
        "--sweep", action="store_true", help="Include sensitivity cases"
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Check that the configured profile matches the live board",
    )
    args = parser.parse_args()
    (pcb,) = (args.root / "hardware").glob("*.kicad_pcb")
    board = rt.load(pcb)
    cfg = profile(board, scale=args.scale)
    if args.verify:
        stored = json.loads((args.root / "rea/critical.json").read_text())["dc_drop"]
        if cfg.model_dump(mode="json") != stored:
            raise SystemExit(
                "Reconcile the DC drop model with the current pins and load budget"
            )
        return
    if args.sweep:
        for temp, wall in ((20, 25), (45, 20), (105, 15)):
            cfg.cases.append(
                cfg.cases[0].model_copy(
                    update={
                        "role": "sensitivity",
                        "copper_C": temp,
                        "wall_um": wall,
                        "name": str(temp) + "C",
                    }
                )
            )
        # Lower aggregate efficiency at U3. Supply 0.42 A at 4.75 V, enough
        # for 0.451 A at 3.51 V with 80% conversion efficiency. Other
        # prescribed PMIC currents, output loads and switch values unchanged.
        stressed = cfg.cases[0].model_copy(deep=True)
        stressed.name = "U3 input 420 mA"
        stressed.role = "sensitivity"
        for nodes in stressed.currents_A.values():
            for pin, change in (
                ("TYPEC1.A4B9", -0.04),
                ("U6.5", 0.04),
                ("U6.6", -0.04),
                ("U3.4", 0.04),
                ("TYPEC1.A1B12", 0.04),
                ("U3.2", -0.04),
            ):
                if pin in nodes:
                    nodes[pin] += change
        for item in stressed.budgets:
            if item.name in ("USB host 500 mA", "HDMI 55 mA"):
                item.fixed_mV += 0.04 * 45
        cfg.cases.append(stressed)
    if args.replay:
        r = GateResult("dc", "electrical", "Copper")
        dc_drop.check(board, cfg, r)
        design = critical.Design.model_validate_json(
            (args.root / "rea/critical.json").read_bytes()
        )
        parts = kicad.load_board(pcb).footprints
        feedback.check(board, parts, design.feedback, r)
        protection.check(board, parts, design.protection, cfg, r, design.supply)
        print(
            json.dumps(r.metrics | {"issues": [vars(x) for x in r.findings]}, indent=2)
        )
    else:
        print(cfg.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
