#!/usr/bin/env bash
# Tau Zero boot image build: TF-A BL31 (sun50i_h616) + mainline U-Boot (our defconfig, dts and DRAM patches)
# + Linux v7.4 with the H616 HDMI patches + a small bring-up root filesystem with the radio files
# + boot.scr + SD image. Needs no root and installs nothing system-wide.
#
#   ./build.sh                 full build
#   TAU_SCH=/path/to/tau-zero-rpi-clone.kicad_sch ./build.sh
#
# Environment:
#   TAU_BUILD_DIR  where sources/toolchain/objects go (default: <firmware>/../build, never committed)
#   TAU_SCH        schematic for check_pins.py (default: <firmware>/../hardware/tau-zero-rpi-clone.kicad_sch)
#   DRAM           480-cl8 (default) | 480-ca1c12 | 504-cl8 | 648-cl9 | 648-cl13: clock and latencies of the DRAM, and for 480-ca1c12 the
#                  command drive 0x1c12 instead of 0x0e0e, see BRINGUP.md section 5. 648-cl13 is outside
#                  the data sheet of the DRAM: the checks refuse it, so it also needs SKIP_PIN_CHECK=1. For finding faults only
#   SKIP_PIN_CHECK=1  skip check_pins.py (the build then says so; not for releases)
#   RADIO_EXTRA_DIR  extra files for /lib/firmware, for example your own brcm/BCM43430A0.hcd (see radio/files.txt)
#   JOBS           parallel jobs (default: nproc)
set -euo pipefail

FW=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# shellcheck source=versions.env
. "$FW/versions.env"
BUILD=${TAU_BUILD_DIR:-$FW/../build}
mkdir -p "$BUILD"; BUILD=$(cd "$BUILD" && pwd)
OUT=$FW/out
TAU_SCH=${TAU_SCH:-$FW/../hardware/tau-zero-rpi-clone.kicad_sch}
JOBS=${JOBS:-$(nproc)}
SRC=$BUILD/src
DL=$BUILD/dl
export TMPDIR=${TMPDIR:-$BUILD/tmp}
mkdir -p "$SRC" "$DL" "$TMPDIR" "$BUILD/tmp" "$OUT" "$FW/logs"

LOG=$FW/logs/build.log
# the log is committed to a public repository: no local paths in it
exec > >(tee >(sed -u "s|$BUILD|<build>|g; s|$FW|<firmware>|g; s|$(dirname "$FW")|<repo>|g; s|$TMPDIR|<tmp>|g; s|$HOME|~|g; s| $(id -un) $(id -gn) | builder builder |" > "$LOG")) 2>&1

step() { printf '\n==== %s  (%s)\n' "$*" "$(date -u +%H:%M:%S)"; }
die() { echo "ERROR: $*" >&2; exit 1; }

echo "Tau Zero firmware build, $(date -u +%Y-%m-%dT%H:%M:%SZ), host $(uname -srm)"
echo "firmware dir $FW"; echo "build dir    $BUILD"

# ---------------------------------------------------------------- host tools
step "host tools"
have_sys_tools=1
for t in bison flex swig dtc; do command -v "$t" >/dev/null || have_sys_tools=0; done
python3 -c 'import setuptools, elftools, yaml' 2>/dev/null || have_sys_tools=0
HOSTTOOLS=$BUILD/hosttools
if [ "$have_sys_tools" = 1 ]; then
    echo "using system bison/flex/swig/dtc/python modules"
    PYTHON=$(command -v python3)
else
    if [ ! -x "$HOSTTOOLS/bin/bison" ]; then
        CONDA=${CONDA:-$(command -v conda || true)}
        [ -n "$CONDA" ] || CONDA=$HOME/miniconda3/bin/conda
        [ -x "$CONDA" ] || die "need bison/flex/swig/dtc and python setuptools+pyelftools+pyyaml, or conda/miniconda (to create them from $HOSTTOOLS_LOCK) without root"
        echo "creating $HOSTTOOLS from $HOSTTOOLS_LOCK with $CONDA"
        CONDA_PKGS_DIRS=$BUILD/condapkgs "$CONDA" create -y -q -p "$HOSTTOOLS" --file "$FW/$HOSTTOOLS_LOCK"
    fi
    export PATH=$HOSTTOOLS/bin:$PATH
    PYTHON=$HOSTTOOLS/bin/python3
