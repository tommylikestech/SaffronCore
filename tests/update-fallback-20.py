#!/usr/bin/python3
"""Exercise the old-desktop fallback window without installing or checking anything."""
from pathlib import Path
import sys
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip()=='QEMU'
sys.path.insert(0,'/usr/share/saffroncore-recovery-update')
from update_app import Update
from gi.repository import GLib
app=Update();app.set_application_id('org.saffroncore.UpdateFallbackQA')
errors=[]
def check():
 try:
  assert app.pages.system.get_root() is app.window
  assert app.pages.packages.get_root() is app.window
  assert not app.pages.busy and not app.pages.install_button.get_visible()
  assert not app.pages.package_install.get_visible()
  print('PASS: legacy standalone updater hosts both pages with no automatic network/install action')
 except Exception as e:errors.append(e)
 app.quit();return False
GLib.timeout_add(1000,check);app.run(['fallback-qa'])
if errors:raise errors[0]
