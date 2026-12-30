"""Land patterns as the makers publish them, typed from their drawings for tools/land_overlays.py. No number here comes from our footprints.

Top view, mm, y down. A pad is (name, x, y, w, h) or (name, x, y, w, h, "o") for a round one, or (name, [(x0, y0, x1, y1), ...]) for a joined shape.
kind: "maker" = the maker's own land; "ipc" = no land published, land of the IPC-7351 method from the source named; "library" = no land published, a common library land that is not from an IPC generator; "package" = no land published, compared with the terminals.
term = terminals or balls of the package outline. body = (w, h) about the maker's origin. body_ours = box in OUR footprint frame, from rea/assembly-bodies.json.
limit = largest edge difference already looked at and accepted, with the reason in note. Without it the limit is 0.05 mm.
"""


def two(gap, length, width, names="12"):
    x = (gap + length) / 2
    return [(names[0], -x, 0, length, width), (names[1], x, 0, length, width)]


def row(names, x, y, dx, dy, w, h):
    return [(str(n), x + i * dx, y + i * dy, w, h) for i, n in enumerate(names)]


def grid(rows, cols, pitch, d):
    return [(f"{r}{c}", (c - (cols[0] + cols[-1]) / 2) * pitch, (i - (len(rows) - 1) / 2) * pitch, d, d, "o") for i, r in enumerate(rows) for c in cols]


def ring(n, a, b, w, h):
    """Four sides of n pads, pin 1 at the top of the left side, counted anticlockwise. a = centre of the row, b = step."""
    e = (n - 1) / 2 * b
    return (row(range(1, n + 1), -a, -e, 0, b, w, h) + row(range(n + 1, 2 * n + 1), -e, a, b, 0, h, w)
            + row(range(2 * n + 1, 3 * n + 1), a, e, 0, -b, w, h) + row(range(3 * n + 1, 4 * n + 1), e, -a, -b, 0, h, w))


def corner(name, sx, sy):
    x = sorted((sx * .6, sx * 1.2)), sorted((sx * .6, sx * .85))
    y = sorted((sy * .55, sy * .85)), sorted((sy * .55, sy * 1.2))
    return (name, [(x[0][0], y[0][0], x[0][1], y[0][1]), (x[1][0], y[1][0], x[1][1], y[1][1])])


ALTIUM = "IPC-7351 table as printed at resources.altium.com/p/whats-your-bga-land-pattern-and-footprint (second hand, the standard was not at hand)"
KICAD = "KiCad library 9.0.4"
IPC_CAP = "Land of the KiCad IPC footprint: narrower gap and longer lands than the maker asks. Common practice, accepted"

