#!/usr/bin/python3
"""Measure responsive Home allocations at a compact window size in a QA VM."""
from pathlib import Path
import json,sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore')
from welcome import SaffronCore
from gi.repository import GLib
app=SaffronCore();app.set_application_id('org.saffroncore.HomeResponsiveQA');app.register(None);app.activate()
app.window.set_default_size(700,500)
rows=iter(app.rows);results={};errors=[]
def step():
    try:
        key=next(rows)
    except StopIteration:
        assert app.split.get_collapsed()
        app.go('home');app.find_preferences()
        assert app.split.get_show_sidebar()
        print(json.dumps(results),flush=True)
        app.quit();return False
    app.go(key)
    def check():
        try:
            scroll=app._pages[key][0]
            clamp=scroll.get_child()
            assert clamp.get_width()<=scroll.get_width(),key
            assert app.window.get_width()<=700,(key,app.window.get_width())
            results[key]={'window':app.window.get_width(),'content':clamp.get_width(),'sidebar_collapsed':app.split.get_collapsed()}
        except Exception as error:errors.append(error)
        GLib.timeout_add(100,step)
        return False
    GLib.timeout_add(250,check)
    return False
GLib.timeout_add(1000,step)
app.run(['responsive-qa'])
if errors:raise errors[0]
print('PASS: all thirteen pages fit the 700-pixel window; navigation collapses and remains reachable')
