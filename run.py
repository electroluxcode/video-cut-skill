"""Video Cut Skill · 手法检索与预览。"""
import argparse
import sys

from scripts import techniques
from scripts.preview import preview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")
    groups, tags = techniques.catalog()

    search = commands.add_parser("techniques", help="按名称、key 或源码位置检索手法")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--json", action="store_true", help="输出所有匹配项")
    search.add_argument("--limit", type=int, default=15)
    view = commands.add_parser("preview", help="打开手法浏览器")
    view.add_argument("--query")
    view.add_argument("--style")
    view.add_argument("--no-open", action="store_true", help="仅输出本地地址")
    for command in (search, view):
        command.add_argument("--group", choices=[g["id"] for g in groups])
        command.add_argument("--tag", choices=list(tags))

    args = parser.parse_args()
    try:
        if args.command == "techniques":
            if args.limit < 1:
                parser.error("--limit 应大于 0")
            techniques.display(groups, tags, args)
        elif args.command == "preview":
            preview(args)
        else:
            parser.print_help()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
