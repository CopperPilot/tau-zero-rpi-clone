#!/usr/bin/env bash
# Mutation tests for check_pins.py: each case breaks one thing (device tree, defconfig or netlist)
# and the checker must exit non-zero with the expected message. The unmodified inputs must pass.
# Usage: tests/test_check_pins.sh   (after build.sh: uses the patched Linux in the build dir, the kicad netlist export and out/)
set -uo pipefail
FW=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
BUILD=${TAU_BUILD_DIR:-$FW/../build}; BUILD=$(cd "$BUILD" && pwd)
TAU_SCH=${TAU_SCH:-$FW/../hardware/tau-zero-rpi-clone.kicad_sch}
HT=$BUILD/hosttools/bin; [ -d "$HT" ] && PATH=$HT:$PATH
DTC=$BUILD/obj/u-boot/scripts/dtc/dtc; [ -x "$DTC" ] || DTC=$(command -v dtc)
W=$BUILD/tmp/mut; rm -rf "$W"; mkdir -p "$W"
LDTS=$BUILD/obj/linux-src/arch/arm64/boot/dts/allwinner
UBSRC=$BUILD/obj/u-boot-src
TIMING=$UBSRC/arch/arm/mach-sunxi/dram_timings/h616_ddr3_1333.c; BOOTCMD=$FW/boot/boot.cmd
PINCTRL=(--pinctrl "$BUILD/src/linux/drivers/pinctrl/sunxi/pinctrl-sun50i-h616.c" --pinctrl "$BUILD/src/linux/drivers/pinctrl/sunxi/pinctrl-sun50i-h616-r.c")
kicad-cli sch export netlist --format kicadxml -o "$W/net.xml" "$TAU_SCH" >/dev/null 2>&1 || { echo "kicad-cli failed"; exit 2; }

build_dtb() { # in.dts out.dtb
    cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp -I "$LDTS" -I "$BUILD/obj/linux-src/include" -I "$FW/u-boot/dts" -o "$W/pp.dts" "$1" 2>/dev/null &&
    "$DTC" -I dts -O dtb -qq -o "$2" "$W/pp.dts"
}
DTBOPT=--dtb
run() { # dtb defconfig netlist [dot-config]
    python3 -I "$FW/check_pins.py" --netlist "$3" "$DTBOPT" "$1" --dtc "$DTC" --defconfig "$2" --dot-config "${4:-$FW/out/u-boot.config}" \
        "${PINCTRL[@]}" --reference-ddr "$FW/data/ref_h616_ddr3_map.csv" --dram-timing "$TIMING" --boot-cmd "$BOOTCMD" 2>&1
}
pass=0; failn=0
expect() { # name expected-substring exit-expected output
    local name=$1 sub=$2 want=$3 out=$4 rc=$5
    if [ "$want" = 0 ] && [ "$rc" = 0 ]; then echo "PASS  $name"; pass=$((pass+1)); return; fi
    if [ "$want" = 1 ] && [ "$rc" != 0 ] && grep -qF -- "$sub" <<<"$out"; then echo "PASS  $name (rejected: $sub)"; pass=$((pass+1)); return; fi
    echo "FAIL  $name (exit $rc, wanted $want, needle '$sub')"; grep -E "^FAIL" <<<"$out" | head -3; failn=$((failn+1))
}
DTS=$FW/u-boot/dts/sun50i-h616-tau-zero.dts; DEF=$FW/u-boot/configs/tau-zero_defconfig
cp "$DTS" "$W/base.dts"; build_dtb "$W/base.dts" "$W/base.dtb" || { echo "dts build failed"; exit 2; }

out=$(run "$W/base.dtb" "$DEF" "$W/net.xml"); expect "unmodified inputs" "" 0 "$out" $?

