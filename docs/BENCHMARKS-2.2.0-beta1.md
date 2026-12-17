# SaffronCore 2.1.0 Stable and 2.2 Beta 1 performance

13 December 2026 · Installed systems · QEMU/KVM

**The 2.2 upgrade freed about 357 MiB at idle.** Repeat launches of Home
and Files were close enough that this test shows no clear speed advantage.
The largest consistent slowdown was the App Library, whose icons took
about 173 ms longer to appear on repeat openings.

## Memory

| Median of three 10-second samples | 2.1.0 Stable | 2.2 Beta 1 | Reduction |
| --- | ---: | ---: | ---: |
| Whole system after sign-in | 1,207.0 MiB | 850.0 MiB | 29.6% |
| Whole system after closing apps | 1,318.5 MiB | 976.3 MiB | 26.0% |
| User processes after sign-in | 899.5 MiB | 545.9 MiB | 39.3% |
| User processes after closing apps | 1,001.2 MiB | 684.4 MiB | 31.6% |

The first sample window began roughly 75 seconds after the desktop started.
The second began about 15 seconds after the last app test. No foreground
apps were open during either window. Neither guest used swap at the checks.

Whole-system use is Linux `MemTotal` minus `MemAvailable`. User process
memory uses proportional set size (PSS), which shares the cost of a mapped
page across the processes that use it. That memory is already included in
the whole-system total. Both sessions had very little idle CPU activity.

[Memory samples (CSV)](benchmarks/2.2.0-beta1-memory.csv) · [Idle sampling code](https://github.com/tommylikestech/SaffronCore/blob/v2.2.0-beta.1/tests/native-idle.py)

## Time from Shelf click to visible content

| Action | Trials per version | 2.1.0 Stable | 2.2 Beta 1 |
| --- | ---: | ---: | ---: |
| Home, first launch | 1 | 974 ms | 1,029 ms |
| Home, repeat launch | 6 | 967 ms | 987 ms |
| Files, first launch | 1 | 1,162 ms | 1,483 ms |
| Files, quick reopen | 3 | 261 ms | 260 ms |
| Files, reopen after using Home | 3 | 932 ms | 948 ms |
| App Library, first opening | 1 | 232 ms | 294 ms |
| App Library, repeat opening | 6 | 91 ms | 264 ms |

Repeat results are medians. Each first launch was a single observation.
Files opened much faster when reopened immediately on both versions, so
the table separates those runs from the runs interrupted by using Home.

The test clicked the pinned icons, alternated which VM ran first, then
closed each window. It sampled the center of the screen about every
20–30 ms. For Home and Files the timer stopped when over 70% of the
sampled points in a 480 × 320 pixel region became light. A difference of
one screen sample is inconclusive.

The two App Library layouts differ. The test compared each layout with
its own settled appearance. It recorded the first of three consecutive
frames with at least 80% of the final count of newly bright points.
This estimates when the icons appeared. It does not test when every
control accepted input.

[Individual launch times (CSV)](benchmarks/2.2.0-beta1-launches.csv)

## What the comparison covers

Two copies of one installed [2.1.0 Stable](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.1.0)
disk used the same account, 4 virtual CPUs, 6 GiB of RAM, Secure Boot,
1280 × 800 VirtIO graphics, software rendering, kernel
`6.12.118+deb13-amd64` and Files `48.3-2`. One copy received the published
[2.2 Beta 1](https://github.com/tommylikestech/SaffronCore/releases/tag/v2.2.0-beta.1)
Testing update in place.

The 2.1 session displayed its default desktop cards. The 2.2 session did
not display them. These results reflect the whole upgrade, including
differences in desktop features and background services. They cannot
isolate the effect of removing GNOME or predict physical GPU performance,
battery life, gesture smoothness or RAM requirements for a fresh install.
