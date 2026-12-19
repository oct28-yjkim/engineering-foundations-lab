"""Observe resident pages before and after writing a bounded anonymous mapping."""

import mmap
import os
from pathlib import Path
import resource


SIZE = 16 * 1024 * 1024


def report(label):
    resident_pages = int(Path("/proc/self/statm").read_text().split()[1])
    print(
        f"{label} rss_kib={resident_pages * mmap.PAGESIZE // 1024} "
        f"minor_faults={resource.getrusage(resource.RUSAGE_SELF).ru_minflt}"
    )


report("before")
with mmap.mmap(-1, SIZE) as pages:
    report("mapped")
    for offset in range(0, SIZE, mmap.PAGESIZE):
        pages[offset] = 1
    report("touched")
report("closed")
print(f"page_size={os.sysconf('SC_PAGE_SIZE')} mapped_bytes={SIZE}")
