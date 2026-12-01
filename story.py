"""Kun öqituvçisi — tasdiqlangan 3B «Story uslubi» video (9:16, ~21 s, ovozsiz, fon musiqa zarbalarga sinxron).
Dars lavhasi guruhdagi videodan (bot kesadi); bölmasa — taşakkurnoma körsatiladi."""
import base64, io, json, os, shutil, subprocess, sys, tempfile, time, types
from playwright.sync_api import sync_playwright
import dkit
import dkit as B
import dkit as K
import dkit as K2
import fan_icons as F
from dkit import CSS, BLUE, NAVY, LEAF

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dek")   # shriftlar: dek/fonts
FPS, VW, VH = 30, 1080, 1920
# zarbalar (musiqa 37.5 s dan boşlanadi): kuçli zarbalar 0, 3.07, 7.41, 8.78, 15.33, 19.69; ritm ~0.543 s
HITS = dict(intro=0.0, s2=3.07, clip=7.41, cert=14.4, sweep=15.33, end=17.9, logo=19.69)
BEAT = 0.543
DUR = 21.2


def b64(p, mime):
    return f"data:{mime};base64," + base64.b64encode(open(p, "rb").read()).decode()


TURK = [False]


def leaf_svg(px, color="#fff", op=1, cls=""):
    if TURK[0]:
        flt = "brightness(0) invert(1)" if color.lower() in ("#fff", "#ffffff") else "none"
        return f'<img class="{cls}" src="parts/turkiston_mark.svg" style="width:{px * .8:.0f}px;display:block;opacity:{op};filter:{flt}">'
    return f'<svg class="{cls}" viewBox="0 0 241.24 172.14" style="width:{px}px;display:block;opacity:{op}"><path fill="{color}" d="{LEAF}"/></svg>'


