#!/bin/bash

if ! command -v nvidia-smi >/dev/null 2>&1; then
	echo "NVIDIA management utility not found."
	exit 1
fi

if [ "$EUID" -ne 0 ]; then
	if ! command -v sudo >/dev/null 2>&1; then
		echo "ERROR: sudo is not installed."
		echo "Please run this script as root."
		exit 1
	fi

	echo "Checking sudo privileges..."

	if ! sudo -v; then
		echo "ERROR: Unable to obtain sudo privileges."
		exit 1
	fi

	SUDO="sudo"
fi


echo "========================================"
echo "GPU Diagnostics - $(hostname)"
date
echo "========================================"

echo
echo "=== NVIDIA GPU Identification ==="
nvidia-smi -L

echo
echo "=== PCIe Link Configuration ==="
nvidia-smi --query-gpu=index,name,pci.bus_id,pcie.link.gen.current,pcie.link.gen.max,pcie.link.width.current,pcie.link.width.max --format=csv

echo
echo "=== GPU Operating Conditions ==="
nvidia-smi --query-gpu=index,temperature.gpu,power.draw,power.limit,utilization.gpu,utilization.memory,clocks.gr,clocks.mem,pstate --format=csv

echo
echo "=== GPU Memory ==="
nvidia-smi --query-gpu=index,memory.total,memory.used,memory.free --format=csv

echo
echo "=== Detailed PCIe Status ==="
for BUS in $(lspci -Dn -d 10de: | awk '$2 ~ /^03/ {print $1}')
do
	echo
	sudo lspci -s "$BUS" -vv | grep -E 'NVIDIA|LnkCap:|LnkSta:|CESta:|UESta:'
done

echo
echo "=== PCIe Replay Errors ==="
nvidia-smi -q | grep -Ei 'Bus Id|Replay'

echo
echo "=== GPU Topology ==="
nvidia-smi topo -m

echo
echo "=== PCIe Device Tree ==="
lspci -tv

echo
echo "=== Recent Kernel GPU and PCIe Errors ==="
$SUDO journalctl -k -b --no-pager | grep -Ei 'NVRM|Xid|AER:|PCIe Bus Error|fallen off' | grep -vi 'loading NVIDIA' || echo "No matching GPU or PCIe errors found."

echo
echo "=== PCIe Traffic - 10 Samples ==="
nvidia-smi dmon -s t -c 10

echo
echo "=== NVIDIA MPS Status ==="
systemctl is-enabled nvidia-mps.service 2>/dev/null
systemctl is-active nvidia-mps.service 2>/dev/null
ps -ef | grep '[n]vidia-cuda-mps'
systemctl show boinc-client -p Environment

echo
echo "=== End of Diagnostics ==="