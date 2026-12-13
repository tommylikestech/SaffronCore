#!/usr/bin/python3
"""Real GTK latency/CPU samples in a disposable VM, including page changes."""
from pathlib import Path
import cProfile
import hashlib
import json
import os
import sys
import time

assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
started = time.monotonic()
sys.path.insert(0, '/usr/share/saffroncore')
if len(sys.argv)>1:
    sys.path.insert(0,sys.argv[1])
profile = cProfile.Profile()
profile.enable()
import welcome
from gi.repository import GLib

app = welcome.SaffronCore()
app.set_application_id('org.saffroncore.HomePerformance')
app.register(None)
app.activate()
build_ms = (time.monotonic() - started) * 1000
results = {'version': welcome.VERSION, 'source_sha256':hashlib.sha256(Path(welcome.__file__).read_bytes()).hexdigest(),
           'build_ms': build_ms, 'pages': {}}
pages = iter(app.rows)
last = time.monotonic()
gaps = []

def heartbeat():
    global last
    now = time.monotonic()
    gaps.append((now - last) * 1000)
    last = now
    return True

def step():
    try:
        key = next(pages)
    except StopIteration:
        app.go('home')
        cpu = time.process_time()
        def finish():
            profile.disable()
            profile.dump_stats('/var/tmp/home-performance.prof')
            memory = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/self/smaps_rollup').read_text().splitlines()[1:]}
            results.update(idle_cpu_percent_one_core=(time.process_time()-cpu)/3*100,
                           pss_mib=memory['Pss']/1024, rss_mib=memory['Rss']/1024,
                           heartbeat_max_ms=max(gaps), heartbeat_p95_ms=sorted(gaps)[int(len(gaps)*.95)])
            print(json.dumps(results), flush=True)
            app.quit()
            return False
        GLib.timeout_add(3000, finish)
        return False
    start = time.monotonic()
    app.go(key)
    results['pages'][key] = {'construct_ms': (time.monotonic()-start)*1000}
    def painted(widget, clock):
        results['pages'][key]['next_frame_ms'] = (time.monotonic()-start)*1000
        GLib.timeout_add(700, step)
        return False
    app.window.add_tick_callback(painted)
    return False

GLib.timeout_add(16, heartbeat)
GLib.timeout_add(1200, step)
app.run(['home-performance'])
