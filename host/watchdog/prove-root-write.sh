#!/bin/sh
# prove-root-write.sh: the three outcomes of host/watchdog/root-write on a real kernel.
# Run as root in a throwaway VM with a blank disk at /dev/vdb, from the repository root:
#   sh host/watchdog/prove-root-write.sh
# A copy of root-write probes a scratch filesystem in place of /:
#   healthy           passes at once
#   frozen (fsfreeze) fails after its 45 s wait: the device completes no writes
#   slow (dm-delay)   passes after its 45 s wait and logs "slow, not frozen":
#                     the probe is still blocked but the device keeps completing writes
set -u
here=$(cd "$(dirname "$0")" && pwd)
failed=0

variant() { # MNT NAME: root-write aimed at MNT with its own state files
  sed -e "s#findmnt -no SOURCE /)#findmnt -no SOURCE $1)#" \
    -e "s#d=/var/lib/watchdog-probe#d=$1/probe#" \
    -e "s#run=/run/watchdog-root-write#run=/run/rw-$2#" "$here/root-write" >"/run/rw-$2.sh"
  grep -q "findmnt -no SOURCE $1)" "/run/rw-$2.sh" || { echo "variant $2: the probe path was not replaced"; exit 2; }
}

check() { # NAME LABEL WANT_RC MIN_S MAX_S
  start=$(date +%s)
  sh "/run/rw-$1.sh" test
  rc=$? took=$(($(date +%s) - start))
  if [ "$rc" = "$3" ] && [ "$took" -ge "$4" ] && [ "$took" -le "$5" ]; then verdict=PASS; else verdict=FAIL failed=1; fi
  echo "$verdict $2: exit $rc (want $3) in ${took} s (want $4-$5 s)"
}

# Healthy, then frozen: ext4 on the blank disk.
mkfs.ext4 -q -F /dev/vdb && mkdir -p /mnt/a && mount /dev/vdb /mnt/a || exit 2
variant /mnt/a a
check a healthy 0 0 5
fsfreeze -f /mnt/a
check a frozen 1 44 55
fsfreeze -u /mnt/a

# Slow: ext4 on a loop file behind dm-delay, every write held 30 s, with a writer that keeps completing them.
truncate -s 512M /var/tmp/slow.img
loop=$(losetup -f --show /var/tmp/slow.img) || exit 2
mkfs.ext4 -q -F "$loop" && mkdir -p /mnt/b && mount "$loop" /mnt/b || exit 2
mkdir -p /mnt/b/probe
dd if=/dev/zero of=/mnt/b/fill bs=64k count=1 conv=fsync status=none # allocated now, so the writer needs no journal
umount /mnt/b
sectors=$(blockdev --getsz "$loop")
dmsetup create rw-slow --table "0 $sectors delay $loop 0 0 $loop 0 30000" || exit 2
mount /dev/mapper/rw-slow /mnt/b || exit 2
(while :; do dd if=/dev/zero of=/mnt/b/fill bs=64k count=1 oflag=direct conv=notrunc status=none; done) &
writer=$!
sleep 2
variant /mnt/b b
check b slow 0 44 55
kill "$writer" 2>/dev/null
if journalctl -t watchdog-root-write -n 5 --no-pager 2>/dev/null | grep -q 'slow, not frozen'; then
  echo "PASS slow: journal names it slow, not frozen"
else
  echo "FAIL slow: no 'slow, not frozen' journal line"
  failed=1
fi
exit "$failed"