fi
for t in bison flex swig dtc make; do printf '%-6s %s\n' "$t" "$(command -v $t)"; done
$PYTHON --version

# ---------------------------------------------------------------- fetch (pinned by commit)
fetch() { # name url commit
    local name=$1 url=$2 commit=$3
    local d=$SRC/$name
    if [ ! -d "$d/.git" ]; then
        git init -q "$d"
        git -C "$d" remote add origin "$url"
    fi
    if [ "$(git -C "$d" rev-parse -q --verify HEAD 2>/dev/null || true)" != "$commit" ]; then
        git -C "$d" fetch -q --depth 1 origin "$commit"
        git -C "$d" checkout -q --force "$commit"
    fi
    [ "$(git -C "$d" rev-parse HEAD)" = "$commit" ] || die "$name HEAD is not $commit"
    [ -z "$(git -C "$d" status --porcelain --untracked-files=no)" ] || die "$name has local modifications (build.sh never edits sources in place; delete $d to refetch)"
    echo "$name  $(git -C "$d" rev-parse HEAD)"
}

step "fetch sources"
fetch u-boot "$UBOOT_URL" "$UBOOT_COMMIT"
fetch tf-a "$TFA_URL" "$TFA_COMMIT"
fetch linux "$LINUX_URL" "$LINUX_COMMIT"
fetch sunxi-tools "$SUNXI_TOOLS_URL" "$SUNXI_TOOLS_COMMIT"
fetch_file() { # url sha256 destination
    mkdir -p "$(dirname "$3")"
    if ! echo "$2  $3" | sha256sum -c --status - 2>/dev/null; then
        curl -fsSL --retry 3 -o "$3.part" "$1"
        echo "$2  $3.part" | sha256sum -c --status - || die "checksum mismatch: $1"
        mv "$3.part" "$3"
    fi
    echo "$2  $(basename "$3")"
}
fetch_file "$BUSYBOX_URL" "$BUSYBOX_SHA256" "$DL/$(basename "$BUSYBOX_URL")"
RADIO_COMMIT=$(awk '$1 == "commit" {print $2}' "$FW/radio/files.txt")
RADIO=$BUILD/obj/radio; rm -rf "$RADIO"
while read -r sha path dest; do
    fetch_file "https://gitlab.com/kernel-firmware/linux-firmware/-/raw/$RADIO_COMMIT/$path" "$sha" "$DL/linux-firmware/$path"
    install -D -m 644 "$DL/linux-firmware/$path" "$RADIO/$dest"
done < <(grep -E '^[0-9a-f]{64} ' "$FW/radio/files.txt")
if [ -n "${RADIO_EXTRA_DIR:-}" ]; then
    echo "NOTE: adding your own radio files from RADIO_EXTRA_DIR; this image is not the pinned one"
    cp -rL "$RADIO_EXTRA_DIR/." "$RADIO/"
fi
[ "$(git -C "$SRC/u-boot" describe --tags --exact-match 2>/dev/null || echo "$UBOOT_TAG")" = "$UBOOT_TAG" ] || die "u-boot tag mismatch"

# ---------------------------------------------------------------- toolchain
step "cross toolchain"
TC=$BUILD/tc/$TOOLCHAIN_NAME
if [ ! -x "$TC/bin/aarch64-none-linux-gnu-gcc" ]; then
    tarball=$DL/$(basename "$TOOLCHAIN_URL")
    [ -f "$tarball" ] || curl -fsSL --retry 3 -o "$tarball" "$TOOLCHAIN_URL"
    echo "$TOOLCHAIN_SHA256  $tarball" | sha256sum -c - || die "toolchain checksum mismatch"
    mkdir -p "$BUILD/tc" && tar -xf "$tarball" -C "$BUILD/tc"
else
    echo "$TOOLCHAIN_SHA256  $DL/$(basename "$TOOLCHAIN_URL")" | sha256sum -c - 2>/dev/null || echo "(tarball not kept; extracted toolchain reused)"
fi
CROSS=$TC/bin/aarch64-none-linux-gnu-
"${CROSS}gcc" --version | head -1

