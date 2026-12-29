from urllib.parse import urlencode
import webbrowser

from .runtime_paths import BROWSER


def preview(args):
    params = {"g": args.group, "q": args.query, "t": args.tag, "lang": args.lang}
    target = BROWSER
    if args.technique:
        if args.group or args.tag or args.query:
            raise ValueError("单项详情不与列表筛选条件混用")
        group, key = args.technique.split("/")
        params = {"g": group, "key": key, "lang": args.lang, **args.options}
        target = BROWSER.with_name("detail.html")
    query = urlencode({k: str(v).lower() if isinstance(v, bool) else v for k, v in params.items() if v is not None})
    url = target.as_uri() + ("?" + query if query else "")
    print(url)
    if not args.no_open and not webbrowser.open(url):
        raise ValueError("无法自动打开浏览器，请使用上方地址")
