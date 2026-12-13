#!/usr/bin/python3
"""Real GTK/GSettings preservation and selection tests in a disposable VM."""
import os,sys
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,Gio,GLib
sys.path.insert(0,'/usr/share/saffroncore/native')
from keyboard_layouts import LayoutGroup,catalog
Adw.init()
settings=Gio.Settings.new('org.gnome.desktop.input-sources')
saved={key:settings.get_user_value(key) for key in ('sources','xkb-options')}
group=None
def drain():
 context=GLib.MainContext.default()
 while context.pending():context.iteration(False)
def set_sources(values):
 settings.set_value('sources',GLib.Variant('a(ss)',values));Gio.Settings.sync();drain()
def sources():return settings.get_value('sources').unpack()
try:
 definitions=catalog()
 assert 'de' in definitions and 'intl' in dict(definitions['us'][1])
 fixture=[('ibus','pinyin'),('xkb','us'),('xkb','de'),('xkb','fr+oss')]
 set_sources(fixture)
 group=LayoutGroup()
 assert sources()==fixture
 group.layout.set_selected(group.layout_ids.index('de'));drain()
 assert sources()==[('ibus','pinyin'),('xkb','de'),('xkb','us'),('xkb','fr+oss')]
 group.layout.set_selected(group.layout_ids.index('us'));drain()
 group.variant.set_selected(group.variant_ids.index('intl'));drain()
 assert sources()==[('ibus','pinyin'),('xkb','us+intl'),('xkb','de'),('xkb','fr+oss')]
 assert settings.get_user_value('xkb-options')==saved['xkb-options']
 # Unknown custom layouts/variants and input methods must survive opening and
 # external changes, without replacing values with a combo's first entry.
 unknown=[('ibus','pinyin'),('xkb','private_qa+variant_qa'),('xkb','de')]
 set_sources(unknown)
 assert group.layout_ids[group.layout.get_selected()]=='private_qa'
 assert group.variant_ids[group.variant.get_selected()]=='variant_qa'
 assert sources()==unknown and not group.variant.get_sensitive()
 set_sources([('xkb','us+private_variant')])
 assert sources()==[('xkb','us+private_variant')]
 assert group.variant_ids[group.variant.get_selected()]=='private_variant'
 set_sources([('ibus','pinyin')])
 assert sources()==[('ibus','pinyin')]
 group.layout.set_selected(group.layout_ids.index('de'));drain()
 assert sources()==[('xkb','de'),('ibus','pinyin')]
 group.cleanup();assert not group.handlers
 selected=group.layout.get_selected()
 set_sources([('xkb','fr')]);assert group.layout.get_selected()==selected
 print('PASS: real GTK controls change primary layout/variant, preserve other XKB/input-method sources and options, display unknown saved definitions without rewriting them, follow external changes and release handlers on close')
finally:
 if group:group.cleanup()
 for key,value in saved.items():
  if value is None:settings.reset(key)
  else:settings.set_value(key,value)
 Gio.Settings.sync();drain()
 assert {key:settings.get_user_value(key) for key in saved}==saved
