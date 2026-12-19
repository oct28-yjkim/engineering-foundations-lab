#!/usr/bin/env bash
set -euo pipefail

if (( $# > 1 )); then
    printf 'usage: %s [PCI-BDF]\n' "$0" >&2
    exit 2
fi

pci_device=${1:-}
pci_device=${pci_device,,}
if [[ -n $pci_device ]] &&
    { [[ ! $pci_device =~ ^[[:xdigit:]]{4,8}:[[:xdigit:]]{2}:[[:xdigit:]]{2}\.[0-7]$ ]] ||
      [[ ! -d /sys/bus/pci/devices/$pci_device ]]; }; then
    printf 'PCI device not found: %s\n' "$pci_device" >&2
    exit 2
fi

read_value() {
    if [[ -r $1 ]]; then
        cat -- "$1"
    else
        printf 'unavailable\n'
    fi
}

link_name() {
    if [[ -L $1 ]]; then
        basename -- "$(readlink -- "$1")"
    else
        printf 'unavailable\n'
    fi
}

source /etc/os-release
printf 'os=%s\nkernel=%s\n' "$PRETTY_NAME" "$(uname -r)"
printf 'online_nodes=%s\n' "$(read_value /sys/devices/system/node/online)"
lscpu -e=CPU,CORE,SOCKET,NODE
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' "/proc/$$/status"
cgroup_type=$(findmnt -n -o FSTYPE /sys/fs/cgroup) || cgroup_type=unavailable
printf 'cgroup_filesystem=%s\n' "$cgroup_type"

awk '/^HugePages_|^Hugepagesize:/ {print}' /proc/meminfo
for pool in /sys/devices/system/node/node[0-9]*/hugepages/hugepages-*; do
    [[ -d $pool ]] || continue
    node=${pool%/hugepages/*}
    printf '%s %s total=%s free=%s\n' "${node##*/}" "${pool##*/}" \
        "$(read_value "$pool/nr_hugepages")" "$(read_value "$pool/free_hugepages")"
done

for policy in /sys/devices/system/cpu/cpufreq/policy[0-9]*; do
    [[ -d $policy ]] || continue
    printf '%s driver=%s governor=%s\n' "${policy##*/}" \
        "$(read_value "$policy/scaling_driver")" "$(read_value "$policy/scaling_governor")"
done

if [[ -n $pci_device ]]; then
    device="/sys/bus/pci/devices/$pci_device"
    printf 'pci=%s numa_node=%s driver=%s iommu_group=%s\n' "$pci_device" \
        "$(read_value "$device/numa_node")" "$(link_name "$device/driver")" \
        "$(link_name "$device/iommu_group")"
    printf 'sriov_vfs=%s sriov_total=%s\n' "$(read_value "$device/sriov_numvfs")" \
        "$(read_value "$device/sriov_totalvfs")"
    for entry in "$device"/msi_irqs/[0-9]*; do
        [[ -e $entry ]] || continue
        irq=${entry##*/}
        printf 'irq=%s requested_cpus=%s effective_cpus=%s\n' "$irq" \
            "$(read_value "/proc/irq/$irq/smp_affinity_list")" \
            "$(read_value "/proc/irq/$irq/effective_affinity_list")"
    done
fi
