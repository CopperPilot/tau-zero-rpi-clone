"""TABLES.md section 2c: 10 uH with 20 Ohm across it between +5V1 and U4, and more ceramic on +5V1. A proposal, not on the board.

    python3 tools/rescope/choke_option.py

Plain time steps, no SPICE. U8 and U4 as in startup_sim.droop(), but the gain of U8 does not grow with the added capacitance. The inductor loses 30 % at
its rated saturation current and more above it. Freewheel diode from U4.VIN to +5V1: 0.3 V + 0.1 Ohm, less than a small Schottky has at 2 A or more.
"""
VOLT, BASE_F, DEVICE_F = 4.95, 8.2e-6, 10e-6
CABLE = {"plugged in directly": (.06, 20e-9), "1 m cable": (.524, 1e-6)}


def solve(cable=None, more_uF=23.2, henry=10e-6, sat_A=3., ohm=.2, vin_uF=1.3, lag=4e-6, load_A=0., diode=False, end=100e-6, dt=4e-10):
    """cable: a device with 10 uF is plugged in through it. None: a short of 20 mOhm at TYPEC2. Returns dip of +5V1, highest VIN of U4, highest inductor current."""
    gain, c_e, c_k = BASE_F / lag, BASE_F + more_uF * 1e-6, vin_uF * 1e-6
    current = lambda x: sat_A * (x + .1 * x ** 5)       # x: flux over the flux at sat_A without saturation
    low, high = 0., 2.
    for _ in range(60):
        x = (low + high) / 2
        low, high = (x, high) if current(x) < load_A else (low, x)
    r, l = CABLE[cable] if cable else (.02, 20e-9)
    e, k, i8, total = VOLT, VOLT - load_A * ohm, load_A + .061, load_A + .061
    u, dev, i_dev, t = k - load_A * .034, 0., load_A, 0.
    least, most, peak = e, k, 0.
    while t < end:
        coil = current(x)
        damp, back = (e - k) / 20, max(0., (k - e - .3) / .1) if diode else 0.
        switch = min(200. if t < 5e-6 else .99, max(0., (k - u) / .034))
        want = min(2.6, max(0., total + (VOLT - e) * gain))
        i8 += (want - i8) * dt / (lag / 2)
        if want < 2.6 or e > VOLT:
            total += gain / (4 * lag) * (VOLT - e) * dt
        e, k, x, u, i_dev, dev, t = (
            e + (i8 - .061 - coil - damp + back) * dt / c_e, k + (coil + damp - back - switch) * dt / c_k, x + (e - k - coil * ohm) * dt / (henry * sat_A),
            u + (switch - i_dev) * dt / .1e-6, i_dev + (u - dev - i_dev * r) * dt / l, dev + (i_dev - dev / 44) * dt / DEVICE_F if cable else 0., t + dt)
        least, most, peak = min(least, e), max(most, k), max(peak, coil)
    return dict(dip_V=round(VOLT - least, 2), vin_V=round(most, 2), coil_A=round(peak, 2))


def main():
    part = dict(henry=8e-6, sat_A=2.2)
    for diode in (False, True):
        for more in (23.2, 29.):
            for cable in CABLE:
                rows = [solve(cable, more, lag=lag, diode=diode, **kw) for lag in (2e-6, 4e-6) for kw in ({}, part)]
                print(f"{cable}, +{more} uF, diode {diode}: " + ", ".join(f"{k} {min(x[k] for x in rows)} to {max(x[k] for x in rows)}" for k in rows[0]))
        rows = [solve(load_A=.5, more_uF=23.2, lag=lag, diode=diode, **kw) for lag in (2e-6, 4e-6) for kw in ({}, part)]
        print(f"short at TYPEC2, diode {diode}: " + ", ".join(f"{k} {min(x[k] for x in rows)} to {max(x[k] for x in rows)}" for k in rows[0]))


if __name__ == "__main__":
    main()
