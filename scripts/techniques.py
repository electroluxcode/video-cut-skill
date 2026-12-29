"""Read the browser's offline catalog and translations without executing JavaScript."""
from functools import cache
import json
import re

from .runtime_paths import BROWSER


def _data(path, variable):
    source = path.read_text(encoding="utf-8").split(f"const {variable} = ", 1)[1]
    return json.JSONDecoder().raw_decode(source)[0]


@cache
def locales():
    return _data(BROWSER.with_name("locales.js"), "LOCALES")


@cache
def extensions():
    return _data(BROWSER.with_name("extensions.js"), "EXTENSIONS")


@cache
def names():
    labels = _data(BROWSER.with_name("names.js"), "LABELS")
    for technique, meta in extensions().items():
        group, key = technique.split("/")
        labels[group][key] = meta["names"][:2]
    return labels


@cache
def notes():
    data = _data(BROWSER.with_name("notes.js"), "NOTES")
    for technique, meta in extensions().items():
        group, key = technique.split("/")
        data[group][key] = meta["notes"]
    return data


@cache
def sources():
    return _data(BROWSER.with_name("sources.js"), "SOURCE_REFS")


def description(gid, item, lang):
    key = item["key"]
    idx = ("zh", "en", "ja").index(lang)
    note = notes().get(gid, {}).get(key)
    if note:
        text = note[idx]
    else:
        title = (*names()[gid][key], item["name"])[idx]
        text = locales()[lang]["methods"][gid].format(name=title)
    return text + ("." if lang == "en" else "。")


@cache
def controls():
    return _data(BROWSER.with_name("controls.js"), "CONTROLS")


@cache
def parameters():
    return _data(BROWSER.with_name("parameters.js"), "PARAMETERS")


def choice_token(value, index):
    # Keep copied instructions a single shell-safe token, including punctuation labels.
    text = str(value)
    return text if re.fullmatch(r"[a-zA-Z0-9_.-]+", text) else f"opt{index}"


def parse_param(spec, value):
    if spec == "bool":
        if value in ("true", "false"):
            return value == "true"
    elif isinstance(spec, list):
        if any(choice_token(v, i) == value for i, v in enumerate(spec)):
            return value
    elif re.fullmatch(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", value):
        number = float(value)
        if spec["min"] <= number <= spec["max"]:
            if spec["step"] != 1:
                return number
            if number.is_integer():
                return int(number)
    raise ValueError(f"参数值无效 {value!r}，允许的范围或选项为 {spec}")


def read_options(args):
    options = {}
    group = (args.technique or "").split("/")[0]
    kind = group if group in {"cam", "trans", "fx"} else "text"
    targets = {group, kind, args.technique}
    for key, spec in controls().items():
        value = getattr(args, key.replace("-", "_"), None)
        if value is None:
            continue
        if key == "seed" and not group and args.command == "cut":
            continue  # The original project seed also works without a technique.
        capability = spec.get("capability")
        if (not group or targets.isdisjoint(spec["for"]) or args.technique in spec.get("except", ())
                or (capability and args.technique not in parameters()[capability])):
            raise ValueError(f"--{key} 不适用于当前手法")
        if spec.get("type") == "color":
            if not re.fullmatch("[a-fA-F0-9]{6}", value):
                raise ValueError(f"--{key} 需要六位十六进制色值")
            value = value.lower()
        elif not spec["min"] <= value <= spec["max"]:
            raise ValueError(f"--{key} 应在 {spec['min']} 到 {spec['max']} 之间")
        options[key] = value
    if args.param:
        fields = parameters()["table"].get(args.technique, {})
        for pair in args.param:
            name, sep, raw = pair.partition("=")
            if not sep or name not in fields or "param-" + name in options:
                raise ValueError(f"--param {pair} 不适用于当前手法或重复指定")
            options["param-" + name] = parse_param(fields[name], raw)
    return options


def catalog():
    groups = _data(BROWSER.with_name("catalog.js"), "DATA")["groups"]
    by_id = {g["id"]: g["items"] for g in groups}
    for technique, meta in extensions().items():
        group, key = technique.split("/")
        zh, _, ja = meta["names"]
        by_id[group].append(dict(key=key, name=ja, zh=zh, tags=meta["tags"],
                                 badges=[], src=None, ae=None, desc=""))
    return groups, locales()["zh"]["tags"]


def search(groups, tags, query="", group=None, tag=None, lang="zh"):
    query = query.casefold().strip()
    ui = locales()[lang]
    for section in groups:
        gid = section["id"]
        if group and gid != group:
            continue
        for item in section["items"]:
            if tag and tag not in item["tags"]:
                continue
            key = item["key"]
            zh, en = names()[gid][key]
            ref = sources()[gid][key]
            if query:
                fields = [ref, key, zh, en, item["name"], item["zh"], item["src"], item["ae"],
                          item["desc"], *item["tags"]]
                for code, loc in locales().items():
                    fields.append(description(gid, item, code))
                    fields.extend(loc["tags"][t] for t in item["tags"])
                if not any(query in f.casefold() for f in fields if f):
                    continue
            title = {"zh": zh, "ja": item["name"], "en": en}[lang]
            desc = description(gid, item, lang)
            labels = tags if lang == "zh" else ui["tags"]
            yield {"key": key, "name": item["name"], "zh": zh, "en": en, "title": title,
                   "source": ref, "group": gid, "category": ui["groups"][gid], "desc": desc, "tags": item["tags"],
                   "tag_names": [labels[t] for t in item["tags"]]}


def display(groups, tags, args):
    lang = args.lang or "zh"
    ui = locales()[lang]
    if not (args.query or args.group or args.tag or args.json):
        for g in groups:
            gid = g["id"]
            print(f"{gid:7} {ui['groups'][gid]}  {len(g['items']):3}  {ui['roles'][gid]}")
        print(ui["total"].format(n=sum(len(g["items"]) for g in groups)))
        return
    rows = list(search(groups, tags, args.query, args.group, args.tag, lang))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    rows.sort(key=lambda r: r["key"].casefold() != args.query.casefold())
    sep = ", " if lang == "en" else "、"
    for r in rows[:args.limit]:
        print(f"{r['group']}/{r['key']}  {r['title']}  {sep.join(r['tag_names'])}")
        print(f"  {r['desc']}")
    total = ui.get("totalOne", ui["total"]) if len(rows) == 1 else ui["total"]
    print(total.format(n=len(rows)), ui["shown"].format(n=min(args.limit, len(rows))))
