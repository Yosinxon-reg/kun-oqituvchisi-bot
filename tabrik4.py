"""Kun öqituvçisi — tabrik videosi v4 (9:16). Dars lavhasisiz: monitoring izohi bilan, falsafiy ramzlar
(şam -> nur -> Registon bargi), brend belgilari, musiqa zarbalariga mos harakat. Video hеç qayerda saqlanmaydi."""
import base64, io, json, math, os, shutil, subprocess, tempfile, time, types
import dkit
import fan_icons as F
from dkit import CSS, BLUE, NAVY, LEAF

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dek")
FPS, VW, VH = 30, 1080, 1920
MUSIC = os.path.join(HERE, "tabrik_music.mp3")
# musiqa zarbalari (117 bpm): birinçi zarba 0.63 s, keyin har 0.505 s; kuçli urğular 0.35, 1.53, 2.67, 6.18
B0, BT = 0.63, 0.5025
GOLD = "#F6B306"
ICONS = ["ic_birds", "ic_plane", "ic_sun", "ic_flower", "ic_lupa", "ic_cap", "ic_music"]


def beat(t):
    """t ga eng yaqin zarba."""
    k = round((t - B0) / BT)
    return B0 + max(0, k) * BT


def split_sent(t):
    import re
    s = [x.strip() for x in re.split(r"(?<=[.!?])\s+", t.strip()) if x.strip()]
    out = []
    for x in s:                                   # juda qisqa gaplarni oldingisiga qöşamiz
        if out and len(x.split()) < 4:
            out[-1] += " " + x
        else:
            out.append(x)
    return out


def timeline(izoh):
    T = {"A": 0.0, "B": 6.18, "C": 12.19}
    T["D"] = beat(17.7)
    sents = split_sent(izoh) if izoh else []
    cur, st = T["D"] + 1.0, []
    for s in sents:
        d = min(7.2, max(3.4, 1.5 + 0.36 * len(s.split())))
        st.append([round(cur, 3), round(beat(cur + d), 3)])
        cur = beat(cur + d)
    T["imzo"] = cur
    T["E"] = beat(cur + (1.8 if sents else 0.2))
    T["F"] = beat(T["E"] + 6.0)
    T["END"] = T["F"] + 5.6
    return T, sents, st


def _img(name, w, op=1, extra=""):
    p = os.path.join(HERE, "parts", f"{name}.png")
    if not os.path.exists(p):
        return ""
    d = "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()
    return f'<img src="{d}" style="width:{w}px;display:block;opacity:{op};{extra}">'


def leaf(px, color, op=1, extra=""):
    return f'<svg viewBox="0 0 241.24 172.14" style="width:{px}px;display:block;opacity:{op};{extra}"><path fill="{color}" d="{LEAF}"/></svg>'


