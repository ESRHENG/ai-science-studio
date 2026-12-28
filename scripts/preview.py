"""A self-contained timed table read. No network or media dependencies."""
import json


def preview(show, episode, rows, warnings):
    frames = []
    shots = [shot for s in episode["segments"] for shot in s["shots"]]
    for row, shot in zip(rows, shots):
        speech = []
        for line in shot.get("lines", []):
            name = show.chars[line["who"]]["name"]
            speech.append(name + (" · 画外" if line.get("vo") else "") + "　" + line["text"])
        frames.append(dict(seg=row[0], n=row[1], sec=shot["dur"], place=row[4],
                           cast=row[5], desc=row[6], lines=speech, sfx=row[8], card=row[9],
                           sources=row[10]))
    data = dict(title=episode["title"], frames=frames, warnings=warnings,
                ratio=show.s.get("ratio", "16:9"))
    return PAGE.replace("/*DATA*/", json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"))


PAGE = """<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>AI Science Studio · 试映</title>
<style>
*{box-sizing:border-box}body{background:#111618;color:#f4efdf;font:16px/1.55 system-ui,sans-serif;
margin:auto;max-width:1060px;padding:3vw 5vw}header,footer,.controls,.bar{display:flex;align-items:center;justify-content:space-between;gap:12px}
header,footer{font:600 12px monospace;letter-spacing:1px;color:#aab4b4}b,#tag{color:#ffbd78}
header{border-bottom:1px solid #344044;padding:16px 0}h1{font-size:clamp(22px,3vw,36px)}
main{padding:clamp(18px,4vw,42px);background:#1d272b;border-radius:18px;min-height:290px}
#tag,time{font:600 15px monospace}#shot{font-size:clamp(19px,2.5vw,28px);margin:24px 0}
#line{font-size:clamp(17px,2vw,22px);white-space:pre-line;color:#ffce93}#info{color:#acbfc1;font-size:14px}
button{background:#2b383c;color:#fff;border:1px solid #415256;border-radius:9px;cursor:pointer;padding:10px 16px}
button:focus-visible{outline:2px solid #fff}button:hover{background:#46605e}
#play,#rail .on{background:#ffbe75;color:#161b1f}#rail{display:flex;gap:4px;margin-top:24px;overflow:auto}
#rail button{flex-shrink:0;flex-basis:0;min-width:30px;padding:8px 0;font:13px monospace}
#rail button:nth-child(even){border-color:#6a8186}input{width:100%;accent-color:#ffbe75;margin:16px 0}
.controls{justify-content:flex-start;flex-wrap:wrap}.controls time{margin-left:auto}footer{margin:30px 0}
details{margin-top:18px;color:#ffce93}pre{white-space:pre-wrap}summary{cursor:pointer}
@media(max-width:510px){.controls{gap:5px}button{padding:9px}time,.controls time{font-size:13px}main{min-height:300px}}
</style>
<header><b>AI SCIENCE STUDIO</b><span id="format"></span></header>
<h1 id="title"></h1>
<main><div class="bar"><span id="tag"></span><time id="span"></time></div>
<p id="shot"></p><p id="line"></p><div id="info"></div></main>
<div id="rail" aria-label="选择分镜"></div>
<input type="range" id="pos" min="0" value="0" step="0.01" aria-label="时间轴">
<div class="controls"><button id="prev">上镜</button><button id="play">播放</button><button id="next">下镜</button><time id="tc"></time></div>
<details id="warn"><summary>待修改</summary><pre id="issues"></pre></details>
<footer><span>文字试映 · 无声</span><span>Keane / @esrhengwu</span></footer>
<script>
const data=/*DATA*/, el=id=>document.getElementById(id), set=(id,t)=>el(id).textContent=t;
const frames=data.frames, slider=el('pos'), rail=el('rail');
let total=0,index=-1,playing=false,base=0,request;
set('title',data.title);set('format',data.ratio+' / '+frames.length+' 镜');
el('warn').hidden=!data.warnings.length;set('issues',data.warnings.join('\\n'));
frames.forEach((f,i)=>{
 f.start=total;total=Math.round((total+Number(f.sec))*1000)/1000;
 const b=document.createElement('button');b.style.flexGrow=f.sec;b.textContent=i+1;
 b.title=f.place+' · '+f.sec+'s';b.onclick=()=>seek(f.start);rail.append(b);
});
slider.max=total;
const fmt=x=>Math.floor(x/60)+':'+String(Math.floor(x%60)).padStart(2,'0');
function draw(t){
 slider.value=t;set('tc',fmt(t)+' / '+fmt(total));
 let j=0;while(j+1<frames.length&&frames[j+1].start<=t)j++;
 if(j===index)return;index=j;
 const f=frames[j];set('tag','第 '+f.seg+' 段  /  镜 '+f.n);set('span',f.sec+'s');
 set('shot',f.desc);set('line',f.lines.join('\\n')||'（无对白）');
 set('info',[f.place,f.cast||'空镜',f.sfx&&'音效 '+f.sfx,f.card&&'字卡 '+f.card,f.sources&&'依据 '+f.sources].filter(Boolean).join('  ·  '));
 [...rail.children].forEach((b,i)=>b.classList.toggle('on',j===i));
 const b=rail.children[j];rail.scrollLeft=b.offsetLeft-rail.offsetLeft-rail.clientWidth/2;
}
function pause(){playing=false;cancelAnimationFrame(request);set('play','播放')}
function seek(t){pause();draw(t)}
function tick(){const t=Math.min(total,(performance.now()-base)/1000);draw(t);
 if(t>=total)pause();else request=requestAnimationFrame(tick)}
el('play').onclick=()=>{if(playing)return pause();playing=true;set('play','暂停');
 base=performance.now()-(+slider.value>=total?0:+slider.value)*1000;tick()};
slider.oninput=()=>seek(+slider.value);
el('prev').onclick=()=>seek(frames[Math.max(index-1,0)].start);
el('next').onclick=()=>seek(frames[Math.min(index+1,frames.length-1)].start);
draw(0);
</script></html>"""

