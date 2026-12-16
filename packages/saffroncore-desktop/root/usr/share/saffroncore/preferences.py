"""Small, local navigation index; searching never instantiates settings pages."""
import unicodedata
from device_settings import SEARCH_TERMS

PAGES = [
    ('home', 'Overview', 'go-home-symbolic', 'Your desktop', 'home welcome summary'),
    ('appearance', 'Appearance', 'applications-graphics-symbolic', 'Your desktop', 'wallpaper background theme dark light accent color font typography glass animation clock date pointer cursor size'),
    ('taskbar', 'Taskbar', 'view-grid-symbolic', 'Your desktop', 'dock shelf pinned apps icons size alignment order'),
    ('widgets', 'Widgets', 'preferences-desktop-display-symbolic', 'Your desktop', 'desktop cards clock calendar remove position'),
    ('productivity', 'Productivity Bar', 'audio-x-generic-symbolic', 'Your desktop', 'media focus timer notifications banners position hide top edge always visible opacity transparency artwork cover spotify'),
    ('search', 'Ask & search', 'system-search-symbolic', 'Your desktop', 'files privacy browser web bing search'),
    ('devices', 'Device settings', 'preferences-system-symbolic', 'Your device', 'all settings wifi wi-fi monitor tap click ' + SEARCH_TERMS),
    ('session', 'Notifications & lock', 'preferences-system-notifications-symbolic', 'Your device', 'notification banner privacy screen lock timeout idle session battery percentage clock greeting glass opacity wallpaper password'),
    ('security', 'Security', 'security-high-symbolic', 'Your device', 'firewall apparmor secure boot encryption protection vault file check downloads antivirus malware quarantine clamav'),
    ('hardware', 'About this device', 'computer-symbolic', 'Your device', 'about version processor cpu intel amd memory ram storage power performance'),
    ('shortcuts', 'Keyboard shortcuts', 'preferences-desktop-keyboard-shortcuts-symbolic', 'Your device', 'keys hotkeys super multitasking spaces'),
    ('updates', 'SaffronCore updates', 'saffroncore-release-update', 'Updates', 'release version upgrade ota usb update download restart stable beta testing'),
    ('packages', 'Apps & system', 'saffroncore-package-updates', 'Updates', 'packages debian security apps drivers libraries update apt software fixes'),
]


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if not unicodedata.combining(c))


def matches(query):
    words = normalize(query).split()
    return [key for key, name, _icon, _group, terms in PAGES
            if all(word in normalize(name + ' ' + terms) for word in words)]
