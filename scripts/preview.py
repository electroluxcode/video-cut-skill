from urllib.parse import urlencode
import webbrowser

from .runtime_paths import BROWSER


def preview(args):
    params = {"g": args.group, "q": args.query, "t": args.tag, "lang": args.lang}
    query = urlencode({k: v for k, v in params.items() if v})
    url = BROWSER.as_uri() + ("?" + query if query else "")
    print(url)
    if not args.no_open and not webbrowser.open(url):
        raise ValueError("无法自动打开浏览器，请使用上方地址")