dts_case() { # name sed-expr needle
    sed -E "$2" "$DTS" > "$W/m.dts"; cmp -s "$DTS" "$W/m.dts" && { echo "FAIL  $1 (sed did not change the dts)"; failn=$((failn+1)); return; }
    if ! build_dtb "$W/m.dts" "$W/m.dtb"; then echo "FAIL  $1 (mutated dts does not compile)"; failn=$((failn+1)); return; fi
    out=$(run "$W/m.dtb" "$DEF" "$W/net.xml"); expect "$1" "$3" 1 "$out" $?
}
dts_case "WL_REG_ON moved PG18->PG19"       's/<&pio 6 18 GPIO_ACTIVE_LOW>/<\&pio 6 19 GPIO_ACTIVE_LOW>/' "PG19"
dts_case "SD card detect PF6->PF5"          's/cd-gpios = <&pio 5 6/cd-gpios = <\&pio 5 5/' "cd-gpios"
dts_case "Wi-Fi host-wake PG15->PG14"       's/interrupts = <6 15 /interrupts = <6 14 /' "PG14"
dts_case "BT UART RTS/CTS group dropped"    's/, <&uart1_rts_cts_pins>//' "does not mux it"
dts_case "status LED PC13->PC12"            's/gpios = <&pio 2 13 /gpios = <\&pio 2 12 /' "PC12"
dts_case "PMIC IRQ PC9->PC8"                's/interrupts = <2 9 /interrupts = <2 8 /' "PC8"
dts_case "i2c1 on PI7/PI9"                  's/pins = "PI7", "PI8";/pins = "PI7", "PI9";/' "PI9"
dts_case "DRAM rail range off (1.50 V)"     's/regulator-(min|max)-microvolt = <1360000>/regulator-\1-microvolt = <1500000>/' "vdd-dram"
dts_case "pin bank PG on the wrong rail"    's/vcc-pg-supply = <&reg_vcc3v3>/vcc-pg-supply = <\&reg_dldo1>/' "vcc-pg-supply"
dts_case "uart5 function typo (uart6)"      's/function = "uart5"/function = "uart6"/' "no function"
dts_case "spi1 dropped from device tree"    '/^&spi1 \{/,/^\};/ s/status = "okay"/status = "disabled"/' "has no device-tree binding"
dts_case "CPU cap removed"                  '/delete-node\/ opp-1512000000/d' "highest CPU clock"
dts_case "critical trip back at 110 C"      '/^&cpu_critical/,/^\};/ s/<105000>/<110000>/' "critical trip"
dts_case "CPU table without its 1008 MHz clock" 's/delete-node\/ opp-1032000000/delete-node\/ opp-1008000000/' "highest CPU clock"
dts_case "critical trips left at the included 110 C" '/^&(cpu|gpu_temp|ve_temp|ddr_temp)_critical \{/,/^\};/d' "critical trip"
dts_case "GPU enabled"                      '/^&gpu \{/,/^\};/ s/status = "disabled"/status = "okay"/' "the GPU is enabled"
dts_case "GPU node deleted"                 '/^&gpu \{/,/^\};/d; $a \/delete-node\/ &gpu;' "no GPU node"
dts_case "GPU without a status, so on by default" '/^&gpu \{/,/^\};/ s/status = "disabled";/\/delete-property\/ status;/' "the GPU is enabled"
dts_case "CPU thermal zone disabled"       '$a / { thermal-zones { cpu-thermal { status = "disabled"; }; }; };' "cpu-thermal is disabled"
dts_case "all thermal zones disabled"       '$a / { thermal-zones { status = "disabled"; }; };' "cpu-thermal is disabled"
dts_case "thermal sensor disabled"          '$a \&ths { status = "disabled"; };' "its sensor"
dts_case "CPU zone without its sensor"      '$a / { thermal-zones { cpu-thermal { \/delete-property\/ thermal-sensors; }; }; };' "its sensor"
dts_case "CPU thermal zone deleted"         '$a / { thermal-zones { \/delete-node\/ cpu-thermal; }; };' "no cpu-thermal zone"

dts_case "no cooling maps"                  '/^\t\t\tcooling-maps \{/,/^\t\t\t\};/d' "no cooling map"
dts_case "CPU 3 left out of the cooling map" 's/<&cpu2 (.*)>,/<\&cpu2 \1>;/; /<&cpu3 THERMAL/d' "cpu@3"
dts_case "cooling map on the critical trip" 's/trip = <&cpu_target>/trip = <\&cpu_critical>/' "not a passive trip"
dts_case "cooling range limited to one step" 's/<&cpu0 THERMAL_NO_LIMIT THERMAL_NO_LIMIT>/<\&cpu0 0 1>/' "full range"
dts_case "CPU 0 is not a cooling device"    '$a \&cpu0 { \/delete-property\/ #cooling-cells; };' "#cooling-cells"
dts_case "throttling starts at 95 C"        '$a \&cpu_target { temperature = <95000>; };' "throttling starts at 95 C"
dts_case "one CPU clock only, nothing to throttle to" '/delete-node\/ opp-1032000000/i \/delete-node\/ opp-480000000; \/delete-node\/ opp-600000000; \/delete-node\/ opp-720000000; \/delete-node\/ opp-792000000; \/delete-node\/ opp-936000000;' "speed grade"

