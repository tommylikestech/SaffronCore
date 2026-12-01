"""Exercise actual GTK Ask selection, scrolling, debounce and empty-state behavior."""
from pathlib import Path
import sys,time
from unittest.mock import Mock
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore')
from compass import Ask
from gi.repository import Gio,GLib,Gdk
app=Ask();app.set_application_id('org.saffroncore.AskQA');app.register(None);app.build();app.window.present()
def settle(seconds=.3):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
        time.sleep(.01)
try:
    settle();empty=app.window.get_height()
    app.entry.set_text('saffroncore');settle(.6)
    app.mode='Apps';app.local_search();settle()
    assert app.list.get_row_at_index(0)
    assert app.window.get_height()>empty
    for i in range(6):app.key(None,Gdk.KEY_Down,0,0);settle(.02)
    selected=app.list.get_selected_row();a=selected.get_allocation();adj=app.scroll.get_vadjustment()
    assert adj.get_value()<=a.y and a.y+a.height<=adj.get_value()+adj.get_page_size()+1,(a.y,a.height,adj.get_value(),adj.get_page_size(),adj.get_upper())
    identity=app.result_id(selected.item)
    items=[];row=app.list.get_first_child()
    while row:items.append(row.item);row=row.get_next_sibling()
    app.render(items);assert app.result_id(app.list.get_selected_row().item)==identity
    app.open_result=Mock();app.web_search=Mock()
    app.entry.set_text('zzzz-no-such-app-141');app.activate_selected()
    app.open_result.assert_not_called();app.web_search.assert_called_once()
    app.entry.set_text('');settle()
    assert not app.results.get_reveal_child() and app.list.get_first_child() is None
    assert app.window.get_height()==empty,(empty,app.window.get_height())
    print('PASS: real GTK expands/shrinks, selection stays visible, async rerender preserves selection and Enter cannot launch an old query result')
finally:app.window.close();settle(.1)
