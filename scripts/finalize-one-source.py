"""One-time migration of the preview's documentation and remaining palette."""
from pathlib import Path
root = Path(__file__).resolve().parents[1]
p = root / 'packages/saffron-desktop/root/usr/share/gnome-shell/extensions/saffron@saffron.local/stylesheet.css'
s = p.read_text()
for a,b in {'rgba(25, 20, 32, 0.46)':'rgba(24, 35, 30, 0.56)', '#dfac7f':'#bfd1ba', 'rgba(29, 23, 36, 0.98)':'rgba(245, 247, 242, 0.98)', '#fff1df':'#263b30', '#151119':'#ffffff', '#5c4668':'#c7d4c4', '#e6b481':'#779278', '#dca676':'#58735b', '#b7a6c2':'#617665', '#3b2b43':'#dce7d7', '#eebf90':'#4a6a50', '#bcb0c4':'#5c7161', '#b29aba':'#617665', '#af9dbb':'#617665', '#c3b2ce':'#617665', '#46384f':'#dce7d7'}.items():
    s=s.replace(a,b)
p.write_text(s)
p=root/'docs/recovery/START-HERE.txt'
s=p.read_text().replace('Saffron 1.1 desktop payload', 'Saffron Version One desktop payload').replace('1.1.0-1', '1.2.0-1')
s=s.replace('SAFFRON — RESTART UPDATE', 'SAFFRON VERSION ONE — USB UPDATE (RECOMMENDED)\n\nUse at your own risk. Experimental; no warranty. Back up first.\nTo the extent permitted by law, the authors are not responsible for\ndata loss, boot failure or a bricked device. See RISK-NOTICE.txt.\nOTA updates are experimental and may not work; USB is recommended.')
s += '\nPRIVATE OTA TESTING\n\nOpen Saffron System Update, then Online updates. Choose Testing and use a\nGitHub token with Contents: read for tommylikestech/saffron. Check, download,\nthen Install & prepare restart. Save work and restart manually. Stable has\na separate signed feed. Testing builds are never promoted automatically.\nThe token is kept in memory only. See docs/PRIVATE-OTA.md in the repository.\n'
p.write_text(s)
for name in ('offline-update.sh',):
 p=root/'tests'/name;s=p.read_text().replace('= 1.1.0','= "${SAFFRON_EXPECTED_VERSION:-1.2.0}"').replace("grep -qx 'SAFFRON_VERSION=1.1.0'",'grep -qx "SAFFRON_VERSION=${SAFFRON_EXPECTED_VERSION:-1.2.0}"');p.write_text(s)
