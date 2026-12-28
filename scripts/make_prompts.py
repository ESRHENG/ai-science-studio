"""AI Science Studio · Keane (@esrhengwu). See LICENSE for upstream credits."""
import argparse
from pathlib import Path
from timeline import audit, sheet, require
from preview import preview
import json
import os
import sys

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

MAX_REFS = int(os.environ.get("JIMENG_MAX_REFS", 9))

GRIDS = {1:(1,1), 2:(1,2), 3:(1,3), 5:(1,5), 4: (2, 2), 6: (2, 3), 8: (2, 4), 9: (3, 3), 10: (2, 5), 12: (3, 4)}
CN = "零一二三四五六七八九十"
def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("写好了", p)


def fmt(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


def cn(n):
    return CN[n] if n <= 10 else "十" + CN[n - 10]


def cells(idx):
    """[1,2,3,7,8] → 第一到第三、第七、第八格"""
    runs, cur = [], [idx[0]]
    for i in idx[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            runs.append(cur)
            cur = [i]
    runs.append(cur)
    parts = []
    for r in runs:
        if len(r) >= 3:
            parts.append(f"第{cn(r[0])}到第{cn(r[-1])}")
        else:
            parts.extend(f"第{cn(i)}" for i in r)
    return "、".join(parts) + "格"


def shot_nums(idx):
    return "、".join(str(i) for i in idx)


class Show:
    def __init__(self, series_dir):
        self.dir = series_dir
        self.s = load(os.path.join(series_dir, "series.json"))
        self.chars = {c["id"]: c for c in self.s["characters"]}
        self.scenes = {sc["name"]: sc for sc in self.s.get("scenes", [])}

    def episode(self, ep):
        e = load(os.path.join(self.dir, ep, "episode.json"))
        scenes = dict(self.scenes)
        for sc in e.get("scenes", []):
            scenes[sc["name"]] = sc
        return e, scenes


def speakers(shot):
    return [ln["who"] for ln in shot.get("lines", [])]


def refs_for(show, seg, scenes):
    """参考图顺序：可见的角色（按 series.json 顺序）→ 用到的有图场景（按出现顺序）→ 分镜（最后）。"""
    visible = set()
    for sh in seg["shots"]:
        visible.update(sh.get("cast", []))
    refs = [{"kind": "char", "item": c, "name": c["name"]} for cid, c in show.chars.items() if cid in visible]
    seen = []
    for sh in seg["shots"]:
        sc = scenes.get(sh.get("place", ""))
        if sc and sc.get("ref") and sc["name"] not in seen:
            seen.append(sc["name"])
            refs.append({"kind": "scene", "item": sc, "name": sc["name"]})
    refs.append({"kind": "board", "item": None, "name": "分镜"})
    for i, r in enumerate(refs, 1):
        r["n"] = i
    return refs


# ---------- 设定图 ----------

def sheet_char(show, c):
    exp = c.get("expressions") or ["得意", "惊讶", "委屈", "崩溃"]
    pos = c.get("poses") or ["双手叉腰", "边走边说话"]
    return (f"角色设定图，同一个角色：左边是全身三视图（正面、侧面、背面），中间上方是一张正脸大特写，"
            f"中间下方是 {len(exp)} 个说话时的表情（{'、'.join(exp)}），右边是 {len(pos)} 个动作（{'；'.join(pos)}）。"
            f"排版干净，纯浅灰背景，左上角写名字「{c['name']}」。\n"
            f"外形：{c['look']}。\n"
            f"{show.s.get('sheet_style', '均匀棚拍光')}，所有格子里是同一个角色，脸和衣服完全一致，不像任何明星。")


def sheet_scene(show, sc):
    views = sc.get("views") or ["朝一边拍", "朝另一边拍"]
    sides = ["左边", "右边", "第三格", "第四格"]
    v = "，".join(f"{sides[i] if i < 4 else str(i+1)}{x}" for i, x in enumerate(views))
    return (f"场景设定图，没有任何人物，同一个地方的 {len(views)} 个画面，{'左右两格' if len(views) == 2 else '并排'}：{v}。\n"
            f"{sc['name']}：{sc['look'].rstrip('。')}。\n"
            f"{show.s.get('scene_style', '写实电影质感，35mm 广角，自然光')}，8K 高清，几格是同一个地方，东西的位置能对上。")


def cmd_sheets(show):
    out = ["# 设定图提示词", "", "角色设定图建议用横版，场景图按成片画幅，文件名见下方。", ""]
    for c in show.chars.values():
        out += [f"## {c['name']}", f"存成 `{c['ref']}`。", "```", sheet_char(show, c), "```", ""]
    for sc in show.scenes.values():
        if sc.get("ref"):
            out += [f"## {sc['name']}", f"存成 `{sc['ref']}`。", "```", sheet_scene(show, sc), "```", ""]
    write(os.path.join(show.dir, "设定图提示词.md"), "\n".join(out))


# ---------- 分镜 ----------

def cast_tag(show, sh, names):
    if sh.get("cast_note"):
        return f"（这一格：{sh['cast_note']}）"
    here = [show.chars[c]["name"] for c in sh.get("cast", [])]
    if not here:
        return "（空镜，无人出镜）"
    absent = [n for n in names if n not in here]
    s = "、".join(f"{n} 1 个" for n in here)
    if len(here) == 1:
        s = "只有" + s
    if absent:
        s += "，没有" + "、".join(absent)
    return f"（这一格：{s}）"


def board_rules(show, refs, rows, cols, n):
    names = [r["name"] for r in refs if r["kind"] == "char"]
    order = "，".join(f"第{cn(r + 1)}行从左到右是{cells(list(range(r * cols + 1, min(n, (r + 1) * cols) + 1)))[:-1]}格"
                     for r in range(rows))
    dup = ("参考图里的设定图把同一个角色画了好几个角度和表情，只是让你看清长相：每一格里"
           + "、".join(f"{x}最多出现一次" for x in names)
           + "，不能出现" + "或".join(f"两个{x}" for x in names) + "，这一格没写到的角色不要画。") if names else ""
    who = "，".join(
        f"图 {r['n']} 是{r['name']}" + (f"（{r['item']['short']}）" if r["kind"] == "char" and r["item"].get("short") else "")
        for r in refs if r["kind"] != "board")
    return (f"要求：各格保持同一美术风格、人物造型和场景光源，"
            f"画面干净不杂乱，无多余画面；格子里不要任何文字、数字、序号，{order}。"
            f"{dup}角色外形参考：{who}。")


def places_line(shots):
    groups = {}
    for i, sh in enumerate(shots, 1):
        groups.setdefault(sh.get("place", "同一个地方"), []).append(i)
    return "；".join(f"{cells(ix)}在{p}" for p, ix in groups.items()) + "。"


def board_prompt(show, e, k, seg, refs):
    shots = seg["shots"]
    n = len(shots)
    rows, cols = GRIDS[n]
    names = [r["name"] for r in refs if r["kind"] == "char"]
    lines = [f"生成 {rows} 行 {cols} 列的分镜图。每格独立构图，单格画幅 {show.s.get('ratio', '16:9')}。{show.s.get('style', '写实电影').rstrip('。')}。"
             + board_rules(show, refs, rows, cols, n) + places_line(shots), ""]
    for i, sh in enumerate(shots, 1):
        lines.append(f"第{cn(i)}格：{(sh.get('panel') or sh['desc']).rstrip('。')}。{cast_tag(show, sh, names)}")
    return "\n".join(lines)


# ---------- 视频 ----------

def say(show, sh):
    out = []
    for ln in sh.get("lines", []):
        name = show.chars[ln["who"]]["name"]
        out.append(f"{name}的画外音：“{ln['text']}”" if ln.get("vo") else f"{name}说：“{ln['text']}”")
    return "，".join(out)


def video_prompt(show, e, seg, refs, shots, start=0.0, note=""):
    board = [r for r in refs if r["kind"] == "board"][0]
    lines = [f"根据故事板 @图{board['n']} 生成分镜视频，仅参考其镜头设计、动作节奏、景别和运镜，镜头顺序按故事板从左到右、从上到下，"
             f"禁止直接拼接故事板图片；故事板只是参考，每个镜头都要重新生成连续的动作，画面里不能出现宫格、分割线和序号。{note}", ""]
    for r in refs:
        if r["kind"] == "char":
            c = r["item"]
            lines.append(f"@图{r['n']} 是{c['name']}，外形必须和参考图完全一致：{c['look']}。声音：{c['voice']}。")
        elif r["kind"] == "scene":
            idx = [i for i, sh in enumerate(shots, 1) if sh.get("place") == r["name"]]
            where = f"镜头 {shot_nums(idx)} 在这里，" if idx else ""
            lines.append(f"@图{r['n']} 是{r['name']}，{where}布局和参考图一致。")
    visible = {c for sh in shots for c in sh.get("cast", [])}
    chars = [c for cid, c in show.chars.items() if cid in visible]
    audio = {c for sh in shots for c in speakers(sh)} - visible
    for cid, c in show.chars.items():
        if cid in audio:
            lines.append(f"{c['name']}仅有画外音，不出镜。声音：{c['voice']}。")
    lines += ["", f"风格：{show.s.get('style', '').rstrip('。')}。{show.s.get('lang_note', '角色说普通话，口型和台词对上。')}只要台词和音效，不要背景音乐。", ""]
    cont = []
    if seg.get("entry"):
        cont.append("起始状态 " + seg["entry"])
    if seg.get("exit"):
        cont.append("末帧停在 " + seg["exit"])
    if chars:
        cont.append("全片只有" + "、".join(f"一个{c['name']}" for c in chars) + "，长相和衣服始终和参考图一致")
    cont += [x.rstrip("。") for x in seg.get("continuity", [])]
    for i, sh in enumerate(shots, 1):
        if sh.get("link") and i > 1:
            cont.append(f"镜头 {i - 1} 到镜头 {i} 是一个连续镜头，{sh['link']}，中间不切黑")
    if cont:
        lines += ["连贯要求：" + "；".join(cont) + "。", ""]
    t = start
    for i, sh in enumerate(shots, 1):
        words = say(show, sh)
        body = sh["desc"].rstrip("。") + cast_tag(show, sh, [c["name"] for c in chars]) + ("，" + words if words else "")
        lines.append(f"镜头 {i}｜{fmt(t)}-{fmt(t + sh['dur'])}s：{body}")
        lines.append(f"音效：{sh.get('sfx', '')}")
        lines.append("")
        t += sh["dur"]
    lines.append("画面里不要出现字幕、文字和商标" + (f"；{seg['text_note']}" if seg.get("text_note") else "") + "。")
    return "\n".join(lines)


def select_line(refs, board_name):
    return "、".join(r["name"] if r["kind"] != "board" else board_name for r in refs)


def seg_arg(args):
    if "--seg" not in args:
        sys.exit("要加 --seg 第几段")
    return int(args[args.index("--seg") + 1])


def cmd_panel(show, ep, args):
    e, scenes = show.episode(ep)
    k = seg_arg(args)
    require(1 <= k <= len(e["segments"]), "段号越界")
    seg = e["segments"][k - 1]
    i = int(args[1])
    rows, cols = GRIDS[len(seg["shots"])]
    require(1 <= i <= len(seg["shots"]), "格号越界")
    sh = seg["shots"][i - 1]
    refs = [r for r in refs_for(show, seg, scenes) if r["kind"] != "board"]
    names = [r["name"] for r in refs if r["kind"] == "char"]
    who = "，".join(f"图 {r['n']} 是{r['name']}" for r in refs)
    body = (f"生成一张 {show.s.get('ratio', '16:9')} {show.s.get('style','电影剧照').rstrip('。')}，"
            f"画面里不要任何文字和数字。参考图只是让你看清长相，画面里每个角色最多出现一次。角色外形参考：{who}。\n"
            f"地点：{sh.get('place', '')}。\n画面：{(sh.get('panel') or sh['desc']).rstrip('。')}。{cast_tag(show, sh, names)}")
    print(f"【分镜重绘｜图片生成｜框选：{'、'.join(r['name'] for r in refs)}｜出 4 张挑 1 张】\n"
          f"出好后：python scripts/grid.py split {ep}/分镜_第{k}段.png 单格 --rows {rows} --cols {cols}，换掉第 {i} 格，"
          f"再 python scripts/grid.py grid {ep}/修订_第{k}段.png 单格/*.png --cols {cols}\n\n{body}")


def cmd_patch(show, ep, args):
    e, scenes = show.episode(ep)
    k = seg_arg(args)
    require(1 <= k <= len(e["segments"]), "段号越界")
    seg = e["segments"][k - 1]
    a, b = (int(x) for x in args[1].split("-"))
    require(1 <= a <= b <= len(seg["shots"]), "补拍范围越界或顺序颠倒")
    # Keep a continuous move intact even if only the middle was requested.
    chain = seg["shots"]
    while a > 1 and chain[a-1].get("link"):
        a -= 1
    while b < len(chain) and chain[b].get("link"):
        b += 1
    seg = dict(seg)
    if a > 1:
        seg["entry"] = "承接上一镜 " + chain[a-2]["desc"]
    if b < len(chain):
        seg["exit"] = "准备接下一镜 " + chain[b]["desc"]
    shots = chain[a-1:b]
    refs = refs_for(show, seg, scenes)
    dur = sum(sh["dur"] for sh in shots)
    note = f"只拍故事板里第{cn(a)}到第{cn(b)}格对应的这 {len(shots)} 个镜头。"
    print(f"【视频生成｜多图参考｜框选：{select_line(refs, f'第{k}段分镜')}｜{fmt(dur)} 秒｜先做低清测试】\n"
          f"出好后：python scripts/compile.py replace {ep}/clips/第{k}段.mp4 "
          f"{fmt(sum(sh['dur'] for sh in seg['shots'][:a - 1]))} {fmt(sum(sh['dur'] for sh in seg['shots'][:b]))} 补拍.mp4 新的第{k}段.mp4\n\n"
          + video_prompt(show, e, seg, refs, shots, note=note))



def render(show, ep, e, scenes, data, mode):
    rows, captions, warnings = data
    dest = Path(show.dir) / ep
    ratio = show.s.get("ratio", "16:9")
    title = e["title"]
    author = "AI Science Studio · Keane [@esrhengwu](https://x.com/esrhengwu)"
    header = [f"# {title}", "", f"{ratio} · {len(rows)} 镜 · {rows[-1][3]} · {author}", ""]
    if warnings:
        header += ["**草稿 · 待修改**", ""] + ["- " + w for w in warnings] + [""]
    script = header.copy()
    for key, label in [("topic","选题"), ("challenge","挑战"), ("bet","赌约")]:
        if e.get(key):
            script.append(f"- **{label}**　{e[key]}")
    script.extend("- " + hook for hook in e.get("hooks", []))
    prompts = header.copy()
    for sc in e.get("scenes", []):
        if sc.get("ref"):
            prompts += [f"## 场景设定 · {sc['ref']}", "", sheet_scene(show, sc), ""]
    step = 0
    for k, seg in enumerate(e["segments"], 1):
        shots = seg["shots"]
        refs = refs_for(show, seg, scenes)
        seconds = seg.get("seconds", e.get("seg_seconds", 30))
        heading = f"## 第 {k} 段 · {seg.get('title', '')} · {seconds} 秒"
        script += ["", heading, ""]
        for sh in shots:
            r = rows[step]
            step += 1
            script += [f"**{r[1]}**　`{r[2]} – {r[3]}`　{r[4]} · {r[6]}  ",
                       "  \n".join(t for t in (say(show, sh), "音效 " + r[8] if r[8] else "",
                             "后期字卡 " + r[9] if r[9] else "", "依据 " + r[10] if r[10] else "") if t), ""]
        files = [r["item"]["ref"] for r in refs[:-1]]
        board_file = f"{ep}/分镜_第{k}段.png"
        prompts += [heading, "", "### 分镜图", "", "参考顺序　" + (" → ".join(files) or "无需参考图"),
                    "", "```text", board_prompt(show, e, k, seg, refs), "```", "",
                    "### 视频", "", "参考顺序　" + " → ".join(files + [board_file]), "",
                    "```text", f"画幅 {ratio}，总时长 {seconds} 秒。",
                    video_prompt(show, e, seg, refs, shots), "```", ""]
    if e.get("next_bet"):
        script.extend(["## 下集", "", e["next_bet"], ""])
    script += ["## 证据与边界", "", "核对标记由作者填写，脚本只检查字段与关联。", ""]
    for n, fact in enumerate(e.get("facts", []), 1):
        script.extend([f"- **{fact.get('id',f'F{n}')}**　{fact['claim']}  ",
                       f"  {fact['source']}　{fact.get('url','')}  ", "  " + fact.get("note",""), ""])
    if mode in ("script", "all"):
        write(dest / "剧本.md", "\n".join(script))
    if mode in ("prompts", "all"):
        write(dest / "提示词.md", "\n".join(prompts))
    if mode == "all":
        cmd_sheets(show)
        write(dest / "字幕.srt", captions)
        write(dest / "剪辑表.csv", sheet(rows))
        write(dest / "试映.html", preview(show, e, rows, warnings))


def main():
    parser = argparse.ArgumentParser(description="AI Science Studio · Keane @esrhengwu")
    parser.add_argument("series")
    parser.add_argument("episode", help="例如 ep01 或 sheets")
    parser.add_argument("mode", nargs="?", default="prompts",
                        choices=("all", "check", "script", "prompts", "panel", "patch"))
    parser.add_argument("target", nargs="?", help="格号或连续镜头范围")
    parser.add_argument("--seg", type=int)
    parser.add_argument("--strict", action="store_true", help="拒绝证据不全和台词过快的草稿")
    args = parser.parse_args()
    show = Show(args.series)
    ep = args.episode
    if ep == "sheets":
        cmd_sheets(show)
        return
    require(Path(ep).name == ep and ep not in (".","..",""), "请给单集目录名")
    e, scenes = show.episode(ep)
    data = audit(show, e, scenes, refs_for, GRIDS, MAX_REFS, args.strict)
    for issue in data[2]:
        print("待修改", issue, file=sys.stderr)
    if args.mode == "check":
        print(f"{len(data[0])} 个镜头，{len(data[2])} 条提醒")
    elif args.mode in ("panel", "patch"):
        require(args.target is not None and args.seg, "请提供格号或镜头范围以及 --seg 段号")
        action = cmd_panel if args.mode == "panel" else cmd_patch
        action(show, ep, [args.mode, args.target, "--seg", str(args.seg)])
    else:
        render(show, ep, e, scenes, data, args.mode)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, AttributeError, KeyError, OSError) as exc:
        sys.exit(f"请检查输入文件或参数 · {exc}")