dts_case "USB2 VBUS back on +5V"             's/usb2_vbus-supply = <&reg_acc_5v>/usb2_vbus-supply = <\&reg_vcc5v>/' "USB2 (FPC)"
dts_case "USB3 VBUS on +5V1, before the limiter" 's/usb3_vbus-supply = <&reg_acc_5v>/usb3_vbus-supply = <\&reg_vcc5v1>/' "USB3 (FPC)"
dts_case "HDMI switch fed from +5V"          '/^\treg_hdmi_5v:/,/^\t\};/ s/<&reg_vcc5v1>/<\&reg_vcc5v>/' "regulator hdmi-5v vin-supply"
dts_case "U9 without a vin-supply"           '/^\treg_acc_5v:/,/^\t\};/ { /vin-supply/d; }' "regulator acc-5v vin-supply"
dts_case "U8 missing from the device tree"   's/regulator-name = "vcc-5v1"/regulator-name = "vcc-5v2"/' "no regulator named 'vcc-5v1'"

dts_case "+5V1 described as 3.3 V"           's/<5050000>/<3300000>/' "regulator vcc-5v1 is 3.300 V"
dts_case "ACC_5V described as 12 V"          '/^\treg_acc_5v:/,/^\t\};/ s/<5000000>/<12000000>/' "regulator acc-5v is 12.000 V"
dts_case "ACC_5V with a range up to 12 V"    '/^\treg_acc_5v:/,/^\t\};/ s/max-microvolt = <5000000>/max-microvolt = <12000000>/' "regulator acc-5v is 5.000..12.000 V"

LINUXDTS=$FW/linux/dts/sun50i-h616-tau-zero-linux.dts
linux_case() { # name sed-expr needle    (empty expression: the unmodified file must pass)
    sed -E "$2" "$LINUXDTS" > "$W/m.dts"
    [ -z "$2" ] || ! cmp -s "$LINUXDTS" "$W/m.dts" || { echo "FAIL  $1 (sed did not change the dts)"; failn=$((failn+1)); return; }
    if ! build_dtb "$W/m.dts" "$W/m.dtb"; then echo "FAIL  $1 (does not compile)"; failn=$((failn+1)); return; fi
    out=$(DTBOPT=--linux-dtb run "$W/m.dtb" "$DEF" "$W/net.xml"); local rc=$? want=1
    [ -n "$2" ] || want=0
    expect "$1" "$3" "$want" "$out" "$rc"
}
linux_case "unmodified Linux device tree"    '' ""
linux_case "HDMI controller off"             '/^&hdmi \{/,/^\};/ s/"okay"/"disabled"/' "hdmi@6000000$ is missing or disabled"
linux_case "display engine off"              '/^&de \{/,/^\};/ s/"okay"/"disabled"/' "display-engine$ is missing or disabled"
linux_case "TCON TV0 off"                    '/^&tcon_tv0 \{/,/^\};/ s/"okay"/"disabled"/' "lcd-controller@6515000$ is missing or disabled"
linux_case "HDMI supply on 3.3 V"            's/hvcc-supply = <&reg_aldo1>/hvcc-supply = <\&reg_dldo1>/' "HDMI hvcc-supply"
linux_case "connector linked to itself"      's/remote-endpoint = <&hdmi_con_in>/remote-endpoint = <\&hdmi_out_con>/' "display link /soc/hdmi@6000000"
out=$(DTBOPT=--linux-dtb run "$W/base.dtb" "$DEF" "$W/net.xml"); expect "Linux device tree without display nodes" "is missing or disabled" 1 "$out" $?