def page(t, fk, cert, T, sents, st, turk=False):
    sch = "TURKISTAN" if turk else "REGISTAN"
    words = t.ism.upper().split()
    # brend line-ikonkalari: komment sahnasida çetlarda sekin suzadi
    deco = []
    pos = [(60, 250, 150, -8), (860, 300, 140, 10), (70, 1450, 130, 6), (870, 1500, 150, -6), (900, 880, 110, 0), (40, 860, 110, 0), (470, 1640, 120, 4)]
    for i, (x, y, w, r) in enumerate(pos):
        deco.append(f'<div class="dc" data-i="{i}" style="left:{x}px;top:{y}px;transform:rotate({r}deg)">{_img(ICONS[i % len(ICONS)] + "_b", w, .24)}</div>')
    ros = "".join(dkit.rosette(540, 960, 150, 54, 92, k=3.2, color="#9FB4EA", sw=.8, op=1, rot=r) for r in (0, 6, 12))
    sent_html = "".join(f'<div class="sn4" data-a="{a}" data-b="{b}">{s}</div>' for s, (a, b) in zip(sents, st))
    dots = "".join(f'<i data-a="{a}"></i>' for a, b in st)
    wsp = "".join(f'<div class="w" data-i="{i}">{w}</div>' for i, w in enumerate(words))
    dkit.RING_TXT = f"KUN ÖQITUVÇISI · {t.oy.upper()} {t.yil} · {sch} SCHOOL · "
    lockw = (f'<img src="parts/turkiston_mark.svg" style="width:64px;filter:brightness(0) invert(1)">' if turk else leaf(78, "#fff"))
    lockb = (f'<img src="parts/turkiston_mark.svg" style="width:52px">' if turk else leaf(62, BLUE))
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{CSS}
html,body{{margin:0;width:{VW}px;height:{VH}px;overflow:hidden;background:#fff}}
#st{{position:absolute;inset:0;overflow:hidden}}
.L{{position:absolute;left:0;top:0;width:{VW}px;height:{VH}px}}
.c{{position:absolute;left:50%;transform:translateX(-50%)}}
.w{{font:800 112px/1.02 M;color:{NAVY};white-space:nowrap;opacity:0;text-align:center}}
.cap4{{font:700 25px/1 M;letter-spacing:.4em;text-transform:uppercase;padding-left:.4em}}
.sn4{{position:absolute;left:110px;right:110px;top:0;font:500 50px/1.42 M;color:{NAVY};text-align:center;opacity:0}}
.dc{{position:absolute}}
#dots i{{display:inline-block;width:14px;height:14px;border-radius:50%;background:#D5DCEE;margin:0 7px}}
.sweep{{position:absolute;inset:0;overflow:hidden;pointer-events:none}}
.sweep i{{position:absolute;top:-30%;bottom:-30%;width:30%;background:linear-gradient(100deg,transparent,rgba(255,250,225,.7),transparent);transform:skewX(-18deg)}}
</style></head><body><div id="st">
 <div class="L" id="sky" style="background:radial-gradient(90% 60% at 50% 40%,#2F4A97 0%,#1B2340 70%)"></div>
 <div class="L" id="day" style="background:radial-gradient(120% 70% at 50% 40%,#fff 0%,#F2F5FC 70%,#E8EDF8 100%);opacity:0"></div>
 <svg class="L" id="ros" viewBox="0 0 {VW} {VH}" style="opacity:0">{ros}</svg>

 <!-- A: şam -->
 <svg class="L" id="cand" viewBox="0 0 {VW} {VH}" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
   <defs><radialGradient id="gl"><stop offset="0" stop-color="#FFE7A0" stop-opacity=".95"/><stop offset=".35" stop-color="{GOLD}" stop-opacity=".45"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient></defs>
   <circle id="glow" cx="540" cy="650" r="300" fill="url(#gl)" stroke="none" opacity="0"/>
   <path class="dw" d="M120 1100 C260 1100 330 1060 420 1060 L420 1060 L420 760 C420 748 430 740 442 740 L638 740 C650 740 660 748 660 760 L660 1060 C760 1060 840 1100 960 1100"/>
   <path class="dw" d="M440 800 C500 815 580 815 640 800"/>
   <path class="dw" d="M540 740 L540 700"/>
   <path id="flame" d="M540 700 C500 660 492 610 540 540 C588 610 580 660 540 700 Z" fill="{GOLD}" stroke="#FFE7A0" stroke-width="3" opacity="0"/>
 </svg>
 <div class="c" id="qa" style="top:1200px;width:900px;text-align:center;font:300 52px/1.4 M;color:#fff;opacity:0">Bir şam boşqa şamni yoqsa,<br><b style="font-weight:700">uning nuri kamaymaydi.</b></div>

 <!-- B: nur tarqaladi -> barg -->
 <svg class="L" id="sparks" viewBox="0 0 {VW} {VH}"></svg>
 <svg id="lfsrc" viewBox="0 0 241.24 172.14" style="position:absolute;left:-9999px;width:241px"><path id="lfp" d="{LEAF}"/></svg>
 <div class="c" id="lf" style="top:620px;opacity:0">{leaf(520, BLUE)}</div>
 <div class="c" id="qb" style="top:1260px;width:900px;text-align:center;font:300 50px/1.4 M;color:#fff;opacity:0">Ustoz yoqqan nur —<br><b style="font-weight:700">öquvçilarida davom etadi.</b></div>

 <!-- C: unvon va ism -->
 <div class="L" id="sC" style="opacity:0">
   <div class="c" id="lk" style="top:130px;display:flex;align-items:center;gap:18px">{lockb}<div style="font:800 22px/1.05 M;color:{NAVY}">{sch}<br>SCHOOL</div></div>
   <div class="c" id="pill" style="top:300px;background:{BLUE};color:#fff;font:800 27px/1 M;letter-spacing:.3em;padding:20px 40px 20px 48px;border-radius:60px;white-space:nowrap">KUN ÖQITUVÇISI</div>
   <div class="c cap4" id="dt" style="top:400px;color:#B98A00;white-space:nowrap">{t.sana_txt}</div>
   <div class="c" id="nm" style="top:500px;width:1000px;display:flex;flex-direction:column;align-items:center;gap:14px">{wsp}</div>
   <div class="c" id="rg" style="top:1010px;width:260px;height:260px">{dkit.icon_ring(fk, 260, BLUE, rid="r4", sw=2.2)}</div>
   <div class="c" id="fl" style="top:1310px;width:1000px;text-align:center;font:500 40px/1.35 M;color:#5A6385">{t.fan}<br>{t.filial}</div>
 </div>

 <!-- D: monitoring izohi -->
 <div class="L" id="sD" style="opacity:0">
   <div class="L" id="dec">{"".join(deco)}</div>
   <div class="c" style="top:170px;display:flex;align-items:center;gap:22px">
     <div style="width:96px;height:96px;border-radius:50%;background:#fff;box-shadow:0 0 0 3px {BLUE}">{dkit.icon_ring(fk, 96, BLUE, ring=False, sw=3)}</div>
     <div><div class="cap4" style="color:{BLUE};font-size:21px;padding-left:0">Monitoring izohi</div>
       <div style="font:700 34px/1.2 M;color:{NAVY};margin-top:10px">{t.qisqa}</div></div></div>
   <div class="c" style="top:430px;font:300 260px/1 Georgia,serif;color:{GOLD};opacity:.55">“</div>
   <div class="L" id="sents" style="top:700px;height:700px">{sent_html}</div>
   <svg class="L" id="path4" viewBox="0 0 {VW} {VH}" fill="none"><path id="road" d="M-20 1640 C200 1560 300 1720 540 1640 C780 1560 880 1720 1100 1630" stroke="{BLUE}" stroke-width="4" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>
     <g id="walker">{''}</g></svg>
   <div class="c" id="dots" style="top:1520px;white-space:nowrap">{dots}</div>
   <div class="c" id="imzo" style="top:1730px;font:600 30px/1 M;color:{BLUE};white-space:nowrap;opacity:0">— {sch.capitalize().replace("Registan", "Registon").replace("Turkistan", "Turkiston")} monitoring bölimi</div>
 </div>

 <!-- E: taşakkurnoma -->
 <div class="L" id="sE" style="opacity:0">
   <div class="c cap4" style="top:330px;color:{BLUE};white-space:nowrap">Taşakkurnoma</div>
   <div class="c" style="top:390px;font:800 70px/1 M;color:{NAVY};white-space:nowrap">№ {t.n:04d}</div>
   <div class="c" id="crt" style="top:560px;width:1000px;perspective:1600px"><div id="crtin" style="width:1000px;height:707px;border-radius:12px;overflow:hidden;position:relative;box-shadow:0 0 0 1px #D5DCEE,0 40px 90px rgba(27,35,64,.25)">
     <img src="{cert}" style="width:1000px;height:707px;display:block"><div class="sweep"><i id="sw"></i></div></div></div>
   <div class="c" id="et" style="top:1340px;width:940px;text-align:center;font:500 36px/1.45 M;color:#5A6385">Mehnatingiz uçun<br><b style="color:{NAVY};font-weight:700">çin qalbdan rahmat!</b></div>
 </div>

 <!-- F: yakun -->
 <div class="L" id="sF" style="opacity:0;background:radial-gradient(90% 60% at 50% 40%,#3955A1 0%,#1B2340 75%)">
   <svg class="L" viewBox="0 0 {VW} {VH}" style="opacity:.16">{ros.replace('#9FB4EA', '#fff')}</svg>
   <div class="c" id="lg" style="top:300px;display:flex;flex-direction:column;align-items:center;gap:24px">{lockw if turk else leaf(300, "#fff")}
     <div style="font:800 52px/1.04 M;color:#fff;text-align:center">{sch}<br>SCHOOL</div></div>
   <div class="c" id="qr" style="top:860px;display:flex;flex-direction:column;align-items:center;gap:24px">
     <div style="background:#fff;padding:26px;border-radius:30px;box-shadow:0 0 0 4px {GOLD}">{dkit.qr(f"https://yosinxon-reg.github.io/kun-oqituvchisi-bot/?n={t.n}", 320)}</div>
     <div style="font:700 28px/1 M;letter-spacing:.22em;color:{GOLD};padding-left:.22em">№ {t.n:04d}</div></div>
   <div class="c" id="ft" style="top:1390px;width:1000px;text-align:center">
     <div style="font:300 44px/1.35 M;color:#fff">Nuringiz <b style="font-weight:700">hamişa</b><br>yoruğ bölsin!</div>
     <div style="font:500 25px/1.4 M;color:#AFBCE3;margin-top:26px;letter-spacing:.06em">Taşakkurnomani QR orqali tekşiring</div></div>
 </div>
 <div class="L" id="fade" style="background:#1B2340;opacity:0"></div>
</div>
<script>
const T={json.dumps(T)}, B0={B0}, BT={BT};
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), pr=(t,a,d)=>cl((t-a)/d);
const eo=x=>1-Math.pow(1-x,3), eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const back=x=>{{const c1=1.7,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2)}};
const pulse=(t)=>{{const k=Math.round((t-B0)/BT);const d=Math.abs(t-(B0+k*BT));return Math.max(0,1-d/.12)}};
// çiziq bilan çiziş
$$('#cand .dw').forEach(e=>{{e.setAttribute('pathLength','1');e.style.strokeDasharray='1';e.style.strokeDashoffset='1'}});
$$('#rg svg *, #sD svg.dummy *').forEach(e=>{{}});
$$('#rg [stroke]').forEach(e=>{{if(e.tagName!=='text'){{e.setAttribute('pathLength','1');e.style.strokeDasharray='1';e.style.strokeDashoffset='1'}}}});
// uçqunlar (nur zarralari) va barg nuqtalari
const N=46, sp=$('#sparks'), lp=$('#lfp'), LL=lp.getTotalLength();
let rnd=7; const R=()=>{{rnd=(rnd*16807)%2147483647;return rnd/2147483647}};
const P=[];for(let i=0;i<N;i++){{const pt=lp.getPointAtLength(LL*i/N);
  P.push({{x1:80+R()*920,y1:220+R()*1300,x2:540-260+pt.x*520/241.24,y2:620+pt.y*520/241.24,d:R()*.8}});
  const g=document.createElementNS('http://www.w3.org/2000/svg','circle');g.setAttribute('r','7');g.setAttribute('fill','{GOLD}');sp.appendChild(g);P[i].el=g}}