MAKERS = {
    "BGA-284_L14.0-W12.0-P0.65-TL": dict(
        kind="ipc", src="H616 data sheet Rev 1.0 p59 fig 7-2 (outline only); ball map p58", ipc=ALTIUM + ": 20 % less than the ball at 0.50 and 0.30. No row for 0.35, so 0.28 is our calculation",
        pads=grid("ABCDEFGHJKLMNPRTUV", range(1, 22), .65, .28), term=grid("ABCDEFGHJKLMNPRTUV", range(1, 22), .65, .35), subset=284, body=(14, 12), first="A1",
        tol="ball 0.30 to 0.40, body +/-0.10", note="Land 0.254 is 73 % of the ball: small end, less margin"),
    "TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL": dict(
        kind="ipc", src="Samsung K4B4G1646E Rev 1.1 p7 (outline only)", ipc=ALTIUM + ": ball 0.50, land 0.40, allowed 0.35 to 0.45",
        pads=grid("ABCDEFGHJKLMNPRT", range(1, 10), .8, .40), term=grid("ABCDEFGHJKLMNPRT", range(1, 10), .8, .50), subset=96, body=(7.5, 13.3), first="A1",
        tol="ball +/-0.05, body +/-0.10", note="Land 0.348 is at the lower end of 0.35 to 0.45"),
    "QFN-20_L3.0-W3.0-P0.40-BL-EP1.7": dict(
        kind="ipc", src="AXP313A p29 fig 9-1 (outline only)", ipc=KICAD + ", QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm, made by its IPC generator",
        pads=ring(5, 1.45, .4, .85, .2) + [("21", 0, 0, 1.65, 1.65)], term=ring(5, 1.3, .4, .4, .2) + [("21", 0, 0, 1.65, 1.65)], body=(3, 3),
        tol="b 0.15 to 0.25, L 0.35 to 0.45, D2 1.55 to 1.75, body +/-0.10", limit=.14, note="Toe 0.24 instead of 0.375 past the terminal. Enough for a fillet. Paste covers the whole exposed pad"),
    "Silergy_SY8089AAC": dict(
        kind="maker", src="SY8089 Rev 0.9A p9", pads=row("123", -.95, 1.2, .95, 0, .55, .8) + [("4", .95, -1.2, .55, .8), ("5", -.95, -1.2, .55, .8)], body=(2.99, 1.6),
        tol="body 2.88 to 3.10 x 1.50 to 1.70, over leads 2.70 to 3.00"),
    "AP6212_12x12_P0.90_AMPAK": dict(
        kind="maker", src="AP6212 p14 (PDF page 16), body p13",
        pads=ring(11, 5.6875, .9, 1.125, .5) + [("45", -2.7, -3.6, .6, .6, "o"), ("46", -.9, -3.6, .6, .6, "o"), ("47", .9, -3.6, .6, .6, "o")], body=(12, 12), tol="body +/-0.10"),
    "HDMI-SMD_A71-05H4-111N1": dict(
        kind="maker", src="XKB A71-05H4-111N1 rev A0",
        pads=row(range(1, 20), 3.6, 0, -.4, 0, .23, 1.2) + [("20", -5.425, 1.15, 1.25, 2), ("21", 5.425, 1.15, 1.25, 2), ("22", -5.425, 5.65, 1.25, 1.8), ("23", 5.425, 5.65, 1.25, 1.8)],
        holes=[("20", -5.425, 1.15, .65, 1.4), ("21", 5.425, 1.15, .65, 1.4), ("22", -5.425, 5.65, .65, 1.2), ("23", 5.425, 5.65, .65, 1.2), ("", -3.75, 1.95, .99, .99), ("", 3.75, 1.95, .99, .99)],
        body_ours=(-5.6, -3.42, 5.6, 5.28), limit=.08, tol="+/-0.2 up to 4 mm, pads 0.03 in place", note="Shell lands 0.15 narrower (0.075 a side), rear slot 0.10 longer"),
    "HRO_TYPE-C-31-M-12": dict(
        kind="maker", src="HRO TYPE-C-31-M-12 rev A",
        pads=[(n, x, -1.07, w, 1.14) for n, x, w in (("A1B12", -3.2, .6), ("A4B9", -2.4, .6), ("B8", -1.75, .3), ("A5", -1.25, .3), ("B7", -.75, .3), ("A6", -.25, .3),
              ("A7", .25, .3), ("B6", .75, .3), ("A8", 1.25, .3), ("B5", 1.75, .3), ("B4A9", 2.4, .6), ("B1A12", 3.2, .6))]
        + [("1", 4.325, -.5, .9, 2), ("4", -4.325, -.5, .9, 2), ("2", 4.325, 3.68, .9, 1.7), ("3", -4.325, 3.68, .9, 1.7)],
        holes=[("1", 4.325, -.5, .6, 1.7), ("4", -4.325, -.5, .6, 1.7), ("2", 4.325, 3.68, .6, 1.4), ("3", -4.325, 3.68, .6, 1.4), ("", -2.89, 0, .6, .6), ("", 2.89, 0, .6, .6)],
        body_ours=(-4.47, -2.28, 4.47, 5.07), first="A1B12", limit=.10, tol="+/-0.05 on the layout", note="Shell lands larger than asked, slots 0.05 wider"),
    "SD-SMD_DM3AT-SF-PEJM5": dict(
        kind="maker", src="Hirose EDC-325165-00-00",
        pads=row(range(1, 9), 0, -.6, -1.1, 0, .7, 1.2) + [("9", -8.65, -.6, .7, 1.2), ("14", 1.55, -.6, 1, 1.2), ("10", -9.6, 3.7, 1, 1.2), ("11", -9.6, 9.9, 1, .8), ("12", -9.6, 14.05, 1, 2.8), ("13", 3.9, 14.5, 1.3, 1.9)],
        keep=[(-10, -.15, -9.25, 7.9), (-8.9, 5.7, -8.2, 13.3), (-8.2, 4.4, .5, 6), (.15, 14.1, 2.7, 15.45)], body_ours=(-6.85, -8.15, 7, 9), tol="+/-0.05 on the layout",
        note="Hatched: no conductive traces (Hirose). The board's copper there is listed in the index"),
    "FPC-SMD_24P-P0.50_05A20L24P": dict(
        kind="maker", src="HanElectricity 05A20LXX rev A", pads=row(range(1, 25), -5.75, 0, .5, 0, .3, 1.25) + [("25", 7.44, 2.325, 2, 3), ("26", -7.44, 2.325, 2, 3)],
        body_ours=(-8.205, -1.785, 8.205, 4.715), tol="+/-0.03 pad width, +/-0.05 pitch", note="The maker does not number the contacts, so pin 1 is our choice"),
    "HDR-TH_40P-P2.54-V-M-R2-C20-S2.54": dict(
        kind="maker", src="Bomu 2.54-2*NP H2.54 L11.2 (holes only, no land)",
        holes=[(str(2 * i + 1 + k), (i - 9.5) * 2.54, 1.27 - 2.54 * k, 1.0, 1.0) for i in range(20) for k in (0, 1)], body=(50.8, 5.0), limit=.055,
        tol="pin row +/-0.10, housing 5.0 +/-0.1", note="Holes 0.10 larger than asked, for a 0.64 square pin (0.905 over the corners). The maker does not number the pins"),
    "ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T": dict(
        kind="maker", src="Abracon AANI-CH-0070 Rev A p4", pads=[("1", .3, -.175, .3, .25), ("2", -.3, -.175, .3, .25), ("3", -.3, .175, .3, .25), ("4", .3, .175, .3, .25)], body=(1, .5),
        note="Numbers by function: feed 1 and 4, ground 2 and 3, as the layout drawing shows"),
    "TI_YBH0006_C02": dict(
        kind="maker", src="TPS22950 p24 YBH0006-C02, body p23", pads=[(f"{r}{c}", (c - 1.5) * .4, (i - 1) * .4, .2, .2, "o") for i, r in enumerate("ABC") for c in (1, 2)], body=(.706, 1.106), first="A1",
        tol="ball 0.185 to 0.225, mask up to +0.05"),
    "VQFN-10_L2.0-W2.0-P0.45-TL": dict(
        kind="maker", src="TPS25947 p73 RPW0010A, body p72",
        pads=[corner("1", -1, -1), ("2", -.9, -.225, .6, .25), ("3", -.9, .225, .6, .25), corner("4", -1, 1), ("5", -.25, 0, .3, 2.4), ("6", .25, 0, .3, 2.4),
              corner("7", 1, 1), ("8", .9, .225, .6, .25), ("9", .9, -.225, .6, .25), corner("10", 1, -1)], body=(2, 2), limit=.07, tol="body +/-0.10, mask up to +0.05",
        note="Legs of the corner lands are 0.35 and 0.40 wide instead of 0.25 and 0.30. Nearest other land 0.18 away, 0.20 at the maker"),
    "TUSB320LAI_RWB0012A_TI": dict(
        kind="maker", src="TUSB320LI p35 RWB0012A (land), p34 (outline)",
        pads=[("1", -.65, -.2, .7, .2), ("2", -.65, .2, .7, .2)] + row(range(3, 7), -.6, .75, .4, 0, .2, .5) + [("7", .65, .2, .7, .2), ("8", .65, -.2, .7, .2)] + row(range(9, 13), .6, -.75, -.4, 0, .2, .5),
        body=(1.6, 1.6), tol="body +/-0.05, mask up to +0.05"),
    "VSON-HR-10_2x3_P0.5_TI_DLA0010A": dict(
        kind="maker", src="TPS63802 p36 DLA0010A, body p35",
        pads=row(range(1, 6), -.9, -1, 0, .5, .6, .25) + [("6", .75, 1, .9, .25), ("7", .75, .5, .9, .25), ("8", .55, 0, 1.3, .25), ("9", .75, -.5, .9, .25), ("10", .75, -1, .9, .25)],
        body=(2, 3), tol="body +/-0.10, mask up to +0.07"),
    "WSON-6-1EP_2x2_P0.65_TI_DRV0006A": dict(
        kind="maker", src="TLV767 p38 DRV0006A", pads=row("123", -.975, -.65, 0, .65, .45, .3) + row("456", .975, .65, 0, -.65, .45, .3) + [("7", 0, 0, 1, 1.6)], body=(2, 2), tol="mask up to +0.07"),
    "WSON-8_L6.0-W5.0-P1.27-BL-EP": dict(
        kind="ipc", src="W25Q128JV PDF page 70 section 10.3, package P (outline only)", ipc=KICAD + ", WSON-8-1EP_6x5mm_P1.27mm_EP3.4x4.3mm, made by its IPC generator",
        pads=row("1234", -2.7, -1.905, 0, 1.27, .75, .5) + row("5678", 2.7, 1.905, 0, -1.27, .75, .5) + [("9", 0, 0, 3.4, 4.3)],
        term=row("1234", -2.7, -1.905, 0, 1.27, .6, .4) + row("5678", 2.7, 1.905, 0, -1.27, .6, .4) + [("9", 0, 0, 3.4, 4.3)], body=(6, 5), limit=.58,
        tol="b 0.35 to 0.48, L 0.55 to 0.65, body +/-0.10", note="Toe 0.65 past the terminal: long lands, no fault. Paste covers the whole exposed pad"),
    "OSC_Epson_TG-3541CE": dict(
        kind="maker", src="TG-3541CE rev 3.0 p3",
        pads=[(str(i + 1 if s > 0 else 10 - i), x, s, .7 if i in (0, 4) else .4, .9) for s in (1, -1) for i, x in enumerate((-1.55, -.7, 0, .7, 1.55))], body=(3.2, 2.5), tol="body +/-0.20"),
    "CRYSTAL-SMD_4P-L2.0-W1.6-BL": dict(
        kind="maker", src="YXC YSX211SL p1", pads=[("1", -.7, .55, .9, .8), ("2", .7, .55, .9, .8), ("3", .7, -.55, .9, .8), ("4", -.7, -.55, .9, .8)], body=(2, 1.6), tol="body +/-0.10"),
    "CRYSTAL-SMD_4P-L3.2-W2.5-BL": dict(
        kind="maker", src="HELE X3S026000BG1S-HU p1", pads=[("1", -1.1, .85, 1.4, 1.2), ("2", 1.1, .85, 1.4, 1.2), ("3", 1.1, -.85, 1.4, 1.2), ("4", -1.1, -.85, 1.4, 1.2)], body=(3.2, 2.5), tol="body +/-0.10"),
    "USBLC6-2P6_ST_SOT-666": dict(
        kind="maker", src="Semtech RClamp0502A p7 (SOT-666)", pads=row("123", -.5, .725, .5, 0, .3, .85) + row("456", .5, -.725, -.5, 0, .3, .85), body=(1.6, 1.2), limit=.16,
        tol="over leads 1.55 to 1.70, lead 0.15 to 0.30 wide", note="Lands 0.15 longer to the outside: more room for the fillet"),
    "Tech_Public_RCLAMP0524P_C907837_DFN2510-10": dict(
        kind="maker", src="Tech Public RCLAMP0524P p5",
        pads=[("1", -1, .4375, .2, .675), ("2", -.5, .4375, .2, .675), ("3", 0, 0, .4, 1.55), ("4", .5, .4375, .2, .675), ("5", 1, .4375, .2, .675),
              ("6", 1, -.4375, .2, .675), ("7", .5, -.4375, .2, .675), ("8", 0, 0, .4, 1.55), ("9", -.5, -.4375, .2, .675), ("10", -1, -.4375, .2, .675)], body=(2.5, 1.0), tol="body +/-0.10"),
    "D_DFN0603-2_TPESD0P2RF": dict(kind="maker", src="Tech Public TPESD0P2RF-02LS p4", pads=two(.15, .25, .3), body=(.6, .3), tol="body +/-0.05"),
    "PESD24VF1BL_SOD882_Nexperia": dict(kind="maker", src="Nexperia PESD24VF1BL p8 fig 9", pads=two(.3, .4, .7), body=(.985, .585), tol="body 0.95 to 1.02 x 0.55 to 0.62; mask 0.5 x 0.8, paste 0.3 x 0.6"),
    "DFN-2L_L1.0-W0.6-P0.65-BI": dict(
        kind="maker", src="Tech Public AZ5825-01F p4", pads=two(.3, .5, .6), term=[("1", -.325, 0, .25, .5), ("2", .325, 0, .25, .5)], body=(1, .6), limit=.14, tol="L 0.20 to 0.30, body +/-0.05",
        note="Ours ends 0.13 earlier on the outside. The terminal is covered, toe 0.07: small fillet, accepted"),
    "SOD-323_L1.8-W1.3-LS2.5-RD": dict(kind="maker", src="JCET SOD-323 p3", pads=two(1.45, .7, .7), body=(1.7, 1.3), tol="+/-0.05 on the layout"),
    "LED-SMD_L1.0-W0.5_FC-F1005UGK": dict(kind="maker", src="NationStar FC-F1005 p2", pads=two(.4, .35, .5), body=(1, .5), tol="+/-0.10", note="Pin 1 is the cathode, as the maker numbers it"),
    "SOT-23_L2.9-W1.3-P1.90-LS2.4-BR": dict(
        kind="ipc", src="AO3401A: the sheet has no outline", ipc=KICAD + ", SOT-23 (JEDEC TO-236 AB), made by its IPC generator",
        pads=[("1", -.9375, -.95, 1.475, .6), ("2", -.9375, .95, 1.475, .6), ("3", .9375, 0, 1.475, .6)], body=(1.3, 2.9), limit=.46, note="Same outer end. Ours starts 0.45 later under the body, where the lead does not touch"),
    "SOT-323_L2.0-W1.3-P1.30-LS2.1-TR": dict(
        kind="library", src="ROHM 2SK3018 p1, UMT3 (outline only)", ipc=KICAD + ", SOT-323_SC-70 (drawn by hand there, not by its generator)",
        pads=[("1", -1, .65, .7, .45), ("2", -1, -.65, .7, .45), ("3", 1, 0, .7, .45)], term=[("1", -.95, .65, .2, .3), ("2", -.95, -.65, .2, .3), ("3", .95, 0, .2, .3)], body=(1.25, 2.0), limit=.31,
        note="ROHM numbers source 1 and gate 2, the reverse of the usual SOT-323. Ours follows ROHM. Lands wider and nearer the body, toe 0.20. Lead foot drawn 0.20 long: assumed, the sheet gives only 0.1 min"),
    "KEMET_T490_B_3528_21_DensityB": dict(kind="maker", src="KEMET T2004 T490 p8 table 2, case B, density B", pads=two(1.12, 1.8, 2.23), body=(3.5, 2.8), tol="body +/-0.20", note="Pin 1 is plus"),
    "L_Cybermax_CMLO252010T": dict(kind="maker", src="Cybermax CMLO252010T p1", pads=two(1, .9, 2.1), body=(2.5, 2), tol="body +/-0.20"),
    "L_Abracon_AOTA-B252010S": dict(kind="maker", src="Abracon AOTA-B252010S p3", pads=two(.8, 1, 2), body=(2.5, 2), tol="body +/-0.20"),
    "L_Murata_DFE201612E_2016": dict(kind="package", src="Murata DFE201612E p1 (outline only)", term=two(1, .5, 1.6), body=(2, 1.6), tol="body +/-0.20, terminal 0.5 +/-0.3"),
    "IND-SMD_L2.5-W2.0-B": dict(kind="package", src="PNLS252010 p3 (outline only)", term=two(.8, .85, 2), body=(2.5, 2), tol="body +/-0.30 x +/-0.35, terminal 0.85 max"),
    "SW_SPST_B3U-1000P": dict(kind="maker", src="Omron B3U p A-241", pads=two(2.6, .8, 1.7), body=(3, 2.5), tol="+/-0.10 on the layout"),
    "R_Yageo_RC0201": dict(kind="maker", src="Yageo mounting guide V.10 p4 table 1, reflow", pads=two(.3, .35, .4), body=(.6, .3)),
    "R_Yageo_RT0201": dict(kind="maker", src="Yageo mounting guide V.10 p4 table 1, reflow", pads=two(.3, .35, .4), body=(.6, .3)),
    "R_Yageo_RT0402": dict(kind="maker", src="Yageo mounting guide V.10 p4 table 1, reflow", pads=two(.5, .5, .6), body=(1, .5)),
    "R_0201_0603Metric": dict(kind="maker", src="Yageo mounting guide V.10 p4 table 1, as class land", pads=two(.3, .35, .4), body=(.6, .3), limit=.065, note=IPC_CAP),
    "C_Murata_GRM033_KE14": dict(kind="maker", src="Murata reflow table, 0603M +/-0.03", pads=two(.225, .25, .3), abc=((.20, .25), (.20, .30), (.25, .35)), body=(.6, .3)),
    "C_0201_0603Metric_C335103": dict(kind="maker", src="Murata reflow table, 0603M +/-0.09", pads=two(.265, .30, .35), abc=((.23, .30), (.25, .35), (.30, .40)), body=(.6, .3)),
    "C_0201_0603Metric": dict(kind="maker", src="Samsung p32, 0603M +/-0.03. CW29: Murata LQP03HQ p9, gap 0.30, over all 0.90", pads=two(.25, .34, .33), abc=((.22, .28), (.31, .37), (.30, .36)), body=(.6, .3), limit=.09, note=IPC_CAP),
    "C_0402_1005Metric_C15525": dict(kind="maker", src="Samsung p32, 1005M +/-0.20", pads=two(.46, .57, .70), abc=((.42, .50), (.53, .61), (.66, .74)), body=(1, .5)),
    "C_Samsung_CL05_015": dict(kind="maker", src="Samsung p32, 1005M +/-0.15", pads=two(.44, .56, .65), abc=((.40, .48), (.52, .60), (.61, .69)), body=(1, .5)),
    "C_0603_1608Metric_C96446": dict(kind="maker", src="Samsung p32, 1608M +/-0.20", pads=two(.72, .79, 1), abc=((.67, .77), (.74, .84), (.95, 1.05)), body=(1.6, .8)),
    "C_0603_1608Metric": dict(kind="maker", src="Samsung p32, 1608M +/-0.20", pads=two(.72, .79, 1), abc=((.67, .77), (.74, .84), (.95, 1.05)), body=(1.6, .8), limit=.08, note=IPC_CAP),
    "TestPoint_Pad_D1.0mm": dict(kind="none", src="no part"),
    "MountingHole_2.7mm_M2.5": dict(kind="none", src="no part; the Raspberry Pi Zero drawing has 2.75 holes"),
}
