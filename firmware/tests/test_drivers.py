#!/usr/bin/env python3
"""Every enabled node of the Linux device tree must have a driver in the kernel Image, because the image has no modules.
It looks for the node's compatible strings, whole and NUL-terminated, in out/Image. That shows that a driver names the device, not that it works.
Usage: tests/test_drivers.py DTC   (after build.sh)"""
import os
import sys
FW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FW)
import check_pins as c  # noqa: E402

# Nodes without a driver of their own, or without one in Linux v7.4, that this board does not need
NO_DRIVER = {
    "arm,armv8-timer": "early boot code", "arm,gic-400": "early boot code",
    "arm,cortex-a53": "CPU", "fixed-clock": "clock core", "operating-points": "read by cpufreq",
    "allwinner,sun50i-h616-crypto": "crypto engine, optional", "allwinner,sun50i-h616-video-engine": "video decoder, optional",
    "allwinner,sun50i-h616-hstimer": "second timer, optional",
}
image = open(os.path.join(FW, "out", "Image"), "rb").read()
dt = c.DT(os.path.join(FW, "out", "sun50i-h616-tau-zero.linux.dtb"), sys.argv[1])
bad = n = 0
for node in dt.nodes[1:]:
    comp = c.strings(node.props.get("compatible", ""))
    if not comp or not dt.enabled(node):
        continue
    n += 1
    if not any(image.find(x.encode() + b"\0") >= 0 for x in comp) and not any(x in NO_DRIVER for x in comp):
        bad += 1
        print("FAIL  %s: no driver for %s" % (node.path, comp))
print("%d enabled devices, %d without a driver" % (n, bad))
sys.exit(1 if bad or n < 40 else 0)
