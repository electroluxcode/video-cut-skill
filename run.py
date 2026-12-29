"""Video Cut Skill · 自动剪辑、文字动效与手法检索。"""
import argparse
import sys
from pathlib import Path

from scripts import cut, techniques
from scripts.preview import preview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")
    groups, tags = techniques.catalog()

    edit = commands.add_parser("cut", help="自动剪辑视频或生成文字动效 MP4")
    edit.add_argument("inputs", type=Path, nargs="*", help="按顺序列出视频，或单个文字文件")
    edit.add_argument("--output-dir", "-o", type=Path)
    edit.add_argument("--keep-silence", action="store_true", help="保留长静音")
    edit.add_argument("--shot-seconds", type=float, help="识别画面切换，限制每镜保留秒数")
    edit.add_argument("--max-shots", type=int, help="从视频中按时间顺序均匀选取，最多保留指定镜数")
    edit.add_argument("--titles", type=Path, help="叠加字幕或文字工程")
    edit.add_argument("--technique", metavar="GROUP/KEY", help="按剪辑技巧库中的编号剪辑，如 decor/barcode")
    edit.add_argument("--aspect", choices=["16:9", "9:16", "1:1", "4:5", "4:3", "3:4"])
    edit.add_argument("--size", type=int, choices=[180, 360, 540, 720, 1080], default=720, help="短边像素")
    edit.add_argument("--webp", action="store_true", help="同时导出动态 WebP 预览")
    edit.add_argument("--gif", action="store_true", help="同时导出 GIF")

    search = commands.add_parser("techniques", help="按名称、key 或源码位置检索手法")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--json", action="store_true", help="输出所有匹配项")
    search.add_argument("--limit", type=int, default=15)
    view = commands.add_parser("preview", help="打开剪辑技巧库")
    view.add_argument("--query")
    view.add_argument("--technique", metavar="GROUP/KEY", help="直接打开单项详情")
    view.add_argument("--no-open", action="store_true", help="仅输出本地地址")
    for command in (edit, view):
        command.add_argument("--param", action="append", metavar="KEY=VALUE",
                              help="设置手法专属参数，可重复，如 --param dir=L")
        for key, spec in techniques.controls().items():
            color = spec.get("type") == "color"
            limits = "RRGGBB" if color else f"{spec['min']}–{spec['max']} {spec['unit']}"
            command.add_argument("--" + key, type=str if color else int if key == "seed" else float,
                                 help=techniques.locales()["zh"]["controls"][key] + " " + limits)
    for command in (search, view):
        command.add_argument("--lang", choices=["zh", "en", "ja"], help="手法语言")
        command.add_argument("--group", choices=[g["id"] for g in groups])
        command.add_argument("--tag", choices=list(tags))

    args = parser.parse_args()
    try:
        if getattr(args, "technique", None) and not any(
                args.technique == f"{g['id']}/{it['key']}" for g in groups for it in g["items"]):
            parser.error("未知手法，请使用剪辑技巧库中的 GROUP/KEY")
        if args.command in {"preview", "cut"}:
            args.options = techniques.read_options(args)
        if args.command == "cut":
            if not args.inputs and not args.technique:
                parser.error("请提供素材或指定 --technique 制作手法示例")
            cut.edit(args)
        elif args.command == "techniques":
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
