#!/usr/bin/python3
"""Build a pinned, optional unprivileged SDDM helper correction; never install it."""
import argparse,difflib,hashlib,json,os,shutil,subprocess,tarfile,tempfile
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);args=parser.parse_args()
root=Path(__file__).resolve().parents[1];package=root/'packages/saffroncore-greeter-recovery';vendor=root/'vendor/sddm'
metadata=json.loads((vendor/'upstream.json').read_text());version=(root/'VERSION').read_text().strip()
control=(package/'debian/control').read_text();assert f'Version: {version}\n' in control
assert subprocess.check_output(['dpkg','--print-architecture'],text=True).strip()=='amd64'
for name,checksum in metadata['sha256'].items():assert hashlib.sha256((vendor/name).read_bytes()).hexdigest()==checksum,name
args.output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='saffroncore-greeter-recovery-') as temporary:
 temp=Path(temporary)
 with tarfile.open(vendor/metadata['archive']) as archive:
  for member in archive:
   assert not member.name.startswith('/') and '..' not in Path(member.name).parts
  archive.extractall(temp,filter='data')
 work=temp/metadata['directory'];names=('src/helper/waylandhelper.cpp','src/helper/waylandhelper.h','src/helper/HelperStartWayland.cpp')
 original={name:(work/name).read_text() for name in names}
 def replace(name,old,new):
  path=work/name;value=path.read_text();assert value.count(old)==1,(name,old);path.write_text(value.replace(old,new))
 cpp=names[0];header=names[1]
 # The launcher needs only this exact upstream enum, not Auth's QML API.
 auth=(work/'src/auth/Auth.h').read_text();start=auth.index('        enum HelperExitStatus {');end=auth.index('};',start)+2
 (work/'src/helper/AuthExitStatus.h').write_text(auth[:auth.index('#ifndef')]+\
  '\nnamespace SDDM { struct Auth {\n'+auth[start:end]+'\n}; }\n')
 replace(names[2],'#include "Auth.h"','#include "AuthExitStatus.h"\n#include "recovery_budget.h"')
 shutil.copyfile(package/'src/recovery_budget.h',work/'src/helper/recovery_budget.h')
 replace(names[2],'    Q_ASSERT(::getuid() != 0);',
  '    if (::getuid() == 0 || ::geteuid() == 0) return Auth::HELPER_OTHER_ERROR;')
 replace(names[2],'    WaylandHelper helper;', '''    RecoveryBudget budget;
    if (!budget.permitted()) {
        qCritical("Greeter recovery stopped: three failures within 60 seconds or unsafe state. Use Ctrl+Alt+F3 to sign in and inspect journalctl -b -u sddm; correct the problem and restart sddm after 60 seconds.");
        return Auth::HELPER_SUCCESS; // Do not ask the daemon to loop again.
    }
    WaylandHelper helper;''')
 replace(names[2],'        return Auth::HELPER_DISPLAYSERVER_ERROR;',
  '        budget.finish(true);\n        return Auth::HELPER_SESSION_ERROR;')
 replace(names[2],'    return app.exec();',
  '    const int result = app.exec();\n    budget.finish(result != Auth::HELPER_SUCCESS);\n    return result;')
 replace(cpp,'#include "Configuration.h"','#include "AuthExitStatus.h"\n#include <QTimer>')
 replace(cpp,'#include "VirtualTerminal.h"','')
 replace(header,'    QProcessEnvironment m_environment;',
  '    bool m_stopping = false;\n    void finish(int status);\n    QProcessEnvironment m_environment;')
 replace(cpp,'void WaylandHelper::stop()\n{','''void WaylandHelper::finish(int status)
{
    if (m_stopping) return;
    m_stopping = true;
    // Preserve the first result, including during child cleanup. Failure delay
    // avoids an immediate daemon restart loop; no idle timer is installed.
    QTimer::singleShot(status == Auth::HELPER_SUCCESS ? 0 : 2000, this, [status] {
        QCoreApplication::exit(status);
    });
}

void WaylandHelper::stop()
{
    m_stopping = true;''')
 replace(cpp,'''            process, [](int exitCode, QProcess::ExitStatus exitStatus) {
        qDebug() << "wayland compositor finished" << exitCode << exitStatus;
        if (exitCode != 0 || exitStatus != QProcess::NormalExit)
            QCoreApplication::instance()->quit();''','''            this, [this](int exitCode, QProcess::ExitStatus exitStatus) {
        qDebug() << "wayland compositor finished" << exitCode << exitStatus;
        finish(Auth::HELPER_SESSION_ERROR);''')
 replace(cpp,'''            m_greeterProcess, [](int exitCode, QProcess::ExitStatus exitStatus) {
        qDebug() << "wayland greeter finished" << exitCode << exitStatus;
        QCoreApplication::instance()->quit();
    });''','''            this, [this](int exitCode, QProcess::ExitStatus exitStatus) {
        qDebug() << "wayland greeter finished" << exitCode << exitStatus;
        finish(exitCode == 0 && exitStatus == QProcess::NormalExit
            ? Auth::HELPER_SUCCESS : Auth::HELPER_SESSION_ERROR);
    });
    connect(m_greeterProcess, &QProcess::errorOccurred, this, [this](QProcess::ProcessError error) {
        if (error == QProcess::FailedToStart) finish(Auth::HELPER_SESSION_ERROR);
    });''')
 patch=''.join(''.join(difflib.unified_diff(original[name].splitlines(True),(work/name).read_text().splitlines(True),fromfile='a/'+name,tofile='b/'+name)) for name in names)
 shutil.copyfile(package/'src/CMakeLists.txt',work/'CMakeLists.txt')
 build=temp/'build';environment=os.environ.copy();environment['SOURCE_DATE_EPOCH']='1796812800'
 flags='-fstack-protector-strong -Wformat -Werror=format-security -D_FORTIFY_SOURCE=3 -fPIE -fstack-clash-protection -fcf-protection'
 flags+=' -ffile-prefix-map='+str(temp)+'=/usr/src/saffroncore-greeter-recovery'
 subprocess.run(['cmake','-G','Ninja','-S',str(work),'-B',str(build),'-DCMAKE_BUILD_TYPE=Release',
  '-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG','-DCMAKE_CXX_FLAGS='+flags,
  '-DCMAKE_EXE_LINKER_FLAGS=-Wl,-z,relro,-z,now,-z,noexecstack -pie'],check=True,env=environment)
 subprocess.run(['cmake','--build',str(build),'--parallel','2'],check=True,env=environment)
 staged=temp/'package';binary=staged/'usr/lib/x86_64-linux-gnu/sddm/sddm-helper-start-wayland'
 binary.parent.mkdir(parents=True);shutil.copyfile(build/'sddm-helper-start-wayland',binary)
 subprocess.run(['strip','--strip-unneeded',str(binary)],check=True)
 docs=staged/'usr/share/doc/saffroncore-greeter-recovery';shutil.copytree(vendor,docs)
 shutil.copyfile(root/'LICENSE',docs/'LICENSE-SaffronCore')
 shutil.copyfile(root/'docs/NATIVE-GREETER-RECOVERY.md',docs/'architecture.md')
 shutil.copyfile(Path(__file__),docs/'package-greeter-recovery.py')
 shutil.copyfile(package/'src/CMakeLists.txt',docs/'CMakeLists.txt')
 shutil.copyfile(package/'src/recovery_budget.h',docs/'recovery_budget.h')
 shutil.copyfile(work/'src/helper/AuthExitStatus.h',docs/'AuthExitStatus.h')
 shutil.copyfile('/usr/share/common-licenses/LGPL-2.1',docs/'LICENSE-LGPL-2.1')
 (docs/'saffroncore.patch').write_text(patch)
 (docs/'copyright').write_text('SDDM helper: GPL-2.0-or-later; auth enum headers LGPL-2.1-or-later.\nSee LICENSE and upstream.json; full source archive and exact patch included.\nSaffronCore integration: GPL-3.0-or-later; see LICENSE-SaffronCore.\n')
 debian=staged/'DEBIAN';debian.mkdir();size=sum((p.stat().st_size+1023)//1024 for p in staged.rglob('*') if p.is_file())
 (debian/'control').write_text(control+f'Installed-Size: {size}\n')
 for name in ('preinst','postrm'):shutil.copyfile(package/'debian'/name,debian/name)
 for path in staged.rglob('*'):path.chmod(0o755 if path.is_dir() or path==binary or path in (debian/'preinst',debian/'postrm') else 0o644)
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(staged),str(args.output/f'saffroncore-greeter-recovery_{version}_amd64.deb')],check=True,env=environment)