document.fonts.ready.then(()=>{{$$('.w').forEach(w=>{{let s=112;w.style.fontSize=s+'px';while(w.scrollWidth>980&&s>40){{s-=2;w.style.fontSize=s+'px'}}}});
  $$('.sn4').forEach(e=>{{let s=50;e.style.fontSize=s+'px';while(e.getBoundingClientRect().height>620&&s>30){{s-=1;e.style.fontSize=s+'px'}}
     e.style.top=Math.max(0,(560-e.getBoundingClientRect().height)/2)+'px'}});document.body.dataset.ok=1}});
window.draw=function(t){{
  // fon: tun -> tong (nur tarqalib kunduz böladi)
  const dawn=eio(pr(t,10.4,1.8)); $('#day').style.opacity=dawn; $('#ros').style.opacity=.32*dawn;
  $('#ros').style.transform=`rotate(${{t*1.6}}deg) scale(${{1+t*.004}})`;
  // A
  $$('#cand .dw').forEach((e,i)=>e.style.strokeDashoffset=String(1-eo(pr(t,.35+i*.35,1.9))));
  const fl=pr(t,2.62,.35); const fk=1+.06*Math.sin(t*11)+.04*Math.sin(t*17.3);
  $('#flame').style.opacity=fl; $('#flame').style.transformOrigin='540px 700px'; $('#flame').style.transform=`scale(${{(.4+.6*back(fl))*fk}},${{(.4+.6*back(fl))*(2-fk)}})`;
  $('#glow').setAttribute('opacity',fl*(.8+.2*Math.sin(t*7))); $('#glow').setAttribute('r',300+60*pulse(t));
  const oA=1-pr(t,T.B+.2,.8); $('#cand').style.opacity=oA;
  $('#qa').style.opacity=eo(pr(t,3.1,.8))*(1-pr(t,5.6,.5)); $('#qa').style.transform=`translateX(-50%) translateY(${{(1-eo(pr(t,3.1,.8)))*30}}px)`;
  // B: zarralar tarqaladi, keyin barg şaklida yiğiladi
  const s1=pr(t,T.B,1.3), s2=eio(pr(t,8.6,1.9));
  P.forEach((p,i)=>{{const a=eo(cl((s1-p.d*.4)/.7));const x0=540,y0=620;
    let x=x0+(p.x1-x0)*a,y=y0+(p.y1-y0)*a;x=x+(p.x2-x)*s2;y=y+(p.y2-y)*s2;
    p.el.setAttribute('cx',x);p.el.setAttribute('cy',y+Math.sin(t*3+i)*6*(1-s2));
    p.el.setAttribute('opacity',(t>T.B?1:0)*(1-pr(t,10.3,.5)));p.el.setAttribute('r',6+5*pulse(t+i*.05))}});
  const lf=pr(t,10.1,.6); $('#lf').style.opacity=lf*(1-pr(t,T.C-.1,.4));
  $('#lf').style.transform=`translateX(-50%) scale(${{.92+.08*eo(lf)+.03*pulse(t)}})`;
  $('#qb').style.opacity=eo(pr(t,7.0,.7))*(1-pr(t,9.9,.5));
  // C
  const oC=pr(t,T.C,.4)*(1-pr(t,T.D-.35,.35)); $('#sC').style.opacity=oC;
  $('#pill').style.transform=`translateX(-50%) scale(${{back(pr(t,T.C+.1,.45))}})`;
  $('#dt').style.opacity=eo(pr(t,T.C+.4,.5)); $('#lk').style.opacity=eo(pr(t,T.C,.5));
  $$('.w').forEach((w,i)=>{{const a=T.C+BT*(2+i);const p=pr(t,a,.3);w.style.opacity=p;w.style.transform=`scale(${{1.35-.35*back(p)}})`;w.style.filter=`blur(${{(1-p)*8}}px)`}});
  const af=T.C+BT*(2+$$('.w').length);
  $$('#rg [pathLength]').forEach((e,i,a)=>e.style.strokeDashoffset=String(1-eo(cl(pr(t,af,1.4)*1.3-i/a.length*.3))));
  $('#rg').style.opacity=pr(t,af,.2); $('#rg').style.transform=`translateX(-50%) rotate(${{(1-eo(pr(t,af,1.4)))*-40}}deg)`;
  $('#fl').style.opacity=eo(pr(t,af+.4,.5));
  // D
  const oD=pr(t,T.D,.4)*(1-pr(t,T.E-.3,.35)); $('#sD').style.opacity=oD;
  $$('.dc').forEach((d,i)=>{{d.style.translate=`${{Math.sin(t*.4+i)*16}}px ${{Math.cos(t*.33+i*1.7)*20}}px`}});
  $$('.sn4').forEach(e=>{{const a=+e.dataset.a,b=+e.dataset.b;const o=eo(pr(t,a,.45))*(1-pr(t,b-.35,.35));
     e.style.opacity=o;e.style.transform=`translateY(${{(1-eo(pr(t,a,.5)))*40-pr(t,b-.35,.35)*30}}px)`}});
  $$('#dots i').forEach(i=>{{const on=t>=+i.dataset.a;i.style.background=on?'{BLUE}':'#D5DCEE';i.style.transform=`scale(${{on?1.15:1}})`}});
  $('#road').style.strokeDashoffset=String(1-cl((t-T.D)/(T.imzo-T.D+.01)));
  $('#imzo').style.opacity=eo(pr(t,T.imzo-.2,.5));
  // E
  const oE=pr(t,T.E,.4)*(1-pr(t,T.F-.3,.35)); $('#sE').style.opacity=oE;
  const c=eo(pr(t,T.E+.15,.8)); $('#crtin').style.transform=`rotateX(${{(1-c)*35}}deg) translateY(${{(1-c)*140}}px) scale(${{1+.012*pulse(t)}})`;
  $('#sw').style.left=(-50+170*eio(pr(t,T.E+1.2,1.1)))+'%';
  $('#et').style.opacity=eo(pr(t,T.E+1.6,.6));
  // F
  $('#sF').style.opacity=pr(t,T.F,.5);
  const l=back(pr(t,T.F+.1,.6)); $('#lg').style.transform=`translateX(-50%) scale(${{.6+.4*l+.04*pulse(t)}})`;
  const q=back(pr(t,T.F+.6,.6)); $('#qr').style.transform=`translateX(-50%) scale(${{q}})`; $('#qr').style.opacity=pr(t,T.F+.6,.2);
  $('#ft').style.opacity=eo(pr(t,T.F+1.2,.6));
  $('#fade').style.opacity=pr(t,T.END-.7,.7);
}};
</script></body></html>'''


def _ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


OYLAR = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]


def render(ism, fan_txt, filial, n, cert_jpg, izoh, sana, maktab="registon", timeout=900, preview=None, out_dir=None):
    """-> MP4 baytlari (preview bölsa — kadrlar yöllari)."""
    from playwright.sync_api import sync_playwright
    from PIL import Image
    t0 = time.time()
    turk = maktab == "turkiston"
    im = Image.open(io.BytesIO(cert_jpg)).convert("RGB"); im.thumbnail((2000, 2000))
    b = io.BytesIO(); im.save(b, "JPEG", quality=88)
    cert = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    fil = filial if "filial" in (filial or "").lower() else f"{filial} filiali"
    ismlar = ism.split()
    qisqa = " ".join(ismlar[1:3]) if len(ismlar) > 1 else ism
    t = types.SimpleNamespace(ism=ism, fan=fan_txt, filial=fil, n=int(n), oy=OYLAR[sana.month - 1], yil=sana.year,
                              sana_txt=f"{sana.day}-{OYLAR[sana.month - 1]} · {sana.year}", qisqa=qisqa)
    T, sents, st = timeline(izoh or "")
    html = page(t, F.key_of(fan_txt), cert, T, sents, st, turk)
    p = os.path.join(HERE, f"_t4_{os.getpid()}.html")
    open(p, "w", encoding="utf-8").write(html)
    tmp = tempfile.mkdtemp(prefix="t4_")
    out = os.path.join(tmp, "v.mp4")
    try:
        with sync_playwright() as pw:
            try:
                br = pw.chromium.launch()
            except Exception:
                br = pw.chromium.launch(channel="chrome")
            pg = br.new_page(viewport={"width": VW, "height": VH})
            pg.goto("file://" + p); pg.wait_for_selector("body[data-ok]", timeout=30000)
            if preview:
                res = []
                for tt in preview:
                    pg.evaluate(f"draw({tt})")
                    f = os.path.join(out_dir, f"p4_{tt:05.2f}.jpg"); pg.screenshot(path=f, type="jpeg", quality=80); res.append(f)
                br.close(); return res, T
            dur = T["END"]
            ff = subprocess.Popen([_ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                                   "-c:v", "mjpeg", "-i", "-", "-i", MUSIC, "-map", "0:v", "-map", "1:a", "-t", f"{dur:.2f}",
                                   "-af", f"afade=t=out:st={dur - 2.6:.2f}:d=2.6", "-c:v", "libx264", "-preset", "veryfast",
                                   "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                                   "-movflags", "+faststart", out], stdin=subprocess.PIPE)
            for f in range(int(dur * FPS)):
                if time.time() - t0 > timeout:
                    raise TimeoutError("tabrik videosi juda uzoq çizildi")
                pg.evaluate(f"draw({f / FPS})")
                ff.stdin.write(pg.screenshot(type="jpeg", quality=90))
            ff.stdin.close()
            if ff.wait(timeout=180) != 0:
                raise RuntimeError("ffmpeg xatosi")
            br.close()
        data = open(out, "rb").read()
        print(f"tabrik4 #{n}: {len(data) // 1024} KB, {dur:.1f} s video, {time.time() - t0:.0f} s", flush=True)
        return data
    finally:
        if os.path.exists(p):
            os.remove(p)
        shutil.rmtree(tmp, ignore_errors=True)
