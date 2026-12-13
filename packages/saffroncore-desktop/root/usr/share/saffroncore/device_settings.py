"""Searchable controls. The native index contains only routed destinations."""
from desktop_settings import native_session

GROUPS = [
    ('Connections', [
        ('Wi-Fi', 'Wireless networks, saved connections and hotspot', 'network-wireless-symbolic', ('wifi',)),
        ('Network & VPN', 'Ethernet, wired connections, VPN, proxy and DNS', 'network-wired-symbolic', ('network',)),
        ('Bluetooth', 'Pair headphones, keyboards and other devices', 'bluetooth-symbolic', ('bluetooth',)),
        ('Mobile network', 'Cellular data, SIM and mobile broadband; requires a modem', 'network-cellular-symbolic', ('wwan',)),
        ('Sharing', 'Share files and media on your network', 'folder-publicshare-symbolic', ('sharing',)),
        ('Remote desktop', 'Remote login and screen access permissions', 'preferences-desktop-remote-desktop-symbolic', ('system', 'remote-desktop')),
    ]),
    ('Hardware', [
        ('Displays', 'Resolution, scaling, refresh rate, arrangement and Night Light', 'video-display-symbolic', ('display',)),
        ('Sound', 'Output, speakers, input, microphone and volume levels', 'audio-volume-high-symbolic', ('sound',)),
        ('Power & battery', 'Power mode, screen blanking, suspend and battery saving', 'battery-symbolic', ('power',)),
        ('Mouse & touchpad', 'Pointer speed, click, natural scroll and tap settings', 'input-mouse-symbolic', ('mouse',)),
        ('Keyboard', 'Input layouts, typing and custom keyboard shortcuts', 'input-keyboard-symbolic', ('keyboard',)),
        ('Printers', 'Add a printer, print queues and printer options', 'printer-symbolic', ('printers',)),
        ('Color management', 'Display, printer and scanner color profiles', 'preferences-color-symbolic', ('color',)),
        ('Drawing tablets', 'Stylus, buttons and tablet mapping; requires a supported tablet', 'input-tablet-symbolic', ('wacom',)),
        ('Accessibility', 'Seeing, hearing, typing, pointing, zoom and screen reader', 'preferences-desktop-accessibility-symbolic', ('universal-access',)),
    ]),
    ('Apps & privacy', [
        ('Applications', 'App permissions, handlers and default applications', 'view-app-grid-symbolic', ('applications',)),
        ('Notifications', 'Per-app alerts, sounds and lock-screen notifications', 'preferences-system-notifications-symbolic', ('notifications',)),
        ('Privacy & security', 'Screen lock, camera, location, file history, trash, diagnostics, Thunderbolt and device security', 'security-high-symbolic', ('privacy',)),
        ('Online accounts', 'Connect email, calendars and cloud accounts', 'goa-panel-symbolic', ('online-accounts',)),
        ('Search providers', 'Configure which apps provide desktop search results', 'system-search-symbolic', ('search',)),
        ('Wellbeing', 'Screen time, movement and eyesight break reminders', 'preferences-system-time-symbolic', ('wellbeing',)),
    ]),
    ('System & desktop', [
        ('Users & passwords', 'Add and remove accounts, change password, administrator and fingerprint options', 'system-users-symbolic', ('system', 'users')),
        ('Region & language', 'System language, formats and localization', 'preferences-desktop-locale-symbolic', ('system', 'region')),
        ('Date & time', 'Time zone, automatic clock and date', 'preferences-system-time-symbolic', ('system', 'datetime')),
        ('About & system', 'Device name, system details and the complete System panel', 'computer-symbolic', ('system',)),
        ('Multitasking', 'Hot corners, active screen edges, workspaces and app switching', 'focus-windows-symbolic', ('multitasking',)),
        ('Background & appearance', 'Native wallpapers and appearance preferences', 'preferences-desktop-wallpaper-symbolic', ('background',)),
    ]),
]

# Keep legacy-only control center targets out of both search and navigation.
NATIVE_PAGES = {('notifications',):'session', ('privacy',):'security',
                ('background',):'appearance', ('system',):'hardware',
                ('search',):'search', ('multitasking',):'shortcuts'}
if native_session():
    native = {
        ('wifi',): 'Wireless networks and saved connections',
        ('network',): 'Ethernet, saved connections and VPN editor',
        ('bluetooth',): 'Adapters, pairing and permissions',
        ('display',): 'Resolution, scaling, orientation and monitor arrangement',
        ('sound',): 'Input, microphone, speakers and volume levels',
        ('power',): 'Screen brightness, battery status, power profile and screen lock',
        ('keyboard',): 'Layouts, repeat keys and typing test',
        ('mouse',): 'Pointer speed, touchpad, scrolling and tap to click',
        ('system','datetime'): 'Date, time, time zone and clock format',
        ('system','users'): 'Accounts, administrator access and passwords',
        ('notifications',): 'Banners, lock screen and idle timeout',
        ('privacy',): 'Device security and protection status',
        ('background',): 'Wallpaper, themes and animations',
        ('applications',): 'Default apps for web links, documents, photos, music and video',
        ('universal-access',): 'Reduce motion, text scaling and cursor blinking',
        ('system',): 'System details, processor, memory and storage',
        ('search',): 'Ask SaffronCore and search preferences',
        ('multitasking',): 'Keyboard shortcuts for Spaces and windows',
    }
    GROUPS = [(title, [(name, native[args], icon, args) for name, _, icon, args in entries
                       if args in native]) for title, entries in GROUPS]
    for index, (title, entries) in enumerate(GROUPS):
        GROUPS[index] = (title, [('Default applications' if args == ('applications',) else name, desc, icon, args)
                                 for name, desc, icon, args in entries])
    next(entries for title, entries in GROUPS if title == 'Apps & privacy').insert(0,
        ('Android apps', 'Experimental · Enable Android and install APK files',
         'phone-symbolic', ('android',)))

ENTRIES = [entry for _group, entries in GROUPS for entry in entries]
SEARCH_TERMS = ' '.join(title + ' ' + description + ' ' + ' '.join(args) for title, description, _icon, args in ENTRIES)


def matching_entries(query):
    # Import lazily: preferences also imports this module's index.
    from preferences import normalize
    words = normalize(query).split()
    return {args for title, description, _icon, args in ENTRIES
            if all(word in normalize(title + ' ' + description + ' ' + ' '.join(args)) for word in words)}


def best_match(query):
    """Prefer a named setting over incidental words in another description."""
    from preferences import normalize
    query = normalize(query)
    found = matching_entries(query)
    def rank(entry):
        title = normalize(entry[0])
        if title == query:
            return 0
        if title.startswith(query):
            return 1
        if all(word in title for word in query.split()):
            return 2
        return 3
    entries = [entry for entry in ENTRIES if entry[3] in found]
    return min(entries, key=rank)[3] if entries else None