def page(t, fan_key, cert_img, clip_dir):
    words = t.ism.upper().split()
    drift = []
    for i in range(16):
        x = (i * 211) % 1000 + 40
        y0 = (i * 397) % 1900
        sz = 46 + (i * 37) % 50
        if i % 2:
            inner = leaf_svg(sz, BLUE, .06)
        else:
            inner = F.svg(fan_key, sz, BLUE, 3).replace('style="display:block', 'style="opacity:.10;display:block')
        drift.append(f'<div class="dr" data-x="{x}" data-y="{y0}" data-s="{.6 + (i % 5) * .18:.2f}" data-r="{(i * 47) % 360}">{inner}</div>')
    ros = "".join(K.rosette(540, 960, 150, 54, 92, k=3.2, color="#9FB4EA", sw=.8, op=1, rot=r) for r in (0, 6, 12))
    wspans = "".join(f'<div class="w" data-i="{i}">{w}</div>' for i, w in enumerate(words))
    fanline = f"{t.fan} · {t.filial}"
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>{CSS}
html,body{{margin:0;background:#fff;width:{VW}px;height:{VH}px;overflow:hidden}}
#st{{position:absolute;left:0;top:0;width:{VW}px;height:{VH}px;overflow:hidden;background:radial-gradient(120% 70% at 50% 42%,#FFFFFF 0%,#F2F5FC 70%,#E8EDF8 100%)}}
.L{{position:absolute;left:0;top:0;width:{VW}px;height:{VH}px}}
.c{{position:absolute;left:50%;transform:translateX(-50%)}}
.dr{{position:absolute;left:0;top:0}}
.w{{font:800 120px/1 M;color:{NAVY};text-align:center;white-space:nowrap;letter-spacing:.01em;opacity:0}}
.cap2{{font:700 26px/1 M;letter-spacing:.42em;color:{BLUE};text-transform:uppercase;padding-left:.42em}}
.sweep{{position:absolute;inset:0;overflow:hidden;pointer-events:none}}
.sweep i{{position:absolute;top:-20%;bottom:-20%;width:34%;background:linear-gradient(100deg,transparent 0%,rgba(255,255,255,.0) 20%,rgba(255,250,225,.75) 50%,rgba(255,255,255,0) 80%,transparent);transform:skewX(-18deg)}}
</style></head><body><div id="st">
 <svg class="L" id="ros" viewBox="0 0 {VW} {VH}" style="opacity:.35">{ros}</svg>
 <div class="L" id="drift">{"".join(drift)}</div>

 <div class="L" id="s1">
   <div class="c" id="emb" style="top:560px">{leaf_svg(440, BLUE)}</div>
   <div class="c" id="fic" style="top:520px;width:220px;height:220px;border-radius:50%;background:#fff;box-shadow:0 0 0 5px {BLUE},0 0 0 14px #fff,0 0 0 16px #F6B306,0 24px 60px rgba(27,35,64,.18);display:grid;place-items:center">
     <div class="draw">{F.svg(fan_key, 130, BLUE, 3.6)}</div></div>
   <div class="c" id="t1" style="top:1010px;text-align:center;width:1000px">
     <div class="cap2" id="t1a" style="color:#B98A00">Registan school</div>
     <div id="t1b" style="font:300 104px/1 M;color:{BLUE};margin-top:26px;letter-spacing:.02em">KUN</div>
     <div id="t1c" style="font:800 104px/1 M;color:{BLUE};margin-top:6px;letter-spacing:.02em">ÖQITUVÇISI</div></div>
 </div>

 <div class="L" id="flash" style="background:{BLUE};opacity:0"></div>

 <div class="L" id="s2" style="opacity:0">
   <div class="c" id="pill" style="top:300px;background:{BLUE};color:#fff;font:800 28px/1 M;letter-spacing:.34em;padding:20px 40px 20px 48px;border-radius:60px">DEKABR · 2026</div>
   <div class="c cap2" id="bk" style="top:470px;white-space:nowrap">Bugungi Kun ustozi</div>
   <div class="c" id="nm" style="top:560px;width:1000px;display:flex;flex-direction:column;align-items:center;gap:18px">{wspans}</div>
   <div class="c" id="gl" style="top:1130px;width:120px;height:6px;background:linear-gradient(90deg,#9A6E00,#F6B306,#FFE08A,#F6B306,#9A6E00);border-radius:3px"></div>
   <div class="c" id="fn" style="top:1190px;display:flex;flex-direction:column;align-items:center;gap:26px;width:1000px">
     <div class="draw">{F.svg(fan_key, 150, BLUE, 3.2)}</div>
     <div style="font:500 40px/1.3 M;color:#5A6385;text-align:center">{fanline}</div></div>
 </div>

 <div class="L" id="s3" style="opacity:0">
   <div class="c" id="hd3" style="top:380px;display:flex;flex-direction:column;align-items:center;gap:22px;width:1000px">
     <div style="background:{BLUE};color:#fff;font:700 24px/1 M;letter-spacing:.24em;padding:16px 30px 16px 36px;border-radius:40px">● DARSDAN LAVHA</div>
     <div style="font:500 30px/1.3 M;color:#5A6385;text-align:center">{getattr(t, "dars", "")}</div></div>
   <div class="c" id="card" style="top:600px;width:980px;height:551px;border-radius:30px;overflow:hidden;box-shadow:0 0 0 10px #fff,0 0 0 13px {BLUE},0 40px 90px rgba(27,35,64,.25)">
     <img id="clip" style="width:980px;height:551px;display:block;object-fit:cover">
     <div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(27,35,64,0) 70%,rgba(27,35,64,.55) 100%)"></div>
     <div style="position:absolute;left:30px;bottom:26px;display:flex;align-items:center;gap:14px">{leaf_svg(52, "#fff", .95)}
       <div style="font:800 15px/1.05 M;color:#fff">REGISTAN<br>SCHOOL</div></div>
     <div id="pb" style="position:absolute;left:0;bottom:0;height:7px;background:#F6B306;width:0"></div>
   </div>
   <div class="c" id="lt" style="top:1225px;width:1000px;display:flex;flex-direction:column;align-items:center;gap:20px">
     <div style="font:800 50px/1.12 M;color:{NAVY};text-transform:uppercase;text-align:center">{t.ism}</div>
     <div style="display:flex;align-items:center;gap:16px">{F.svg(fan_key, 50, BLUE, 3.4)}
       <div style="font:500 32px/1.25 M;color:#5A6385">{fanline}</div></div>
     <div style="margin-top:26px;border:3px solid {BLUE};color:{BLUE};font:700 30px/1 M;padding:20px 36px;border-radius:50px;background:#fff">★ {getattr(t, "natija", "")}</div></div>
 </div>

 <div class="L" id="s4" style="opacity:0">
   <div class="c" id="med" style="top:250px;width:330px;height:330px;border-radius:50%;background:#fff;box-shadow:0 20px 60px rgba(27,35,64,.14)">{K2.icon_ring(fan_key, 330, BLUE, rid="vr")}
     <div class="sweep" style="border-radius:50%"><i id="sw1" style="left:-60%"></i></div></div>
   <div class="c" id="cert" style="top:660px;width:1000px;perspective:1400px">
     <div id="certin" style="width:1000px;height:707px;border-radius:14px;overflow:hidden;position:relative;box-shadow:0 0 0 1px #D5DCEE,0 40px 90px rgba(27,35,64,.22)">
       <img src="{cert_img}" style="width:1000px;height:707px;display:block">
       <div class="sweep"><i id="sw2" style="left:-60%"></i></div></div></div>
   <div class="c" id="ctx" style="top:1440px;text-align:center;width:1000px">
     <div class="cap2">Taşakkurnoma</div>
     <div style="font:800 64px/1 M;color:{NAVY};margin-top:22px">№ {t.n:04d}</div></div>
 </div>

 <div class="L" id="s5" style="opacity:0">
   <div class="c" id="lg" style="top:330px;display:flex;flex-direction:column;align-items:center;gap:26px">{leaf_svg(300, BLUE)}
     <div style="font:800 54px/1.04 M;color:{NAVY};text-align:center;letter-spacing:.02em">REGISTAN<br>SCHOOL</div></div>
   <div class="c" id="qr" style="top:900px;display:flex;flex-direction:column;align-items:center;gap:24px">
     <div style="background:#fff;padding:26px;border-radius:30px;box-shadow:0 0 0 4px {BLUE},0 30px 70px rgba(27,35,64,.18)">{B.qr(f"https://yosinxon-reg.github.io/kun-oqituvchisi-bot/?n={t.n}", 330)}</div>
     <div style="font:700 28px/1 M;letter-spacing:.22em;color:{BLUE};padding-left:.22em">№ {t.n:04d}</div></div>
   <div class="c" id="qt" style="top:1420px;text-align:center;width:1000px">
     <div style="font:600 40px/1.3 M;color:{NAVY}">Taşakkurnomani QR orqali<br>tekşiring</div>
     <div style="font:500 26px/1.4 M;color:#5A6385;margin-top:22px;letter-spacing:.06em">Registon maktabi · Monitoring bölimi</div></div>
 </div>
 <div class="L" id="fade" style="background:#fff;opacity:0"></div>
</div>
<script>
const H={json.dumps(HITS)}, BEAT={BEAT}, DUR={DUR};
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const pr=(t,a,d)=>cl((t-a)/d);
const eo=x=>1-Math.pow(1-x,3), eio=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const back=x=>{{const c1=1.9,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2)}};
// çiziqli çiziş (draw-on)
$$('.draw svg *').forEach(e=>{{if(e.tagName!=='g'&&e.tagName!=='text'){{e.setAttribute('pathLength','1');e.style.strokeDasharray='1';e.style.strokeDashoffset='1';}}}});
function drawOn(root,p){{root.querySelectorAll('[pathLength]').forEach((e,i,a)=>{{const q=cl(p*1.25-i/a.length*.25);e.style.strokeDashoffset=String(1-q)}});
  root.querySelectorAll('text,g>path[fill]:not([fill="none"])').forEach(e=>e.style.opacity=p);}}
