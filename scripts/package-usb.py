#!/usr/bin/env python3
"""Package the complete local updater and human instructions for an ordinary USB."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import zipfile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('package',type=Path); p.add_argument('output',type=Path)
p.add_argument('--development',action='store_true',help='Permit a local Testing alpha bundle; does not publish it')
a=p.parse_args(); root=Path(__file__).resolve().parents[1]
name=subprocess.check_output(['dpkg-deb','-f',str(a.package),'Package'],text=True).strip()
version=subprocess.check_output(['dpkg-deb','-f',str(a.package),'Version'],text=True).strip()
release=bool(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9]+)?',version))
development=bool(a.development and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+~alpha[1-9][0-9]*',version)
                 and (root/'CHANNEL').read_text().strip()=='testing')
release=release or bool(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+~beta[1-9][0-9]*',version)
                         and (root/'CHANNEL').read_text().strip()=='testing')
if name!='saffroncore-recovery-update' or not (release or development):p.error('Expected a release package, or --development for a local Testing alpha')
if version!=(root/'VERSION').read_text().strip():p.error('Package and instruction source versions differ')
filename=f'saffroncore-recovery-update_{version}_all.deb'
files={filename:a.package.read_bytes(),'RISK-NOTICE.txt':(root/'RISK-NOTICE.txt').read_bytes(),
 'LOGIN-RECOVERY.txt':(root/'docs/recovery/LOGIN-RECOVERY.txt').read_bytes(),
 'PRIVATE-OTA.md':(root/'docs/PRIVATE-OTA.md').read_bytes(),
 'SIGNATURE-DESKTOP.md':(root/'docs/SIGNATURE-DESKTOP.md').read_bytes(),
 'PRODUCTIVITY-BAR.md':(root/'docs/PRODUCTIVITY-BAR.md').read_bytes(),
 'START-HERE.txt':re.sub(r'saffroncore-recovery-update_[0-9A-Za-z.+:~\-]+_all\.deb',filename,(root/'docs/recovery/START-HERE.txt').read_text()).encode()}
files['INSTALL-USB.sh']=f'''#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${{BASH_SOURCE[0]}}")"
sha256sum -c SHA256SUMS
sudo dpkg -i "./{filename}"
printf '\\nOpen SaffronCore Updates. Choose Check for updates, then Prepare update. On 2.0, these controls are inside Home. Save your work and choose Restart & install when ready.\\n'
'''.encode()
files['SHA256SUMS']=''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n' for name,data in sorted(files.items())).encode()
a.output.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(a.output,'w',compression=zipfile.ZIP_DEFLATED) as archive:
 for name,data in files.items():
  info=zipfile.ZipInfo(name); info.create_system=3; info.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
  archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
print(f'Complete USB bundle: {a.output} ({len(files)} files)')
