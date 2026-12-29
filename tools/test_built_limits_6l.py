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


def nodes(cap=1008000000, slow=70000, stop=105000, cpus=4, maps=4, kind=b"passive\0", sensor=b"okay\0", full=bl.NO_LIMIT, sdio=None, group=None, card=None, volts=3300000):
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
    pins = {"pins": b"".join(f"PG{n}\0".encode() for n in range(6)), "bias-pull-up": b"", "phandle": u32(40)}
    out |= {"/soc": {}, "/soc/pinctrl": {}, "/soc/pinctrl/mmc1-pins": pins if group is None else group, "/soc/pinctrl/bare": {"pins": b"PG4\0", "phandle": u32(41)},
            bl.SDIO: {"status": b"okay\0", "pinctrl-names": b"default\0", "pinctrl-0": u32(40), "vqmmc-supply": u32(50)} | (sdio or {}),
            "/io": {"phandle": u32(50), "regulator-min-microvolt": u32(3300000), "regulator-max-microvolt": u32(volts)},
            bl.PORTS["card"]: {"status": b"okay\0", "no-1-8-v": b"", "max-frequency": u32(150000000), "mmc-ddr-3_3v": b""} | (card or {})}
    return out


ALL = b"PG0\0PG1\0PG2\0PG3\0PG4\0PG5\0"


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


def spl(value=0x270072, times=1, address=bl.RFSHTMG):
    """The instructions of the real SPL: the address in x0 less 160, the value in w1."""
    top = address + 160
    one = [0xd2800000 | (top & 0xffff) << 5, 0xf2a00000 | (top >> 16) << 5, 0xd5033fbf, 0x52800001 | (value & 0xffff) << 5, 0x72a00001 | (value >> 16) << 5, 0xb8160001, 0xd65f03c0]
    return struct.pack(f"<{7 * times}I", *(one * times))


def build(folder, uboot=None, linux=None, code=None, clk=648, kernel=bl.KERNEL, **damage):
    code, one, two = code or spl(), blob(uboot or nodes()), blob(linux or nodes())
    boot = code + b"BL31" + one
    files = {bl.SPL: code, bl.BOOT: boot, bl.UBOOT: b"x" + one, bl.CARD: bytes(8192) + boot + bytes(100) + two, bl.TREES["u-boot"]: one, bl.TREES["linux"]: two,
             "u-boot.config": f"CONFIG_DRAM_CLK={clk}\n".encode(), "linux.config": "".join(f"CONFIG_{k}=y\n" for k in kernel).encode()}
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
    (dict(sdio={"pinctrl-0": b""}), "no bias-pull-up on PG1"), (dict(sdio={"pinctrl-0": u32(40, 41)}), "no bias-pull-up on PG4"),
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
    assert bad and all(words in b for b in bad)


@pytest.mark.parametrize("value, words", [(0x4e0072, "every 7704 ns"), (0x280072, "every 3951 ns"), (0x72, "every 0 ns"), (0x270040, "lasts 198 ns")])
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
    assert "every" in build(tmp_path, clk=600)[0]                            # the same ticks last longer


def test_files_that_are_not_the_recorded_or_not_in_the_image(tmp_path):
    assert build(tmp_path, files={bl.CARD: bytes(8192) + spl() + b"BL31" + blob(nodes()) + bytes(9)}) == [] # both trees are the same here
    other = blob(nodes(cap=600000000))
    assert build(tmp_path, files={bl.BOOT: spl() + other})[0].endswith("another boot file")
    assert any("another Linux device tree" in b for b in build(tmp_path, files={bl.CARD: bytes(8192) + spl() + b"BL31"}))
    build(tmp_path)
    (tmp_path / bl.SPL).write_bytes(b"new")
    assert any(b == f"{bl.SPL} is not the recorded one" for b in bl.problems(tmp_path, tmp_path / "SUMS"))
    (tmp_path / bl.SPL).unlink()
    assert list(bl.problems(tmp_path, tmp_path / "SUMS")) == [f"{bl.SPL} is missing"]


def test_a_kernel_without_the_drivers_fails(tmp_path):
    assert "SUN8I_THERMAL" in build(tmp_path, kernel=[k for k in bl.KERNEL if k != "SUN8I_THERMAL"])[0]
