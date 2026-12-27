#!/usr/bin/env bash
# Tau Zero boot image build: TF-A BL31 (sun50i_h616) + mainline U-Boot (our defconfig and dts)
# + Linux dtb + boot.scr + SD image. Needs no root and installs nothing system-wide.
#
#   ./build.sh                 full build
#   TAU_SCH=/path/to/tau-zero-rpi-clone.kicad_sch ./build.sh
#
# Environment:
#   TAU_BUILD_DIR  where sources/toolchain/objects go (default: <firmware>/../build, never committed)
#   TAU_SCH        schematic for check_pins.py (default: <firmware>/../hardware/tau-zero-rpi-clone.kicad_sch)
#   SKIP_PIN_CHECK=1  skip check_pins.py (the build then says so; not for releases)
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
exec > >(tee "$LOG") 2>&1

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
fetch() { # name url commit [sparse paths...]
    local name=$1 url=$2 commit=$3; shift 3
    local d=$SRC/$name
    if [ ! -d "$d/.git" ]; then
        git init -q "$d"
        git -C "$d" remote add origin "$url"
    fi
    if [ "$(git -C "$d" rev-parse -q --verify HEAD 2>/dev/null || true)" != "$commit" ]; then
        if [ $# -gt 0 ]; then
            git -C "$d" config remote.origin.promisor true
            git -C "$d" config remote.origin.partialclonefilter blob:none
            git -C "$d" sparse-checkout init --cone
            git -C "$d" sparse-checkout set "$@"
            git -C "$d" fetch -q --depth 1 --filter=blob:none origin "$commit"
        else
            git -C "$d" fetch -q --depth 1 origin "$commit"
        fi
        git -C "$d" checkout -q --force "$commit"
    fi
    [ "$(git -C "$d" rev-parse HEAD)" = "$commit" ] || die "$name HEAD is not $commit"
    [ -z "$(git -C "$d" status --porcelain --untracked-files=no)" ] || die "$name has local modifications (build.sh never edits sources in place; delete $d to refetch)"
    echo "$name  $(git -C "$d" rev-parse HEAD)"
}

step "fetch sources"
fetch u-boot "$UBOOT_URL" "$UBOOT_COMMIT"
fetch tf-a "$TFA_URL" "$TFA_COMMIT"
fetch linux "$LINUX_URL" "$LINUX_COMMIT" arch/arm64/boot/dts/allwinner include/dt-bindings drivers/pinctrl/sunxi
fetch sunxi-tools "$SUNXI_TOOLS_URL" "$SUNXI_TOOLS_COMMIT"
[ "$(git -C "$SRC/u-boot" describe --tags --exact-match 2>/dev/null || echo "$UBOOT_TAG")" = "$UBOOT_TAG" ] || die "u-boot tag mismatch"

# ---------------------------------------------------------------- toolchain
step "cross toolchain"
TC=$BUILD/tc/$TOOLCHAIN_NAME
if [ ! -x "$TC/bin/aarch64-none-linux-gnu-gcc" ]; then
    tarball=$DL/$(basename "$TOOLCHAIN_URL")
    [ -f "$tarball" ] || curl -fL --retry 3 -o "$tarball" "$TOOLCHAIN_URL"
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
UB_SRC=$SRC/u-boot
UB_OBJ=$BUILD/obj/u-boot
rm -rf "$UB_OBJ"; mkdir -p "$UB_OBJ"
# Our files are copied into the pinned tree (not patched in place); remove them again at the end
# so the checkout stays pristine and the next run's cleanliness check passes.
UB_ADDED=(configs/tau-zero_defconfig dts/upstream/src/arm64/allwinner/sun50i-h616-tau-zero.dts)
cleanup_ub() { for f in "${UB_ADDED[@]}"; do rm -f "$UB_SRC/$f"; done; }
trap cleanup_ub EXIT
cp "$FW/u-boot/configs/tau-zero_defconfig" "$UB_SRC/configs/"
cp "$FW/u-boot/dts/sun50i-h616-tau-zero.dts" "$UB_SRC/dts/upstream/src/arm64/allwinner/"
shopt -s nullglob
for p in "$FW"/u-boot/patches/*.patch; do
    echo "applying $(basename "$p")"
    git -C "$UB_SRC" apply "$p"
    UB_PATCHED=1
done
shopt -u nullglob
[ -z "${UB_PATCHED:-}" ] || die "U-Boot patches would leave the checkout modified; extend cleanup_ub first"

UBMAKE=(make -C "$UB_SRC" O="$UB_OBJ" CROSS_COMPILE="$CROSS" BL31="$BL31" PYTHON="$PYTHON" PYTHON3="$PYTHON")
"${UBMAKE[@]}" tau-zero_defconfig

# Every symbol in our defconfig must survive Kconfig (a typo or a dependency would silently drop it).
missing=0
while IFS= read -r line; do
    case "$line" in ''|'#'*) continue;; esac
    grep -qxF "$line" "$UB_OBJ/.config" || { echo "defconfig symbol dropped by Kconfig: $line"; missing=1; }
done < "$FW/u-boot/configs/tau-zero_defconfig"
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

# ---------------------------------------------------------------- Linux dtb (same dts, Linux v7.4 includes)
step "Linux dtb against $LINUX_TAG includes"
LDTS=$SRC/linux/arch/arm64/boot/dts/allwinner
cp "$FW/u-boot/dts/sun50i-h616-tau-zero.dts" "$BUILD/tmp/sun50i-h616-tau-zero.dts"
"${CROSS}gcc" -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
    -I "$LDTS" -I "$SRC/linux/include" -I "$BUILD/tmp" \
    -o "$BUILD/tmp/tau-linux.dts.pp" "$BUILD/tmp/sun50i-h616-tau-zero.dts"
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
        --dtb "$OUT/sun50i-h616-tau-zero.uboot.dtb" --dtb "$OUT/sun50i-h616-tau-zero.linux.dtb" \
        --defconfig "$FW/u-boot/configs/tau-zero_defconfig" --dot-config "$UB_OBJ/.config" \
        --pinctrl "$SRC/linux/drivers/pinctrl/sunxi/pinctrl-sun50i-h616.c" \
        --pinctrl "$SRC/linux/drivers/pinctrl/sunxi/pinctrl-sun50i-h616-r.c" \
        --reference-ddr "$FW/data/ref_h616_ddr3_map.csv" \
        --workdir "$BUILD/tmp"
fi

# ---------------------------------------------------------------- artifacts
step "artifacts"
cp "$UB_OBJ/u-boot-sunxi-with-spl.bin" "$UB_OBJ/spl/sunxi-spl.bin" "$UB_OBJ/u-boot.bin" "$BL31" "$OUT/"
"$FW/scripts/make-sd-image.sh" "$OUT/tau-zero-sd.img" "$OUT/u-boot-sunxi-with-spl.bin" "$OUT/boot.scr" \
    "$OUT/sun50i-h616-tau-zero.linux.dtb"

step "sunxi-fel (FEL recovery tool)"
if [ -x "$HOSTTOOLS/bin/pkg-config" ] || pkg-config --exists libusb-1.0 2>/dev/null; then
    rm -rf "$BUILD/obj/sunxi-tools"; cp -a "$SRC/sunxi-tools" "$BUILD/obj/sunxi-tools"
    ( export PKG_CONFIG_PATH=${HOSTTOOLS}/lib/pkgconfig; export CFLAGS="-I$HOSTTOOLS/include" LDFLAGS="-L$HOSTTOOLS/lib -Wl,-rpath,$HOSTTOOLS/lib"
      make -C "$BUILD/obj/sunxi-tools" -j"$JOBS" sunxi-fel ) && cp "$BUILD/obj/sunxi-tools/sunxi-fel" "$OUT/" || echo "sunxi-fel build failed (non-fatal; use a distro package)"
else
    echo "libusb-1.0 not available; skipping sunxi-fel"
fi

step "checksums"
( cd "$OUT" && rm -f SHA256SUMS && sha256sum u-boot-sunxi-with-spl.bin sunxi-spl.bin u-boot.bin bl31.bin boot.scr \
    sun50i-h616-tau-zero.uboot.dtb sun50i-h616-tau-zero.linux.dtb u-boot.config tau-zero-sd.img > SHA256SUMS
  [ -f sunxi-fel ] && sha256sum sunxi-fel >> SHA256SUMS || true
  # The ext4 boot partition carries random inode generation numbers, so the whole image differs
  # between runs. The first MiB (MBR + SPL + U-Boot) is reproducible and is what identifies the boot code.
  head -c 1048576 tau-zero-sd.img > tau-zero-sd.first-1MiB.bin
  sha256sum tau-zero-sd.first-1MiB.bin >> SHA256SUMS
  cat SHA256SUMS; echo; echo "sizes (bytes):"; stat -c '%s  %n' $(awk '{print $2}' SHA256SUMS) )
{
  echo "u-boot $UBOOT_TAG $UBOOT_COMMIT"; echo "tf-a $TFA_TAG $TFA_COMMIT"
  echo "linux (dts includes only) $LINUX_TAG $LINUX_COMMIT"; echo "sunxi-tools $SUNXI_TOOLS_COMMIT"
  echo "toolchain $TOOLCHAIN_NAME sha256 $TOOLCHAIN_SHA256"
  echo "SOURCE_DATE_EPOCH $SOURCE_DATE_EPOCH"
} > "$OUT/VERSIONS.txt"
step "done"
