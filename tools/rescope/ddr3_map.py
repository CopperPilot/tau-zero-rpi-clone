"""H616 <-> DDR3 x16 wiring for Tau Zero 6L (option B).

The command/address map is the H616 DDR3 remap used by two independent working boards:
Kononenko-K Allwinner_H616_Devboard H616_DDR3 (reported Linux boot) and YuzukiHD
YuzukiChameleon (sold commercially). Both agree ball for ball. The DQ assignment copies the
Kononenko board (byte swap: DRAM lower byte on H616 byte 1). Bit swizzling inside a byte lane
is allowed for DDR3, but this map keeps the proven one.
"""

# H616 ball -> net (DDR3 function)
SOC = {
    # address / command
    "P18": "DDR_A0", "R15": "DDR_A1", "T18": "DDR_A2", "R19": "DDR_A3", "U16": "DDR_A4",
    "R20": "DDR_A5", "N13": "DDR_A6", "T21": "DDR_A7", "V17": "DDR_A8", "T20": "DDR_A9",
    "U19": "DDR_A10", "U17": "DDR_A11", "P16": "DDR_A12", "R18": "DDR_A13", "P15": "DDR_A14",
    "U18": "DDR_A15",
    "P20": "DDR_BA0", "U15": "DDR_BA1", "U20": "DDR_BA2",
    "T16": "DDR_RAS_N", "N16": "DDR_CAS_N", "V20": "DDR_WE_N", "P21": "DDR_CS_N",
    "N20": "DDR_ODT", "V15": "DDR_CKE", "T14": "DDR_CK_P", "U14": "DDR_CK_N", "U21": "DDR_RST_N",
    # lower DRAM byte on H616 byte 1
    "V3": "DDR_DQ0", "P6": "DDR_DQ1", "R4": "DDR_DQ2", "R6": "DDR_DQ3",
    "N4": "DDR_DQ4", "P5": "DDR_DQ5", "P4": "DDR_DQ6", "N5": "DDR_DQ7",
    "U2": "DDR_DQS0_P", "V2": "DDR_DQS0_N", "R3": "DDR_DM0",
    # upper DRAM byte on H616 byte 0
    "T4": "DDR_DQ8", "P1": "DDR_DQ9", "U4": "DDR_DQ10", "P2": "DDR_DQ11",
    "T2": "DDR_DQ12", "N3": "DDR_DQ13", "U3": "DDR_DQ14", "N2": "DDR_DQ15",
    "R2": "DDR_DQS1_P", "R1": "DDR_DQS1_N", "U1": "DDR_DM1",
}

# H616 DRAM balls left unconnected with a single x16 rank (rank 1 controls and bytes 2-3)
SOC_UNUSED = ["N19", "N21", "P13",
              "T11", "U12", "T12", "U9", "T6", "U5", "T7", "T5",
              "R9", "P7", "N7", "P9", "P10", "U11", "P12", "R12",
              "V8", "U8", "V10", "U10", "T9", "N10"]

# DDR3 x16 96-ball (JEDEC) ball -> (pin name, net or rail)
DRAM_SIGNALS = {
    "E3": ("DQL0", "DDR_DQ0"), "F7": ("DQL1", "DDR_DQ1"), "F2": ("DQL2", "DDR_DQ2"),
    "F8": ("DQL3", "DDR_DQ3"), "H3": ("DQL4", "DDR_DQ4"), "H8": ("DQL5", "DDR_DQ5"),
    "G2": ("DQL6", "DDR_DQ6"), "H7": ("DQL7", "DDR_DQ7"),
    "D7": ("DQU0", "DDR_DQ8"), "C3": ("DQU1", "DDR_DQ9"), "C8": ("DQU2", "DDR_DQ10"),
    "C2": ("DQU3", "DDR_DQ11"), "A7": ("DQU4", "DDR_DQ12"), "A2": ("DQU5", "DDR_DQ13"),
    "B8": ("DQU6", "DDR_DQ14"), "A3": ("DQU7", "DDR_DQ15"),
    "F3": ("DQSL", "DDR_DQS0_P"), "G3": ("~{DQSL}", "DDR_DQS0_N"), "E7": ("DML", "DDR_DM0"),
    "C7": ("DQSU", "DDR_DQS1_P"), "B7": ("~{DQSU}", "DDR_DQS1_N"), "D3": ("DMU", "DDR_DM1"),
    "N3": ("A0", "DDR_A0"), "P7": ("A1", "DDR_A1"), "P3": ("A2", "DDR_A2"), "N2": ("A3", "DDR_A3"),
    "P8": ("A4", "DDR_A4"), "P2": ("A5", "DDR_A5"), "R8": ("A6", "DDR_A6"), "R2": ("A7", "DDR_A7"),
    "T8": ("A8", "DDR_A8"), "R3": ("A9", "DDR_A9"), "L7": ("A10/AP", "DDR_A10"), "R7": ("A11", "DDR_A11"),
    "N7": ("A12/~{BC}", "DDR_A12"), "T3": ("A13", "DDR_A13"), "T7": ("A14", "DDR_A14"),
    # Samsung Rev 1.1 pp 6–8. External trace reserved for the 8 Gb alternate.
    "M7": ("NC", "DDR_A15"),
    "M2": ("BA0", "DDR_BA0"), "N8": ("BA1", "DDR_BA1"), "M3": ("BA2", "DDR_BA2"),
    "J3": ("~{RAS}", "DDR_RAS_N"), "K3": ("~{CAS}", "DDR_CAS_N"), "L3": ("~{WE}", "DDR_WE_N"),
    "L2": ("~{CS}", "DDR_CS_N"), "K1": ("ODT", "DDR_ODT"), "K9": ("CKE", "DDR_CKE"),
    "J7": ("CK", "DDR_CK_P"), "K7": ("~{CK}", "DDR_CK_N"), "T2": ("~{RESET}", "DDR_RST_N"),
    "L8": ("ZQ", "DDR_ZQ"), "H1": ("VREFDQ", "DDR_VREF"), "M8": ("VREFCA", "DDR_VREF"),
}
DRAM_NC = ["J1", "J9", "L1", "L9"]
VDD = ["B2", "D9", "G7", "K2", "K8", "N1", "N9", "R1", "R9"]
VDDQ = ["A1", "A8", "C1", "C9", "D2", "E9", "F1", "H2", "H9"]
VSS = ["A9", "B3", "E1", "G8", "J2", "J8", "M1", "M9", "P1", "P9", "T1", "T9"]
VSSQ = ["B1", "B9", "D1", "D8", "E2", "E8", "F9", "G1", "G9"]


def check() -> None:
    balls = list(DRAM_SIGNALS) + DRAM_NC + VDD + VDDQ + VSS + VSSQ
    assert len(balls) == 96 and len(set(balls)) == 96, (len(balls), len(set(balls)))
    soc_nets = set(SOC.values())
    dram_nets = {n for _, n in DRAM_SIGNALS.values()} - {"DDR_ZQ", "DDR_VREF"}
    assert soc_nets == dram_nets, soc_nets ^ dram_nets
    assert not set(SOC) & set(SOC_UNUSED)


if __name__ == "__main__":
    check()
    print("ok", len(SOC), "SoC balls,", len(SOC_UNUSED), "unused")
