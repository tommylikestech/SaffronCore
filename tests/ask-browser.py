"""Run inside a disposable desktop guest; test the real Ask submit handler."""
import importlib.util
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, '/usr/share/saffroncore')
spec = importlib.util.spec_from_file_location('compass', '/usr/share/saffroncore/compass.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def fixture(query, enabled=True):
    return SimpleNamespace(entry=SimpleNamespace(get_text=lambda: query),
                           source=SimpleNamespace(get_boolean=lambda key: enabled),
                           window=SimpleNamespace(close=Mock()), message=SimpleNamespace(set_text=Mock()))

with patch.object(module.Gio.AppInfo, 'launch_default_for_uri') as launch:
    for query, enabled in [('', True), ('private query', False)]:
        app = fixture(query, enabled)
        module.Ask.web_search(app)
        launch.assert_not_called()
        app.window.close.assert_not_called()
    app = fixture('café & tea #1')
    module.Ask.web_search(app)
    launch.assert_called_once_with('https://www.bing.com/search?q=caf%C3%A9+%26+tea+%231', None)
    app.window.close.assert_called_once()
    launch.reset_mock()
    launch.side_effect = RuntimeError('No default browser')
    app = fixture('example')
    module.Ask.web_search(app)
    app.window.close.assert_not_called()
    assert 'No default browser' in app.message.set_text.call_args.args[0]
print('PASS: empty/disabled searches launch nothing; explicit submission uses the default browser; browser failure stays visible')