# Reproducibility: fixed timestamps and identity inside the binaries.
export SOURCE_DATE_EPOCH=$(git -C "$SRC/u-boot" log -1 --format=%ct)
export KBUILD_BUILD_TIMESTAMP="@${SOURCE_DATE_EPOCH}"
export KBUILD_BUILD_USER=tau KBUILD_BUILD_HOST=tau LC_ALL=C TZ=UTC

# ---------------------------------------------------------------- TF-A BL31
step "TF-A $TFA_TAG BL31 for sun50i_h616"
TFA_BUILD=$BUILD/obj/tf-a
rm -rf "$TFA_BUILD"
make -C "$SRC/tf-a" -j"$JOBS" CROSS_COMPILE="$CROSS" PLAT=sun50i_h616 DEBUG=0 \
     BUILD_BASE="$TFA_BUILD" BUILD_MESSAGE_TIMESTAMP='"reproducible"' bl31
BL31=$TFA_BUILD/sun50i_h616/release/bl31.bin
ls -l "$BL31"

# ---------------------------------------------------------------- U-Boot
step "U-Boot $UBOOT_TAG, tau-zero_defconfig"
UB_SRC=$BUILD/obj/u-boot-src
UB_OBJ=$BUILD/obj/u-boot
rm -rf "$UB_OBJ" "$UB_SRC"; mkdir -p "$UB_OBJ" "$UB_SRC"
# A copy of the pinned tree gets our patches and files; the checkout stays as fetched.
git -C "$SRC/u-boot" archive "$UBOOT_COMMIT" | tar -x -C "$UB_SRC"
for p in "$FW"/u-boot/patches/*.patch; do
    ( cd "$UB_SRC" && GIT_CEILING_DIRECTORIES=$BUILD/obj git apply "$p" ) || die "patch $p does not apply"
    echo "applied $(basename "$p")"
done
DEFCONFIG=$UB_SRC/configs/tau-zero_defconfig
cp "$FW/u-boot/configs/tau-zero_defconfig" "$DEFCONFIG"
case "${DRAM:=480-cl8}" in
    480-cl8) ;;
    480-ca1c12) sed -i 's/^CONFIG_DRAM_SUNXI_CA_DRI=0x0e0e$/CONFIG_DRAM_SUNXI_CA_DRI=0x1c12/' "$DEFCONFIG";;
    504-cl8) sed -i 's/^CONFIG_DRAM_CLK=480$/CONFIG_DRAM_CLK=504/' "$DEFCONFIG";;
    648-cl9) sed -i 's/^CONFIG_DRAM_CLK=480$/CONFIG_DRAM_CLK=648/; s/^CONFIG_SUNXI_DRAM_H616_DDR3_CL8=y$/CONFIG_DRAM_SUNXI_TPR2=0x100/' "$DEFCONFIG";;
    648-cl13) sed -i 's/^CONFIG_DRAM_CLK=480$/CONFIG_DRAM_CLK=648/; /^CONFIG_SUNXI_DRAM_H616_DDR3_CL8=y$/d' "$DEFCONFIG";;
    *) die "DRAM=$DRAM is not known";;
esac
[ "$DRAM" = 480-cl8 ] || ! cmp -s "$FW/u-boot/configs/tau-zero_defconfig" "$DEFCONFIG" || die "DRAM=$DRAM changed nothing"
echo "DRAM setting $DRAM$([ "$DRAM" = 480-cl8 ] || echo ": NOT the setting of the recorded image")"
cp "$FW/u-boot/dts/sun50i-h616-tau-zero.dts" "$UB_SRC/dts/upstream/src/arm64/allwinner/"
DRAM_TIMING=arch/arm/mach-sunxi/dram_timings/h616_ddr3_1333.c
grep -q 'ns_to_t(3900)' "$UB_SRC/$DRAM_TIMING" || die "the U-Boot patches had no effect"

UBMAKE=(make -C "$UB_SRC" O="$UB_OBJ" CROSS_COMPILE="$CROSS" BL31="$BL31" PYTHON="$PYTHON" PYTHON3="$PYTHON")
"${UBMAKE[@]}" tau-zero_defconfig

# Every symbol in our defconfig must survive Kconfig (a typo or a dependency would silently drop it).
missing=0
while IFS= read -r line; do
    case "$line" in ''|'#'*) continue;; esac
    grep -qxF "$line" "$UB_OBJ/.config" || { echo "defconfig symbol dropped by Kconfig: $line"; missing=1; }
done < "$DEFCONFIG"
[ "$missing" = 0 ] || die "defconfig not fully honoured"

"${UBMAKE[@]}" -j"$JOBS" all
for f in u-boot-sunxi-with-spl.bin spl/sunxi-spl.bin u-boot.bin; do ls -l "$UB_OBJ/$f"; done
UB_DTB=$UB_OBJ/dts/upstream/src/arm64/allwinner/sun50i-h616-tau-zero.dtb
[ -f "$UB_DTB" ] || UB_DTB=$(find "$UB_OBJ" -name 'sun50i-h616-tau-zero.dtb' | head -1)
[ -f "$UB_DTB" ] || die "dtb not built"
cp "$UB_OBJ/.config" "$OUT/u-boot.config"
DTC=$UB_OBJ/scripts/dtc/dtc; [ -x "$DTC" ] || DTC=$(command -v dtc)

# ---------------------------------------------------------------- boot script
step "boot.scr"
"$UB_OBJ/tools/mkimage" -A arm64 -T script -C none -n "Tau Zero boot" -d "$FW/boot/boot.cmd" "$OUT/boot.scr"

# ---------------------------------------------------------------- Linux source with the HDMI patches
step "Linux $LINUX_TAG + H616 HDMI patches"
LSRC=$BUILD/obj/linux-src
rm -rf "$LSRC"; mkdir -p "$LSRC"
git -C "$SRC/linux" archive "$LINUX_COMMIT" | tar -x -C "$LSRC"
while read -r p _; do
    ( cd "$LSRC" && GIT_CEILING_DIRECTORIES=$BUILD/obj git apply --whitespace=nowarn "$FW/linux/patches/$p" ) || die "patch $p does not apply"
    echo "applied $p"
done < <(grep -E '^[0-9]{4}-' "$FW/linux/patches/series")
[ "$(grep -cE '^[0-9]{4}-' "$FW/linux/patches/series")" = "$(ls "$FW"/linux/patches/*.patch | wc -l)" ] || die "linux/patches/series and the patch files differ"
grep -q 'sun50i-h616-hdmi-phy' "$LSRC/drivers/gpu/drm/sun4i/sun8i_hdmi_phy.c" || die "the patches had no effect"

# ---------------------------------------------------------------- Linux dtb (board dts + display nodes)
step "Linux dtb"
LDTS=$LSRC/arch/arm64/boot/dts/allwinner
"${CROSS}gcc" -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
    -I "$LDTS" -I "$LSRC/include" -I "$FW/u-boot/dts" \
    -o "$BUILD/tmp/tau-linux.dts.pp" "$FW/linux/dts/sun50i-h616-tau-zero-linux.dts"
"$DTC" -@ -I dts -O dtb -Wno-unit_address_vs_reg -Wno-avoid_unnecessary_addr_size \
    -o "$OUT/sun50i-h616-tau-zero.linux.dtb" "$BUILD/tmp/tau-linux.dts.pp"
cp "$UB_DTB" "$OUT/sun50i-h616-tau-zero.uboot.dtb"
ls -l "$OUT"/*.dtb

# ---------------------------------------------------------------- pin check against the netlist
step "check_pins.py (device tree + defconfig vs schematic netlist)"
if [ "${SKIP_PIN_CHECK:-0}" = 1 ]; then
    echo "SKIPPED (SKIP_PIN_CHECK=1)"
else
    [ -f "$TAU_SCH" ] || die "schematic not found: $TAU_SCH (set TAU_SCH, or SKIP_PIN_CHECK=1)"
    "$PYTHON" "$FW/check_pins.py" --sch "$TAU_SCH" --dtc "$DTC" \
        --axp-spl "$UB_SRC/drivers/power/axp_spl.c" \
        --dtb "$OUT/sun50i-h616-tau-zero.uboot.dtb" --linux-dtb "$OUT/sun50i-h616-tau-zero.linux.dtb" \
        --defconfig "$DEFCONFIG" --dot-config "$UB_OBJ/.config" \
        --pinctrl "$SRC/linux/drivers/pinctrl/sunxi/pinctrl-sun50i-h616.c" \
        --pinctrl "$SRC/linux/drivers/pinctrl/sunxi/pinctrl-sun50i-h616-r.c" \
        --reference-ddr "$FW/data/ref_h616_ddr3_map.csv" \
        --dram-timing "$UB_SRC/$DRAM_TIMING" --boot-cmd "$FW/boot/boot.cmd" \
        --workdir "$BUILD/tmp"
fi

# ---------------------------------------------------------------- Linux kernel
step "Linux kernel"
avail=$(awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo)
[ "$avail" -ge "${KERNEL_MIN_GIB:-4}" ] || die "only $avail GiB of memory available, KERNEL_MIN_GIB asks for ${KERNEL_MIN_GIB:-4}"
LOBJ=$BUILD/obj/linux
rm -rf "$LOBJ"; mkdir -p "$LOBJ"
LMAKE=(make -C "$LSRC" O="$LOBJ" ARCH=arm64 CROSS_COMPILE="$CROSS" KBUILD_BUILD_VERSION=1)
"${LMAKE[@]}" -s defconfig
# other SoC families off, then our fragment on top
{ sed -n -E 's/^(CONFIG_ARCH_[A-Z0-9_]+)=y$/# \1 is not set/p' "$LSRC/arch/arm64/configs/defconfig" | grep -v CONFIG_ARCH_SUNXI
  cat "$FW/linux/tau-zero.config"; } > "$LOBJ/tau.fragment"
"$LSRC/scripts/kconfig/merge_config.sh" -m -O "$LOBJ" "$LOBJ/.config" "$LOBJ/tau.fragment" > "$LOBJ/merge.log"
"${LMAKE[@]}" -s olddefconfig
missing=0
while IFS= read -r line; do
    case "$line" in CONFIG_*|'# CONFIG_'*' is not set') ;; *) continue;; esac
    if [[ $line == '# '* ]]; then sym=${line#'# '}; sym=${sym%% *}; grep -qE "^$sym=" "$LOBJ/.config" && { echo "still on: $sym"; missing=1; }
    else grep -qxF "$line" "$LOBJ/.config" || { echo "kernel symbol dropped by Kconfig: $line"; missing=1; }; fi
done < "$FW/linux/tau-zero.config"
[ "$missing" = 0 ] || die "linux/tau-zero.config not fully honoured"
"${LMAKE[@]}" -s -j"$JOBS" Image
cp "$LOBJ/arch/arm64/boot/Image" "$OUT/Image"; cp "$LOBJ/.config" "$OUT/linux.config"
ls -l "$OUT/Image"; strings "$OUT/Image" > "$BUILD/tmp/image.strings"; grep -m1 '^Linux version' "$BUILD/tmp/image.strings"

# ---------------------------------------------------------------- bring-up root filesystem
step "busybox + initramfs"
BBSRC=$BUILD/obj/busybox-src; rm -rf "$BBSRC"; mkdir -p "$BBSRC"
tar -xf "$DL/$(basename "$BUSYBOX_URL")" -C "$BBSRC" --strip-components=1
export KCONFIG_NOTIMESTAMP=1
make -C "$BBSRC" -s ARCH=arm64 CROSS_COMPILE="$CROSS" defconfig > "$BUILD/tmp/busybox-config.log"
# no traffic control (old kernel API) and no x86 SHA instructions (they break the 1.37.0 build for arm64)
sed -i -E 's/^# CONFIG_STATIC is not set/CONFIG_STATIC=y/; s/^CONFIG_(TC|FEATURE_TC_INGRESS|SHA1_HWACCEL|SHA256_HWACCEL)=y/# CONFIG_\1 is not set/' "$BBSRC/.config"
make -C "$BBSRC" -s ARCH=arm64 CROSS_COMPILE="$CROSS" oldconfig < /dev/null > "$BUILD/tmp/busybox-config.log"
grep -qx CONFIG_STATIC=y "$BBSRC/.config" || die "busybox is not static"
make -C "$BBSRC" -s -j"$JOBS" ARCH=arm64 CROSS_COMPILE="$CROSS" busybox > "$BUILD/tmp/busybox.log" 2>&1 || { tail -20 "$BUILD/tmp/busybox.log"; die "busybox build failed"; }
cc -O2 -o "$BUILD/obj/gen_init_cpio" "$LSRC/scripts/gen_init_cpio.c"
"$FW/scripts/make-initramfs.sh" "$OUT/initramfs.cpio.gz" "$BUILD/obj/gen_init_cpio" "$BBSRC/busybox" "$RADIO"

# ---------------------------------------------------------------- artifacts
step "artifacts"
cp "$UB_OBJ/u-boot-sunxi-with-spl.bin" "$UB_OBJ/spl/sunxi-spl.bin" "$UB_OBJ/u-boot.bin" "$BL31" "$OUT/"
"$FW/scripts/make-sd-image.sh" "$OUT/tau-zero-sd.img" "$OUT/u-boot-sunxi-with-spl.bin" "$OUT/boot.scr" \
    "$OUT/sun50i-h616-tau-zero.linux.dtb" "$OUT/Image" "$OUT/initramfs.cpio.gz"

step "sunxi-fel (FEL recovery tool)"
if [ -x "$HOSTTOOLS/bin/pkg-config" ] || pkg-config --exists libusb-1.0 2>/dev/null; then
    rm -rf "$BUILD/obj/sunxi-tools"; cp -a "$SRC/sunxi-tools" "$BUILD/obj/sunxi-tools"
    # library path relative to the program, so that the result does not depend on the folder of the build
    ( rel=$(realpath --relative-to="$OUT" "$HOSTTOOLS/lib"); export PKG_CONFIG_PATH=${HOSTTOOLS}/lib/pkgconfig; export CFLAGS="-I$HOSTTOOLS/include" LDFLAGS="-L$HOSTTOOLS/lib -Wl,-rpath,'\$\$ORIGIN/$rel'"
      make -C "$BUILD/obj/sunxi-tools" -j"$JOBS" sunxi-fel ) && cp "$BUILD/obj/sunxi-tools/sunxi-fel" "$OUT/" || echo "sunxi-fel build failed (non-fatal; use a distro package)"
else
    echo "libusb-1.0 not available; skipping sunxi-fel"
fi

step "checksums"
( cd "$OUT" && rm -f SHA256SUMS && sha256sum u-boot-sunxi-with-spl.bin sunxi-spl.bin u-boot.bin bl31.bin boot.scr \
    sun50i-h616-tau-zero.uboot.dtb sun50i-h616-tau-zero.linux.dtb u-boot.config \
    Image linux.config initramfs.cpio.gz tau-zero-sd.img > SHA256SUMS
  [ -f sunxi-fel ] && sha256sum sunxi-fel >> SHA256SUMS || true
  # The first MiB (MBR + SPL + U-Boot) identifies the boot code on a card.
  head -c 1048576 tau-zero-sd.img > tau-zero-sd.first-1MiB.bin
  sha256sum tau-zero-sd.first-1MiB.bin >> SHA256SUMS
  cat SHA256SUMS; echo; echo "sizes (bytes):"; stat -c '%s  %n' $(awk '{print $2}' SHA256SUMS) )
{
  echo "firmware commit $(git -C "$FW" rev-parse HEAD 2>/dev/null || echo unknown)$([ -z "$(git -C "$FW" status --porcelain -- . ":!logs" ":!SHA256SUMS" 2>/dev/null)" ] || echo ", with uncommitted changes")"
  echo "u-boot $UBOOT_TAG $UBOOT_COMMIT + u-boot/patches"; echo "tf-a $TFA_TAG $TFA_COMMIT"
  echo "linux $LINUX_TAG $LINUX_COMMIT + linux/patches/series"; echo "sunxi-tools $SUNXI_TOOLS_COMMIT"
  echo "toolchain $TOOLCHAIN_NAME sha256 $TOOLCHAIN_SHA256"
  echo "busybox $(basename "$BUSYBOX_URL") sha256 $BUSYBOX_SHA256"; echo "linux-firmware $RADIO_COMMIT"
  echo "SOURCE_DATE_EPOCH $SOURCE_DATE_EPOCH"
} > "$OUT/VERSIONS.txt"
step "done"
