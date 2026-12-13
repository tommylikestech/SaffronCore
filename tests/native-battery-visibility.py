#!/usr/bin/python3
"""Real UPower loss/recovery updates Home and Shelf in desktop/laptop QA VMs."""
import json,os,sys
from pathlib import Path
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
assert os.getuid()!=0
import gi
gi.require_version('Gtk','4.0');gi.require_version('Adw','1')
from gi.repository import Adw,Gio,GLib
sys.path.insert(0,'/usr/share/saffroncore/native')
from power_settings import PowerDialog
from control_center import ControlCenter
Adw.init()
record=Path(sys.argv[1]);assert not record.exists()
has_battery='--battery' in sys.argv[2:]
if has_battery:
 assert any((path/'model_name').is_file() and (path/'model_name').read_text().strip()=='QEMU QA Battery'
            for path in Path('/sys/class/power_supply').iterdir()),'Boot the explicit QA battery fixture'
interface=Gio.Settings.new('org.gnome.desktop.interface')
saved=interface.get_user_value('show-battery-percentage')
dialog=PowerDialog(lambda:None)
control=ControlCenter(dialog.services,lambda:None,lambda:None,lambda:None,interface)
loop=GLib.MainLoop();phase='starting';events=[];failures=[]
def changed():
 global phase
 try:
  dialog.render();control.update()
  data=dialog.services.battery_data
  if phase=='starting' and data['available']:phase='ready'
  elif phase=='ready' and not data['available']:phase='unavailable'
  elif phase=='unavailable' and data['available']:phase='recovered'
  if phase in ('ready','recovered'):
   assert data['present']==has_battery
   assert control.battery_icon.get_visible()==has_battery
   assert control.percent.get_visible()==(has_battery and interface.get_boolean('show-battery-percentage'))
   assert dialog.icon.get_visible()==has_battery and dialog.percentage.get_visible()==has_battery
   if has_battery:assert data['label']=='55%' and dialog.level.get_value()==55
  elif phase=='unavailable':
   assert control.battery_icon.get_visible() and dialog.icon.get_visible()
   assert 'unavailable' in control.button.get_tooltip_text()
  assert interface.get_user_value('show-battery-percentage')==saved
  if len(events)<24:events.append({'phase':phase,'battery':data,'shelf_icon':control.battery_icon.get_visible(),'home_icon':dialog.icon.get_visible()})
  record.write_text(json.dumps({'phase':phase,'events':events},indent=2));record.chmod(0o600)
  if phase=='recovered':loop.quit()
 except Exception as error:failures.append(str(error));loop.quit()
dialog.services.changed=changed
timer=GLib.timeout_add_seconds(40,lambda:(loop.quit(),False)[1])
try:
 loop.run()
 assert not failures and phase=='recovered',(phase,failures)
 print('PASS: real UPower loss shows unavailable status; recovery restores correct '+('laptop battery icons and 55% charge' if has_battery else 'desktop battery absence')+' without changing preferences')
finally:
 GLib.source_remove(timer);control.close();dialog.cleanup()
 assert not dialog.services.handlers
 assert interface.get_user_value('show-battery-percentage')==saved
