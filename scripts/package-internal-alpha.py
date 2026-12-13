#!/usr/bin/env python3
"""Build a local test kit. Does not sign a public feed, upload, or restart anything."""
from pathlib import Path
import argparse, hashlib, io, re, subprocess, tarfile, zipfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('artifacts',type=Path)
parser.add_argument('verification',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
root=Path(__file__).resolve().parents[1]
version=(root/'VERSION').read_text().strip()
assert re.fullmatch(r'\d+\.\d+\.\d+~alpha[1-9]\d*',version), 'Private alpha versions only'
assert (root/'packages/saffroncore-desktop/root/usr/share/saffroncore/internal-alpha').is_file()
filename=f'saffroncore-recovery-update_{version}_all.deb'
package=args.artifacts/filename
assert subprocess.check_output(['dpkg-deb','-f',str(package),'Version'],text=True).strip()==version
guide=(root/'docs/recovery/START-HERE.txt').read_bytes()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['dpkg-deb','--fsys-tarfile',str(package)]))) as archive:
    assert archive.extractfile('./usr/share/doc/saffroncore-recovery-update/START-HERE.txt').read()==guide,'Packaged instructions differ from source'
files={filename:package.read_bytes(),'START-HERE.txt':guide,'VERIFICATION.md':args.verification.read_bytes(),
       'BOOT-POLICY.md':(root/'docs/BOOT-POLICY.md').read_bytes(),'RISK-NOTICE.txt':(root/'RISK-NOTICE.txt').read_bytes()}
files['INSTALL-ALPHA.sh']=f'''#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${{BASH_SOURCE[0]}}")"
sha256sum --check SHA256SUMS
sudo dpkg -i "./{filename}"
sudo saffroncore-system-update --prepare
printf '\\nAlpha prepared. Save your work before restarting.\\n'
printf 'To install on restart: sudo saffroncore-system-update --restart\\n'
printf 'To cancel:             sudo saffroncore-system-update --cancel\\n'
'''.encode()
files['SHA256SUMS']=''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n' for name,data in sorted(files.items())).encode()
args.output.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(args.output,'w',compression=zipfile.ZIP_DEFLATED) as archive:
    for name,data in files.items():
        info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=(0o100755 if name.endswith('.sh') else 0o100644)<<16
        archive.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(args.output) as archive:
    assert archive.testzip() is None
    assert set(archive.namelist())==set(files)
    for name,data in files.items():assert archive.read(name)==data
print('Verified complete local alpha kit:',args.output)