// ism sözlarini kenglikka moslaş
document.fonts.ready.then(()=>{{$$('.w').forEach(w=>{{let s=128;w.style.fontSize=s+'px';while(w.scrollWidth>980&&s>40){{s-=2;w.style.fontSize=s+'px'}}}});document.body.dataset.ok=1}});
function scene(id,a,b,fi=.35,fo=.35){{const t=window._t;let o=cl(pr(t,a,fi))*(1-pr(t,b-fo,fo));$(id).style.opacity=o;return o}}
window.draw=function(t){{
  window._t=t;
  $('#ros').style.transform=`rotate(${{t*2.2}}deg) scale(${{1+t*.006}})`;
  $$('.dr').forEach((d,i)=>{{const s=+d.dataset.s,x=+d.dataset.x;let y=(+d.dataset.y+t*60*s)%2000-80;
     d.style.transform=`translate(${{x+Math.sin(t*.6+i)*30}}px,${{y}}px) rotate(${{+d.dataset.r+t*14*(i%2?1:-1)}}deg) scale(${{s}})`}});
  // 1. kiriş: emblema "kitob kabi" oçiladi, fan ikonkasi undan çiqadi, sarlavha
  const o1=1-pr(t,H.s2-.05,.25); $('#s1').style.opacity=o1;
  const e1=eo(pr(t,.05,1.0)); $('#emb').style.transform=`translateX(-50%) scale(${{.55+.45*e1}}) scaleY(${{.15+.85*e1}})`; $('#emb').style.opacity=e1;
  const e2=back(pr(t,.9,.6)); $('#fic').style.transform=`translateX(-50%) translateY(${{(1-e2)*160-10}}px) scale(${{.3+.7*e2}})`;
  $('#fic').style.opacity=pr(t,.9,.2); $('#emb').style.marginTop=(pr(t,.9,.6)*260)+'px'; drawOn($('#fic'),pr(t,1.1,1.0));
  ['#t1a','#t1b','#t1c'].forEach((s,i)=>{{const p=eo(pr(t,1.55+i*BEAT*.5,.45));$(s).style.opacity=p;$(s).style.transform=`translateY(${{(1-p)*50}}px)`}});
  $('#t1').style.top=(1010+pr(t,.9,.6)*170)+'px';
  const z=pr(t,H.s2-.2,.3); $('#s1').style.transform=`scale(${{1+z*.35}})`;
  $('#flash').style.opacity=Math.max(.0,(1-Math.abs(t-H.s2)/.16))*.9;
  // 2. ism
  scene('#s2',H.s2,H.clip,.15,.3);
  const pb=back(pr(t,H.s2,.4)); $('#pill').style.transform=`translateX(-50%) scale(${{pb}})`;
  const bk=eo(pr(t,H.s2+.2,.4)); $('#bk').style.opacity=bk; $('#bk').style.letterSpacing=(.6-.18*bk)+'em';
  $$('.w').forEach((w,i)=>{{const a=H.s2+BEAT*(1+i);const p=pr(t,a,.28);w.style.opacity=p;w.style.transform=`scale(${{1.45-.45*back(p)}})`;
     w.style.filter=`blur(${{(1-p)*10}}px)`}});
  const nw=$$('.w').length, af=H.s2+BEAT*(1+nw)+.1;
  $('#gl').style.width=(120*eo(pr(t,af,.4)))+'px';
  $('#fn').style.opacity=eo(pr(t,af,.4)); $('#fn').style.transform=`translateX(-50%) translateY(${{(1-eo(pr(t,af,.5)))*40}}px)`;
  drawOn($('#fn .draw'),pr(t,af,1.1));
  $('#nm').style.transform=`translateX(-50%) scale(${{1+pr(t,af,4)*.03}})`;
  // 3. dars lavhasi
  const o3=scene('#s3',H.clip,H.cert+.05,.25,.35);
  const ce=eo(pr(t,H.clip,.55)); $('#card').style.transform=`translateX(-50%) translateY(${{(1-ce)*240}}px) scale(${{.9+.1*ce}}) rotate(${{(1-ce)*-3}}deg)`;
  $('#pb').style.width=(980*pr(t,H.clip,H.cert-H.clip))+'px';
  $('#lt').style.opacity=eo(pr(t,H.clip+.5,.5)); $('#lt').style.transform=`translateX(-50%) translateY(${{(1-eo(pr(t,H.clip+.5,.5)))*40}}px)`; $('#hd3').style.opacity=eo(pr(t,H.clip+.2,.4));
  const ex=pr(t,H.cert-.3,.35); if(ex>0) $('#card').style.transform+=` translateX(${{-ex*300}}px)`;
  // 4. taşakkurnoma + medal
  scene('#s4',H.cert,H.end,.3,.35);
  const m=back(pr(t,H.cert+.1,.6)); $('#med').style.transform=`translateX(-50%) scale(${{m}}) rotate(${{(1-pr(t,H.cert+.1,.9))*-60}}deg)`;
  const c=eo(pr(t,H.cert+.3,.7)); $('#certin').style.transform=`rotateX(${{(1-c)*38}}deg) translateY(${{(1-c)*160}}px)`; $('#cert').style.opacity=c;
  $('#sw1').style.left=(-60+170*eio(pr(t,H.sweep-.1,.7)))+'%'; $('#sw2').style.left=(-60+170*eio(pr(t,H.sweep+.25,.9)))+'%';
  $('#ctx').style.opacity=eo(pr(t,H.cert+.7,.4));
  $('#cert').style.transform=`translateX(-50%) scale(${{1+pr(t,H.cert,3.5)*.025}})`;
  // 5. yakun: logotip va QR
  scene('#s5',H.end,DUR+1,.3,.1);
  const l=back(pr(t,H.end+.05,.55)); $('#lg').style.transform=`translateX(-50%) scale(${{.6+.4*l}})`;
  const pop=Math.max(0,1-Math.abs(t-H.logo)/.25); $('#lg svg, #lg img').style.transform=`scale(${{1+pop*.08}})`;
  const q=back(pr(t,H.end+.45,.55)); $('#qr').style.transform=`translateX(-50%) scale(${{q}})`; $('#qr').style.opacity=pr(t,H.end+.45,.2);
  $('#qt').style.opacity=eo(pr(t,H.end+.9,.5));
  $('#fade').style.opacity=pr(t,DUR-.6,.6);
}};
</script></body></html>'''


def _ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def render(ism, fan_txt, filial, n, cert_jpg, clip=None, dars="", natija="", oy="DEKABR", yil=2026,
           maktab="registon", timeout=480):
    """-> MP4 baytlari. clip: dars lavhasi (mp4 yöli) yoki None."""
    from playwright.sync_api import sync_playwright
    from PIL import Image
    t0 = time.time()
    turk = maktab == "turkiston"
    TURK[0] = turk
    sch = "TURKISTAN" if turk else "REGISTAN"
    K2.RING_TXT = f"KUN ÖQITUVÇISI · {oy.upper()} {yil} · {sch} SCHOOL · "
    tmp = tempfile.mkdtemp(prefix="story_")
    try:
        im = Image.open(io.BytesIO(cert_jpg)).convert("RGB"); im.thumbnail((2000, 2000))
        b = io.BytesIO(); im.save(b, "JPEG", quality=88)
        cert = "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
        frames, cdir = [], os.path.join(tmp, "clip")
        if clip and os.path.exists(clip):
            os.makedirs(cdir)
            rc = subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", clip, "-t", "7.4", "-vf",
                                 "fps=30,scale=980:-2,eq=saturation=1.06:contrast=1.04", "-q:v", "3",
                                 os.path.join(cdir, "%04d.jpg")], capture_output=True, text=True)
            frames = sorted(os.listdir(cdir)) if rc.returncode == 0 else []
        fil = filial if "filial" in (filial or "").lower() else f"{filial} filiali"
        t = types.SimpleNamespace(ism=ism, fan=fan_txt, filial=fil, n=int(n), dars=dars or "", natija=natija or "")
        html = page(t, F.key_of(fan_txt), cert, cdir)
        html = html.replace("DEKABR · 2026", f"{oy.upper()} · {yil}")
        if turk:
            html = html.replace("REGISTAN<br>SCHOOL", "TURKISTAN<br>SCHOOL").replace(">Registan school<", ">Turkistan school<") \
                       .replace("Registon maktabi", "Turkiston maktabi")
        if not frames:   # dars videosi yöq — kartada taşakkurnoma
            html = html.replace('<img id="clip" style="width:980px;height:551px;display:block;object-fit:cover">',
                                f'<img id="clip" src="{cert}" style="width:980px;height:551px;display:block;object-fit:contain;background:#fff">')
            html = html.replace("● DARSDAN LAVHA", "● TAŞAKKURNOMA")
        p = os.path.join(HERE, f"_story{os.getpid()}.html")
        open(p, "w", encoding="utf-8").write(html)
        out = os.path.join(tmp, "v.mp4")
        try:
            with sync_playwright() as pw:
                try:
                    br = pw.chromium.launch()
                except Exception:
                    br = pw.chromium.launch(channel="chrome")
                pg = br.new_page(viewport={"width": VW, "height": VH})
                pg.goto("file://" + p); pg.wait_for_selector("body[data-ok]", timeout=30000)
                ff = subprocess.Popen([_ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                                       "-c:v", "mjpeg", "-i", "-", "-i", os.path.join(HERE, "story_music.m4a"),
                                       "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                                       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
                                       "-movflags", "+faststart", out], stdin=subprocess.PIPE)
                cur = [None]
                for f in range(int(DUR * FPS)):
                    if time.time() - t0 > timeout:
                        raise TimeoutError("story video juda uzoq çizildi")
                    tt = f / FPS
                    k = int((tt - HITS["clip"]) * FPS)
                    if frames and 0 <= k:
                        src = "file://" + os.path.join(cdir, frames[min(k, len(frames) - 1)])
                        if src != cur[0]:
                            pg.evaluate("s=>{const i=document.getElementById('clip');i.src=s;return i.decode()}", src)
                            cur[0] = src
                    pg.evaluate(f"draw({tt})")
                    ff.stdin.write(pg.screenshot(type="jpeg", quality=90))
                ff.stdin.close()
                if ff.wait(timeout=120) != 0:
                    raise RuntimeError("ffmpeg xatosi")
                br.close()
        finally:
            if os.path.exists(p):
                os.remove(p)
        data = open(out, "rb").read()
        print(f"story #{n}: {len(data) // 1024} KB, {time.time() - t0:.0f} s, lavha={'bor' if frames else 'yöq'}", flush=True)
        return data
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