defcase() { # name sed needle
    sed -E "$2" "$DEF" > "$W/m.defconfig"; cmp -s "$DEF" "$W/m.defconfig" && { echo "FAIL  $1 (sed no-op)"; failn=$((failn+1)); return; }
    sed -E "$2" "$FW/out/u-boot.config" > "$W/m.config"   # same edit in the resolved .config
    out=$(run "$W/base.dtb" "$W/m.defconfig" "$W/net.xml" "$W/m.config"); expect "$1" "$3" 1 "$out" $?
}
defcase "defconfig DCDC3 back to 1100 mV"   's/CONFIG_AXP_DCDC3_VOLT=1360/CONFIG_AXP_DCDC3_VOLT=1100/' "DCDC3"
defcase "defconfig DCDC3 1350 (no such step)" 's/CONFIG_AXP_DCDC3_VOLT=1360/CONFIG_AXP_DCDC3_VOLT=1350/' "exact AXP313A step"
defcase "defconfig DRAM not DDR3"           's/CONFIG_SUNXI_DRAM_H616_DDR3_1333=y/CONFIG_SUNXI_DRAM_H616_LPDDR4=y/' "not DDR3"
defcase "defconfig DRAM training off"        's/CONFIG_DRAM_SUNXI_TPR10=0xf83438/CONFIG_DRAM_SUNXI_TPR10=0x002f0006/' "DRAM training must be fully on"
defcase "DRAM at 648 MHz with CL13/CWL9 (image of 28 December)" 's/CONFIG_DRAM_CLK=480/CONFIG_DRAM_CLK=648/; /DDR3_CL8/d' "DRAM CL13/CWL9 at 648 MHz"
defcase "DRAM at 480 MHz with CL13/CWL9"     '/DDR3_CL8/d' "DRAM CL13/CWL9 at 480 MHz"
defcase "DRAM at 480 MHz with CL9/CWL7"      's/CONFIG_SUNXI_DRAM_H616_DDR3_CL8=y/CONFIG_DRAM_SUNXI_TPR2=0x100/' "DRAM CL9/CWL7 at 480 MHz"
defcase "DRAM at 648 MHz with CL8/CWL6"      's/CONFIG_DRAM_CLK=480/CONFIG_DRAM_CLK=648/' "DRAM CL8/CWL6 at 648 MHz"
defcase "U-Boot releases WL_REG_ON itself"   '$a CONFIG_MMC_PWRSEQ=y' "CONFIG_MMC_PWRSEQ"

filecase() { # TIMING|BOOTCMD name sed needle
    local -n f=$1; local keep=$f
    sed -E "$3" "$keep" > "$W/m.file"; cmp -s "$keep" "$W/m.file" && { echo "FAIL  $2 (sed no-op)"; failn=$((failn+1)); return; }
    f=$W/m.file; out=$(run "$W/base.dtb" "$DEF" "$W/net.xml"); local rc=$?; f=$keep
    expect "$2" "$4" 1 "$out" $rc
}
filecase TIMING "DRAM refresh back at 7.8 us" 's/ns_to_t\(3900\)/ns_to_t(7800)/' "refresh interval"
filecase TIMING "DRAM refresh divider 16, so 7.7 us" 's|ns_to_t\(3900\) / 32|ns_to_t(3900) / 16|' "refresh interval"
filecase TIMING "tRFC of a 2 Gb chip"        's/ns_to_t\(350\)/ns_to_t(160)/' "tRFC"
filecase TIMING "tRAS(max) for 7.8 us"       's|trasmax\s*= [^;]*;|trasmax = (para->clk / 2) / 15;|' "tRAS(max)"
filecase TIMING "refresh register not written" '/rfshtmg/d' "rfshtmg"
filecase TIMING "refresh changed again before it is written" 's/^(\s*)writel\(\(trefi/\1trefi *= 2; writel((trefi/' "changed again"
filecase BOOTCMD "LPO wait of 1 s"           's/^sleep 3/sleep 1/' "32.768 kHz"
filecase BOOTCMD "LPO wait commented out"    's/^sleep 3/# sleep 3/' "32.768 kHz"
filecase BOOTCMD "LPO wait after the kernel is loaded" '/^sleep 3/d; s/^( *)booti /\1sleep 3; booti /' "32.768 kHz"
filecase BOOTCMD "BT_REG_ON not held low"    '/^gpio clear PG19/d' "PG19"
filecase BOOTCMD "WL_REG_ON released during the wait" 's/^sleep 3/gpio set PG18\nsleep 3/' "PG18"

