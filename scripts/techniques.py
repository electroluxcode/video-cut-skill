"""Read the original browser's embedded catalog without executing its JavaScript."""
import json

from .runtime_paths import BROWSER


def catalog():
    page = BROWSER.read_text(encoding="utf-8")
    decoder = json.JSONDecoder()
    groups = decoder.raw_decode(page.split("const DATA = ", 1)[1])[0]["groups"]
    tags = decoder.raw_decode(page.split("const TAG_ZH = ", 1)[1])[0]
    return groups, tags


def search(groups, tags, query="", group=None, tag=None):
    query = query.casefold().strip()
    for section in groups:
        if group and section["id"] != group:
            continue
        for item in section["items"]:
            if tag and tag not in item["tags"]:
                continue
            labels = [tags.get(t, t) for t in item["tags"]]
            fields = [item[k] or "" for k in ("key", "name", "zh", "desc", "src", "ae")]
            if query not in " ".join(fields + item["tags"] + labels).casefold():
                continue
            yield {"key": item["key"], "name": item["name"], "zh": item["zh"],
                   "group": section["id"], "category": section["zh"],
                   "desc": item["desc"], "tags": item["tags"],
                   "tag_names": labels}


def display(groups, tags, args):
    if not (args.query or args.group or args.tag or args.json):
        for g in groups:
            print(f"{g['id']:7} {g['zh']}  {len(g['items']):3}  {g['role']}")
        print(f"共 {sum(len(g['items']) for g in groups)} 项")
        return
    rows = list(search(groups, tags, args.query, args.group, args.tag))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    rows.sort(key=lambda r: r["key"].casefold() != args.query.casefold())
    for r in rows[:args.limit]:
        print(f"{r['group']}/{r['key']}  {r['zh'] or r['name']}  {'、'.join(r['tag_names'])}")
        print(f"  {r['desc']}")
    print(f"共 {len(rows)} 项，显示 {min(args.limit, len(rows))} 项")
