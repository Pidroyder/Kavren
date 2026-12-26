import webbrowser

try:
    from jnius import autoclass
except ImportError:
    autoclass = None

GITHUB_URL = 'https://github.com/Pidroyder/Kavren'


def open_link(url):
    if autoclass is not None:
        try:
            python_activity = autoclass('org.kivy.android.PythonActivity')
            intent_class = autoclass('android.content.Intent')
            uri_class = autoclass('android.net.Uri')
            intent = intent_class(
                intent_class.ACTION_VIEW, uri_class.parse(url)
            )
            python_activity.mActivity.startActivity(intent)
            return
        except Exception:
            pass
    webbrowser.open(url)


def open_github():
    open_link(GITHUB_URL)