netcase() { # name python-expr needle
    python3 -I - "$W/net.xml" "$W/mnet.xml" "$2" <<'PY'
import sys, xml.etree.ElementTree as ET
src, dst, spec = sys.argv[1:4]
t = ET.parse(src); root = t.getroot()
kind, a, b = spec.split(":")
nets = {n.get("name"): n for n in root.find("nets")}
if kind == "swapu1":      # swap the U1 pin membership of two nets
    na, nb = nets[a], nets[b]
    pa = [x for x in na if x.get("ref") == "U1"][0]; pb = [x for x in nb if x.get("ref") == "U1"][0]
    na.remove(pa); nb.remove(pb); na.append(pb); nb.append(pa)
elif kind == "move":      # move ref.pin from its net to net b   (a = ref.pin)
    ref, pin = a.split(".")
    for n in root.find("nets"):
        for x in list(n):
            if x.get("ref") == ref and x.get("pin") == pin:
                n.remove(x)
                if b != "-":        # "-": leave the pin open
                    nets[b].append(x)
elif kind == "value":     # change the value of part a to b (a = C1+C2: both)
    for c in root.find("components"):
        if c.get("ref") in a.split("+"):
            c.find("value").text = b
elif kind == "dnp":       # part a is on the schematic but not fitted
    for c in root.find("components"):
        if c.get("ref") in a.split("+"):
            ET.SubElement(c, "property", name="dnp")
t.write(dst)
PY
    out=$(run "$W/base.dtb" "$DEF" "$W/mnet.xml"); expect "$1" "$3" 1 "$out" $?
}
netcase "DDR_A3/DDR_A4 swapped at the SoC"  "swapu1:DDR_A3:DDR_A4" "ddr:"
netcase "SDIO CMD and D0 swapped at the SoC" "swapu1:WL_SDIO_CMD:WL_SDIO_D0" "PG1"
netcase "WL_REG_ON pin moved to BT_REG_ON net" "swapu1:WL_REG_ON:BT_REG_ON" "PG18"
netcase "PCM clock ball of U1 wired again"    "move:U1.B10:/Wi-Fi BT AP6212/WL_LPO" "PG11 (ball B10"
netcase "PCM sync ball of U1 wired again"     "move:U1.C9:/Wi-Fi BT AP6212/WL_LPO" "PG12 (ball C9"
netcase "PCM data ball PG13 wired again"      "move:U1.C10:/Wi-Fi BT AP6212/WL_LPO" "PG13 (ball C10"
netcase "PCM data ball PG14 wired again"      "move:U1.B9:/Wi-Fi BT AP6212/WL_LPO" "PG14 (ball B9"
netcase "UW1 VBAT moved off +3V3"            "move:UW1.9:+3V3_VCC_IO" "vbat-supply"
netcase "FPC 5 V contact 23 on GND"          "move:J1.23:GND" "J1.23"
netcase "FPC 5 V contact 12 back on +5V"     "move:J1.12:+5V" "J1.12"
netcase "header pin 2 back on +5V"           "move:DP40.2:+5V" "DP40.2"
netcase "header pin 4 on +5V1, past the limiter" "move:DP40.4:+5V1" "DP40.4"
netcase "limiter U9 fed from +5V"            "move:U9.B1:+5V" "U9.B1"
netcase "FPC 3.3 V contact on ACC_5V"        "move:J1.9:ACC_5V" "J1.9"
netcase "header 3.3 V pin 1 on ACC_5V"       "move:DP40.1:ACC_5V" "DP40.1"
netcase "header 3.3 V pin 17 on ACC_5V"      "move:DP40.17:ACC_5V" "DP40.17"
netcase "header 3.3 V pin 17 on +5V"         "move:DP40.17:+5V" "DP40.17"
netcase "header 3.3 V pin 1 open"            "move:DP40.1:-" "DP40.1"
netcase "header ground pin 6 on +3V3"        "move:DP40.6:+3V3" "DP40.6"
netcase "FPC signal PC1 on ACC_5V"          "move:J1.16:ACC_5V" "J1.16"
netcase "header signal pin 29 on +5V1"       "move:DP40.29:+5V1" "DP40.29"
netcase "FPC unused contact 11 on ACC_5V"    "move:J1.11:ACC_5V" "J1.11"
netcase "U5 (HDMI) enable on GND"            "move:U5.A1:GND" "U5.A1"
netcase "U8 (+5V1) enable on GND"            "move:U8.1:GND" "U8.1"
netcase "U8 enable divider without R52"      "move:R52.1:-" "U8.1"
netcase "U9 (ACC_5V) enable on GND"          "move:U9.A1:GND" "U9.A1"
netcase "U3 (+3V3) enable on GND"            "move:U3.1:GND" "U3.1"
netcase "U9 ILIM open"                       "move:U9.C2:-" "U9.C2"
netcase "R54 not on U9 ILIM"                 "move:R54.1:-" "U9.C2"
netcase "R54 470 ohm, higher limit"          "value:R54:470" "U9.C2"
netcase "U6 input limit resistor open"       "move:RE2.1:-" "U6.9"
netcase "+5V1 feedback divider changed"      "value:R50:150k" "U8.4"
netcase "+3V3 feedback divider changed"      "value:R40:68k" "U3.5"
netcase "U10 (AVCC) enable on GND"           "move:U10.4:GND" "U10.4"
netcase "U10 enable on +5V, before VCC_PLL"   "move:U10.4:+5V" "U10.4"
netcase "U10 enable open, its pull-up starts it" "move:U10.4:-" "U10.4"
netcase "U10 input on GND"                   "move:U10.6:GND" "U10.6"
netcase "U10 input back on +3V3"             "move:U10.6:+3V3" "U10.6"
netcase "U10 is the 3.3 V version"          "value:U10:TLV76733DRVR" "U10 is TLV76733DRVR"
netcase "U10 is the adjustable version"      "value:U10:TLV76701DRVR" "U10 is TLV76701DRVR"
netcase "U10 is the 3.3 V second source"     "value:U10:TLV75733PDRVR" "U10 is TLV75733PDRVR"
netcase "U10 without a value"                "value:U10:" "U10 is"
netcase "U10 output on GND"                  "move:U10.1:GND" "U10.1"
netcase "U10 output back on +1V8"            "move:U10.1:+1V8" "U10.1"
netcase "U10 sense on +1V8"                  "move:U10.2:+1V8" "U10.2"
netcase "U10 ground open"                    "move:U10.3:-" "U10.3"
netcase "AVCC ball H17 on +3V3"              "move:U1.H17:+3V3" "U1.H17"
netcase "AC_AVCC ball D18 on +5V"            "move:U1.D18:+5V" "U1.D18"
netcase "VCC_TV ball H20 on GND"             "move:U1.H20:GND" "U1.H20"
netcase "AVCC ball H17 back on +1V8"         "move:U1.H17:+1V8" "U1.H17"
netcase "VCC_PLL ball D11 on +3V3"           "move:U1.D11:+3V3" "U1.D11"
netcase "VCC_PLL ball D12 open"              "move:U1.D12:-" "U1.D12"
netcase "VCC_HDMI ball F18 on +3V3"          "move:U1.F18:+3V3" "U1.F18"
netcase "VDD18_DRAM ball L14 on +1V8_AVCC"   "move:U1.L14:+1V8_AVCC" "U1.L14"
netcase "I/O supply ball M18 on +1V8"        "move:U1.M18:+1V8" "U1.M18"
netcase "R55 15 ohm on U10"                  "value:R55:15" "1500 ohm"
netcase "R55 (base load of U10) open"        "move:R55.1:-" "1500 ohm"
netcase "R55 not fitted"                     "dnp:R55:-" "1500 ohm"
netcase "R56 (holds U10 off) open"           "move:R56.1:-" "10000 ohm"
netcase "R56 to +3V3, a pull-up"             "move:R56.2:+3V3" "10000 ohm"
netcase "R56 100k, as before, too weak"      "value:R56:100k" "10000 ohm"
netcase "R56 not fitted"                     "dnp:R56:-" "10000 ohm"
netcase "U10 without its output capacitors"  "value:C56+C57:100nF" "capacitor at"
netcase "U10 output capacitors not fitted"   "dnp:C56+C57:-" "capacitor at"
netcase "U10 without its input capacitor"    "move:C55.1:-" "capacitor at"
netcase "pull-down on SDIO D2 (radio to gSPI)" "move:R15.1:WL_SDIO_D2" "WL_SDIO_D2 also reaches R15.1"
netcase "the same behind RW13, at the radio"  "move:R15.1:UW1_D2" "WL_SDIO_D2 also reaches R15.1"
netcase "RW13 not fitted"                    "dnp:RW13:-" "PG4"
netcase "card D0 resistor on the D1 line"    "move:RS10.1:TF_D1" "PF1"
echo; echo "$pass passed, $failn failed"; [ "$failn" = 0 ]
