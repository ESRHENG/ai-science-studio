"""Shared production timeline. Times are integer milliseconds, never accumulated floats."""
import csv
import io
import re
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ms(value, context):
    try:
        n = Decimal(str(value)) * 1000
    except InvalidOperation:
        raise ValueError(context + " 时长无效") from None
    require(n.is_finite() and 0 < n <= 86400000 and n == int(n),
            context + " 时长须为正数，最多三位小数")
    return int(n)


def stamp(t):
    m, v = divmod(t, 60000)
    return f"{m // 60:02}:{m % 60:02}:{v // 1000:02},{v % 1000:03}"


def units(text):
    # Conservative estimate, not recorded dialogue or forced alignment.
    return len(re.sub(r"[\W_]", "", text))


def field(obj, key, context):
    v = obj.get(key)
    require(isinstance(v, str) and v.strip(), f"{context} 缺少 {key}")
    return v.strip()


def audit(show, ep, scenes, get_refs, grids, max_refs, strict=False):
    segments = ep.get("segments")
    require(isinstance(segments, list) and segments, "请先添加分段和镜头")
    require(show.chars and len(show.chars) == len(show.s["characters"]), "角色 ID 缺失或重复")
    for c in show.chars.values():
        for key in ("name", "look", "id", "voice", "ref"):
            field(c, key, "角色")
    field(ep, "title", "剧集")
    facts, warnings, rows, cues = {}, [], [], []
    for n, fact in enumerate(ep.get("facts", []), 1):
        fid = fact.get("id", f"F{n}")
        require(isinstance(fid, str) and fid.strip() and fid not in facts, f"证据编号重复或为空 {fid}")
        facts[fid] = fact
        field(fact, "claim", fid)
        field(fact, "source", fid)
        url = urlparse(fact.get("url", ""))
        if not (url.scheme in ("https", "http") and url.hostname and fact.get("checked") is True
                and str(fact.get("note") or "").strip()):
            warnings.append(f"{fid} 待核查，请补原文链接、适用范围和人工核对标记 checked")
    if not facts:
        warnings.append("缺少证据表，不可作为科普定稿")
    used = set()
    now = 0
    for k, seg in enumerate(segments, 1):
        loc = f"第{k}段"
        span = ms(seg.get("seconds", ep.get("seg_seconds", 30)), loc)
        shots = seg.get("shots")
        require(isinstance(shots, list) and shots, loc + " 缺少镜头")
        require(len(shots) in grids, loc + f" 请用 {sorted(grids)} 中的一种格数")
        require(not shots[0].get("link"), loc + " 首镜不可跨段连续转场")
        require(span <= 30000, loc + " 请拆为每段不超过 30 秒的镜头组")
        start = now
        for j, sh in enumerate(shots, 1):
            pos = f"{loc}镜{j}"
            dur = ms(sh.get("dur"), pos)
            require(dur >= 1000, pos + " 至少留 1 秒")
            for fieldname in ("place", "desc"):
                field(sh, fieldname, pos)
            cast = sh.get("cast", [])
            require(isinstance(cast, list) and len(cast) == len(set(cast))
                    and all(c in show.chars for c in cast), pos + " 角色重复或未知")
            lines = sh.get("lines", [])
            require(isinstance(lines, list), pos + " lines 应为数组")
            texts, weights, ids = [], [], []
            for line in lines:
                who = line["who"]
                require(who in show.chars, pos + f" 未知发言人 {who}")
                require(who in cast or line.get("vo") is True, pos + " 未出镜的发言人须设置 vo=true")
                txt = " ".join(field(line, "text", pos).split())
                keys = line.get("facts", [])
                require(isinstance(keys, list) and all(x in facts for x in keys), pos + " 引用了未知证据")
                if not keys and (line.get("claim") or re.search(r"\d|[零一二三四五六七八九十百千万两]+(?:倍|秒|度|成|岁|毫升|克|天|小时|人|次|分之)", txt)):
                    if not line.get("fiction"):
                        warnings.append(pos + " 数字或结论没有关联证据")
                ids.extend(keys)
                used.update(keys)
                texts.append(txt)
                weights.append(max(1, units(txt)))
            count = sum(weights)
            if count * 1000 > 6 * dur:
                warnings.append(f"{pos} 语速过快，{count} 字/{dur/1000:g} 秒，建议删字或延长")
            cursor = 0
            for txt, weight in zip(texts, weights):
                a = now + dur * cursor // count
                cursor += weight
                b = now + dur * cursor // count
                require(b > a, pos + " 字幕时间不足")
                cues.append(f"{len(cues)+1}\n{stamp(a)} --> {stamp(b)}\n{txt}\n")
            rows.append([k, j, stamp(now), stamp(now+dur), sh["place"],
                         "、".join(show.chars[c]["name"] for c in cast),
                         sh["desc"], " / ".join(texts), sh.get("sfx", ""),
                         sh.get("card", ""), " ".join(dict.fromkeys(ids))])
            now += dur
        require(now-start == span, f"{loc} 实际 {(now-start)/1000:g} 秒，目标 {span/1000:g} 秒")
        require(len(get_refs(show, seg, scenes)) <= max_refs, loc + " 参考图超出设定上限")
        if k > 1 and seg.get("entry") and segments[k-2].get("exit"):
            require(seg["entry"] == segments[k-2]["exit"] or seg.get("cut"),
                    loc + " 起始状态与前段末帧不一致，有意跳切请写 cut 原因")
    warnings += [f"{fid} 未绑定到台词" for fid in facts if fid not in used]
    if strict and warnings:
        raise ValueError("未通过严格检查\n" + "\n".join(warnings))
    return rows, "\n".join(cues), warnings


def sheet(rows):
    buf = io.StringIO(newline="")
    writer = csv.writer(buf)
    writer.writerow("段 镜 起点 终点 场景 出镜 画面 台词 音效 字卡 证据".split())
    for row in rows:
        writer.writerow([("'" + str(x)) if str(x).lstrip().startswith(("=", "+", "-", "@")) else x for x in row])
    return "\ufeff" + buf.getvalue()

