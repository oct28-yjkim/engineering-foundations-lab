#!/usr/bin/env bash
# Ubuntu 24.04 amd64 host. Run each stage in the same private build directory.
set -euo pipefail
umask 077
export LC_ALL=C
base=https://releases.ubuntu.com/noble
disk=ubuntu-numa.qcow2
die() { printf '%s\n' "$*" >&2; exit 1; }
[[ $EUID != 0 ]] || die 'Run as a regular user, without sudo.'
[[ "$(uname -m)" == x86_64 ]] || die 'This example targets amd64.'
verify() {
    gpgv --keyring /usr/share/keyrings/ubuntu-archive-keyring.gpg SHA256SUMS.gpg SHA256SUMS
    iso=$(awk '/ \*ubuntu-24\.04(\.[0-9]+)?-live-server-amd64\.iso$/ {print substr($2,2)}' SHA256SUMS |
          sort -V | tail -n1)
    [[ -n $iso ]] || die 'No Noble live-server amd64 ISO in the signed list.'
}
check_iso() { grep -F " *$iso" SHA256SUMS | sha256sum --check --strict -; }
fresh() {
    local f
    for f in "$@"; do
        [[ ! -e $f && ! -L $f ]] || die "$f already exists. Use a new directory."
    done
}
accel=tcg
if [[ -r /dev/kvm && -w /dev/kvm ]]; then accel=kvm; fi
vm=(qemu-system-x86_64 -accel "$accel" -m 4096 -smp 2 -nic none
    -display none -serial stdio -monitor none -no-reboot
    -drive "file=$disk,if=none,format=qcow2,id=os"
    -device virtio-blk-pci,drive=os,serial=NUMALAB01)
case ${1:-} in
fetch)
    fresh SHA256SUMS SHA256SUMS.gpg
    for f in SHA256SUMS SHA256SUMS.gpg; do
        curl -fsSL --retry 3 "$base/$f" -o "$f"
    done
    verify
    fresh "$iso" "$iso.part"
    curl -fL --retry 3 "$base/$iso" -o "$iso.part"
    mv "$iso.part" "$iso"
    check_iso
    ;;
prepare)
    fresh vmlinuz initrd user-data meta-data seed.iso "$disk" inputs.sha256
    verify
    check_iso
    xorriso -osirrox on -indev "$iso" -extract /casper/vmlinuz vmlinuz -extract /casper/initrd initrd
    hash=$(openssl passwd -6)
    [[ $hash == '$6$'* ]] || die 'Password hash missing.'
    cat > user-data <<EOF
#cloud-config
autoinstall:
  version: 1
  refresh-installer:
    update: false
  identity:
    hostname: numa-lab
    username: lab
    password: '$hash'
  apt:
    geoip: false
    fallback: offline-install
  storage:
    layout:
      name: direct
      match:
        serial: NUMALAB01
  late-commands:
    - |
      echo 'GRUB_CMDLINE_LINUX="console=tty0 console=ttyS0,115200n8"' > /target/etc/default/grub.d/99-numa-serial.cfg
      curtin in-target --target=/target -- update-grub
  shutdown: poweroff
EOF
    printf '%s\n' 'instance-id: numa-lab-install' > meta-data
    xorriso -as mkisofs -o seed.iso -V CIDATA -J -r user-data meta-data
    sha256sum "$iso" vmlinuz initrd user-data meta-data seed.iso > inputs.sha256
    qemu-img create -f qcow2 "$disk" 24G
    ;;
install)
    fresh install.log
    [[ -f $disk && ! -L $disk ]] || die 'Prepare a new virtual disk first.'
    verify
    check_iso
    sha256sum -c inputs.sha256
    printf 'Installing with %s. Keep this terminal open until poweroff.\n' "$accel"
    "${vm[@]}" -drive "file=$iso,media=cdrom,readonly=on,format=raw" \
        -drive file=seed.iso,media=cdrom,readonly=on,format=raw \
        -kernel vmlinuz -initrd initrd \
        -append 'autoinstall noprompt console=ttyS0,115200n8 ---' 2>&1 | tee install.log
    qemu-img check "$disk"
    ;;
boot)
    [[ -f $disk && ! -L $disk ]] || die 'No virtual disk.'
    qemu-img check "$disk"
    # No ISO, seed, external kernel or initrd. Boot from the disk alone.
    "${vm[@]}" -boot c -snapshot
    ;;
*)
    die 'Usage: bash ubuntu-image.sh fetch|prepare|install|boot'
    ;;
esac
