#!/usr/bin/python3
"""Measure the real Home startup in a disposable graphical QA session."""
import json
from pathlib import Path
import sys
import time

started = time.monotonic()
sys.path.insert(0, sys.argv[1] if len(sys.argv)>1 else '/usr/share/saffroncore')
import welcome
from gi.repository import GLib

app = welcome.SaffronCore()
app.set_application_id('org.saffroncore.HomeBenchmark')
build_ms = None

def count_widgets(widget):
    count = 1
    child = widget.get_first_child()
    while child:
        count += count_widgets(child)
        child = child.get_next_sibling()
    return count

def report():
    memory = {line.split(':')[0]: int(line.split()[1]) for line in Path('/proc/self/smaps_rollup').read_text().splitlines()[1:]}
    result = {'version': welcome.VERSION, 'home_build_ms_including_imports': round(build_ms, 2),
              'pss_mib': round(memory['Pss'] / 1024, 2), 'rss_mib': round(memory['Rss'] / 1024, 2),
              'widget_count': count_widgets(app.window),
              'materialized_pages': sum(app.stack.get_child_by_name(row.key).get_child() is not None for row in app.rows.values())}
    print(json.dumps(result), flush=True)
    app.quit()
    return False

original_activate = app.activate

def activated(*args):
    global build_ms
    original_activate(*args)
    build_ms = (time.monotonic() - started) * 1000
    GLib.timeout_add(750, report)

app.activate = activated
app.run(['saffroncore-home-benchmark'])
