"""@kun_oqituvchisi_bot — «Kun öqituvçisi» hisob-kitob, reyting, taşakkurnoma va rekordlar tizimi.

Asosiy qoidalar (egasi bergan topşiriq böyiça):
* Hisob birligi — tasdiqlangan «Kun öqituvçisi» NATIJALARI soni (noyob ustozlar emas). Foiz 100% bilan çeklanmaydi.
* Bir ustoz bir kalendar oyida 3 martagaça hisoblanadi; 4-natija «tekşiriş kutilmoqda» holatiga ötadi.
* Sana — xabar guruhga yuborilgan sana (Asia/Tashkent), dars sanasi emas.
* Nusxalar: bir xabar (chat+message_id) bir marta; bir xil media (file_unique_id) qayta kelsa — nusxa.
  Tahrir avvalgi yozuvni yangilaydi. Şubhali takrorlar tekşirişga chiqariladi.
* Hisob-kitob va taşakkurnomalar faqat egasining şaxsiy çatiga. Manba guruhiga hech narsa yozilmaydi.
* Ismlar tekşiruvi (rasmiy röyxat böyiça) — har kuni 17:45 da RegMon guruhiga; javoblar doimiy saqlanadi.
"""
import datetime as dt
import base64
import hashlib
import collections
import json
import os
import re
import shutil
import subprocess
import threading
import sys
import time
import traceback
from fractions import Fraction
from zoneinfo import ZoneInfo

import requests

import names
import websayt
import izoh as izoh_mod
import render2
import dek
import story
import tabrik4

TOKEN = os.environ.get("BOT_TOKEN", "")
API = f"https://api.telegram.org/bot{TOKEN}"
TZ = ZoneInfo("Asia/Tashkent")
STATE_FILE = os.environ.get("STATE_FILE", "state.enc")
STATE_KEY = os.environ.get("STATE_KEY")
RUN_SECONDS = int(os.environ.get("RUN_SECONDS", "0"))
GIT_SYNC = os.environ.get("GIT_SYNC") == "1"

OY = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul",
      "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
render2.OYLAR = OY

FILIAL = {  # normallaşgan kalit -> (nom, maktab şabloni)
    "sergeli": ("Turkiston", "turkiston"), "turkiston": ("Turkiston", "turkiston"),
    "turkistan": ("Turkiston", "turkiston"),
    "tinclik": ("Tinçlik", "registon"), "fargona": ("Farğona", "registon"), "fargna": ("Farğona", "registon"),
    "yunusobod": ("Yunusobod", "registon"), "cilonzor": ("Çilonzor", "registon"),
    "samarqand": ("Samarqand", "registon"), "buxoro": ("Buxoro", "registon"),
}
FILIALLAR = ["Tinçlik", "Çilonzor", "Yunusobod", "Samarqand", "Farğona", "Buxoro", "Turkiston"]  # kunlik xabar tartibi
CAP = 3  # bir ustoz bir oyda


def _norm(t):
    t = (t or "").lower()
    for a, b in (("ʻ", ""), ("‘", ""), ("’", ""), ("'", ""), ("`", ""), ("ch", "c"), ("sh", "s"),
                 ("ç", "c"), ("ş", "s"), ("ğ", "g"), ("ö", "o"), ("ı", "i"), ("i̇", "i")):
        t = t.replace(a, b)
    return t


def find_filial(text):
    low = _norm(text)
    for k, v in FILIAL.items():
        if k in low:
            return v
    # imlo xatosi bilan yozilgan filial (masalan «Tinçlk», «Yunusobd»): bitta harf farqi
    for w in re.findall(r"[a-z]{5,}", low):
        for k, v in FILIAL.items():
            if len(k) >= 6 and names.lev(w, k) <= 1:
                return v
    return None


def now():
    return dt.datetime.now(TZ)


def sana_txt(d, yil=False):
    s = f"{d.day}-{OY[d.month - 1]}"
    return s + f" {d.year}" if yil else s


def D(iso):
    return dt.date.fromisoformat(iso)


# ================================================================ holat
def _fernet():
    from cryptography.fernet import Fernet
    return Fernet(STATE_KEY.encode())


def default_state():
    nov = {"Tinçlik": 96, "Çilonzor": 54, "Yunusobod": 79, "Samarqand": 85, "Farğona": 86, "Buxoro": 58, "Turkiston": 51}
    return {
        "v": 3, "offset": 0, "owner": None, "group": None,
        "next": 154, "izoh": "🏆🏆🌟KUN ÖQITUVÇISI NOMINATSIYASI🌟🏆🏆\n{filial} maktabi\n{ism} {fan}",
        "dizayn": "v3", "vaqt": "18:00",
        "setup_day": None,            # sozlaş kuni: 17:00 dastlabki + 18:00 qayta tekşiriş
        "rid": 0, "results": [],      # manba natijalar
        "baseline": {"2026-11": {"as_of": "2026-11-12",
                                 "by": {"Çilonzor": 22, "Farğona": 35, "Yunusobod": 29, "Buxoro": 16,
                                        "Samarqand": 21, "Turkiston": 12, "Tinçlik": 19}}},
        "xodim_v": [{"from": "2026-11-01", "counts": nov, "sabab": "Noyabr boşlanğiç bazasi (egasi tasdiği)",
                     "kiritildi": "2026-11-13"}],
        "archive_day": {  # tasdiqlangan kunlik arxiv (boşlanğiç qoldiq içida)
            "2026-11-09": {"Tinçlik": 2, "Çilonzor": 3, "Yunusobod": 6, "Samarqand": 3, "Farğona": 2, "Buxoro": 2, "Turkiston": 3},
            "2026-11-10": {"Tinçlik": 0, "Çilonzor": 3, "Yunusobod": 11, "Samarqand": 0, "Farğona": 1, "Buxoro": 4, "Turkiston": 1},
            "2026-11-11": {"Tinçlik": 4, "Çilonzor": 2, "Yunusobod": 1, "Samarqand": 6, "Farğona": 5, "Buxoro": 1, "Turkiston": 2},
            "2026-11-12": {"Tinçlik": 5, "Çilonzor": 4, "Yunusobod": 2, "Samarqand": 6, "Farğona": 9, "Buxoro": 3, "Turkiston": 2},
        },
        "extra_branch_day": [["Farğona", 6, "2026-09-16"], ["Farğona", 7, "2026-10-28"], ["Farğona", 7, "2026-10-30"]],
        "extra_system_day": {"2026-10-20": 16},
        "monthly_hist": [  # [filial, foiz, "YYYY-MM", öquv yili]
            ["Farğona", 92.5, "2026-05", "2025–2026"], ["Çilonzor", 88.6, "2026-10", "2026–2027"],
            ["Farğona", 64.7, "2026-04", "2025–2026"], ["Yunusobod", 64.4, "2026-05", "2025–2026"],
            ["Yunusobod", 61.4, "2026-09", "2026–2027"], ["Farğona", 60.5, "2026-10", "2026–2027"],
            ["Çilonzor", 59.1, "2026-09", "2026–2027"], ["Tinçlik", 57.3, "2026-09", "2026–2027"],
            ["Yunusobod", 55.7, "2026-10", "2026–2027"], ["Farğona", 54.4, "2026-09", "2026–2027"],
            ["Tinçlik", 53.0, "2026-05", "2025–2026"], ["Samarqand", 52.5, "2026-05", "2025–2026"],
            ["Farğona", 50.7, "2026-02", "2025–2026"], ["Samarqand", 50.6, "2026-10", "2026–2027"],
            ["Farğona", 47.9, "2026-03", "2025–2026"], ["Çilonzor", 45.0, "2026-04", "2025–2026"]],
        "order": ["Çilonzor", "Farğona", "Yunusobod", "Buxoro", "Samarqand", "Turkiston", "Tinçlik"],  # oxirgi ekran tartibi
        "ranks": {"Çilonzor": 1, "Farğona": 2, "Yunusobod": 3, "Buxoro": 4, "Samarqand": 5, "Turkiston": 6, "Tinçlik": 7},
        "packages": {},               # "sana|tur" -> {...}
        "rec_snap": None,             # oxirgi yuborilgan rekordlar holati
        "milestones": {},             # "YYYY-MM|filial" -> [100, 200]
        "certs": [],                  # yuborilgan taşakkurnomalar jurnali
        "audit": [],
        # ismlar tekşiruvi
        "regmon": None, "chats": {}, "aliases": {}, "roster_add": [], "roster": None, "qmsg": {},
        "ism_live": None, "outbox_sent": [],
        "tahrir": None, "topics": {}, "tahrir_q": {}, "roster_fix": {}, "fixes_done": [],
        "ism_vaqt": "17:45", "ism_kun": {"2026-11-13": "16:45"},   # bir martalik kunlik istisno
    }


def load_state():
    st = default_state()
    if os.path.exists(STATE_FILE):
        raw = open(STATE_FILE, "rb").read()
        if STATE_KEY:
            tok = raw if raw[:5] == b"gAAAA" else base64.urlsafe_b64encode(raw)
            raw = _fernet().decrypt(tok)
        old = json.loads(raw)
        if old.get("v") == 3:
            st.update(old)
        else:
            st = migrate(old, st)
    if st["rec_snap"] is None:
        st["rec_snap"] = records_state(st, now().date())
    for r in st["results"]:
        if "nc" not in r:
            apply_check(st, r)
    return st


def migrate(old, st):
    """v2 holatidan ko'çiriş: egasi, offset, raqam va yiğilgan natijalar (qayta tekşirib)."""
    for k in ("offset", "owner", "next", "dizayn", "vaqt"):
        if k in old:
            st[k] = old[k]
    st["setup_day"] = now().date().isoformat()
    for it in old.get("items", []):
        if it.get("hisobot"):
            continue
        day = it["sana"]
        if day <= st["baseline"]["2026-11"]["as_of"]:
            audit(st, "migratsiya", f"{it['ism']} ({day}) — boşlanğiç qoldiq içida, qöşilmadi")
            continue
        m = {"chat": {"id": it.get("chat") or 0, "type": "supergroup"}, "message_id": it.get("mid") or 0,
             "date": int(it.get("t") or time.time()), "caption": it.get("manba", "")}
        ingest(st, m, notify=False)
    audit(st, "migratsiya", f"v2 dan ko'çirildi: {len(st['results'])} ta yozuv")
    return st


def save_state(st, msg="holat"):
    st["audit"] = st["audit"][-3000:]
    raw = json.dumps(st, ensure_ascii=False).encode()
    if STATE_KEY:
        raw = base64.urlsafe_b64decode(_fernet().encrypt(raw))   # ikkilik fayl: GitHub "maxfiy kalit" deb yanglişib bloklamasin
    tmp = STATE_FILE + ".tmp"
    open(tmp, "wb").write(raw)
    os.replace(tmp, STATE_FILE)
    if GIT_SYNC:
        subprocess.run(["git", "add", STATE_FILE], check=False)
        if subprocess.run(["git", "commit", "-q", "-m", msg], capture_output=True).returncode == 0:
            for _ in range(3):
                if subprocess.run(["git", "push", "-q"]).returncode == 0:
                    break
                subprocess.run(["git", "pull", "-q", "--rebase", "-X", "ours"])


def audit(st, tur, matn):
    st["audit"].append([now().isoformat(timespec="seconds"), tur, matn])


# ================================================================ telegram
SENT = []  # sinovda: yuborilganlar


def tg(method, **kw):
    if not TOKEN:  # sinov rejimi
        SENT.append((method, kw))
        return {"message_id": len(SENT)}
    files = kw.pop("files", None)
    for attempt in range(5):
        try:
            r = requests.post(f"{API}/{method}", data=kw if files else None,
                              json=None if files else kw, files=files, timeout=70)
            j = r.json()
            if j.get("ok"):
                return j["result"]
            if j.get("error_code") == 429:
                time.sleep(j.get("parameters", {}).get("retry_after", 5))
                continue
            print("TG xato", method, j.get("description"), file=sys.stderr)
            return None
        except requests.RequestException as e:
            print("tarmoq", e, file=sys.stderr)
            time.sleep(3 + attempt * 3)
    return None


def owners(st):
    """Egasi va u ruxsat bergan qöşimça akkauntlari — hammasiga bir xil maʼlumot boradi."""
    return ([st["owner"]] if st.get("owner") else []) + [x for x in st.get("extra_owners", []) if x != st.get("owner")]


def say(st, text):
    out = None
    for ch in owners(st):
        for i in range(0, len(text), 4000):
            r = tg("sendMessage", chat_id=ch, text=text[i:i + 4000])
            if ch == st.get("owner"):
                out = r
    return out


# ================================================================ postni tanib oliş
WORD = r"[A-ZÖĞŞÇ][\w'ʻ‘’`\-]+"
OTA = re.compile(r"(ovich|evich|ovna|evna|qizi|o['ʻ‘’`]?g['ʻ‘’`]?li|ugli)$", re.I)
FIELD = re.compile(r"^[^\w\n]*([\w'ʻ‘’` ]{2,40}?)[^\w\n]*[ \t]*[:;][ \t]*(.+)$", re.M)   # böş «Dars:» keyingi qatorni yutmasin
STOP = {"robototexnika", "texnologiya", "taekvondo", "kamon", "kamondan", "shaxmat", "şaxmat",
        "futbol", "gimnastika", "suziş", "suzish", "rus", "ingliz", "arab", "ona", "matematika",
        "musiqa", "rasm", "tasviriy", "boşlanğiç", "boshlang'ich", "fan", "fani", "tili", "sinf",
        "öqituvçisi", "o'qituvchisi", "maşğuloti", "mashg'uloti", "ustoz", "ustozi"}
STOP_N = {_norm(x) for x in STOP}


def split_name(s):
    s = (s or "").replace("İ", "I").replace("i̇", "i")          # turkça nuqtali İ (avtotuzatiş) -> I
    s = re.sub(r"\s+", " ", s.strip(" ,.-–—:«»\"'"))
    words = []
    for w in s.split(" "):                                       # «Bunyod-Ingliz tili» -> «Bunyod-» «Ingliz»
        head, sep, tail = w.partition("-")
        if sep and head and tail and (tail.lower().strip(",.") in STOP or _norm(tail).strip(",.") in STOP_N):
            words += [head + "-", tail]
        else:
            words.append(w)
    name = []
    for w in words:
        wc = w.strip(",.;:-–—")
        if not re.match(WORD + "$", wc) or wc.lower() in STOP or _norm(wc) in STOP_N or (wc.isupper() and len(wc) > 3):
            break
        if len(name) >= 2 and not OTA.search(wc):
            break
        name.append(wc)
        if w.endswith(("-", "–", "—", ",")) or len(name) == 3:
            break
    if len(name) < 2:
        return None, ""
    rest = " ".join(words[len(name):]).strip(" ,.-–—")
    return " ".join(name), rest


def name_key(name):
    return re.sub(r"[^a-z]", "", _norm(name))


HESH_RE = re.compile(r"(?<![\w#])#\w+")
HESH_FAN = {"Informatika": "Informatika_IT"}


def heshteg(s):
    """Yangi alifboda hesteg: böşliq -> «_», ʼ va boşqa belgilar olib taşlanadi."""
    s = re.sub(r"[ʼ'’‘`]", "", names.yangi((s or "").strip()))
    s = re.sub(r"\W+", "_", s).strip("_")
    return "#" + s if s else ""


def fan_nomi(fan):
    f = names.yangi((fan or "").strip())
    if _norm(f).startswith(("boshlan", "boslan")):
        return "Boşlanğiç"
    return f


def fan_heshteg(fan):
    f = fan_nomi(fan)
    if not f or f == "Fan aniqlanmagan":
        return ""
    return "#" + HESH_FAN[f] if f in HESH_FAN else heshteg(f)


def hesh_qator(r):
    """Izoh oxiriga: #Filial #Fan."""
    t = " ".join(x for x in (heshteg(r.get("filial")), fan_heshteg(fan_of(r))) if x)
    return ("\n\n" + t) if t else ""


def hesh_tozala(text):
    """Heşteglarni olib taşlaydi. Qiymat faqat heştegdan iborat bölsa («Filial: #Turkiston») — heşteg sözi qoladi.
    -> (matn, heştegdagi fan nomi yoki "")."""
    fils = {_norm(f) for f in FILIALLAR}
    fan = ""
    out = []
    for ln in text.split("\n"):
        for t in HESH_RE.findall(ln):
            w = t[1:].replace("_", " ")
            if _norm(w) not in fils and not fan:
                fan = w
        if ":" in ln:
            k, v = ln.split(":", 1)
            v2 = HESH_RE.sub("", v)
            if not v2.strip():
                v2 = " " + HESH_RE.sub(lambda m: m.group(0)[1:].replace("_", " "), v).strip()
            ln = k + ":" + v2
        else:
            ln = HESH_RE.sub("", ln)
        out.append(ln)
    return "\n".join(out), fan


def parse_post(text):
    """-> None (natija posti emas) yoki dict(ism, filial, maktab, fan, dars, tasdiq, sabab)"""
    if not text:
        return None
    text, hesh_fan = hesh_tozala(text)                    # «Filial: Samarqand #Samarqand» -> «Filial: Samarqand»
    low = _norm(text)
    if "nominatsiya" in low or "joriy natijalari" in low or "kunlik umumiy natijalar" in low or "rekord" in low:
        return None                                       # natija/eʼlon postlari — manba emas
    fields = [(k.strip(), v.strip()) for k, v in FIELD.findall(text)]
    f = {}
    for k, v in fields:
        nk = _norm(k)
        nk = "filial" if nk.startswith(("filial", "filal", "fillial")) else nk
        f.setdefault(nk, v)
    ism, fan = None, ""
    if "ustoz" in f:
        ism, fan = split_name(f["ustoz"])
    elif "ustozi" in f:                                    # «ustozi: Karimova Rözigul #Tikuvçilik»
        ism, fan = split_name(f["ustozi"])
        if not fan and hesh_fan:
            fan = hesh_fan.lower()
            fan = fan + (" sinf" if _norm(fan).startswith(("boshlan", "boslan")) else "") + " öqituvçisi"
    else:
        for k, v in fields:
            if _norm(k).endswith(("oqituvcisi", "oqituvchisi")):
                ism, _ = split_name(v)
                fan = k.lower()
                break
            if _norm(k).endswith(("ustozi", "ustoz")) and len(k.split()) >= 2:   # «Boşlanğiç ustozi: ...»
                ism, _ = split_name(v)
                fan = re.sub(r"\s*ustozi?$", "", k.strip(), flags=re.I).lower()
                fan = (fan + (" sinf" if _norm(fan).startswith("boshlan") or _norm(fan).startswith("boslan") else "") + " öqituvçisi")
                break
    if not ism and f.get("fan"):                          # «Fan: Ona tili ustozi: Ism Familiya»
        m_ = re.match(r"^(.{2,40}?)\s*(ustozi?|öqituvçisi|o['ʻ‘’`]?qituvchisi|oqituvchisi)\s*[:;—–-]\s*(.+)$", f["fan"], re.I)
        if m_:
            ism, _ = split_name(m_.group(3))
            fan = m_.group(1).strip().lower()
            fan = fan + (" sinf" if _norm(fan).startswith(("boshlan", "boslan")) else "") + " öqituvçisi"
    has_person = ism is not None or "ustoz" in f
    if not has_person and "filial" not in f:
        return None                                       # oddiy yozişma
    if not fan and f.get("fan"):
        fan = f"{f['fan'].lower()} fani öqituvçisi"
    fan = re.sub(r"^[-–—,\s]+", "", fan).strip()
    if fan and fan[0].isupper() and not fan.isupper():
        fan = fan[0].lower() + fan[1:]
    fil = find_filial(f.get("filial", "")) or find_filial(text)
    natija = next((v for k, v in f.items() if k.startswith("natija")), "")
    nn = _norm(natija)
    tasdiq = ("kun oqituvcisi" in nn or "kun oqituvchisi" in nn or
              ("25" in nn and "akadem" not in nn and "ball" in nn and natija != ""))
    sabab = []
    if not ism:
        sabab.append("ustoz ismi topilmadi")
    if not fil:
        sabab.append("filial topilmadi")
    if not natija:
        sabab.append("«Natija» qatori yöq — «Kun öqituvçisi» tasdiği yöq")
    elif not tasdiq:
        sabab.append(f"natija aniq emas: «{natija[:60]}»")
    return {"ism": ism, "filial": fil[0] if fil else None, "maktab": fil[1] if fil else None, "fan": fan,
            "dars": f.get("dars") or f.get("sinf") or "", "natija": natija, "tasdiq": tasdiq and not sabab,
            "sabab": "; ".join(sabab)}


# ================================================================ natijalar
def month_of(iso):
    return iso[:7]


def counted(st, month=None, filial=None, day=None, ism_n=None, packaged=False):
    out = []
    for r in st["results"]:
        if r["holat"] != "hisob":
            continue
        if packaged and r.get("paket") is None:
            continue
        if month and month_of(r["sana"]) != month:
            continue
        if filial and r["filial"] != filial:
            continue
        if day and r["sana"] != day:
            continue
        if ism_n and r["ism_n"] != ism_n:
            continue
        out.append(r)
    return out


def link(chat, mid):
    s = str(chat)
    return f"https://t.me/c/{s[4:]}/{mid}" if s.startswith("-100") else ""


def recheck_cap(st, r):
    """Oyiga 3 martalik çeklov: 4-natija tekşirişga."""
    if r["holat"] != "hisob" or not r["ism_n"]:
        return
    same = [x for x in counted(st, month_of(r["sana"]), ism_n=r["ism_n"]) if x["id"] != r["id"]]
    before = [x for x in same if (x["posted"], x["id"]) < (r["posted"], r["id"])]
    if len(before) >= CAP:
        r["holat"] = "tekshir"
        r["sabab"] = f"oyiga {CAP} martalik çeklovdan oşdi ({len(before) + 1}-natija)"


# ================================================================ dars videolari (guruhdan)
VID_MAX = 20 * 1024 * 1024          # Bot API getFile çegarasi


def note_video(st, m):
    """Guruhga tuşgan har bir videoni eslab qoladi (file_id, hajm, davomiylik, albom). True -> yangi video."""
    v = m.get("video") or m.get("animation")
    d = m.get("document")
    if not v and d and str(d.get("mime_type", "")).startswith("video/"):
        v = d
    if not v or not v.get("file_id"):
        return False
    g = st.setdefault("gvid", [])
    if any(x["chat"] == m["chat"]["id"] and x["mid"] == m["message_id"] for x in g):
        return False
    g.append({"chat": m["chat"]["id"], "mid": m["message_id"], "mg": m.get("media_group_id"),
              "from": (m.get("from") or {}).get("id"), "t": int(m.get("date") or 0), "fid": v["file_id"],
              "size": int(v.get("file_size") or 0), "dur": int(v.get("duration") or 0),
              "w": int(v.get("width") or 0), "h": int(v.get("height") or 0)})
    st["gvid"] = g[-400:]
    return True


def lesson_videos(st, r):
    """Natijaga tegişli dars videolari: şu xabar, şu albom yoki şu muallifning ±3 daqiqadagi videolari."""
    pt = int(dt.datetime.fromisoformat(r["posted"]).timestamp())
    out = []
    for x in st.get("gvid", []):
        if x["chat"] != r["chat"]:
            continue
        if x["mid"] == r["mid"] or (r.get("mg") and x.get("mg") == r.get("mg")) or \
                (r.get("from") and x.get("from") == r.get("from") and abs(x["t"] - pt) <= 180):
            out.append(x)
    return out


def pick_video(vs):
    """20 MB gaça bölgan, eng uzun (lekin 4 s dan uzun) videoni tanlaydi."""
    ok = [x for x in vs if 0 < x["size"] <= VID_MAX and x["dur"] >= 4] or [x for x in vs if 0 < x["size"] <= VID_MAX]
    return max(ok, key=lambda x: (x["dur"], x["size"])) if ok else None


def _ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def cut_clip(fid, out, sec=8, dur=0):
    """Videoni yuklab, örtasidan `sec` soniyalik kesim (720p, ovozsiz). True -> tayyor."""
    f = tg("getFile", file_id=fid)
    if not f or not TOKEN:
        return False
    src = out + ".src"
    with requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{f['file_path']}", stream=True, timeout=120) as rq:
        rq.raise_for_status()
        with open(src, "wb") as fh:
            for ch in rq.iter_content(1 << 16):
                fh.write(ch)
    try:
        dur = float(dur or 0)
        ss = max(0.0, dur / 2 - sec / 2) if dur > sec + 1 else 0.0
        tmp = out[:-4] + ".tmp.mp4"
        rc = subprocess.run([_ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", f"{ss:.2f}", "-i", src, "-t", str(sec),
                             "-vf", "scale='min(720,iw)':-2", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                             "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], capture_output=True, text=True)
        if rc.returncode != 0:
            print("kesim ffmpeg:", (rc.stderr or "")[-600:], flush=True)
        rc = rc.returncode
        if rc == 0:
            os.replace(tmp, out)
            return True
        return False
    finally:
        if os.path.exists(src):
            os.remove(src)


KESIM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kesim")


def kesim_tick(st):
    """Video namuna uçun: bugungi dastlabki 2 ta dars videosidan kesim olib, repoga (kesim/) joylaydi."""
    if st.get("kesim_v") != 2:                    # ffprobe'siz versiya: bugungilarni qayta urinib köradi
        st["kesim_v"], st["kesim_left"], st["kesim_done"] = 2, 2, []
    if st.setdefault("kesim_left", 2) <= 0:
        return False
    today = now().date().isoformat()
    done = st.setdefault("kesim_done", [])
    for r in st["results"]:
        if r["sana"] != today or r["id"] in done or r["holat"] == "bekor":
            continue
        vs = lesson_videos(st, r)
        if not vs:
            continue
        done.append(r["id"])
        v = pick_video(vs)
        if not v:
            audit(st, "kesim", f"#{r['id']}: videolar 20 MB dan katta ({len(vs)} ta)")
            return True
        os.makedirs(KESIM_DIR, exist_ok=True)
        out = os.path.join(KESIM_DIR, f"{r['id']}.mp4")
        try:
            ok = cut_clip(v["fid"], out, dur=v["dur"])
        except Exception:
            traceback.print_exc()
            ok = False
        if ok:
            st["kesim_left"] -= 1
            json.dump({"id": r["id"], "fan": r.get("fan"), "filial": r.get("filial"), "videolar": len(vs),
                       "dur": v["dur"], "size": v["size"]}, open(out[:-4] + ".json", "w"), ensure_ascii=False)
            if GIT_SYNC:
                subprocess.run(["git", "add", KESIM_DIR], check=False)
                subprocess.run(["git", "commit", "-q", "-m", f"kesim #{r['id']}"], capture_output=True)
        audit(st, "kesim", f"#{r['id']}: {'saqlandi' if ok else 'bölmadi'} ({len(vs)} ta video, {v['dur']} s, {v['size'] // 1024} KB)")
        return True
    return False


def ingest(st, m, notify=True, edited=False):
    """Guruh xabarini qayta işlaş. True -> holat özgardi."""
    text = m.get("text") or m.get("caption") or ""
    chat, mid = m["chat"]["id"], m["message_id"]
    media = None
    for k in ("video", "animation", "document", "video_note"):
        if k in m:
            media = m[k].get("file_unique_id")
    if "photo" in m and m["photo"]:
        media = m["photo"][-1].get("file_unique_id")
    noted = note_video(st, m) if not edited else False
    p = parse_post(text)
    old = next((r for r in st["results"] if r["chat"] == chat and r["mid"] == mid), None)
    if p is None:
        if noted and not old:
            return True
        if old and edited and old["holat"] != "bekor":    # tahrir natijani olib taşladi
            old["holat"], old["sabab"] = "bekor", "xabar tahrirlanib natija olib taşlandi"
            audit(st, "bekor", f"#{old['id']} {old['ism']}: tahrir")
            return True
        return False
    posted = dt.datetime.fromtimestamp(m["date"], TZ)
    if old:                                               # bir xabar qayta öqildi yoki tahrirlandi
        if not edited:
            return False
        before = (old["ism"], old["filial"], old["holat"])
        old.update(ism=p["ism"], ism_n=name_key(p["ism"] or ""), filial=p["filial"], maktab=p["maktab"],
                   fan=p["fan"], dars=p["dars"], natija=p["natija"], matn=text[:600])
        if old["holat"] != "bekor":
            old["holat"] = "hisob" if p["tasdiq"] else "tekshir"
            old["sabab"] = p["sabab"]
            recheck_cap(st, old)
        if (old["ism"], old["filial"]) != before[:2]:
            apply_check(st, old, force=True)
            if notify:
                live_ism(st, old)
        if (old["ism"], old["filial"], old["holat"]) != before:
            audit(st, "tahrir", f"#{old['id']}: {before} -> {(old['ism'], old['filial'], old['holat'])}")
            return True
        return False
    if media and any(r.get("media") == media and r["holat"] != "bekor" for r in st["results"]):
        audit(st, "nusxa", f"xabar {mid}: shu media avval qayd etilgan — qöşilmadi")
        return False
    st["rid"] += 1
    r = {"id": st["rid"], "chat": chat, "mid": mid, "link": link(chat, mid), "media": media,
         "posted": posted.isoformat(timespec="seconds"), "sana": kun_sanasi(st, posted).isoformat(),
         "ism": p["ism"], "ism_n": name_key(p["ism"] or ""), "filial": p["filial"], "maktab": p["maktab"],
         "fan": p["fan"], "dars": p["dars"], "natija": p["natija"], "matn": text[:600],
         "holat": "hisob" if p["tasdiq"] else "tekshir", "sabab": p["sabab"],
         "forward": bool(m.get("forward_origin") or m.get("forward_date")),
         "paket": None, "cert": None, "cert_sent": False, "tuzatildi": False,
         "author": author_of(m), "mg": m.get("media_group_id"), "from": (m.get("from") or {}).get("id")}
    base = st["baseline"].get(month_of(r["sana"]))
    if base and r["sana"] <= base["as_of"]:
        r["holat"], r["sabab"] = "bekor", f"{base['as_of']} gaça boşlanğiç qoldiq içida — qayta qöşilmaydi"
    if r["holat"] == "hisob":
        dup = [x for x in counted(st, day=r["sana"], ism_n=r["ism_n"])]
        if r["forward"] and dup:
            r["holat"], r["sabab"] = "tekshir", "şubhali takror: uzatilgan xabar, şu kuni şu ustoz bor"
        elif any(x.get("dars") and _norm(x["dars"]) == _norm(r["dars"]) for x in dup):
            r["holat"], r["sabab"] = "tekshir", "şubhali takror: şu kuni şu ustozning aynan şu darsi bor"
        recheck_cap(st, r)
    st["results"].append(r)
    apply_check(st, r)
    takror_check(st, r)
    audit(st, "yangi", f"#{r['id']} {r['ism']} | {r['filial']} | {r['holat']} {r['sabab']} | ism: {r['nc']['holat']}")
    if notify:
        live_ism(st, r)
    if notify and r["holat"] == "tekshir":
        say(st, f"⚠️ Tekşiriş kutilmoqda #{r['id']}\n{r['ism'] or '—'} · {r['filial'] or '—'}\nSabab: {r['sabab']}\n"
                f"{r['link']}\n\nTasdiqlaş: /tasdiq {r['id']}   Bekor: /bekor {r['id']}\n"
                f"Tuzatiş: /tuzat {r['id']} Familiya Ism; Filial; fan")
    return True


# ================================================================ hisoblar
def xodimlar(st, month):
    """Şu oy uçun amaldagi öqituvçilar soni (oy boşidagi versiya)."""
    first = f"{month}-01"
    cur = None
    for v in sorted(st["xodim_v"], key=lambda v: v["from"]):
        if v["from"] <= first or cur is None:
            cur = v["counts"]
    return cur


def month_counts(st, month, packaged=False, upto=None):
    base = st["baseline"].get(month)
    by = {f: (base["by"].get(f, 0) if base else 0) for f in FILIALLAR}
    for r in counted(st, month, packaged=packaged):
        if base and r["sana"] <= base["as_of"]:
            continue
        if upto and r["sana"] > upto:          # «X-sana holatiga» — undan keyingilar kirmaydi
            continue
        by[r["filial"]] = by.get(r["filial"], 0) + 1
    return by


def day_counts(st, iso, packaged=False):
    if iso in st["archive_day"]:
        return dict(st["archive_day"][iso])
    by = {f: 0 for f in FILIALLAR}
    for r in counted(st, day=iso, packaged=packaged):
        by[r["filial"]] += 1
    return by


def known_days(st):
    days = set(st["archive_day"]) | {r["sana"] for r in counted(st)}
    return sorted(days)


def ranking(st, month, packaged=False, upto=None):
    cnt = month_counts(st, month, packaged, upto)
    xod = xodimlar(st, month)
    frac = {f: Fraction(cnt[f], xod[f]) for f in FILIALLAR}
    prev = {f: i for i, f in enumerate(st.get("order") or FILIALLAR)}
    order = sorted(FILIALLAR, key=lambda f: (-frac[f], prev.get(f, 9)))
    ranks, last, lastr = {}, None, 0
    for i, f in enumerate(order, 1):
        if frac[f] != last:
            lastr, last = i, frac[f]
        ranks[f] = lastr
    return order, ranks, frac, cnt, xod


def pct1(fr):
    return f"{float(fr) * 100:.1f}".replace(".", ",")


def pct4(fr):
    return f"{float(fr) * 100:.4f}".replace(".", ",")


MEDAL = {1: "🥇", 2: "🥈", 3: "🥉", 4: "4️⃣", 5: "5️⃣", 6: "6️⃣", 7: "7️⃣"}


def rating_msg(st, day, today_by, late_note=""):
    month = day.isoformat()[:7]
    order, ranks, frac, cnt, xod = ranking(st, month, upto=day.isoformat())
    L = [f"🏆 FILIALLAR KESIMIDAGI {OY[day.month - 1].upper()} OYI JORIY NATIJALARI", "",
         f"📅 {sana_txt(day)} holatiga — foizlar böyiça umumiy reyting", ""]
    for a, b in zip(order, order[1:]):
        if pct1(frac[a]) == pct1(frac[b]) and frac[a] != frac[b]:
            L += [f"{a} va {b}ning yaxlitlangan natijasi bir xil — {pct1(frac[a])}%. Aniq hisobda {a} {pct4(frac[a])}%, "
                  f"{b} {pct4(frac[b])}% bölgani uçun {a} oldinda.", ""]
        elif frac[a] == frac[b]:
            L += [f"{a} va {b}ning natijasi aniq teng — ikkalasi {ranks[a]}-örinda.", ""]
    for f in order:
        b = today_by.get(f, 0)
        L += [f"{MEDAL[ranks[f]]} {f} maktabi — {pct1(frac[f])}%",
              f"{xod[f]} nafar öqituvçi böyiça {cnt[f]} ta “Kun öqituvçisi” natijasi",
              f"📈 Bugungi natija: +{b} ta" if b else "Bugungi natija: 0 ta", ""]
    jt, jm = sum(today_by.values()), sum(cnt.values())
    L.append(f"📎 Eslatma: {sana_txt(day)} kuni jami {jt} ta yangi “Kun öqituvçisi” natijasi qayd etildi. "
             f"{OY[day.month - 1].capitalize()} oyi böyiça umumiy hisob {jm} taga yetdi.")
    if late_note:
        L += ["", late_note]
    old = st.get("ranks", {})
    up = [f"{f} {ranks[f]}-öringa" for f in order if old.get(f) and ranks[f] < old[f]]
    dn = [f"{f} {ranks[f]}-öringa" for f in order if old.get(f) and ranks[f] > old[f]]
    parts = []
    if up:
        parts.append(", ".join(up) + " kötarildi.")
    if dn:
        parts.append(", ".join(dn) + " tuşdi.")
    if parts:
        L += ["", "📊 Reytingdagi özgarişlar: " + " ".join(parts)]
    return "\n".join(L), order, ranks


def counts_msg(by):
    return "\n".join(f"{f}: {by.get(f, 0)} ta" for f in FILIALLAR)


# ================================================================ rekordlar
def records_state(st, upto):
    """Yuborilgan (paketga kirgan) natijalar böyiça rekord holati (taqqoslaş uçun)."""
    days = {}
    for iso in known_days(st):
        if iso <= upto.isoformat():
            days[iso] = day_counts(st, iso, packaged=True)
    sysd = dict(st["extra_system_day"])
    for iso, by in days.items():
        sysd[iso] = sum(by.values())
    top_sys = sorted(sysd.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    br = [list(x) for x in st["extra_branch_day"]]
    for iso, by in days.items():
        for f, n in by.items():
            if n > 0:
                br.append([f, n, iso])
    br.sort(key=lambda r: (-r[1], r[2]))
    cut = br[4][1] if len(br) >= 5 else 0
    top_br = [r for r in br if r[1] >= cut]
    # oylik Top-10: arxiv + joriy oy (bir filial-oy bitta yozuv)
    month = upto.isoformat()[:7]
    order, ranks, frac, cnt, xod = ranking(st, month, packaged=True)
    ent = {(f, ym): [f, p, ym, y, False] for f, p, ym, y in st["monthly_hist"]}
    yil = f"{upto.year}–{upto.year + 1}" if upto.month >= 9 else f"{upto.year - 1}–{upto.year}"
    for f in FILIALLAR:
        ent[(f, month)] = [f, round(float(frac[f]) * 100, 4), month, yil, True]
    top10 = sorted(ent.values(), key=lambda e: -e[1])[:10]
    best = {}
    for f, p, ym, y, cur in ent.values():
        if f not in best or p > best[f][1]:
            best[f] = [f, p, ym, y, cur]
    return {"top_sys": top_sys, "top_br": top_br, "top10": [[e[0], round(e[1], 1), e[2], e[3], e[4]] for e in top10],
            "best": {f: [b[0], round(b[1], 1), b[2], b[3], b[4]] for f, b in best.items()},
            "milest": {f: [m for m in (100, 200, 300) if frac[f] * 100 >= m] for f in FILIALLAR}, "month": month}


def ym_txt(ym, yil=None):
    y, m = ym.split("-")
    return f"{OY[int(m) - 1]}, {yil}" if yil else f"{OY[int(m) - 1]} {y}"


def record_posts(st, day):
    """Faqat özgargan rekordlar haqida bitta yaxlit post."""
    old, new = st["rec_snap"], records_state(st, day)
    parts = []
    if old and new["top_sys"] != old["top_sys"]:
        o1 = old["top_sys"][0] if old["top_sys"] else None
        n1 = new["top_sys"][0]
        if o1 and n1[1] > o1[1] and n1[0] != o1[0]:
            parts.append(f"🏆 YANGI KUNLIK REKORD!\n\nBugun barça filiallar böyiça {n1[1]} ta “Kun öqituvçisi” natijasi qayd etildi.\n\n"
                         f"Avvalgi rekord: {o1[1]} ta — {sana_txt(D(o1[0]), True)}.\nYangi rekord: {n1[1]} ta — {sana_txt(D(n1[0]), True)}.\n"
                         f"Ösiş: +{n1[1] - o1[1]} ta.")
        else:
            parts.append("📊 UMUMIY KUNLIK TOP-5 (mavjud tasdiqlangan arxiv böyiça)\n\n" +
                         "\n".join(f"{i}. {sana_txt(D(k), True)} — {v} ta" for i, (k, v) in enumerate(new["top_sys"], 1)))
    if old and new["top_br"] != old["top_br"]:
        L = ["🎖 BIR FILIALNING BIR KUNLIK TOP-5 (mavjud tasdiqlangan arxiv böyiça)", ""]
        for f, n, iso in new["top_br"]:
            rk = 1 + sum(1 for x in new["top_br"] if x[1] > n)
            L.append(f"{rk}. {f} — {n} ta — {sana_txt(D(iso), True)}")
        if len(new["top_br"]) > 5:
            L += ["", "Teng natijalar sababli röyxatda 5 tadan köp yozuv bor."]
        parts.append("\n".join(L))
    if old and new["top10"] != old["top10"] and any(e[4] for e in new["top10"]):
        L = ["📈 TARIXIY OYLIK TOP-10", ""]
        for i, (f, p, ym, y, cur) in enumerate(new["top10"], 1):
            s = f"{i}. {f} — {str(p).replace('.', ',')}% — {ym_txt(ym, y)}"
            L.append(f"<b>{s} (joriy natija, oy yakunlanmagan)</b>" if cur else s)
        parts.append("\n".join(L))
    if old:
        for f in FILIALLAR:
            ob, nb = old["best"].get(f), new["best"].get(f)
            if nb and nb[4] and ob and nb[1] > ob[1] and not ob[4]:
                parts.append(f"⭐️ {f}: şaxsiy oylik rekord yangilandi — {str(nb[1]).replace('.', ',')}% "
                             f"(avvalgi: {str(ob[1]).replace('.', ',')}%, {ym_txt(ob[2], ob[3])}). Joriy natija, oy yakunlanmagan.")
        for f in FILIALLAR:
            om = set(old["milest"].get(f, [])) if old.get("month") == new["month"] else set()
            for mm in new["milest"][f]:
                key = f"{new['month']}|{f}"
                if mm not in om and mm not in st["milestones"].get(key, []):
                    parts.append(f"🎯 {f}: {OY[day.month - 1]} oyida natijalar nisbati {mm}% marrasidan birinçi marta ötdi.")
                    st["milestones"].setdefault(key, []).append(mm)
    return parts, new


# ================================================================ paket
def pending_for_package(st):
    return [r for r in st["results"] if r["holat"] == "hisob" and (r["paket"] is None or r.get("tuzatildi"))]


def build_package(st, day):
    new = pending_for_package(st)
    today = day.isoformat()
    if not new and not any(r["sana"] == today and r["holat"] == "hisob" for r in st["results"]):
        return None              # bugun hech kim yöq (taşakkurnomalar 20 daqiqalik tartibda ketgan bölsa ham yakun çiqadi)
    by_today = day_counts(st, today)
    late = [r for r in new if r["sana"] < today and r["paket"] is None]
    late_note = ""
    if late:
        g = {}
        for r in late:
            g.setdefault(r["sana"], {}).setdefault(r["filial"], 0)
            g[r["sana"]][r["filial"]] += 1
        late_note = "⏱ Keçikkan qöşimça: " + "; ".join(
            f"{sana_txt(D(s))} hisobiga " + ", ".join(f"{f} +{n} ta" for f, n in fs.items()) for s, fs in sorted(g.items()))
    r1, order, ranks = rating_msg(st, day, by_today, late_note)
    r2 = counts_msg(by_today)
    # taşakkurnomalar tartibi: kunlik son kamayiş, teng bölsa oylik örin
    dcount = {}
    for r in new:
        dcount[r["filial"]] = dcount.get(r["filial"], 0) + 1
    allc = sorted(new, key=lambda r: (-dcount[r["filial"]], ranks.get(r["filial"], 9), r["posted"], r["id"]))
    certs = [r for r in allc if not held(r)]
    hold = [r for r in allc if held(r)]
    return {"rating": r1, "counts": r2, "certs": certs, "held": hold, "order": order, "ranks": ranks}


DEK_FROM = dt.date(2026, 12, 1)          # tasdiqlangan B3 dizayn şu kundan


def cert_jpg(st, r, ism, n):
    """Taşakkurnoma JPG baytlari: dekabrdan B3 (dek.py), undan oldingilari eski qolip (render2)."""
    sana = D(r["sana"])
    if sana < DEK_FROM:
        img = render2.render(st.get("dizayn", "v3"), r["maktab"], ism, n, sana, r["filial"])
        return img.getvalue() if hasattr(img, "getvalue") else img
    k, oy = _tkey(ism), r["sana"][:7]
    nth = 1 + len({c["n"] for c in st["certs"] if c["n"] != n and c.get("ism") and c["sana"][:7] == oy
                   and _tkey(c["ism"]) == k and c["n"] < n})
    rec = next((c for c in st["certs"] if c["n"] == n and c.get("ts")), None)
    vaqt = dt.datetime.fromisoformat(rec["ts"]) if rec else now()
    return dek.render(ism, fan_text(r), r["filial"], n, sana, r["maktab"], nth, vaqt)


def fan_text(r):
    fan = names.yangi(fan_of(r))
    if dek.fan_icons.key_of(fan) == "boshlangich":
        return "Boşlanğiç sinf öqituvçisi"
    if fan == "Fan aniqlanmagan":
        return "Öqituvçi"
    return f"{fan} öqituvçisi"


def tabrik_video(st, r, n, ism, data):
    """Dekabrdan: tasdiqlangan tabrik videosi v4 (monitoring izohi, şam -> nur -> barg, yangi musiqa).
    Video hеç qayerda saqlanmaydi — faqat Telegram orqali yuboriladi. Bölmasa — None."""
    try:
        izoh = ((r.get("izoh_m") or {}).get("t") or "").strip()
        box = {}

        def go():
            box["v"] = tabrik4.render(ism, fan_text(r), r["filial"], n, data, izoh, D(r["sana"]), r["maktab"])
        th = threading.Thread(target=go, daemon=True)
        th.start(); th.join(960)
        if th.is_alive() or not box.get("v"):
            print(f"tabrik4 #{n}: tayyor bölmadi, videosiz yuboriladi", flush=True)
            return None
        r["vid4"] = True
        audit(st, "video", f"#{r['id']} № {n}: tabrik videosi v4")
        return box["v"]
    except Exception:
        traceback.print_exc()
        return None


QAYTA_KUN = "2026-12-01"


def dek_reset(st):
    """Bir martalik: dekabr reytingi noldan. Noyabr yakuniy foizlari oylik tarixga (Top-10 rekordlar) yoziladi,
    oldingi oy örinlari tozalanadi — «özgarişlar» dekabr içida hisoblanadi."""
    if st.get("dek_reset"):
        return False
    order, ranks, frac, cnt, xod = ranking(st, "2026-11")
    have = {(h[0], h[2]) for h in st["monthly_hist"]}
    for f in FILIALLAR:
        if (f, "2026-11") not in have:
            st["monthly_hist"].append([f, round(float(frac[f]) * 100, 1), "2026-11", "2026–2027"])
    st["ranks"], st["order"] = {}, []
    st["dek_reset"] = now().isoformat(timespec="seconds")
    audit(st, "reyting", "Dekabr reytingi noldan boşlandi; noyabr yakunlari oylik tarixga yozildi: " +
          ", ".join(f"{f} {round(float(frac[f]) * 100, 1)}%" for f in order))
    save_state(st, "dekabr reytingi noldan")
    return True


def qayta_tick(st):
    """Bugun (1-dekabr) eski formatda ketgan Kun ustozlariga — yangi taşakkurnoma + v4 tabrik videosi (bittadan)."""
    for r in st["results"]:
        if r["sana"] != QAYTA_KUN or not r.get("cert_sent") or not r.get("cert") or r.get("vid4") or r["holat"] != "hisob":
            continue
        qn = st.setdefault("qayta_n", {})
        if qn.get(str(r["id"]), 0) >= 2:          # videosiz ketganlar bir marta qayta urinib köriladi
            continue
        qn[str(r["id"])] = qn.get(str(r["id"]), 0) + 1
        save_state(st, f"qayta #{r['id']}")
        n, ism = r["cert"], cname(r)
        try:
            data = cert_jpg(st, r, ism, n)
            vid = tabrik_video(st, r, n, ism, data)
            cap = "🎬 YANGI FORMAT · TABRIK VIDEOSI\n" + st["izoh"].format(ism=ism, filial=r["filial"], fan=r["fan"],
                                                                         raqam=f"{n:04d}", sana=sana_txt(D(r["sana"]))) + hesh_qator(r)
            ok = None
            for ch in owners(st):
                res = send_album(ch, cap, n, data, vid) if vid else None
                if not res:
                    res = tg("sendDocument", chat_id=ch, caption=cap[:1024],
                             files={"document": (f"Kun öqituvçisi {n}.jpg", data, "image/jpeg")})
                ok = ok or res
            audit(st, "qayta", f"#{r['id']} № {n}: yangi format {'yuborildi' if ok else 'XATO'}{'' if vid else ' (videosiz)'}")
        except Exception:
            traceback.print_exc()
            audit(st, "qayta", f"#{r['id']}: xato")
        return True
    return False


_clean_t = [0.0]


def outbox_clean(st):
    """Şaxsiy outbox: yuborib bölingan fayllar (rasm, video, izoh) repodan öçiriladi — xotira tölmaydi.
    Bir martalik: dars lavhalari (kesim/) ham öçiriladi."""
    if not GIT_SYNC or time.time() - _clean_t[0] < 1800:
        return False
    _clean_t[0] = time.time()
    rm = []
    kd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kesim")
    if os.path.isdir(kd):
        rm.append(kd)
    sh = os.path.join(OUTBOX, "shaxsiy")
    sent = st.get("outbox_sent", [])
    if os.path.isdir(sh):
        for fn in sorted(os.listdir(sh)):
            low = fn.lower()
            if not low.endswith((".jpg", ".jpeg", ".png", ".pdf", ".mp4")) or low.endswith("_alb.mp4"):
                continue
            done = any(k.startswith(f"shaxsiy|{fn}|") or k.startswith(f"shaxsiy|alb|{fn}|") for k in sent)
            if not done:
                continue
            base = os.path.join(sh, fn.rsplit(".", 1)[0])
            rm += [x for x in (os.path.join(sh, fn), base + ".txt", base + ".mp4" if low.endswith("_alb.jpg") else None)
                   if x and os.path.exists(x)]
    if not rm:
        return False
    subprocess.run(["git", "rm", "-r", "-q", "--"] + rm, capture_output=True)
    for x in rm:
        if os.path.isdir(x):
            shutil.rmtree(x, ignore_errors=True)
        elif os.path.exists(x):
            os.remove(x)
    subprocess.run(["git", "commit", "-q", "-m", f"outbox tozalandi ({len(rm)} ta)"], capture_output=True)
    audit(st, "tozalash", f"{len(rm)} ta yuborilgan fayl repodan öçirildi")
    return True


def story_video(st, r, n, ism, data):
    """Dekabrdan: tasdiqlangan story video (9:16). Dars lavhasi guruhdagi videodan kesiladi. Bölmasa — None."""
    import tempfile
    tmp = tempfile.mkdtemp(prefix="lavha_")
    clip = None
    try:
        v = pick_video(lesson_videos(st, r))
        if v:
            try:
                c = os.path.join(tmp, "c.mp4")
                if cut_clip(v["fid"], c, sec=8, dur=v["dur"]):
                    clip = c
            except Exception:
                traceback.print_exc()
        sana = D(r["sana"])
        natija = (r.get("natija") or "").replace("“", "«").replace("”", "»").replace('"', "")
        dars = re.sub(r"\s+", " ", (r.get("dars") or "")).strip()
        box = {}

        def go():
            box["v"] = story.render(ism, fan_text(r), r["filial"], n, data, clip, dars, natija,
                                    OY[sana.month - 1].upper(), sana.year, r["maktab"])
        th = threading.Thread(target=go, daemon=True)
        th.start(); th.join(600)
        if th.is_alive():
            print(f"story #{n}: vaqt tugadi, videosiz yuboriladi", flush=True)
            return None
        audit(st, "video", f"#{r['id']} № {n}: story video ({'dars lavhasi bilan' if clip else 'lavhasiz'})")
        return box.get("v")
    except Exception:
        traceback.print_exc()
        return None
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def site_key(st, r, ism):
    return f"{'dek-b3' if D(r['sana']) >= DEK_FROM else st.get('dizayn')}|{ism}|{r['filial']}"


def render_cert(st, r):
    v = st.get("dizayn", "v3")
    if not os.path.exists(os.path.join(render2.TPL, f"{v}_{r['maktab']}.png")):
        v = "v3"
    return render2.render(v, r["maktab"], r["ism"], r["cert"], D(r["sana"]), r["filial"])


def send_package(st, day, tur="yakuniy", sinov=False):
    key = f"{day.isoformat()}|{tur}"
    pk = build_package(st, day)
    if pk is None:
        return False
    rec_parts, rec_new = [], None
    pref = "🧪 SINOV — haqiqiy hisobga qöşilmaydi\n\n" if sinov else ""
    if not sinov:
        # raqamlar va paket yozuvi yuborişdan OLDIN saqlanadi (takror yuborilmasin)
        used = {c["n"] for c in st["certs"]}
        for r in pk["certs"]:
            if r["cert"] is None:
                n = st["next"]
                while n in used:
                    n += 1
                r["cert"], st["next"] = n, n + 1
                used.add(n)
            r["paket"] = key
        for r in pk["held"]:
            r["paket"] = key
        st["packages"][key] = {"ts": now().isoformat(timespec="seconds"), "ids": [r["id"] for r in pk["certs"]],
                               "steps": []}
        st["order"], st["ranks"] = pk["order"], pk["ranks"]
        rec_parts, rec_new = record_posts(st, day)
        st["packages"][key]["rec"] = rec_parts
        save_state(st, f"paket {key}")
    steps = st["packages"].get(key, {"steps": []})["steps"] if not sinov else []
    def mark(x):
        steps.append(x)
        if not sinov:
            st["packages"][key]["steps"] = steps
            save_state(st, f"paket {key} {x}")
    if "rating" not in steps:
        say(st, pref + pk["rating"]); mark("rating")
    if "counts" not in steps:
        say(st, (pref + pk["counts"]) if sinov else pk["counts"]); mark("counts")
    for r in pk["certs"]:
        if not sinov and r["cert_sent"]:
            continue
        n = r["cert"] if r["cert"] is not None else 0
        send_cert(st, r, n, key, sinov=sinov)
        if not sinov:
            save_state(st, f"taşakkurnoma {n}")
        time.sleep(0.5)
    if "royxat" not in steps:
        lm = day_list_msg(st, day)
        if lm:
            say(st, (pref if sinov else "") + lm)
        mark("royxat")
    if pk["held"] and "held" not in steps:
        say(st, (pref if sinov else "") + f"⏳ {len(pk['held'])} ta taşakkurnoma ism tasdiğini kutmoqda "
            f"({'RegMon guruhida' if st.get('regmon') else 'sizga'} savol yuborilgan). Qaror bölişi bilan şu yerga keladi:\n" +
            "\n".join(f"#{r['id']} {r['ism']} — {r['filial'] or '—'}" for r in pk["held"]))
        steps.append("held")
    if rec_parts and "records" not in steps:
        import html as _h
        body = "\n\n".join(rec_parts)
        body = _h.escape(body).replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")
        for ch in owners(st):
            tg("sendMessage", chat_id=ch, text=body[:4000], parse_mode="HTML")
        steps.append("records")
    if not sinov:
        st["rec_snap"] = rec_new
        st["packages"][key]["steps"] = steps
        audit(st, "paket", f"{key}: {len(pk['certs'])} ta taşakkurnoma")
        save_state(st, f"paket {key} yuborildi")
    return True


def resend_certs(st):
    """Qayta işga tuşganda: paketga kirgan, lekin fayli yuborilmay qolgan taşakkurnomalar."""
    left = [r for r in st["results"] if r["holat"] == "hisob" and r.get("paket") and not r["cert_sent"] and r["cert"]
            and not held(r)]
    for r in left:
        send_cert(st, r, r["cert"], r["paket"])
    if left:
        save_state(st, "qolgan taşakkurnomalar")


def kun_sanasi(st, t):
    """Kun yakuni — st["vaqt"] (18:00). Undan keyin çiqqan natija ertangi kunga qöşiladi."""
    h, mi = map(int, kun_vaqti(st, t.date().isoformat()).split(":"))
    d = (t + dt.timedelta(days=1)).date() if (t.hour, t.minute) >= (h, mi) else t.date()
    while d.weekday() == 6:                      # yakşanba — dam olişi, keyingi iş kuniga
        d += dt.timedelta(days=1)
    return d


def kun_vaqti(st, iso):
    """Kun yakuni (paket) vaqti: odatda st["vaqt"]; egasi kunni erta yopsa — vaqt_kun[iso]."""
    return (st.get("vaqt_kun") or {}).get(iso) or st.get("vaqt", "18:00")


def ish_kuni(t):
    """Yakşanbadan boşqa hamma kun."""
    return t.weekday() != 6


def run_deadline(start_ts, run_seconds):
    """Navbat 16:50–18:20 oralig'ida tugamasin: unda 16:45 da tugaydi (keyingisi 17:00 gaça tayyor böladi)."""
    if not run_seconds:
        return None
    end = start_ts + run_seconds
    e = dt.datetime.fromtimestamp(end, TZ)
    if (16, 50) <= (e.hour, e.minute) < (18, 20):
        cut = e.replace(hour=16, minute=45, second=0, microsecond=0).timestamp()
        if cut - start_ts > 1800:
            return cut
    return end


def schedule_tick(st, t):
    """17:00/18:00 jadvali. Har bir paket bir marta."""
    today = t.date().isoformat()
    hm = (t.hour, t.minute)
    h, mi = map(int, kun_vaqti(st, today).split(":"))
    iv = st.get("ism_kun", {}).get(today) or st.get("ism_vaqt", "17:45")
    if hm >= tuple(map(int, iv.split(":"))) and f"{today}|ismlar" not in st["packages"]:
        st["packages"][f"{today}|ismlar"] = {"ts": t.isoformat(), "ids": [], "steps": []}
        ism_report(st, t.date())
        st["ism_live"] = today
        did = True
    else:
        did = False
    tv = tuple(map(int, st.get("ism_vaqt", "17:45").split(":")))
    if hm >= tv and f"{today}|tahrir_hisobot" not in st["packages"] and st["tahrir_q"].get(today):
        st["packages"][f"{today}|tahrir_hisobot"] = {"ts": t.isoformat(), "ids": [], "steps": []}
        tahrir_owner_report(st, t.date())
        did = True
    if st.get("setup_day") == today:
        if hm >= (17, 0) and f"{today}|dastlabki" not in st["packages"] and hm < (h, mi):
            if send_package(st, t.date(), "dastlabki"):
                return True
            st["packages"][f"{today}|dastlabki"] = {"ts": t.isoformat(), "ids": [], "steps": ["boş"]}
            return True
    if hm >= (h, mi) and f"{today}|yakuniy" not in st["packages"]:
        if not send_package(st, t.date(), "yakuniy"):
            st["packages"][f"{today}|yakuniy"] = {"ts": t.isoformat(), "ids": [], "steps": ["boş"]}
        return True
    return did


# ================================================================ ismlar tekşiruvi (rasmiy röyxat)
USTOZ_KUTISH = 20 * 60   # guruhda e'lon qilinganidan 20 daqiqa keyin


def ustoz_tick(st, t):
    """Har bir ustoz: e'londan 20 daqiqa ötib — ism tekşiruvi, keyin taşakkurnoma + video bitta albomda."""
    today = t.date().isoformat()
    if f"{today}|yakuniy" in st["packages"]:
        return False
    h, mi = map(int, kun_vaqti(st, today).split(":"))
    if (t.hour, t.minute) >= (h, mi):
        return False
    for r in sorted(st["results"], key=lambda x: (x["posted"], x["id"])):
        if r["sana"] != today or r["holat"] != "hisob" or r.get("paket") or r["cert_sent"]:
            continue
        if (t - dt.datetime.fromisoformat(r["posted"])).total_seconds() < USTOZ_KUTISH:
            continue
        if not (r.get("nc") or {}).get("qaror"):
            apply_check(st, r)
        if held(r):
            if not r["nc"].get("xabar"):
                post_question(st, r)
                audit(st, "ustoz-savol", f"#{r['id']} {r['ism']}: röyxatda topilmadi — RegMon'ga savol")
                return True
            continue
        r["paket"] = f"{today}|ustoz"
        save_state(st, f"ustoz #{r['id']}")
        deliver_now(st, r)
        audit(st, "ustoz", f"#{r['id']} {cname(r)}: taşakkurnoma + video yuborildi (№ {r['cert']})")
        return True
    return False


def held(r):
    nc = r.get("nc")
    return bool(nc) and nc["holat"] in ("savol", "yoq") and not nc.get("qaror")


def cname(r):
    """Taşakkurnomadagi ism: tasdiqlangan rasmiy şakl (yangi alifboda)."""
    return r.get("ism_r") or names.yangi(r["ism"] or "")


VIDEO_ON = bool(os.environ.get("BOT_TOKEN")) and os.environ.get("VIDEO", "1") == "1"


def _tkey(ism):
    return " ".join(sorted(izoh_mod._n(ism).split()[:2]))


def set_izoh(st, r, n, ism):
    """Monitoring bölimining samimiy izohi — bir marta yoziladi va saqlanadi (sayt, video va albomda bir xil)."""
    if r.get("izoh_m"):
        return
    try:
        k = _tkey(ism)
        avval = {c["n"] for c in st["certs"] if c["n"] != n and c.get("ism") and _tkey(c["ism"]) == k}
        nth = len(avval) + 1
        used = st.setdefault("izoh_used", {}).setdefault(k, [])
        t, imzo, keys = izoh_mod.yoz(ism, r.get("matn") or "", fan_of(r), n, nth, used)
        r["izoh_m"] = {"t": t, "imzo": imzo, "nth": nth}
        used.extend(x for x in keys if x not in used)
    except Exception:
        traceback.print_exc()


def make_video(st, r, n, ism, data):
    """Taşakkurnoma tabrik videosi (saytdagi bilan bir xil). Bölmasa — None."""
    if not VIDEO_ON:
        return None
    if D(r["sana"]) >= DEK_FROM:
        return tabrik_video(st, r, n, ism, data)
    try:
        import video
        if not websayt.ready(GIT_SYNC):
            return None
        websayt.put_image(n, data)
        ents, _ = site_entries(st)
        e = {"n": n, "ism": ism, "filial": r["filial"], "fan": names.yangi(fan_of(r)), "sana": r["sana"],
             "maktab": r["maktab"], "img": f"c/{n:04d}.jpg", "thumb": f"c/{n:04d}_t.jpg"}
        if r.get("izoh_m"):
            e["izoh"], e["imzo"] = r["izoh_m"]["t"], r["izoh_m"]["imzo"]
        ents = [x for x in ents if x["n"] != n] + [e]
        box = {}
        th = threading.Thread(target=lambda: box.setdefault("v", video.render(websayt.DIR, n, ents)), daemon=True)
        th.start()
        th.join(600)                              # 10 daqiqadan oşsa — videosiz, faqat taşakkurnoma
        if th.is_alive():
            print(f"video #{n}: vaqt tugadi, videosiz yuboriladi", flush=True)
            return None
        return box.get("v")
    except Exception:
        traceback.print_exc()
        return None


def send_album(ch, cap, n, data, vid):
    """Taşakkurnoma (JPG fayl, asl sifat) va video (MP4 fayl) — bitta albomda, bitta izoh bilan."""
    media = [{"type": "document", "media": "attach://cert"},
             {"type": "document", "media": "attach://vid", "caption": cap[:1024]}]
    return tg("sendMediaGroup", chat_id=ch, media=json.dumps(media, ensure_ascii=False),
              files={"cert": (f"Kun öqituvçisi {n}.jpg", data, "image/jpeg"),
                     "vid": (f"Tabrik videosi {n}.mp4", vid, "video/mp4")})


def send_cert(st, r, n, key, sinov=False):
    try:
        ism = cname(r)
        img = cert_jpg(st, r, ism, n)
        cap = st["izoh"].format(ism=ism, filial=r["filial"], fan=r["fan"], raqam=f"{n:04d}", sana=sana_txt(D(r["sana"]))) + hesh_qator(r)
        if r.get("tuzatildi") and r["cert_sent"]:
            cap = "✏️ TUZATILGAN TAŞAKKURNOMA\n" + cap
        if sinov:
            cap = "🧪 SINOV\n" + cap
        data = img.getvalue() if hasattr(img, "getvalue") else img
        if not sinov:
            set_izoh(st, r, n, ism)
        vid = None if sinov else make_video(st, r, n, ism, data)
        ok = None
        for ch in owners(st):
            res = send_album(ch, cap, n, data, vid) if vid else None
            if not res:
                res = tg("sendDocument", chat_id=ch, caption=cap[:1024],
                         files={"document": (f"Kun öqituvçisi {n}.jpg", data, "image/jpeg")})
            if ch == st.get("owner"):
                ok = res
        if ok is not None and not sinov:
            try:
                if websayt.ready(GIT_SYNC):
                    websayt.put_image(n, data)
                    st.setdefault("site_imgs", {})[str(n)] = site_key(st, r, ism)
            except Exception:
                traceback.print_exc()
            r["cert_sent"], r["tuzatildi"], r["cert_ism"] = True, False, ism
            st["certs"].append({"n": n, "id": r["id"], "ism": ism, "filial": r["filial"], "sana": r["sana"],
                                "paket": key, "ts": now().isoformat(timespec="seconds")})
        return ok is not None
    except Exception:
        traceback.print_exc()
        say(st, f"⚠️ #{r['id']} {r['ism']} taşakkurnomasini tayyorlab bölmadi — tekşiraman.")
        return False


def apply_check(st, r, force=False):
    """Ismni röyxat bilan solişhtiriş. Avvalgi qaror bölsa (force bölmasa) özgartirilmaydi."""
    old = r.get("nc") or {}
    if old.get("qaror") and not force:
        return
    nc = names.check(st, r["ism"], r["filial"], f"{r.get('fan', '')} {r.get('dars', '')}")
    nc.update(qaror=None, xabar=False, auto_xabar=old.get("auto_xabar", False) and nc["holat"] == "auto")
    r["nc"] = nc
    if old.get("xabar") and nc["holat"] in ("ok", "auto"):          # post tahrirlanib savol özi hal böldi
        for k, rid in list(st["qmsg"].items()):
            if rid == r["id"]:
                c, mid = k.split(":")
                tg("editMessageText", chat_id=int(c), message_id=int(mid),
                   text=f"✅ #{r['id']}: post tahrirlandi — endi «{nc['rasmiy']}» ({r['filial']}). Savol yopildi.")
                del st["qmsg"][k]
    elif old.get("xabar"):
        nc["xabar"] = True
    before = r.get("cert_ism")
    r["ism_r"] = nc["rasmiy"] if nc["holat"] in ("ok", "auto") else None
    if r["cert_sent"] and before:                 # yuborilgan taşakkurnoma ismi avtomatik özgarmaydi
        r["ism_r"] = before


def ism_target(st):
    return st.get("regmon") or st.get("owner")


def who(u):
    if not u:
        return "?"
    n = " ".join(x for x in (u.get("first_name"), u.get("last_name")) if x)
    return n + (f" (@{u['username']})" if u.get("username") else "")


def q_text(st, r):
    nc = r["nc"]
    belgi = "❓ ANIQLAŞTIRIŞ KERAK" if nc["holat"] == "savol" else "❗ RÖYXATDA YÖQ"
    L = [f"{belgi} · #{r['id']}",
         f"📍 {r['filial'] or 'filial yozilmagan'} · {r['fan'] or 'fan yozilmagan'}",
         f"📝 Postda: «{r['ism'] or '—'}»",
         f"📅 {sana_txt(D(r['sana']))}" + (f" · {r['link']}" if r.get("link") else ""),
         f"ℹ️ {nc['izoh']}"]
    if nc["nomzodlar"]:
        L += ["", "Öxşaşlari:"]
        L += [f"{i}) {c['disp']} — {c['filial']}, {c['fan']} ({c['ball']}%)" for i, c in enumerate(nc["nomzodlar"], 1)]
    if r["sana"] < now().date().isoformat():
        L += ["", f"⏳ {sana_txt(D(r['sana']))}dan beri qaror kutmoqda"]
    L += ["", "Tugmani bosing yoki şu xabarga «Javob berish» qilib yozing:",
          "raqam (1, 2…) · yangi · postdagi · kiritilmasin · yoki Familiya Ism; Filial; fan"]
    return "\n".join(L)


def q_keyboard(r):
    rows = [[{"text": f"{i}) {c['disp']}"[:60], "callback_data": f"n|{r['id']}|c{i}"}]
            for i, c in enumerate(r["nc"]["nomzodlar"], 1)]
    rows.append([{"text": "🆕 Yangi ustoz", "callback_data": f"n|{r['id']}|new"},
                 {"text": "📝 Postdagi ism", "callback_data": f"n|{r['id']}|post"}])
    rows.append([{"text": "❌ Kiritilmasin", "callback_data": f"n|{r['id']}|no"}])
    return {"inline_keyboard": rows}


def post_question(st, r):
    chat = ism_target(st)
    if not chat:
        return
    res = tg("sendMessage", chat_id=chat, text=q_text(st, r)[:4000], reply_markup=q_keyboard(r),
             disable_web_page_preview=True)
    if res:
        st["qmsg"][f"{chat}:{res['message_id']}"] = r["id"]
        r["nc"]["xabar"] = True


def auto_line(r):
    nc = r["nc"]
    s = f"#{r['id']} «{r['ism']}» → «{nc['rasmiy']}» ({r['filial']}"
    if nc["nomzodlar"]:
        s += f", {nc['nomzodlar'][0]['fan']}"
    s += ")"
    if nc.get("izoh"):
        s += f" — {nc['izoh']}"
    return s


def auto_keyboard(rs):
    rows, row = [], []
    for r in rs:
        row.append({"text": f"↩️ #{r['id']}", "callback_data": f"n|{r['id']}|undo"})
        if len(row) == 4:
            rows.append(row); row = []
    if row:
        rows.append(row)
    return {"inline_keyboard": rows}


PARSE_SABAB = ("topilmadi", "Natija", "natija aniq emas")


def refresh_from_text(st, r):
    """Oxirgi tahrir qilingan matndan maʼlumotlarni yangilaş (postlar kun davomida tahrirlanadi)."""
    if r["holat"] == "bekor" or r.get("qolda") or not r.get("matn"):
        return
    p = parse_post(r["matn"])
    if not p:
        return
    before = (r["ism"], r["filial"], r["holat"])
    for k in ("ism", "filial", "maktab"):
        if p[k]:
            r[k] = p[k]
    r["ism_n"] = name_key(r["ism"] or "")
    if p["fan"]:
        r["fan"] = p["fan"]
    if r["holat"] == "tekshir" and any(x in (r.get("sabab") or "") for x in PARSE_SABAB):
        if p["tasdiq"]:
            r["holat"], r["sabab"] = "hisob", ""
            recheck_cap(st, r)
        else:
            r["sabab"] = p["sabab"]
    if (r["ism"], r["filial"], r["holat"]) != before:
        audit(st, "yangilandi", f"#{r['id']}: {before} -> {(r['ism'], r['filial'], r['holat'])}")


def fan_of(r):
    """Natijaning fani: postdagi fan matni, bölmasa röyxatdagi mos ustozning fani."""
    fs = names.fan_set(f"{r.get('fan', '')}")
    if len(fs) == 1:
        return next(iter(fs))
    nc = r.get("nc") or {}
    if nc.get("nomzodlar") and (nc["holat"] in ("ok", "auto") or nc.get("qaror")):
        return nc["nomzodlar"][0]["fan"]
    if fs:
        return sorted(fs)[0]
    return "Fan aniqlanmagan"


def fan_summary(st, day):
    iso = day.isoformat()
    for r in st["results"]:
        if r["sana"] == iso and r["holat"] in ("hisob", "tekshir"):
            refresh_from_text(st, r)
    cnt = {}
    for r in counted(st, day=iso):
        f = fan_of(r)
        cnt[f] = cnt.get(f, 0) + 1
    rows = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
    body = "\n".join(f"{f} — {n} ta" for f, n in rows) or "Hozirça natija yöq"
    return f"📚 {sana_txt(day)} — fanlar kesimida «Kun öqituvçisi»\n\n{body}\n\nJami: {sum(cnt.values())} ta", rows


def fan_tick(st, t):
    """17:00 — RegMon guruhiga fanlar kesimi; 18:00 — özgarğan bölsa qayta."""
    if not st.get("regmon"):
        return False
    today = t.date().isoformat()
    hm = (t.hour, t.minute)
    k1, k2 = f"{today}|fanlar", f"{today}|fanlar2"
    h, mi = map(int, kun_vaqti(st, today).split(":"))
    if hm >= min((17, 0), (h, mi)) and k1 not in st["packages"]:
        txt, rows = fan_summary(st, t.date())
        st["packages"][k1] = {"ts": t.isoformat(), "ids": [], "steps": [], "rows": rows}
        tg("sendMessage", chat_id=st["regmon"], text=txt)
        return True
    if hm >= (h, mi) and k1 in st["packages"] and k2 not in st["packages"]:
        txt, rows = fan_summary(st, t.date())
        st["packages"][k2] = {"ts": t.isoformat(), "ids": [], "steps": [], "rows": rows}
        if [list(x) for x in rows] != [list(x) for x in st["packages"][k1]["rows"]]:
            tg("sendMessage", chat_id=st["regmon"], text=f"🔄 YANGILANDI ({st['vaqt']})\n" + txt)
        return True
    return False


def ism_report(st, day):
    """Kunlik ismlar tekşiruvi (oxirgi soatda): avval barça postlar oxirgi tahriri böyiça qayta öqiladi."""
    chat = ism_target(st)
    if not chat:
        return
    for r in st["results"]:
        if r["holat"] in ("hisob", "tekshir"):
            refresh_from_text(st, r)
            if not (r.get("nc") or {}).get("qaror"):
                apply_check(st, r, force=True)
    iso = day.isoformat()
    act = [r for r in st["results"] if r["holat"] in ("hisob", "tekshir") and r.get("nc")]
    today = [r for r in act if r["sana"] == iso]
    ok = [r for r in today if r["nc"]["holat"] == "ok" and not r["nc"].get("qaror")]
    auto = [r for r in today if r["nc"]["holat"] == "auto" and not r["nc"].get("qaror")]
    open_q = [r for r in act if held(r)]
    sav = [r for r in open_q if r["nc"]["holat"] == "savol"]
    yoq = [r for r in open_q if r["nc"]["holat"] == "yoq"]
    pre = "" if st.get("regmon") else "ℹ️ RegMon guruhi hali aniqlanmagan — şu sababli sizga yuborildi. Guruhda /regmon deb yozing.\n\n"
    if not auto and not open_q:
        tg("sendMessage", chat_id=chat, text=pre + f"📋 ISMLAR TEKŞIRUVI — {sana_txt(day)}\n\n✅ Barça ismlar röyxatga mos ({len(ok)} ta).")
        return
    tg("sendMessage", chat_id=chat, text=pre + f"📋 ISMLAR TEKŞIRUVI — {sana_txt(day)}\n\n"
       f"✅ Töğri yozilganlar: {len(ok)} ta\n✏️ Avtomatik töğrilanganlar: {len(auto)} ta\n"
       f"❓ Aniqlaştiriş kerak: {len(sav)} ta\n❗ Röyxatda yöq: {len(yoq)} ta" +
       ("\n\nQuyidagi har bir savolga javob bering. Qaror qilinmaguncha taşakkurnoma kutib turadi, savol har kuni 17:45 da qayta çiqadi."
        if open_q else ""))
    if auto:
        txt = "✏️ AVTOMATIK TÖĞRILANGANLAR (röyxat böyiça)\n\n" + "\n".join(auto_line(r) for r in auto) + \
              "\n\nNotöğri bölsa — ↩️ tugmasini bosing, savolga aylanadi."
        tg("sendMessage", chat_id=chat, text=txt[:4000], reply_markup=auto_keyboard(auto[:96]))
        for r in auto:
            r["nc"]["auto_xabar"] = True
    for r in sorted(open_q, key=lambda r: (r["sana"], r["id"])):
        post_question(st, r)
        time.sleep(0.3)
    audit(st, "ismlar", f"{iso}: ok {len(ok)}, auto {len(auto)}, savol {len(sav)}, yoq {len(yoq)}")


def live_ism(st, r):
    """17:45 dan keyin kelgan postlar — darhol."""
    if st.get("ism_live") != now().date().isoformat() or r["holat"] not in ("hisob", "tekshir"):
        return
    chat = ism_target(st)
    if not chat:
        return
    if held(r) and not r["nc"].get("xabar"):
        post_question(st, r)
    elif r["nc"]["holat"] == "auto" and not r["nc"].get("auto_xabar"):
        tg("sendMessage", chat_id=chat, text="✏️ AVTOMATIK TÖĞRILANDI\n\n" + auto_line(r),
           reply_markup=auto_keyboard([r]))
        r["nc"]["auto_xabar"] = True


def close_q(st, r, matn):
    for k, rid in list(st["qmsg"].items()):
        if rid == r["id"]:
            c, mid = k.split(":")
            tg("editMessageText", chat_id=int(c), message_id=int(mid), text=f"✅ #{r['id']}: {matn}. Savol yopildi.")
            del st["qmsg"][k]


def fix_name(st, r, ism, kim="egasi"):
    """Ismni hamma joyda töğrilaş: rasmiy şakl, eslab qoliş, röyxatdagi bosh harfli yozuv, savol va taşakkurnoma."""
    disp = names.display(ism)
    old_post = r["ism"] or ""
    # röyxatda faqat bosh harf bilan turgan bölsa — töliq ism bilan almaştiriladi
    for e in names.roster(st):
        if e["filial"] == r["filial"] and names.compare(names.tokens(ism), names.tokens(e["ism"])) and \
                names.compare(names.tokens(ism), names.tokens(e["ism"]))[0] == "init":
            src = next((x for x in (st.get("roster") or names.base_roster()) + st["roster_add"]
                        if x["filial"] == e["filial"] and names.tokens(x["ism"]) == names.tokens(e["ism"])), None)
            if src:
                st["roster_fix"][f"{src['ism']}|{src['filial']}"] = ism
    st["aliases"][names.alias_key(old_post, r["filial"])] = {"ism": ism, "filial": r["filial"], "disp": disp}
    r["ism_r"] = disp
    if r.get("nc"):
        r["nc"]["qaror"] = {"matn": f"töğrilandi: «{disp}»", "kim": kim, "ts": now().isoformat(timespec="seconds"), "action": "ism"}
    if r["cert_sent"] and r.get("cert_ism") != disp:
        r["tuzatildi"] = True
    close_q(st, r, f"ism töğrilandi — «{disp}»")
    audit(st, "ism-fix", f"#{r['id']} «{old_post}» -> «{disp}» ({kim})")
    deliver_now(st, r)
    return disp


def site_entries(st):
    last = {}
    for c in st["certs"]:
        last[c["n"]] = c
    out = []
    for n in sorted(last):
        r = next((x for x in st["results"] if x["id"] == last[n]["id"]), None)
        if not r or r["holat"] != "hisob":
            continue
        v = hashlib.md5((st.get("site_imgs", {}).get(str(n)) or "").encode()).hexdigest()[:6]
        e = {"n": n, "ism": cname(r), "filial": r["filial"], "fan": names.yangi(fan_of(r)), "sana": r["sana"],
             "maktab": r["maktab"], "img": f"c/{n:04d}.jpg?v={v}", "thumb": f"c/{n:04d}_t.jpg?v={v}"}
        if r.get("izoh_m"):
            e["izoh"], e["imzo"] = r["izoh_m"]["t"], r["izoh_m"]["imzo"]
        out.append(e)
    return out, last


_site_t = [0.0]


def site_tick(st, force=False):
    """Veb-sahifani holat bilan moslaş: yetişmagan yoki eskirgan rasmlarni çizadi, röyxatni yangilaydi."""
    if not force and time.time() - _site_t[0] < 60:
        return False
    _site_t[0] = time.time()
    if not websayt.ready(GIT_SYNC):
        return False
    entries, last = site_entries(st)
    imgs = st.setdefault("site_imgs", {})
    changed = False
    for e in entries:
        r = next(x for x in st["results"] if x["id"] == last[e["n"]]["id"])
        want = site_key(st, r, e["ism"])
        if imgs.get(str(e["n"])) != want or not websayt.has_image(e["n"]):
            websayt.put_image(e["n"], cert_jpg(st, r, e["ism"], e["n"]))
            imgs[str(e["n"])] = want
            changed = True
    if changed:
        entries, _ = site_entries(st)
    try:
        entries = oy_site(st, entries)
    except Exception:
        traceback.print_exc()
    websayt.write_index(entries)
    websayt.push(GIT_SYNC, force=force)
    return changed


# ================================================================ «Oy öqituvçisi» (egasi tasdiqlagan röyxat — oy/*.json)
BOT_DIR = os.path.dirname(os.path.abspath(__file__))
OY_DIR = os.path.join(BOT_DIR, "oy")


def oy_tick(st):
    """oy/*.json ni bir marta öqiydi: raqamlarni Kun öqituvçisi ketma-ketligida band qiladi va saytga qöşadi."""
    import glob
    changed = False
    for f in sorted(glob.glob(os.path.join(OY_DIR, "*.json"))):
        raw = open(f, "rb").read(); h = hashlib.md5(raw).hexdigest()
        if h in st.setdefault("oy_files", []):
            continue
        ents = json.loads(raw.decode("utf-8"))["certs"]
        used = {c["n"] for c in st["certs"]}
        clash = sorted(e["n"] for e in ents if e["n"] in used)
        st["oy_files"].append(h)
        if clash:
            audit(st, "oy", f"{os.path.basename(f)}: raqamlar band — {clash[:5]}")
            say(st, f"⚠️ Oy öqituvçisi röyxati: {len(clash)} ta raqam allaqaçon band ({clash[0]}…). Yuklanmadi.")
            changed = True
            continue
        cur = {e["n"]: e for e in st.setdefault("oy", [])}
        for e in ents:
            cur[e["n"]] = e
        st["oy"] = [cur[k] for k in sorted(cur)]
        mx = max(e["n"] for e in ents)
        if st["next"] <= mx:
            st["next"] = mx + 1
        audit(st, "oy", f"{os.path.basename(f)}: {len(ents)} ta; keyingi raqam {st['next']}")
        changed = True
    return changed


def oy_site(st, entries):
    """Oy öqituvçisi taşakkurnomalarini saytga (rasm + video) çiqaradi; entries röyxatiga qöşadi."""
    imgs = st.setdefault("site_imgs", {})
    out = []
    for e in st.get("oy", []):
        n = e["n"]; src = os.path.join(BOT_DIR, e["src_img"]); want = "oy|" + e.get("v", "1")
        if (imgs.get(str(n)) != want or not websayt.has_image(n)) and os.path.exists(src):
            websayt.put_image(n, open(src, "rb").read()); imgs[str(n)] = want
        vs = os.path.join(BOT_DIR, e.get("src_vid") or "-")
        if os.path.exists(vs) and not websayt.has_video(n):
            websayt.put_video(n, vs)
        if not websayt.has_image(n):
            continue
        v = hashlib.md5(want.encode()).hexdigest()[:6]
        x = {"n": n, "ism": e["ism"], "filial": e["filial"], "fan": e["fan"], "sana": e["sana"], "maktab": e["maktab"],
             "tur": "oy", "nom": e.get("nom", "Oy öqituvçisi"), "izoh": e.get("matn", ""), "imzo": ["— Registon monitoring bölimi"],
             "img": f"c/{n:04d}.jpg?v={v}", "thumb": f"c/{n:04d}_t.jpg?v={v}"}
        if websayt.has_video(n):
            x["video"] = f"v/{n:04d}.mp4?v={v}"
        out.append(x)
    return entries + out


ONE_TIME_LISTS = ["2026-11-13"]   # egasi körsatmasi: bugungi röyxat darhol


ONE_TIME_DESIGN = "v8"   # 21.11.2026: QR 1,5 barobar katta (v7 + katta QR)


ONE_TIME_FIXES = [  # egasi körsatmasi, 13.11.2026
    {"id": 12, "ism": "Nuritdinova Barchinoy", "kut": "nuritdinova", "eski": ["Nuritdinova Barğinoy", "Nuritdinova Barginoy"]},
]


ONE_TIME_RESEND = ["2026-11-13"]   # 14.11.2026: yangi körinişdagi (imzo + QR) taşakkurnomalar egasiga


ONE_TIME_RECOVER = [("2026-11-16", 5116, 5260)]  # bajarildi (fixes_done)   # 16.11: guruhdagi ötkazib yuborilgan xabarlarni qayta öqiş


def recover_range(st, day, a, b):
    """Guruh xabarlarini raqami bo'yiça qayta öqiydi: egasiga ovozsiz forward -> darhol öçiriladi -> ingest.
    Faqat şu kun hisobiga tuşadiganlar qöşiladi. Natija va öqilmagan matnlar st["tikla_log"] ga yoziladi."""
    g, owner = st.get("group"), st.get("owner")
    if not g or not owner:
        return 0
    log, added = [], 0
    for mid in range(a, b + 1):
        if any(r["chat"] == g and r["mid"] == mid for r in st["results"]):
            continue
        f = tg("forwardMessage", chat_id=owner, from_chat_id=g, message_id=mid, disable_notification=True)
        if not f:
            continue
        tg("deleteMessage", chat_id=owner, message_id=f["message_id"])
        fo = f.get("forward_origin") or {}
        m = dict(f)
        m["chat"] = {"id": g, "type": "supergroup"}
        m["message_id"] = mid
        m["date"] = fo.get("date") or f.get("forward_date") or f["date"]
        m.pop("forward_origin", None); m.pop("forward_date", None); m.pop("forward_from", None)
        m.pop("forward_from_chat", None); m.pop("forward_sender_name", None)
        text = m.get("text") or m.get("caption") or ""
        posted = dt.datetime.fromtimestamp(m["date"], TZ)
        p = parse_post(text)
        kun = kun_sanasi(st, posted).isoformat()
        log.append([mid, posted.isoformat(timespec="minutes"), kun, bool(p), text[:160]])
        if p and kun == day:
            n0 = len(st["results"])
            ingest(st, m)
            added += len(st["results"]) - n0
        time.sleep(0.15)
    st["tikla_log"] = log
    audit(st, "tiklash", f"{day}: {a}-{b} oraliği qayta öqildi, {added} ta yangi natija qöşildi")
    return added


ONE_TIME_REPARSE = [("2026-11-19", [5413, 5435, 5438, 5454, 5456]), ("2026-11-24", [5661])]   # 24.11: «Boşlanğiç ustozi:»   # 19.11: «Ism-Ingliz tili» va «İsakova» xatolari


def reparse_fix(st, day, mids):
    """Tuzatilgan ajratgiç bilan postni qayta öqib, ism/fanni hamma joyda töğrilaydi va taşakkurnomani yuboradi."""
    g, owner = st.get("group"), st.get("owner")
    done = []
    for r in [x for x in st["results"] if x["chat"] == g and x["mid"] in mids and x["sana"] == day]:
        p = parse_post(r.get("matn") or "")
        if not p or not p["ism"]:
            continue
        old = r["ism"]
        r["fan"] = p["fan"] or r.get("fan")
        if old != p["ism"]:
            for e in st["roster_add"]:                            # notoğri qöşilgan «...-Ingliz» yozuvi
                if e["ism"] == old and e["filial"] == r["filial"]:
                    e["ism"] = p["ism"]
                    e["fan"] = next(iter(names.fan_set(r["fan"])), e.get("fan"))
            r["ism"] = p["ism"]
            if r.get("ism_r") and names.tokens(r["ism_r"]) != names.tokens(p["ism"]):
                r["ism_r"] = None
        if r["holat"] == "tekshir" and p["tasdiq"]:
            r["holat"], r["sabab"] = "hisob", ""
            r["paket"] = r.get("paket") or f"{day}|yakuniy"
            apply_check(st, r, force=True)
            if held(r):
                resolve(st, r, "post", None, {"first_name": "Ahmadxonov Yosinxon (egasi körsatmasi)"})
            deliver_now(st, r)
        elif r["cert_sent"]:
            fix_name(st, r, r["ism_r"] or p["ism"])
        done.append(f"#{r['id']} «{old}» -> «{cname(r)}»" if old else f"#{r['id']} {cname(r)} ({r['filial']})")
    audit(st, "qayta-öqiş", "; ".join(done))
    return done


ONE_TIME_SUMMARY = [("2026-11-19", "2", "Yunusobod: 2 ta — Karimova Barnoxon va Isakova Kamola")]


ONE_TIME_EARLY = [("2026-11-21", "14:40")]
ONE_TIME_RECOVER += [("2026-11-23", 5528, 5620)]   # 23.11: bugungi öqilmay qolgan post   # egasi: iş kuni erta tugadi, natijalar hozir


ONE_TIME_ALBUM = [99, 105, 106, 107]   # 23.11: Azzamova Lola (fayl); Asanova Nigina, Garyayeva Rita (izoh alohida sahifada)


def roster_dedupe(st):
    """Asosiy röyxatga (F.I.Sh. bilan) kirgan ustozlar roster_add'dan olib taşlanadi — ikkilanmasin."""
    base = names.base_roster()
    keep, gone = [], []
    for e in st.get("roster_add", []):
        tk = names.tokens(e["ism"])
        dup = any(b["filial"] == e["filial"] and (lambda c: c and c[1] <= 1)(names.compare(tk, names.tokens(b["ism"])))
                  for b in base)
        (gone if dup else keep).append(e)
    st["roster_add"] = keep
    return gone


ONE_TIME_IZOH_FIX = [["Texnologiyani şunday öz öğrida işlatganingiz bizga juda yoqdi.", "Texnologiyani şunday öz örnida işlatganingiz bizga juda yoqdi."], ["Bolalarning soğligi va xavfsizligiga", "Bolalarning soğliği va xavfsizligiga"], ["{U}, darsingizni kuzatarkanmiz, vaqt qanday ötganini sezmay qoldik 🙂", "{U}, darsingizni kuzatar ekanmiz, vaqt qanday ötganini sezmay qoldik 🙂"], ["Avval özingiz körsatib, keyin bolalardan sörganingiz bizga juda yoqdi.", "Avval özingiz körsatib, keyin bolalarga bajartirganingiz bizga juda yoqdi."], ["Bolalar özi qöli bilan bajarib örgandi", "Bolalar öz qöllari bilan bajarib örgandi"], ["Bolalar tayyor javobni emas, özi öylab topişni örgandi", "Bolalar tayyor javobni emas, özlari öylab topişni örgandi"], ["Dars oxirida bolalar nimani örganganini özi aytib berdi", "Dars oxirida bolalar nimani örganganini özlari aytib berdi"], ["Bolalar özi nimadir yaratib körganidan juda xursand böldi.", "Bolalar öz qöllari bilan nimadir yaratganidan juda xursand böldi."], ["Bolalarga özini ijodda körsatiş", "Bolalarga özlarini ijodda körsatiş"], ["Bolalar sizning darsingizda özini juda erkin", "Bolalar sizning darsingizda özlarini juda erkin"], ["e'tibor", "eʼtibor"], ["mas'uliyat", "masʼuliyat"]]
ONE_TIME_ALBUM2 = [105, 106, 107, 108]   # 23.11: imlo tuzatilgan izoh bilan qayta


def _dkey(s):
    return re.sub(r"[^0-9a-z]", "", _norm(s or ""))


def _body(r):
    """Post matnining asosiy qismi (sarlavha qatorlaridan keyin) — bir xil postni taniş uçun."""
    parts = (r.get("matn") or "").split("\n\n", 1)
    return _dkey(parts[1])[:150] if len(parts) > 1 and len(_dkey(parts[1])) > 40 else ""


def takror_check(st, r):
    """Şu kuni, şu filialda, şu ustoz (rasmiy ismi bir xil) allaqaçon hisobda bölsa — ikkinçisi hisobga kirmaydi."""
    if r["holat"] != "hisob" or not r.get("ism_r"):
        return False
    dup = next((x for x in st["results"] if x["id"] != r["id"] and x["holat"] == "hisob" and x["sana"] == r["sana"]
                and x["filial"] == r["filial"] and x.get("ism_r") == r["ism_r"] and x["id"] < r["id"]
                and ((_dkey(x.get("dars")) and _dkey(x.get("dars")) == _dkey(r.get("dars")))
                     or (_body(x) and _body(x) == _body(r)))), None)
    if not dup:
        return False
    r["holat"], r["sabab"] = "bekor", f"takror: #{dup['id']} bilan bir xil ustoz, şu kuni allaqaçon hisobda"
    audit(st, "takror", f"#{r['id']} {r['ism_r']} — #{dup['id']} takrori, hisobga qöşilmadi")
    say(st, f"♻️ Takror post: {r['ism_r']} ({r['filial']}) bugun allaqaçon hisobda (#{dup['id']}). "
            f"Ikkinçi post (#{r['id']}) hisobga qöşilmadi.")
    return True


TIKLASH_1214 = [  # 14-dekabr 10:22–15:29 oraliğida saqlanmay qolgan natijalar (taşakkurnomalari yuborilgan)
    ("Ğafforova Durdona Zokirjon qizi", "Tinçlik", "Ingliz tili"),
    ("Miliqulova Feruzaoy Muzaffar qizi", "Yunusobod", "Rus tili"),
    ("Axmedova Dildora", "Samarqand", "Boşlanğiç taʼlim"),
    ("Soliyeva Zarnigor Baxtiyarovna", "Farğona", "Boşlanğiç taʼlim"),
    ("Abduraxmonova Nargiza Xalimovna", "Samarqand", "Informatika"),
    ("Sattorova Feruza Abdugafurovna", "Tinçlik", "Boşlanğiç taʼlim"),
    ("Suvonova Oydin Mardiyevna", "Samarqand", "Rus tili"),
    ("Haqberdiyeva Feruza Muhammadovna", "Buxoro", "Boşlanğiç taʼlim"),
    ("Vaxidova Gulnoza", "Samarqand", "Ona tili"),
]


def apply_fixes(st):
    key = "zarina|2026-12-28"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        nv = [r for r in st["results"] if r["sana"] >= "2026-12-20" and r["holat"] == "hisob" and r.get("cert")
              and "norova" in (r.get("ism_r") or r.get("ism") or "").lower() and "sarvin" in (r.get("ism_r") or r.get("ism") or "").lower()]
        nv.sort(key=lambda r: (r["sana"], r["id"]))
        if nv:
            r = nv[-1]
            old, oldpost = cname(r), r["ism"] or ""
            r["ism"] = "Xoliqova Zarina Komiljon qizi"
            fix_name(st, r, "Xoliqova Zarina Komiljon qizi")
            st["aliases"].pop(names.alias_key(oldpost, r["filial"]), None)   # haqiqiy Norova Sarvinoz keyingi postlari özgarmasin
            save_state(st, key + " tayyor")
            say(st, f"✏️ № {r['cert']:04d} ({r['sana']}, {r['filial']}): «{old}» → {cname(r)} — taşakkurnoma töğri ism bilan qayta yuborildi.")
        else:
            save_state(st, key + " topilmadi")
            say(st, "⚠️ Norova Sarvinoz natijasi topilmadi — tekşiraman.")
    key = "norova-dump|2026-12-28"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        try:
            def hit(t):
                t = (t or "").lower()
                return "sarvin" in t or "norov" in t or "nörov" in t
            R = [{k: r.get(k) for k in ("id", "ism", "filial", "fan", "dars", "sana", "holat", "cert", "cert_sent", "cert_ism", "tuzatildi", "paket", "nc", "mid", "edited")}
                 for r in st["results"] if r["sana"] >= "2026-12-20" and (hit(r.get("ism")) or hit(r.get("cert_ism")))]
            C = [c for c in st["certs"] if c["sana"] >= "2026-12-20" and hit(c.get("ism"))]
            T = [{k: r.get(k) for k in ("id", "filial", "sana", "holat", "cert", "cert_sent")}
                 for r in st["results"] if r["sana"] >= "2026-12-27"]
            A = [a for a in st["audit"] if a[0] >= "2026-12-20" and hit(str(a))][-60:]
            os.makedirs("hisobot", exist_ok=True)
            open("hisobot/norova.json", "w").write(json.dumps({"R": R, "C": C, "T": T, "A": A}, ensure_ascii=False, indent=1, default=str))
            if GIT_SYNC:
                subprocess.run(["git", "add", "hisobot/norova.json"], check=False)
        except Exception:
            traceback.print_exc()
        save_state(st, key)
    key = "buxoro-hisobot|2026-12"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        try:
            out = {"yaratildi": now().isoformat(timespec="seconds"), "monthly_hist": st["monthly_hist"],
                   "xodim_v": [{"from": v["from"], "counts": v["counts"]} for v in st["xodim_v"]], "oylar": {}}
            for ym in ("2026-11", "2026-12"):
                order, ranks, frac, cnt, xod = ranking(st, ym)
                out["oylar"][ym] = {"order": order, "ranks": ranks, "foiz": {f: round(float(frac[f]) * 100, 2) for f in FILIALLAR},
                                    "soni": cnt, "xodim": xod}
            rs = records_state(st, now().date())
            out["top10"], out["best"], out["top_br"] = rs["top10"], rs["best"], rs["top_br"]
            out["kunlik"] = {iso: day_counts(st, iso) for iso in known_days(st) if iso >= "2026-11-01"}
            hafta = {}
            for d in ("2026-12-07", "2026-12-14", "2026-12-21", "2026-12-26"):
                o, rk, fr, c, x = ranking(st, "2026-12", upto=d)
                hafta[d] = {"order": o, "foiz": {f: round(float(fr[f]) * 100, 2) for f in FILIALLAR}, "soni": c}
            out["dekabr_haftalik"] = hafta
            bx = [r for r in counted(st, "2026-12") if r["filial"] == "Buxoro"]
            out["buxoro_dek"] = {"natija": len(bx), "ustoz": len({name_key(r["ism"]) for r in bx}),
                                 "fan": dict(collections.Counter(names.yangi(fan_of(r)) for r in bx))}
            os.makedirs("hisobot", exist_ok=True)
            open("hisobot/buxoro_2026_12.json", "w").write(json.dumps(out, ensure_ascii=False, indent=1))
            if GIT_SYNC:
                subprocess.run(["git", "add", "hisobot/buxoro_2026_12.json"], check=False)
        except Exception:
            traceback.print_exc()
        save_state(st, key)
    key = "nusxa-video|2026-12-25"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        save_state(st, key)
        tgt = [x for x in st.get("extra_owners", [])]
        if tgt:
            say(st, "🎬 25-dekabr taşakkurnomalari videosi bilan qöşimça profilga yuborilmoqda (har biri ~2–3 daqiqa)…")
            tot = sum(copy_certs(st, c, "2026-12-25") for c in tgt)
            say(st, f"📎 25-dekabr: {tot} ta taşakkurnoma videosi bilan qöşimça profilga yuborildi.")
        save_state(st, key + " tayyor")
    key = "nusxa|2026-12-25"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        save_state(st, key)
        tgt = [x for x in st.get("extra_owners", [])]
        if tgt:
            tot = sum(copy_certs(st, c, "2026-12-25") for c in tgt)
            say(st, f"📎 25-dekabr: {tot} ta taşakkurnoma qöşimça profilga yuborildi.")
        else:
            say(st, "⚠️ Qöşimça profil hali ulanmagan: ikkinçi profildan /ulash yuboring, keyin şu yerda /ruxsat ID ni bosing. Söng /nusxa 2026-12-25")
        save_state(st, key + " tayyor")
    key = "homidov|2026-12-22"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        iso, ISM = "2026-12-22", "Homidov Abdumajid"
        fl = find_filial("Farğona")
        c = [r for r in st["results"] if r["sana"] == iso and "homidov" in ((r.get("matn") or "") + " " + (r.get("ism") or "")).lower()]
        if c:
            r = c[-1]
            old = f"topildi (#{r['id']}, {r['holat']})"
        else:
            st["rid"] += 1
            r = {"id": st["rid"], "chat": st.get("group"), "mid": -st["rid"], "link": "", "media": None,
                 "posted": now().isoformat(timespec="seconds"), "sana": iso, "ism": ISM, "ism_n": name_key(ISM), "ism_r": None,
                 "cert_ism": None, "filial": fl[0], "maktab": fl[1], "fan": "Muhandislik", "dars": "", "natija": "25 ball",
                 "matn": "", "holat": "hisob", "sabab": "", "forward": False, "paket": None, "cert": None, "cert_sent": False,
                 "tuzatildi": False, "qolda": True}
            st["results"].append(r)
            old = "eʼlon bot tomonidan öqilmagan — qölda qöşildi"
        r["ism"], r["fan"] = ISM, "Muhandislik"
        r["filial"], r["maktab"] = fl
        if r["holat"] != "hisob":
            r["holat"], r["sabab"] = "hisob", ""
        if r.get("nc") is None:
            apply_check(st, r)
        if held(r):
            resolve(st, r, "new", None, {"first_name": "Ahmadxonov Yosinxon (egasi körsatmasi)"})
        fix_name(st, r, ISM)
        r["paket"] = r.get("paket") or f"{iso}|yakuniy"
        if not r["cert_sent"] or r.get("tuzatildi"):
            deliver_now(st, r)
        audit(st, "qolda", f"{iso}: {ISM} (Farğona, Muhandislik) — {old}")
        save_state(st, key + " tayyor")
        say(st, f"✅ {cname(r)} — Farğona, Muhandislik, 25 ball ({old}). Taşakkurnoma № {r.get('cert') or 0:04d} yuborildi.")
    key = "batirova-qayta|2026-12-17"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        r = next((r for r in st["results"] if r["sana"] == "2026-12-17" and r.get("cert") == 587 and r["holat"] == "hisob"), None)
        if r:
            st["certs"] = [c for c in st["certs"] if c["n"] != 587]
            send_cert(st, r, 587, r.get("paket") or "2026-12-17|qolda")
        save_state(st, key + " tayyor")
    key = "sobirova|2026-12-17"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        iso = "2026-12-17"
        sb = [r for r in st["results"] if r["sana"] == iso and r.get("cert") == 586 and r["holat"] == "hisob"]
        for r in sb:
            r["holat"], r["sabab"] = "bekor", "guruhga xato yuborilgan (örniga Batirova Nigina)"
        st["certs"] = [c for c in st["certs"] if not (c["sana"] == iso and c["n"] == 586)]
        fl = find_filial("Çilonzor")
        st["rid"] += 1
        ISM = "Batirova Nigina Kaxramonovna"
        r = {"id": st["rid"], "chat": st.get("group"), "mid": -st["rid"], "link": "", "media": None,
             "posted": now().isoformat(timespec="seconds"), "sana": iso, "ism": ISM, "ism_n": name_key(ISM), "ism_r": None,
             "cert_ism": None, "filial": fl[0], "maktab": fl[1], "fan": "Boshlang'ich ta'lim", "dars": "", "natija": "",
             "matn": "", "holat": "hisob", "sabab": "", "forward": False, "paket": None, "cert": None, "cert_sent": False,
             "tuzatildi": False, "qolda": True}
        st["results"].append(r)
        apply_check(st, r)
        fix_name(st, r, ISM)
        r["paket"] = r.get("paket") or f"{iso}|qolda"
        deliver_now(st, r)
        audit(st, "almaştirildi", f"{iso}: Sobirova Kamola (№ 0586) bekor -> {cname(r)} № {r.get('cert')}")
        save_state(st, key + " tayyor")
        say(st, f"✏️ 17-dekabr: Sobirova Kamola Saibovna (Farğona, № 0586) bugungi röyxatdan va reytingdan çiqarildi. "
                f"Örniga {cname(r)} (Çilonzor, Boşlanğiç taʼlim) — taşakkurnoma № {r.get('cert') or 0:04d} yuborildi.")
    key = "tiklash|2026-12-16"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        iso, pk = "2026-12-16", "2026-12-16|yakuniy"
        LOST = [(567, "Kamilov Ziyod", "Çilonzor", "Şaxmat"), (568, "Kurbonova Muştariybegim", "Farğona", "Tasviriy sanʼat"),
                (569, "Ahmedova Xolidaxon Baxtiyorovna", "Farğona", "Tikuvçilik"), (570, "Akramova Sitoraxon", "Farğona", "Kamondan öq otiş"),
                (571, "Abdusalomov Dalerjon", "Samarqand", "Şaxmat"), (572, "Urunbayev Sulton", "Farğona", "Ot sporti"),
                (573, "Çoriyeva Munira", "Samarqand", "Şaxmat"), (574, "Turakulova Intizor", "Samarqand", "Robototexnika"),
                (575, "Rustamov Husan", "Samarqand", "Taekvondo"), (576, "Tadjiyev Mansur", "Samarqand", "Muhandislik")]
        st["certs"] = [c for c in st["certs"] if not (c["sana"] == iso and c["n"] in (566, 567, 568))]
        bugun = [r for r in st["results"] if r["sana"] == iso]
        sam = next((r for r in bugun if "samatova" in (r.get("ism") or "").lower()), None)
        if sam:
            sam["cert"], sam["cert_sent"], sam["tuzatildi"] = 566, True, False
            st["certs"].append({"n": 566, "id": sam["id"], "ism": cname(sam), "filial": sam["filial"], "sana": iso, "paket": pk,
                                "ts": now().isoformat(timespec="seconds")})
        sit = [r for r in bugun if "sitora" in (r.get("ism") or "").lower() and r["filial"] == "Samarqand" and r["holat"] == "hisob"]
        for r in sit[:-1]:
            r["holat"], r["sabab"] = "bekor", "takror (Isoyeva Sitora)"
        st["next"] = max(st["next"], 579)

        def add(n, ism, fil, fan, sent=True):
            fl = find_filial(fil)
            st["rid"] += 1
            r = {"id": st["rid"], "chat": st.get("group"), "mid": -st["rid"], "link": "", "media": None,
                 "posted": f"{iso}T17:{n - 560:02d}:00+05:00", "sana": iso, "ism": ism, "ism_n": name_key(ism), "ism_r": ism,
                 "cert_ism": ism, "filial": fl[0], "maktab": fl[1], "fan": fan, "dars": "", "natija": "tiklandi", "matn": "",
                 "holat": "hisob", "sabab": "saqlanmay qolgan natija tiklandi", "forward": False, "paket": pk, "cert": n,
                 "cert_sent": True, "tuzatildi": False, "qolda": True}
            st["results"].append(r)
            st["certs"].append({"n": n, "id": r["id"], "ism": ism, "filial": fl[0], "sana": iso, "paket": pk,
                                "ts": now().isoformat(timespec="seconds")})
            return r
        bor = {name_key(cname(r)) for r in st["results"] if r["sana"] == iso and r["holat"] == "hisob"}
        tik = []
        for n, ism, fil, fan in LOST:
            if n != 576 and name_key(ism) in bor:
                continue
            add(n, ism, fil, fan)
            tik.append(f"№ {n:04d} {ism} — {fil}")
        ni = add(577, "Tadjiyev Mansur", "Samarqand", "Suzish")
        ni["ism"] = "Çölponova Nigina"
        save_state(st, key + " tiklandi")
        say(st, f"♻️ 16-dekabr: saqlanmay qolgan {len(tik)} ta natija hisobga qaytarildi (taşakkurnomalari avval yuborilgan):\n" + "\n".join(tik))
        st["packages"].pop(pk, None)
        say(st, "♻️ 16-dekabr kunlik umumiy reyting — TÖĞRILANGAN (barça natijalar bilan):")
        send_package(st, dt.date(2026, 12, 16))
        fix_name(st, ni, "Çölponova Nigina")                   # № 0577 — töğri ism bilan qayta yuboriladi
        if sit:
            r = sit[-1]
            r["cert"], r["cert_sent"], r["tuzatildi"] = 578, True, True
            r["cert_ism"] = None
            deliver_now(st, r)                                   # № 0578 — Isoyeva Sitora (yagona töğri nusxa)
        save_state(st, key + " tayyor")
        say(st, "✅ Çölponova Nigina — № 0577 (Samarqand, Suziş) va Isoyeva Sitora — № 0578 (Samarqand, Kamondan öq otiş) "
                "taşakkurnomalari yuborildi. Isoyeva Sitoraning avvalgi 2 nusxasi (№ 0566, № 0567) bekor — "
                "bu raqamlar Samatova Munavarxon va Kamilov Ziyodga tegişli.")
    key = "ism2|2026-12-16"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        iso, done = "2026-12-16", []
        bugun = [r for r in st["results"] if r["sana"] == iso and r["holat"] == "hisob"]
        si = [r for r in bugun if "sitora" in (r.get("ism") or "").lower() and r["filial"] == "Samarqand"]
        if si:
            r = si[-1]
            r["ism"] = "Isoyeva Sitora"
            fix_name(st, r, "Isoyeva Sitora")
            done.append(f"#{r['id']} {cname(r)} — Samarqand, Kamondan öq otiş (№ {r['cert']})")
        ni = [r for r in bugun if r.get("cert") == 577 and r["filial"] == "Samarqand"]
        if ni:
            r = ni[-1]
            old = cname(r)
            r["ism"] = "Çölponova Nigina"
            r["fan"] = "Suzish"
            fix_name(st, r, "Çölponova Nigina")
            done.append(f"#{r['id']} «{old}» → {cname(r)} — Samarqand, Suziş (№ {r['cert']})")
        save_state(st, key + " tayyor")
        say(st, "✏️ Ismlar töğrilandi, taşakkurnomalar yangi ism bilan yuborildi:\n" + ("\n".join(done) or "— topilmadi"))
        st["packages"].pop(f"{iso}|yakuniy", None)
        say(st, "♻️ 16-dekabr kunlik umumiy reyting YANGILANDI:")
        send_package(st, dt.date(2026, 12, 16))
    key = "nigina|2026-12-16"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        iso = "2026-12-16"
        bugun = [r for r in st["results"] if r["sana"] == iso and r["chat"] == st["group"] and r["mid"] > 0]
        r = max(bugun, key=lambda x: x["mid"]) if bugun else None
        p = parse_post(r.get("matn") or "") if r else None
        if r and p and p.get("ism") and "nigina" in p["ism"].lower():
            done = reparse_fix(st, iso, [r["mid"]])
            if r["holat"] == "hisob" and (not r["cert_sent"] or r.get("tuzatildi")):
                r["paket"] = r.get("paket") or f"{iso}|yakuniy"
                if held(r):
                    resolve(st, r, "post", None, {"first_name": "Ahmadxonov Yosinxon (egasi körsatmasi)"})
                deliver_now(st, r)
            save_state(st, key + " tayyor")
            say(st, "✏️ Tahrirlangan oxirgi eʼlon qayta öqildi, taşakkurnoma yangi ism bilan yuborildi:\n" + "\n".join(done or [f"#{r['id']} {cname(r)}"]))
        else:
            save_state(st, key + " topilmadi")
            say(st, "⚠️ Oxirgi eʼlonda (#{}) «Nigina» ismi topilmadi: postdagi ism — «{}». Tahrir botga yetib kelmagan bölişi mumkin. "
                    "Töğri ism, filial va fanni yozing: /tuzat {} Familiya Ism; Filial; fan".format(
                        r["id"] if r else "—", (p or {}).get("ism") or (r or {}).get("ism") or "—", r["id"] if r else "ID"))
    key = "sitora|2026-12-16"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        iso, ISM = "2026-12-16", "Isayeva Sitora"

        def _t(r):
            return ((r.get("matn") or "") + " " + (r.get("ism") or "")).lower()
        c = [r for r in st["results"] if r["sana"] == iso and "sitora" in _t(r)
             and any(k in _t(r) for k in ("isay", "isoy", "isae", "isoe", "ісаев"))]
        if not c:
            c = [r for r in st["results"] if r["sana"] == iso and "sitora" in _t(r) and r.get("filial") != "Farğona"]
        fil = find_filial("Samarqand")
        if c:
            r = c[-1]
            old = f"«{r.get('ism') or '—'}» ({r.get('filial') or '—'}, {r['holat']})"
        else:
            st["rid"] += 1
            r = {"id": st["rid"], "chat": st.get("group"), "mid": -st["rid"], "link": "", "media": None,
                 "posted": f"{iso}T17:00:00+05:00", "sana": iso, "ism": ISM, "ism_n": name_key(ISM), "ism_r": None,
                 "cert_ism": None, "filial": fil[0], "maktab": fil[1], "fan": "Kamondan o'q otish", "dars": "",
                 "natija": "", "matn": "", "holat": "hisob", "sabab": "", "forward": False, "paket": None,
                 "cert": None, "cert_sent": False, "tuzatildi": False, "qolda": True}
            st["results"].append(r)
            old = "eʼlon tizimda topilmadi — qölda qöşildi"
        r["filial"], r["maktab"] = fil
        r["fan"] = "Kamondan o'q otish"
        r["ism"] = ISM
        if r["holat"] != "hisob":
            r["holat"], r["sabab"] = "hisob", ""
        r["paket"] = r.get("paket") or f"{iso}|yakuniy"
        fix_name(st, r, ISM)
        if not r["cert_sent"] or r.get("tuzatildi"):
            deliver_now(st, r)
        audit(st, "ism-fix", f"#{r['id']} {old} -> {ISM} (Samarqand, Kamondan öq otiş)")
        save_state(st, key + " tayyor")
        say(st, f"✏️ #{r['id']} {old} → «{cname(r)}», Samarqand, Kamondan öq otiş. "
                f"Taşakkurnoma № {r['cert'] or '—':04} yuborildi." if r.get("cert") else
                f"✏️ #{r['id']} {old} → «{cname(r)}» — taşakkurnoma yuborilmadi, tekşiriş kerak.")
    key = "tiklash|2026-12-14"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        save_state(st, key)
        iso = "2026-12-14"
        st["archive_day"].pop(iso, None)
        bor = {name_key(r.get("ism_r") or r["ism"]) for r in st["results"] if r["sana"] == iso and r["holat"] == "hisob"}
        bor |= {name_key(r["ism"]) for r in st["results"] if r["sana"] == iso and r["holat"] == "hisob"}
        qoshildi = []
        for k, (ism, fil, fan) in enumerate(TIKLASH_1214):
            if name_key(ism) in bor:
                continue
            fl = find_filial(fil)
            st["rid"] += 1
            r = {"id": st["rid"], "chat": st.get("group"), "mid": -st["rid"], "link": "", "media": None,
                 "posted": f"{iso}T10:{30 + k:02d}:00+05:00", "sana": iso, "ism": ism, "ism_n": name_key(ism), "ism_r": ism,
                 "cert_ism": ism, "filial": fl[0], "maktab": fl[1], "fan": fan, "dars": "", "natija": "tiklandi",
                 "matn": "", "holat": "hisob", "sabab": "saqlanmay qolgan natija tiklandi (taşakkurnoma ertalab yuborilgan)",
                 "forward": False, "paket": f"{iso}|tiklandi", "cert": None, "cert_sent": True, "tuzatildi": False, "qolda": True}
            st["results"].append(r)
            qoshildi.append(f"{ism} — {fl[0]}")
        audit(st, "tiklash", f"{iso}: {len(qoshildi)} ta natija tiklandi")
        save_state(st, key + " tayyor")
        if qoshildi:
            say(st, f"♻️ 14-dekabr: saqlanmay qolgan {len(qoshildi)} ta natija hisobga qaytarildi "
                    "(taşakkurnomalari ertalab yuborilgan):\n" + "\n".join(qoshildi))
        st["packages"].pop(f"{iso}|yakuniy", None)
        say(st, "♻️ 14-dekabr kunlik umumiy reyting YANGILANDI:")
        send_package(st, dt.date(2026, 12, 14))
    key = "hesh-fix|2026-12-04"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        for r in st["results"]:
            if r["chat"] == st["group"] and r["mid"] in (6491, 6495) and r["sana"] == "2026-12-04":
                p = parse_post(r.get("matn") or "")
                if p and p.get("filial"):
                    r["filial"], r["maktab"] = p["filial"], p.get("maktab") or r.get("maktab")
        done = reparse_fix(st, "2026-12-04", [6491, 6495])
        save_state(st, key + " tayyor")
        if done:
            say(st, "✏️ Heşteg bilan yozilgan 2 ta eʼlon endi töğri öqildi, taşakkurnoma va video yuborildi:\n" + "\n".join(done))
            st["packages"].pop("2026-12-04|yakuniy", None)
            say(st, "♻️ 4-dekabr kunlik natijalari YANGILANDI (keyin qöşilgan 2 ta natija bilan):")
            send_package(st, dt.date(2026, 12, 4))
    key = "fan-ustozi|2026-11-26"
    if key not in st["fixes_done"] and st.get("group"):
        st["fixes_done"].append(key)
        save_state(st, key)
        done = reparse_fix(st, "2026-11-26", [5855])
        save_state(st, key + " tayyor")
        if done:
            say(st, "✏️ «Fan: … ustozi: Ism» shaklidagi post hisobga olindi, taşakkurnoma yuborildi:\n" + "\n".join(done))
    key = "takror-xumora|2026-11-24"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        save_state(st, key)
        r130 = next((x for x in st["results"] if x["id"] == 130), None)
        if r130 and r130["holat"] == "hisob":
            r130["holat"], r130["sabab"] = "bekor", "takror: #128 bilan bir xil ustoz (Şomuratova Kumuşoy), şu kuni"
            audit(st, "takror", "#130 Şomuratova Kumuşoy — #128 takrori, hisobdan olindi (№ 281 bekor)")
            say(st, "♻️ Turkiston: Şomuratova Kumuşoy Isoq qizi bugun 2 marta qayd etilgan ekan (#128 va #130). "
                    "Ikkinçisi hisobdan olindi, № 0281 taşakkurnoma bekor. Turkistonda bugun 2 ta.")
        done = reparse_fix(st, "2026-11-24", [5676])
        save_state(st, key + " tayyor")
        if done:
            say(st, "✏️ Qolib ketgan taşakkurnoma yuborildi:\n" + "\n".join(done))
    key = "yakun|2026-11-23"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        for r in st["results"]:
            if r.get("tuzatildi"):
                r["tuzatildi"] = False
                if r.get("cert_ism"):
                    r["ism_r"] = r["cert_ism"]
        save_state(st, key)
        pk = st["packages"].get("2026-11-23|yakuniy")
        if pk is not None and "royxat" not in pk.get("steps", []):
            send_package(st, dt.date(2026, 11, 23))
    if "izohfix|1" not in st["fixes_done"]:
        st["fixes_done"].append("izohfix|1")
        nfix = 0
        for r in st["results"]:
            im = r.get("izoh_m")
            if im and im.get("t"):
                t0 = im["t"]
                for a, b in ONE_TIME_IZOH_FIX:
                    im["t"] = im["t"].replace(a.replace("{U}, ", ""), b.replace("{U}, ", ""))
                nfix += im["t"] != t0
        audit(st, "izoh-imlo", f"{nfix} ta izohda imlo tuzatildi")
        save_state(st, "izohfix|1")
    for rid in ONE_TIME_ALBUM2:
        key = f"albom2|{rid}"
        r = next((x for x in st["results"] if x["id"] == rid), None)
        if key not in st["fixes_done"] and r and r["cert_sent"] and r["cert"]:
            st["fixes_done"].append(key)
            save_state(st, key)
            send_cert(st, r, r["cert"], r.get("paket") or "qayta")
    key = "fish|2026-11-23"
    if key not in st["fixes_done"]:
        st["fixes_done"].append(key)
        gone = roster_dedupe(st)
        audit(st, "fish", f"HR F.I.Sh. röyxati: {len(gone)} ta takror röyxatdan olindi: " + ", ".join(e["ism"] for e in gone))
        save_state(st, key)
    for rid in ONE_TIME_ALBUM:
        key = f"albom|{rid}"
        r = next((x for x in st["results"] if x["id"] == rid), None)
        if key not in st["fixes_done"] and r and r["cert_sent"] and r["cert"]:
            st["fixes_done"].append(key)
            save_state(st, key)
            send_cert(st, r, r["cert"], r.get("paket") or "qayta")
    for day, hm in ONE_TIME_EARLY:
        key = f"erta|{day}|{hm}"
        if key not in st["fixes_done"]:
            st["fixes_done"].append(key)
            st.setdefault("vaqt_kun", {})[day] = hm
            st.setdefault("ism_kun", {})[day] = hm
            audit(st, "erta-yopiş", f"{day}: kun {hm} da yopildi")
            save_state(st, key)
    for day, v, izoh in ONE_TIME_SUMMARY:
        key = f"natija|{day}|{v}"
        if key not in st["fixes_done"]:
            st["fixes_done"].append(key)
            save_state(st, key)
            by = day_counts(st, day)
            r1, _, _ = rating_msg(st, D(day), by)
            say(st, f"✏️ TUZATILGAN REYTING — {sana_txt(D(day))} ({izoh})")
            say(st, r1)
            say(st, counts_msg(by))
    for day, mids in ONE_TIME_REPARSE:
        key = f"qayta-oqish|{day}|{len(mids)}"
        if key not in st["fixes_done"] and st.get("group"):
            st["fixes_done"].append(key)
            save_state(st, key)
            done = reparse_fix(st, day, mids)
            save_state(st, key + " tayyor")
            if done:
                say(st, "✏️ Ism ajratiş xatosi tuzatildi, taşakkurnomalar yuborildi:\n" + "\n".join(done))
                by = day_counts(st, day)
                r1, _, _ = rating_msg(st, D(day), by)
                say(st, f"✏️ TUZATILGAN UMUMIY NATIJA — {sana_txt(D(day))} (Isakova Kamola qöşildi, ismlar töğrilandi)")
                say(st, r1)
                say(st, counts_msg(by))
                lm = day_list_msg(st, D(day))
                if lm:
                    say(st, lm)
                save_state(st, key + " natija")
    for day, a, b in ONE_TIME_RECOVER:
        key = f"tiklash|{day}|{a}-{b}"
        if key not in st["fixes_done"] and st.get("group"):
            st["fixes_done"].append(key)
            added = recover_range(st, day, a, b)
            save_state(st, key)
            say(st, f"🔁 Guruhdagi ötkazib yuborilgan xabarlar qayta öqildi: bugungi hisobga +{added} ta natija qöşildi.")
    if f"dizayn|{ONE_TIME_DESIGN}" not in st["fixes_done"]:
        st["fixes_done"].append(f"dizayn|{ONE_TIME_DESIGN}")
        st["dizayn"] = ONE_TIME_DESIGN
        audit(st, "dizayn", ONE_TIME_DESIGN)
        save_state(st, "dizayn v6")
    for d in ONE_TIME_RESEND:
        key = f"qayta|{d}"
        if key not in st["fixes_done"] and st.get("dizayn") == ONE_TIME_DESIGN:
            st["fixes_done"].append(key)
            save_state(st, key)
            for ch in owners(st):
                tg("sendMessage", chat_id=ch, text=f"🆕 {sana_txt(D(d))} taşakkurnomalari — yangi körinişda (asoschi imzosi va QR-kod bilan):")
                n = copy_certs(st, ch, d, pref="🆕 YANGI KÖRINIŞ\n", video=False)
                tg("sendMessage", chat_id=ch, text=f"✅ {n} ta taşakkurnoma yuborildi. Raqamlari özgarmadi.")
    for d in ONE_TIME_LISTS:
        key = f"royxat|{d}"
        if key not in st["fixes_done"]:
            st["fixes_done"].append(key)
            lm = day_list_msg(st, D(d))
            if lm:
                say(st, lm)
            save_state(st, key)
    for f in ONE_TIME_FIXES:
        key = f"{f['id']}|{f['ism']}"
        if key in st["fixes_done"]:
            continue
        r = next((x for x in st["results"] if x["id"] == f["id"] and f["kut"] in _norm(x["ism"] or "")), None)
        st["fixes_done"].append(key)
        if r:
            d = fix_name(st, r, f["ism"])
            for e in f.get("eski", []):
                st["aliases"][names.alias_key(e, r["filial"])] = {"ism": f["ism"], "filial": r["filial"], "disp": d}
            say(st, f"✏️ #{r['id']}: ism hamma joyda töğrilandi — «{d}». Tuzatilgan taşakkurnoma yuborildi.")
        save_state(st, f"tuzatiş {key}")


def day_list_msg(st, day):
    """Kunning «Kun öqituvçisi» röyxati — guruhdagi tartib (post vaqti) böyiça: ism-şarif, filial, fan."""
    iso = day.isoformat()
    rs = sorted(counted(st, day=iso), key=lambda r: (r["posted"], r["id"]))
    if not rs:
        return None
    L = [f"📋 {sana_txt(day)} — «KUN ÖQITUVÇISI» RÖYXATI ({len(rs)} ta)", "(guruhdagi tartib böyiça)", ""]
    for k, r in enumerate(rs, 1):
        num = f" · №{r['cert']:04d}" if r.get("cert") else ""
        wait = " · ⏳ ism tasdiğini kutmoqda" if held(r) else ""
        L.append(f"{k}. {cname(r)} — {r['filial']}, {names.yangi(fan_of(r))}{num}{wait}")
    return "\n".join(L)


def copy_certs(st, chat, day_iso, pref="", video=True):
    """Şu kuni yuborilgan taşakkurnomalarni (eng oxirgi, tuzatilgan holatida) boşqa akkauntga nusxalaş."""
    last = {}
    for c in st["certs"]:
        if c["sana"] == day_iso:
            last[c["n"]] = c
    sent = 0
    for n in sorted(last):
        r = next((x for x in st["results"] if x["id"] == last[n]["id"]), None)
        if not r or r["holat"] != "hisob":
            continue
        ism = cname(r)
        data = cert_jpg(st, r, ism, n)                      # asl taşakkurnoma bilan bir xil
        cap = pref + st["izoh"].format(ism=ism, filial=r["filial"], fan=r["fan"], raqam=f"{n:04d}", sana=sana_txt(D(r["sana"]))) + hesh_qator(r)
        vid = make_video(st, r, n, ism, data) if video else None
        res = send_album(chat, cap, n, data, vid) if vid else None
        if not res:
            res = tg("sendDocument", chat_id=chat, caption=cap[:1024],
                     files={"document": (f"Kun öqituvçisi {n}.jpg", data, "image/jpeg")})
        if res is not None:
            sent += 1
        time.sleep(0.5)
    return sent


def deliver_now(st, r):
    """Qarordan keyin: paket allaqaçon ketgan bölsa — taşakkurnoma darhol egasiga."""
    if r["holat"] != "hisob" or held(r) or not r.get("paket"):
        return
    if r["cert_sent"] and not r.get("tuzatildi"):
        return
    if r["cert"] is None:
        used = {c["n"] for c in st["certs"]}
        n = st["next"]
        while n in used:
            n += 1
        r["cert"], st["next"] = n, n + 1
        save_state(st, f"raqam #{r['id']}")
    send_cert(st, r, r["cert"], r["paket"])


def resolve(st, r, action, arg, user):
    """Savolga qaror. -> (natija matni) yoki None (tuşunilmadi)."""
    nc = r["nc"]
    kim = who(user)
    if action == "undo":
        if nc["holat"] != "auto" or nc.get("qaror"):
            return "Bu yozuv allaqaçon özgartirilgan."
        nc.update(holat="savol", izoh=f"avtomatik tuzatiş bekor qilindi ({kim}); avval: «{nc['rasmiy']}»", rasmiy=None,
                  xabar=False)
        r["ism_r"] = None
        audit(st, "ism-undo", f"#{r['id']} {kim}")
        post_question(st, r)
        return f"↩️ #{r['id']} savolga aylantirildi."
    if nc.get("qaror"):
        return f"Bu savolga allaqaçon javob berilgan: {nc['qaror']['matn']}"
    if action.startswith("c"):
        i = int(action[1:]) - 1
        if not 0 <= i < len(nc["nomzodlar"]):
            return None
        c = nc["nomzodlar"][i]
        r["ism_r"] = c["disp"]
        st["aliases"][names.alias_key(r["ism"] or "", r["filial"])] = {"ism": c["ism"], "filial": c["filial"], "disp": c["disp"]}
        if not r["filial"]:
            fil = find_filial(c["filial"])
            r["filial"], r["maktab"] = fil
            st["aliases"][names.alias_key(r["ism"] or "", r["filial"])] = {"ism": c["ism"], "filial": c["filial"], "disp": c["disp"]}
        matn = f"{i + 1}-nomzod: «{c['disp']}» ({c['filial']}, {c['fan']})"
    elif action == "new":
        if not r["ism"] or not r["filial"]:
            return "Yangi ustoz qöşiş uçun ism va filial kerak — «Familiya Ism; Filial; fan» deb yozing."
        fans = names.fan_set(r.get("fan", ""))
        st["roster_add"].append({"ism": r["ism"], "filial": r["filial"], "fan": next(iter(fans), r.get("fan") or "—"),
                                 "tur": "asosiy", "qoshildi": now().date().isoformat(), "kim": kim})
        r["ism_r"] = names.display(r["ism"])
        matn = f"yangi ustoz — «{r['ism_r']}» röyxatga qöşildi ({r['filial']})"
    elif action == "post":
        if not r["ism"]:
            return None
        r["ism_r"] = names.display(r["ism"])
        matn = f"postdagi ism bilan — «{r['ism_r']}» (röyxatga qöşilmadi)"
    elif action == "no":
        r["holat"], r["sabab"] = "bekor", f"RegMon qarori: kiritilmasin ({kim})"
        r["ism_r"] = None
        matn = "kiritilmasin — natija hisobdan çiqarildi, taşakkurnoma berilmaydi"
    elif action == "text":
        parts = [x.strip() for x in arg.split(";")]
        ism, _ = split_name(" ".join(w[:1].upper() + w[1:] for w in parts[0].split()))
        if not ism:
            return None
        fil = find_filial(parts[1]) if len(parts) > 1 and parts[1] else None
        if len(parts) > 1 and parts[1] and not fil:
            return None
        if fil:
            r["filial"], r["maktab"] = fil
        if len(parts) > 2 and parts[2]:
            r["fan"] = parts[2]
        chk = names.check(st, ism, r["filial"], r.get("fan", ""))
        if chk["holat"] not in ("ok", "auto") and len(parts) < 2:
            return None                       # erkin gap ism deb taxmin qilinmaydi
        if chk["holat"] == "ok" or (chk["holat"] == "auto" and len(parts) < 2):
            r["ism_r"] = chk["rasmiy"]
            e = chk["nomzodlar"][0] if chk["nomzodlar"] else None
            if e:
                st["aliases"][names.alias_key(r["ism"] or "", r["filial"])] = {"ism": e["ism"], "filial": e["filial"], "disp": chk["rasmiy"]}
            matn = f"«{chk['rasmiy']}» (röyxat böyiça) — {r['filial']}"
        else:
            r["ism_r"] = names.display(ism)
            matn = f"yozilgan ism bilan — «{r['ism_r']}» ({r['filial'] or '—'}; röyxatda yöq)"
    else:
        return None
    if r["holat"] == "tekshir" and r["ism"] and r["filial"] and r.get("sabab", "").startswith("filial topilmadi") \
            and "natija" not in r["sabab"]:
        r["holat"], r["sabab"] = "hisob", "filial RegMon qarori bilan aniqlandi"
        recheck_cap(st, r)
    nc["qaror"] = {"matn": matn, "kim": kim, "ts": now().isoformat(timespec="seconds"), "action": action}
    audit(st, "ism-qaror", f"#{r['id']} {r['ism']}: {matn} — {kim}")
    deliver_now(st, r)
    return f"✅ #{r['id']}: {matn}"


ANS = [("kiritilmasin", "no"), ("kiritma", "no"), ("bekor", "no"), ("yangi", "new"), ("postdagi", "post"),
       ("postdagidek", "post"), ("shundayligicha", "post")]


def parse_answer(text):
    t = (text or "").strip()
    low = _norm(t).strip(" .!")
    if re.fullmatch(r"\d", low):
        return f"c{low}", ""
    for k, a in ANS:
        if low.startswith(_norm(k)):
            return a, ""
    return "text", t


def finish_q(st, chat, mid, r, res):
    """Savol xabarini yopiş: qaror yoziladi, tugmalar olinadi."""
    tg("editMessageText", chat_id=chat, message_id=mid, text=(q_text(st, r) + f"\n\n{res}\n👤 {r['nc']['qaror']['kim']}")[:4000],
       disable_web_page_preview=True)



# ================================================================ shablon (Tahrir guruhi a'zolari uçun)
SHABLON_KESH = 6 * 3600


def tahrir_azo(st, uid):
    """Tahrir guruhi a'zosimi (yoki egasi/ruxsatli). Natija 6 soat eslab qolinadi."""
    if uid in owners(st):
        return True
    if not st.get("tahrir"):
        return False
    kesh = st.setdefault("tahrir_azo", {})
    v = kesh.get(str(uid))
    if v and time.time() - v[1] < SHABLON_KESH:
        return v[0]
    res = tg("getChatMember", chat_id=st["tahrir"], user_id=uid) or {}
    ok = (res.get("status") if isinstance(res, dict) else None) in ("creator", "administrator", "member", "restricted")
    kesh[str(uid)] = [ok, time.time()]
    return ok


def _phon_words(s):
    return [names.phon(w) for w in names.canon(s).split(" ") if w]


def ustoz_qidir(st, q):
    qt = [w for w in _phon_words(q) if len(w) >= 3]
    if not qt:
        return []
    out, seen = [], set()
    for e in names.roster(st):
        nw = _phon_words(e["ism"])
        if all(any(w.startswith(t) for w in nw) for t in qt):
            key = (names.yangi(e["ism"]), e["filial"])
            if key not in seen:
                seen.add(key)
                out.append(e)
    return out


def fan_txt(e):
    """«<Fan> ustozi» yorliği (parse_post şuni taniydi)."""
    f = names.yangi((e.get("fan") or "").strip())
    if _norm(f).startswith(("boshlan", "boslan")):
        f = "Boşlanğiç"
    return (f + " ustozi") if f else "Ustoz"


def shablon(e):
    import html as _h
    hf, hn = heshteg(e["filial"]), fan_heshteg(e.get("fan"))
    t = (f"Sana: {now().strftime('%d.%m.%Y')}\n"
         f"Filial: {e['filial']} {hf}".rstrip() + "\n" +
         f"{fan_txt(e)}: {names.yangi(e['ism'])} {hn}".rstrip() + "\n"
         f"Dars: \n"
         f"Natija: 25 ball — “Kun öqituvçisi”")
    return t, "<code>" + _h.escape(t) + "</code>"


def shablon_msg(e):
    """Oddiy matn (kod şrifti emas) + «📋 Nusxa olish» tugmasi — bosilsa matn toza holda nusxalanadi."""
    t = shablon(e)[0]
    kb = {"inline_keyboard": [[{"text": "📋 Nusxa olish", "copy_text": {"text": t}}]]}
    return {"text": t, "reply_markup": json.dumps(kb, ensure_ascii=False)}


SHABLON_HELP = ("✍️ Ustoz ismi yoki familiyasining bir qismini yozing (masalan: <b>/u nigina</b> yoki <b>/u açilova nig</b>).\n"
                "Bot röyxatdan topib, tayyor shablonni beradi: «📋 Nusxa olish» tugmasini bosing, "
                "guruhga qöyib, «Dars» va izohni qöşasiz.")


def shablon_javob(st, chat, q, **kw):
    def send(**a):
        return tg("sendMessage", chat_id=chat, **a, **kw)
    if q.lower() in ("/start", "/help", "/shablon", ""):
        send(text=SHABLON_HELP, parse_mode="HTML")
        return
    found = ustoz_qidir(st, q)
    if not found:
        send(text=f"«{q[:40]}» röyxatda topilmadi. Boşqaça yozib köring (familiya yoki ism).")
    elif len(found) == 1:
        sm = shablon_msg(found[0])
        if not send(**sm):
            send(text=sm["text"])
    elif len(found) <= 10:
        kb = [[{"text": f"{names.yangi(e['ism'])} · {e['filial']}"[:60], "callback_data": f"u|{e['k']}"}] for e in found]
        send(text=f"{len(found)} ta ustoz topildi, keragini tanlang:",
             reply_markup=json.dumps({"inline_keyboard": kb}, ensure_ascii=False))
    else:
        send(text=f"{len(found)} ta ustoz çiqdi — aniqroq yozing (familiya + ism).")


def shablon_cb(st, cq):
    uid = (cq.get("from") or {}).get("id")
    if not tahrir_azo(st, uid):
        tg("answerCallbackQuery", callback_query_id=cq["id"], text="Ruxsat yöq.")
        return False
    k = int(cq["data"].split("|")[1])
    e = next((x for x in names.roster(st) if x["k"] == k), None)
    tg("answerCallbackQuery", callback_query_id=cq["id"])
    if e:
        msg = cq["message"]
        sm = shablon_msg(e)
        if not tg("editMessageText", chat_id=msg["chat"]["id"], message_id=msg["message_id"], **sm):
            tg("editMessageText", chat_id=msg["chat"]["id"], message_id=msg["message_id"], text=sm["text"])
    return False


def tahrir_shablon(st, m):
    """Tahrir guruhida: «/u nigina» yoki «@kun_oqituvchisi_bot nigina» -> şu yerning özida shablon."""
    t = (m.get("text") or "").strip()
    head, _, q = t.partition(" ")
    if head.lower().split("@")[0] not in ("/u", "/ustoz", "/shablon") and head.lower() != "@kun_oqituvchisi_bot":
        return False
    kw = {"reply_to_message_id": m["message_id"]}
    if m.get("message_thread_id") and m.get("is_topic_message"):
        kw["message_thread_id"] = m["message_thread_id"]
    shablon_javob(st, m["chat"]["id"], q.strip() or "/help", **kw)
    return True

def handle_callback(st, cq):
    data = cq.get("data") or ""
    if data.startswith("u|") and ((cq.get("message") or {}).get("chat", {}).get("type") == "private"
                                  or (cq.get("message") or {}).get("chat", {}).get("id") == st.get("tahrir")):
        return shablon_cb(st, cq)
    if data.startswith("t|") and (cq.get("message") or {}).get("chat", {}).get("id") == st.get("tahrir"):
        return handle_tahrir_cb(st, cq)
    msg = cq.get("message") or {}
    chat = msg.get("chat", {}).get("id")
    if not data.startswith("n|") or (chat != st.get("regmon") and chat not in owners(st)):
        tg("answerCallbackQuery", callback_query_id=cq["id"], text="Bu tugma bu yerda ishlamaydi.")
        return False
    _, rid, action = data.split("|")
    r = next((x for x in st["results"] if x["id"] == int(rid)), None)
    if not r:
        tg("answerCallbackQuery", callback_query_id=cq["id"], text="Yozuv topilmadi.")
        return False
    res = resolve(st, r, action, "", cq.get("from"))
    tg("answerCallbackQuery", callback_query_id=cq["id"], text=(res or "Tuşunmadim")[:190])
    if res and action != "undo" and r["nc"].get("qaror"):
        finish_q(st, chat, msg["message_id"], r, res)
    return True


def handle_answer_msg(st, m):
    """RegMon (yoki egasi) savol xabariga reply qilib yozdi."""
    chat = m["chat"]["id"]
    rep = m.get("reply_to_message") or {}
    rid = st["qmsg"].get(f"{chat}:{rep.get('message_id')}")
    if not rid:
        return False
    r = next((x for x in st["results"] if x["id"] == rid), None)
    if not r:
        return False
    action, arg = parse_answer(m.get("text") or "")
    res = resolve(st, r, action, arg, m.get("from"))
    if res is None:
        tg("sendMessage", chat_id=chat, reply_to_message_id=m["message_id"],
           text="🤔 Tuşunmadim — savol oçiq qoldi. Yozing: raqam (1, 2…), «yangi», «postdagi», «kiritilmasin» "
                "yoki «Familiya Ism; Filial; fan».")
        return False
    tg("sendMessage", chat_id=chat, reply_to_message_id=m["message_id"], text=res)
    if r["nc"].get("qaror"):
        finish_q(st, chat, rep["message_id"], r, res)
    return True


def note_chat(st, chat, frm=None, text=""):
    """Guruhlarni qayd etiş; RegMon guruhini aniqlaş."""
    cid, title = chat["id"], chat.get("title") or ""
    st["chats"][str(cid)] = title
    if cid == st.get("group"):
        return
    t = _norm(title).replace(" ", "")
    if st.get("regmon") is None and ("regmon" in t or ("registon" in t and "monitoring" in t)):
        st["regmon"] = cid
        audit(st, "regmon", f"guruh aniqlandi: {title} ({cid})")
        say(st, f"✅ RegMon guruhi aniqlandi: «{title}». Ismlar tekşiruvi har kuni 17:45 da şu guruhga yuboriladi.")
    if (text or "").split("@")[0].strip().lower() == "/regmon" and frm and frm.get("id") in owners(st):
        st["regmon"] = cid
        audit(st, "regmon", f"egasi belgiladi: {title} ({cid})")
        tg("sendMessage", chat_id=cid, text="✅ Bu guruh ismlar tekşiruvi uçun belgilandi. Har kuni 17:45 da savollar şu yerga keladi.")
        say(st, f"✅ RegMon guruhi belgilandi: «{title}».")


def note_topic(st, m):
    """«Tahrir uchun» guruhi mavzularini (sahifalarini) qayd etiş."""
    cid = m["chat"]["id"]
    t = _norm(m["chat"].get("title", ""))
    if st.get("tahrir") is None and "tahrir" in t:
        st["tahrir"] = cid
        audit(st, "tahrir", f"guruh aniqlandi: {m['chat'].get('title')} ({cid})")
        say(st, f"✅ «{m['chat'].get('title')}» guruhi aniqlandi. Har kuni 17:00 da har bir mavzuga sörov yuboriladi.")
    if cid != st.get("tahrir"):
        return
    tid = m.get("message_thread_id")
    if not tid or not m.get("is_topic_message", True):
        return
    name = ((m.get("forum_topic_created") or {}).get("name") or (m.get("forum_topic_edited") or {}).get("name") or
            ((m.get("reply_to_message") or {}).get("forum_topic_created") or {}).get("name"))
    tp = st["topics"].setdefault(str(cid), {})
    if str(tid) not in tp or name:
        if str(tid) not in tp:
            audit(st, "mavzu", f"{name or tid}")
        tp[str(tid)] = name or tp.get(str(tid)) or f"Mavzu {tid}"


def tahrir_tick(st, t):
    """17:00 — har bir mavzuga: «Bugun yana Kun öqituvçisi çiqarasizmi?» (Ha / Yöq)."""
    if not st.get("tahrir"):
        st["tahrir"] = next((int(k) for k, v in st["chats"].items() if "tahrir" in _norm(v)), None)
    cid = st.get("tahrir")
    today = t.date().isoformat()
    key = f"{today}|tahrir"
    if not cid or (t.hour, t.minute) < (17, 0) or key in st["packages"]:
        return False
    if today in (st.get("vaqt_kun") or {}):      # kun erta yopilgan — bugun boşqa çiqmaydi
        st["packages"][key] = {"ts": t.isoformat(), "ids": [], "steps": ["erta yopildi"]}
        return True
    st["packages"][key] = {"ts": t.isoformat(), "ids": [], "steps": []}
    tps = st["topics"].get(str(cid), {})
    if not tps:
        say(st, "ℹ️ «Tahrir uchun» guruhida mavzular hali aniqlanmagan — har bir mavzuga bittadan xabar yozing.")
        return True
    q = st["tahrir_q"].setdefault(today, {})
    for tid, name in tps.items():
        res = tg("sendMessage", chat_id=cid, message_thread_id=int(tid),
                 text=f"❓ {sana_txt(t.date())}: bugun yana «Kun öqituvçisi» çiqarasizmi?",
                 reply_markup={"inline_keyboard": [[{"text": "✅ Ha", "callback_data": f"t|{today}|{tid}|ha"},
                                                     {"text": "❌ Yöq", "callback_data": f"t|{today}|{tid}|yoq"}]]})
        q[tid] = {"nom": name, "msg": res["message_id"] if res else None, "javob": None, "kim": None, "ts": None}
        time.sleep(0.3)
    audit(st, "tahrir", f"{today}: {len(tps)} ta mavzuga sörov")
    return True


def handle_tahrir_cb(st, cq):
    _, day, tid, ans = cq["data"].split("|")
    q = st["tahrir_q"].get(day, {}).get(tid)
    if not q:
        tg("answerCallbackQuery", callback_query_id=cq["id"], text="Sörov topilmadi.")
        return False
    q.update(javob=ans, kim=who(cq.get("from")), ts=now().isoformat(timespec="seconds"))
    txt = "✅ Ha — yana çiqariladi" if ans == "ha" else "❌ Yöq — bugun boşqa yöq"
    tg("answerCallbackQuery", callback_query_id=cq["id"], text=txt)
    tg("editMessageText", chat_id=cq["message"]["chat"]["id"], message_id=cq["message"]["message_id"],
       text=f"❓ {sana_txt(D(day))}: bugun yana «Kun öqituvçisi» çiqarasizmi?\n\n{txt}\n👤 {q['kim']}",
       reply_markup={"inline_keyboard": [[{"text": "✅ Ha", "callback_data": f"t|{day}|{tid}|ha"},
                                           {"text": "❌ Yöq", "callback_data": f"t|{day}|{tid}|yoq"}]]})
    audit(st, "tahrir-javob", f"{day} {q['nom']}: {ans} — {q['kim']}")
    return True


def has_ha(st, iso):
    return any(v["javob"] == "ha" for v in st["tahrir_q"].get(iso, {}).values())


def tahrir_owner_report(st, day):
    """17:45 — Ha/Yöq javoblari faqat egasining şaxsiy çatiga."""
    q = st["tahrir_q"].get(day.isoformat(), {})
    if not q:
        return
    txt = "🗂 TAHRIR GURUHI — " + sana_txt(day) + tahrir_lines(st, day)
    if has_ha(st, day.isoformat()):
        txt += ("\n\nℹ️ «Ha» javoblari bor — bugun 17:00 dan keyin yana «Kun öqituvçisi» çiqadi. "
                f"Ularning hammasi {st['vaqt']} dagi yakuniy paketda yuboriladi. "
                f"{st['vaqt']} dan keyin çiqqanlari ertangi kun hisobiga qöşiladi.")
    say(st, txt)


def tahrir_lines(st, day):
    q = st["tahrir_q"].get(day.isoformat(), {})
    if not q:
        return ""
    ha = [v["nom"] for v in q.values() if v["javob"] == "ha"]
    yoq = [v["nom"] for v in q.values() if v["javob"] == "yoq"]
    jy = [v["nom"] for v in q.values() if not v["javob"]]
    L = ["", "🗂 Tahrir guruhi javoblari:"]
    if ha:
        L.append("✅ Yana çiqaradi: " + ", ".join(ha))
    if yoq:
        L.append("❌ Bugun boşqa yöq: " + ", ".join(yoq))
    if jy:
        L.append("⏳ Javob bermagan: " + ", ".join(jy))
    return "\n".join(L)


def handle_roster_doc(st, m):
    """Egasi yangi röyxat faylini (.txt) yubordi."""
    d = m["document"]
    f = tg("getFile", file_id=d["file_id"])
    if not f or not TOKEN:
        return False
    raw = requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{f['file_path']}", timeout=60).content
    try:
        new = names.parse_roster_text(raw.decode("utf-8"))
    except Exception:
        new = []
    if len(new) < 50:
        say(st, "Faylda röyxat topilmadi (kamida 50 ta ustoz bölişi kerak). Shakl: «=== FILIAL ===» va «- Fan: Ism; Ism».")
        return False
    old = {(names.display(e["ism"]), e["filial"]) for e in (st.get("roster") or names.base_roster())}
    nw = {(names.display(e["ism"]), e["filial"]) for e in new}
    add, rem = sorted(nw - old), sorted(old - nw)
    st["roster"] = new
    audit(st, "royxat", f"yangi röyxat: {len(new)} ta (+{len(add)}, -{len(rem)})")
    say(st, f"✅ Yangi röyxat qabul qilindi: {len(new)} ta ustoz.\n\n➕ Qöşilgan ({len(add)}):\n" +
        "\n".join(f"{a} — {b}" for a, b in add[:60]) + f"\n\n➖ Çiqarilgan ({len(rem)}):\n" +
        "\n".join(f"{a} — {b}" for a, b in rem[:60]))
    return True


# ================================================================ egasi buyruqlari
HELP = """Boşqaruv buyruqlari (faqat siz uçun):
/u ism — post shabloni (masalan: /u nigina)
/bugun — bugungi hisob
/reyting — oylik reyting
/rekordlar — rekordlar holati
/top10 — tarixiy oylik Top-10
/top5 — kunlik Top-5 röyxatlar
/kutilmoqda — tekşiriş kutilayotganlar
/tasdiq ID — natijani tasdiqlaş
/bekor ID sabab — natijani bekor qiliş
/tuzat ID Familiya Ism; Filial; fan — tuzatiş
/yangi Familiya Ism; Filial; fan — qölda natija qöşiş
/xodim Filial son sabab — öqituvçilar sonini yangilaş
/oldindan — paketni oldindan köriş
/yubor — paketni hozir yuboriş
/vaqt 18:00 · /raqam 160 · /holat

Ismlar tekşiruvi (rasmiy röyxat):
/ismlar — oçiq savollar (qayta yuboriladi)
/royxat [Filial] — röyxat holati
/ustoz_qosh Familiya Ism; Filial; fan — röyxatga qöşiş
/kunlik [YYYY-MM-DD] — kunlik röyxat (ism, filial, fan)
/ruxsat ID — boşqa akkauntga ham hammasi borsin · /ruxsat_ol ID
/ism ID Familiya Ism — ismni hamma joyda töğrilaş (taşakkurnoma qayta yuboriladi)
/ismvaqt 17:45 — ismlar tekşiruvi vaqti · /ismhozir — hozir yuboriş
/regmon — RegMon guruhi holati (guruhda /regmon deb yozsangiz, şu guruh belgilanadi)
Yangi röyxat: .txt faylini şu çatga yuboring."""


def find_r(st, arg):
    m = re.match(r"#?(\d+)", arg or "")
    return next((r for r in st["results"] if m and r["id"] == int(m.group(1))), None)


def handle_private(st, m):
    chat = m["chat"]["id"]
    text = (m.get("text") or "").strip()
    if st["owner"] is None and text.startswith("/start"):
        st["owner"] = chat
        say(st, HELP)
        return True
    if chat not in owners(st) and text.split("@")[0].lower() in ("/ulash", "/ulaş"):   # egasining ikkinçi profili
        frm = m.get("from") or {}
        st.setdefault("kutish", {})[str(chat)] = who(frm)
        say(st, f"🔐 Ulaniş sörovi: {who(frm)}\nID: {chat}\n\nŞu profilga ham sizga boradigan barça maʼlumotlar borsin desangiz: /ruxsat {chat}")
        tg("sendMessage", chat_id=chat, text="Sörovingiz Monitoring bölimi rahbariga yuborildi. Ruxsat berilgaç, barça maʼlumotlar şu yerga ham keladi.")
        return True
    if chat not in owners(st) and tahrir_azo(st, chat):       # Tahrir guruhi a'zosi — faqat shablon
        shablon_javob(st, chat, text)
        return False
    if chat not in owners(st):
        frm = m.get("from") or {}
        kut = st.setdefault("kutish", {})
        if str(chat) not in kut:
            kut[str(chat)] = who(frm)
            say(st, f"🔐 Botga yangi akkaunt yozdi: {who(frm)}\nID: {chat}\n\nŞu akkauntga ham sizga boradigan barça "
                    f"maʼlumotlar borsin desangiz: /ruxsat {chat}")
            tg("sendMessage", chat_id=chat, text="Bu bot faqat Monitoring bölimi rahbari uçun. Sörovingiz rahbarga yuborildi.")
            return True
        tg("sendMessage", chat_id=chat, text="Bu bot faqat Monitoring bölimi rahbari uçun. Sörovingiz rahbarda turibdi.")
        return False
    if m.get("document") and "kalit" in m["document"].get("file_name", "").lower() and chat == st.get("owner"):
        return handle_portal_key(st, m)
    if m.get("document") and (m["document"].get("file_name", "").lower().endswith(".txt")):
        return handle_roster_doc(st, m)
    if m.get("reply_to_message") and handle_answer_msg(st, m):
        return True
    head = text.split(" ")[0].split("@")[0].lower()
    if head in ("/u", "/ustoz", "/shablon"):                # egasi uçun shablon faqat buyruq bilan
        shablon_javob(st, chat, text.partition(" ")[2].strip())
        return False
    if not text.startswith("/"):                           # oddiy gap («ok», «rahmat») — javob bermaydi
        return False
    cmd, _, arg = text.partition(" ")
    cmd, arg = cmd.split("@")[0].lower(), arg.strip()
    t = now()
    month = t.date().isoformat()[:7]
    if cmd in ("/start", "/help"):
        say(st, HELP)
    elif cmd == "/bugun":
        rs = [r for r in st["results"] if r["sana"] == t.date().isoformat()]
        L = [f"📅 {sana_txt(t.date())} — hisobga olingan: {len([r for r in rs if r['holat'] == 'hisob'])} ta", ""]
        L += [f"#{r['id']} {'✅' if r['holat'] == 'hisob' else '⏳' if r['holat'] == 'tekshir' else '❌'} {r['ism']} — {r['filial']}"
              for r in rs]
        L += ["", counts_msg(day_counts(st, t.date().isoformat()))]
        say(st, "\n".join(L))
    elif cmd == "/reyting":
        say(st, rating_msg(st, t.date(), day_counts(st, t.date().isoformat()))[0])
    elif cmd == "/kutilmoqda":
        rs = [r for r in st["results"] if r["holat"] == "tekshir"]
        say(st, "\n\n".join(f"#{r['id']} {r['ism'] or '—'} · {r['filial'] or '—'} · {r['sana']}\n{r['sabab']}\n{r['link']}"
                            for r in rs) or "Tekşiriş kutilayotgan natija yöq.")
    elif cmd in ("/tasdiq", "/bekor", "/tuzat"):
        r = find_r(st, arg)
        if not r:
            say(st, "ID topilmadi. /kutilmoqda röyxatidan oling.")
            return False
        if cmd == "/tasdiq":
            if not (r["ism"] and r["filial"]):
                say(st, f"#{r['id']}: ism yoki filial yöq — avval /tuzat {r['id']} Familiya Ism; Filial; fan")
                return False
            r["holat"], r["sabab"] = "hisob", "egasi tasdiqladi"
            audit(st, "tasdiq", f"#{r['id']} {r['ism']}")
            say(st, f"✅ #{r['id']} {r['ism']} hisobga olindi. Keyingi paketda yuboriladi.")
        elif cmd == "/bekor":
            sab = arg.split(" ", 1)[1] if " " in arg else "egasi bekor qildi"
            r["holat"], r["sabab"] = "bekor", sab
            audit(st, "bekor", f"#{r['id']} {r['ism']}: {sab}")
            say(st, f"❌ #{r['id']} {r['ism']} bekor qilindi. Hisoblar qayta hisoblandi.")
        else:
            body = arg.split(" ", 1)[1] if " " in arg else ""
            parts = [x.strip() for x in body.split(";")]
            ism, _ = split_name(parts[0] if parts else "")
            fil = find_filial(parts[1]) if len(parts) > 1 else None
            if not ism:
                say(st, f"Yozilişi: /tuzat {r['id']} Familiya Ism; Filial; fan")
                return False
            before = (r["ism"], r["filial"])
            r["ism"], r["ism_n"] = ism, name_key(ism)
            if fil:
                r["filial"], r["maktab"] = fil
            if len(parts) > 2 and parts[2]:
                r["fan"] = parts[2]
            r["qolda"] = True
            apply_check(st, r, force=True)
            if held(r):
                r["ism_r"] = names.display(ism)
                r["nc"]["qaror"] = {"matn": f"egasi /tuzat bilan: «{r['ism_r']}»", "kim": "egasi",
                                    "ts": t.isoformat(timespec="seconds"), "action": "tuzat"}
            if r["cert_sent"] and r["ism_r"] != r.get("cert_ism"):
                r["tuzatildi"] = True
            if r["cert_sent"]:
                r["tuzatildi"] = True
            audit(st, "tuzatiş", f"#{r['id']}: {before} -> {(r['ism'], r['filial'])}")
            say(st, f"✏️ #{r['id']} tuzatildi: {r['ism']} — {r['filial']}." + (" Tuzatilgan taşakkurnoma keyingi paketda keladi." if r["cert_sent"] else ""))
        return True
    elif cmd == "/yangi":
        parts = [x.strip() for x in arg.split(";")]
        ism, _ = split_name(parts[0] if parts else "")
        fil = find_filial(parts[1]) if len(parts) > 1 else None
        if not ism or not fil:
            say(st, "Yozilişi: /yangi Karimov Anvar; Çilonzor; matematika fani öqituvçisi")
            return False
        st["rid"] += 1
        r = {"id": st["rid"], "chat": chat, "mid": -st["rid"], "link": "", "media": None,
             "posted": t.isoformat(timespec="seconds"), "sana": kun_sanasi(st, t).isoformat(), "ism": ism, "ism_n": name_key(ism),
             "filial": fil[0], "maktab": fil[1], "fan": parts[2] if len(parts) > 2 else "", "dars": "", "natija": "qölda",
             "matn": "qölda", "holat": "hisob", "sabab": "egasi qölda qöşdi", "forward": False, "paket": None,
             "cert": None, "cert_sent": False, "tuzatildi": False}
        recheck_cap(st, r)
        st["results"].append(r)
        apply_check(st, r)
        if held(r):
            r["ism_r"] = names.display(ism)
            r["nc"]["qaror"] = {"matn": "egasi qölda kiritdi", "kim": "egasi", "ts": t.isoformat(timespec="seconds"),
                                "action": "qolda"}
        audit(st, "qölda", f"#{r['id']} {ism} {fil[0]}")
        say(st, f"✅ #{r['id']} {ism} — {fil[0]} ({r['holat']})")
        return True
    elif cmd == "/xodim":
        mm = re.match(r"^(\S+)\s+(\d+)\s*(.*)$", arg)
        fil = find_filial(mm.group(1)) if mm else None
        if not fil:
            say(st, "\n".join(f"{f}: {n}" for f, n in xodimlar(st, month).items()) +
                f"\nJami: {sum(xodimlar(st, month).values())}\n\nYangilaş: /xodim Çilonzor 55 sabab")
            return False
        counts = dict(xodimlar(st, month))
        counts[fil[0]] = int(mm.group(2))
        st["xodim_v"].append({"from": f"{month}-01", "counts": counts, "sabab": mm.group(3) or "egasi tuzatişi",
                              "kiritildi": t.date().isoformat()})
        audit(st, "xodim", f"{fil[0]} = {mm.group(2)} ({mm.group(3)})")
        say(st, f"✅ {fil[0]}: {mm.group(2)} nafar ({month} oyi uçun). Bu qayta hisoblaş — yangi mehnat natijasi emas.")
        return True
    elif cmd == "/oldindan":
        pk = build_package(st, t.date())
        if not pk:
            say(st, "Yuboriladigan yangi natija yöq.")
        else:
            say(st, "👁 OLDINDAN KÖRIŞ (yuborilmagan)\n\n" + pk["rating"])
            say(st, pk["counts"])
            say(st, "Taşakkurnomalar tartibi:\n" + "\n".join(f"{r['filial']} — {r['ism']}" for r in pk["certs"]))
    elif cmd == "/yubor":
        if not send_package(st, t.date(), f"qölda-{t.strftime('%H%M%S')}"):
            say(st, "Yuboriladigan yangi natija yöq.")
        return True
    elif cmd in ("/rekordlar", "/top10", "/top5"):
        rs = records_state(st, t.date())
        if cmd == "/top10":
            say(st, "📈 TARIXIY OYLIK TOP-10\n\n" + "\n".join(
                f"{i}. {f} — {str(p).replace('.', ',')}% — {ym_txt(ym, y)}{' (joriy, oy yakunlanmagan)' if c else ''}"
                for i, (f, p, ym, y, c) in enumerate(rs["top10"], 1)))
        elif cmd == "/top5":
            say(st, "UMUMIY KUNLIK TOP-5:\n" + "\n".join(f"{i}. {sana_txt(D(k), True)} — {v} ta" for i, (k, v) in enumerate(rs["top_sys"], 1))
                + "\n\nBIR FILIAL KUNLIK TOP-5:\n" + "\n".join(f"{f} — {n} ta — {sana_txt(D(s), True)}" for f, n, s in rs["top_br"])
                + "\n\n(mavjud tasdiqlangan arxiv böyiça)")
        else:
            order, ranks, frac, cnt, xod = ranking(st, month)
            sysp = Fraction(sum(cnt.values()), sum(xod.values()))
            L = ["🏅 REKORDLAR (mavjud tasdiqlangan arxiv böyiça)", "",
                 "Tarixiy mutlaq oylik rekord: Farğona — 92,5% (may, 2025–2026)",
                 "Joriy öquv yili oylik rekordi: Çilonzor — 88,6% (oktabr, 2026–2027)", "",
                 "Filiallarning şaxsiy rekordlari:"]
            for f in FILIALLAR:
                b = rs["best"].get(f)
                known = any(h[0] == f for h in st["monthly_hist"])
                L.append(f"• {f}: {str(b[1]).replace('.', ',')}% — {ym_txt(b[2], b[3])}" +
                         ("" if known else " (faqat joriy oy maʼlum — tarixiy arxiv yöq)"))
            L += ["", f"Butun tizim joriy oylik foizi: {pct1(sysp)}% ({sum(cnt.values())} / {sum(xod.values())})",
                  f"Kunlik eng yuqori (tizim): {rs['top_sys'][0][1]} ta — {sana_txt(D(rs['top_sys'][0][0]), True)}",
                  f"Bir filial kunlik eng yuqori: {rs['top_br'][0][0]} — {rs['top_br'][0][1]} ta — {sana_txt(D(rs['top_br'][0][2]), True)}",
                  "", "Tekşirilmagan (töliq arxiv yöq): haftalik va oylik natijalar soni rekordlari, oldingi oy / ötgan yilga nisbatan ösiş, "
                  "oylik ğoliblik va ketma-ket ğoliblik, ketma-ket natijali nazorat kunlari, 50% ga eng tez erişiş (nazorat taqvimi kerak), "
                  "tizimning tarixiy oylik soni va foizi."]
            say(st, "\n".join(L))
    elif cmd == "/ismlar":
        rs = [r for r in st["results"] if r["holat"] in ("hisob", "tekshir") and held(r)]
        if not rs:
            say(st, "✅ Oçiq ism savollari yöq.")
        else:
            say(st, f"Oçiq ism savollari: {len(rs)} ta — {'RegMon guruhiga' if st.get('regmon') else 'şu yerga'} qayta yuborildi.")
            for r in rs:
                post_question(st, r)
        return True
    elif cmd == "/royxat":
        R = names.roster(st)
        fil = find_filial(arg) if arg else None
        if fil:
            by = {}
            for e in R:
                if e["filial"] == fil[0]:
                    by.setdefault(e["fan"], []).append(names.display(e["ism"]))
            say(st, f"📚 {fil[0]} — {sum(len(v) for v in by.values())} ta ustoz\n\n" +
                "\n\n".join(f"{k}: " + "; ".join(v) for k, v in sorted(by.items())))
        else:
            cnt = {}
            for e in R:
                cnt[e["filial"]] = cnt.get(e["filial"], 0) + 1
            say(st, "📚 Rasmiy röyxat (" + ("yangilangan fayl" if st.get("roster") else "portal, 13.11.2026") + f"): {len(R)} ta ustoz\n" +
                "\n".join(f"{f}: {cnt.get(f, 0)}" for f in FILIALLAR) +
                f"\n\nQaror bilan qöşilganlar: {len(st['roster_add'])} ta · Eslab qolingan tuzatişlar: {len(st['aliases'])} ta"
                "\n\nFilial böyiça: /royxat Çilonzor")
    elif cmd == "/ustoz_qosh":
        parts = [x.strip() for x in arg.split(";")]
        ism, _ = split_name(" ".join(w[:1].upper() + w[1:] for w in parts[0].split()) if parts and parts[0] else "")
        fil = find_filial(parts[1]) if len(parts) > 1 else None
        if not ism or not fil:
            say(st, "Yozilişi: /ustoz_qosh Karimova Dilnoza; Çilonzor; ingliz tili")
            return False
        fans = names.fan_set(parts[2] if len(parts) > 2 else "")
        st["roster_add"].append({"ism": ism, "filial": fil[0], "fan": next(iter(fans), parts[2] if len(parts) > 2 else "—"),
                                 "tur": "asosiy", "qoshildi": t.date().isoformat(), "kim": "egasi"})
        audit(st, "royxat+", f"{ism} {fil[0]}")
        say(st, f"✅ Röyxatga qöşildi: {names.display(ism)} — {fil[0]}")
        return True
    elif cmd == "/ruxsat":
        if not arg.lstrip("-").isdigit():
            kut = st.get("kutish", {})
            say(st, "Ruxsat kutayotganlar:\n" + ("\n".join(f"{k} — {v}" for k, v in kut.items()) or "yöq") +
                "\n\nQöşimça akkauntlar: " + (", ".join(map(str, st.get("extra_owners", []))) or "yöq") +
                "\n\nBerish: /ruxsat ID · Olib taşlaş: /ruxsat_ol ID")
            return False
        cid = int(arg)
        st.setdefault("extra_owners", [])
        if cid not in st["extra_owners"] and cid != st["owner"]:
            st["extra_owners"].append(cid)
        st.get("kutish", {}).pop(str(cid), None)
        audit(st, "ruxsat", f"{cid}")
        say(st, f"✅ {cid} akkauntiga ruxsat berildi — endi barça hisobot va taşakkurnomalar unga ham boradi.")
        tg("sendMessage", chat_id=cid, text=HELP)
        n = copy_certs(st, cid, t.date().isoformat())
        if n:
            tg("sendMessage", chat_id=cid, text=f"📎 Bugun ({sana_txt(t.date())}) avval yuborilgan {n} ta taşakkurnoma nusxasi yuborildi.")
            say(st, f"📎 Bugungi {n} ta taşakkurnoma {cid} akkauntiga ham yuborildi.")
        return True
    elif cmd == "/kunlik":
        day = D(arg) if re.match(r"^\d{4}-\d{2}-\d{2}$", arg or "") else t.date()
        say(st, day_list_msg(st, day) or "Bu kunda natija yöq.")
        return False
    elif cmd == "/nusxa":
        day = arg or t.date().isoformat()
        tgt = [x for x in st.get("extra_owners", [])]
        tot = sum(copy_certs(st, c, day) for c in tgt)
        say(st, f"📎 {day}: {tot} ta taşakkurnoma qöşimça akkauntlarga yuborildi." if tgt else "Qöşimça akkaunt yöq.")
        return True
    elif cmd == "/ruxsat_ol":
        if arg.lstrip("-").isdigit() and int(arg) in st.get("extra_owners", []):
            st["extra_owners"].remove(int(arg))
            audit(st, "ruxsat-ol", arg)
            say(st, f"❌ {arg} akkauntidan ruxsat olindi.")
            tg("sendMessage", chat_id=int(arg), text="Bu akkauntga hisobotlar endi yuborilmaydi.")
            return True
        say(st, "Yozilişi: /ruxsat_ol ID")
        return False
    elif cmd == "/ism":
        r = find_r(st, arg)
        body = arg.split(" ", 1)[1].strip() if " " in arg else ""
        ism, _ = split_name(" ".join(w[:1].upper() + w[1:] for w in body.split()))
        if not r or not ism:
            say(st, "Yozilişi: /ism ID Familiya Ism — masalan /ism 12 Nuritdinova Barchinoy")
            return False
        d = fix_name(st, r, ism)
        say(st, f"✅ #{r['id']}: hamma joyda «{d}». Keyingi safar ham şu şaklda yoziladi.")
        return True
    elif cmd == "/ismvaqt":
        if re.match(r"^\d{1,2}:\d{2}$", arg):
            st["ism_vaqt"] = arg.zfill(5)
            say(st, f"✅ Ismlar tekşiruvi vaqti: har kuni {st['ism_vaqt']}")
            return True
        say(st, f"Ismlar tekşiruvi: har kuni {st.get('ism_vaqt', '17:45')}. Özgartiriş: /ismvaqt 17:45")
    elif cmd == "/ismhozir":
        ism_report(st, t.date())
        st["packages"][f"{t.date().isoformat()}|ismlar"] = {"ts": t.isoformat(), "ids": [], "steps": ["qölda"]}
        st["ism_live"] = t.date().isoformat()
        say(st, "✅ Ismlar tekşiruvi hozir yuborildi.")
        return True
    elif cmd == "/regmon":
        rg = st.get("regmon")
        say(st, (f"RegMon guruhi: «{st['chats'].get(str(rg), rg)}»" if rg else "RegMon guruhi hali aniqlanmagan.") +
            "\nBelgilaş: RegMon guruhida /regmon deb yozing.")
    elif cmd == "/vaqt":
        if re.match(r"^\d{1,2}:\d{2}$", arg):
            st["vaqt"] = arg.zfill(5)
            say(st, f"✅ Yakuniy paket vaqti: {st['vaqt']}")
            return True
        say(st, f"Hozir: {st['vaqt']}")
    elif cmd == "/raqam":
        if arg.isdigit():
            st["next"] = int(arg)
            say(st, f"✅ Keyingi taşakkurnoma raqami: {st['next']}")
            return True
        say(st, f"Keyingi raqam: {st['next']}")
    elif cmd == "/holat":
        say(st, f"Paket vaqti: {st['vaqt']}" + (f" (bugun 17:00 dastlabki + {st['vaqt']} qayta tekşiriş)" if st.get("setup_day") == t.date().isoformat() else "") +
            f"\nKeyingi raqam: {st['next']}\nJami yozuvlar: {len(st['results'])}\n"
            f"Kutilmoqda: {len([r for r in st['results'] if r['holat'] == 'tekshir'])}")
    else:
        say(st, "Buyruqni tuşunmadim. /help")
    return False


# ================================================================ outbox: RegMon guruhiga material (video, rasm)
OUTBOX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outbox")
_last_pull = [0.0]


def outbox_album(st, fn, path, targets, where):
    """X_alb.jpg + X_alb.mp4 (+ X_alb.txt izoh) -> bitta albom: ikkalasi fayl sifatida, izoh oxirgisida."""
    base = path[:-4]
    vid = base + ".mp4"
    if not os.path.exists(vid):
        return False
    key = f"{where}|alb|{fn}|{os.path.getsize(path)}|{os.path.getsize(vid)}"
    if key in st["outbox_sent"]:
        return False
    cap = open(base + ".txt", encoding="utf-8").read().strip() if os.path.exists(base + ".txt") else ""
    st["outbox_sent"].append(key)
    save_state(st, f"outbox {fn}")
    name = fn[:-8]
    data, vdata = open(path, "rb").read(), open(vid, "rb").read()
    ok = None
    for chat in targets:
        media = [{"type": "document", "media": "attach://cert"},
                 {"type": "document", "media": "attach://vid", "caption": cap[:1024]}]
        r_ = tg("sendMediaGroup", chat_id=chat, media=json.dumps(media, ensure_ascii=False),
                files={"cert": (f"{name}.jpg", data, "image/jpeg"), "vid": (f"{name}.mp4", vdata, "video/mp4")})
        ok = ok or r_
    audit(st, "outbox", f"{fn} (+mp4 albom): {'yuborildi' if ok else 'XATO'}")
    return True


def outbox_tick(st):
    """outbox/ papkasidagi yangi fayllar (repo orqali) RegMon guruhiga bir marta yuboriladi. Izoh — şu nomli .txt."""
    if GIT_SYNC and time.time() - _last_pull[0] > 300:
        _last_pull[0] = time.time()
        subprocess.run(["git", "pull", "-q", "--rebase", "-X", "ours"], capture_output=True)
    if not os.path.isdir(OUTBOX):
        return False
    changed = False
    items = [(fn, os.path.join(OUTBOX, fn), "regmon") for fn in sorted(os.listdir(OUTBOX))]
    sh = os.path.join(OUTBOX, "shaxsiy")
    if os.path.isdir(sh):
        items += [(fn, os.path.join(sh, fn), "shaxsiy") for fn in sorted(os.listdir(sh))]
    for fn, path, where in items:
        if where == "regmon" and not st.get("regmon"):
            continue
        targets = [st["regmon"]] if where == "regmon" else owners(st)
        ext = fn.rsplit(".", 1)[-1].lower()
        if ext not in ("mp4", "jpg", "jpeg", "png", "pdf"):
            continue
        if os.path.isdir(path):
            continue
        if fn.lower().endswith("_alb.mp4"):              # albomning videosi — jpg bilan birga yuboriladi
            continue
        if fn.lower().endswith("_alb.jpg"):
            changed |= outbox_album(st, fn, path, targets, where)
            continue
        key = f"{where}|{fn}|{os.path.getsize(path)}" if where != "regmon" else f"{fn}|{os.path.getsize(path)}"
        if key in st["outbox_sent"]:
            continue
        txt = os.path.join(os.path.dirname(path), fn.rsplit(".", 1)[0] + ".txt")
        cap = open(txt, encoding="utf-8").read().strip() if os.path.exists(txt) else ""
        st["outbox_sent"].append(key)               # avval belgilanadi — takror yuborilmasin
        save_state(st, f"outbox {fn}")
        ok = None
        for chat in targets:
            with open(path, "rb") as fh:
                if ext == "mp4":
                    r_ = tg("sendVideo", chat_id=chat, caption=cap[:1024], supports_streaming="true",
                            files={"video": (fn, fh, "video/mp4")})
                elif ext == "pdf":
                    r_ = tg("sendDocument", chat_id=chat, caption=cap[:1024], files={"document": (fn, fh, "application/pdf")})
                elif fn.lower().endswith("_doc.jpg"):        # asl sifatdagi fayl (siqilmaydi)
                    r_ = tg("sendDocument", chat_id=chat, caption=cap[:1024],
                            files={"document": (fn[:-8] + ".jpg", fh, "image/jpeg")})
                else:
                    r_ = tg("sendPhoto", chat_id=chat, caption=cap[:1024], files={"photo": (fn, fh, "image/jpeg")})
            ok = ok or r_
        audit(st, "outbox", f"{fn}: {'yuborildi' if ok else 'XATO'}")
        if where == "regmon":
            say(st, f"✅ RegMon guruhiga yuborildi: {fn}" if ok else f"⚠️ {fn} RegMon guruhiga yuborilmadi — tekşiraman.")
        changed = True
    return changed


# ================================================================ asosiy sikl

# ================================================================ portal integratsiyasi (faqat maʼlumot almaşiş)
PORTAL_URL = os.environ.get("PORTAL_URL", "").rstrip("/")
PORTAL_ANON = os.environ.get("PORTAL_ANON", "")
PORTAL_KEY = os.environ.get("PORTAL_KUN_KEY", "")
PORTAL_FROM = "2026-11-01"


def author_of(m):
    f = m.get("from") or {}
    if m.get("sender_chat") and not f.get("first_name"):
        return (m["sender_chat"].get("title") or "").strip() or None
    n = " ".join(x for x in (f.get("first_name"), f.get("last_name")) if x).strip()
    return n or None


PORTAL_SITE = "https://yosinxon-reg.github.io/monitoring-portal/"


def handle_portal_key(st, m):
    """Egasi kun_bot_kalit.txt faylini botga taşlaydi -> kalit şifrlangan holatda saqlanadi, xabar öçiriladi."""
    global PORTAL_KEY
    d = m["document"]
    val = ""
    try:
        f = tg("getFile", file_id=d["file_id"])
        if f and d.get("file_size", 0) < 4096:
            val = requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{f['file_path']}", timeout=30).text.strip()
    except Exception:
        traceback.print_exc()
    tg("deleteMessage", chat_id=m["chat"]["id"], message_id=m["message_id"])
    if not val or len(val) < 16 or len(val) > 400 or "\n" in val:
        tg("sendMessage", chat_id=m["chat"]["id"], text="⚠️ Kalit faylini öqib bölmadi. kun_bot_kalit.txt faylini qayta taşlang.")
        return False
    st["portal_kun_key"] = val
    PORTAL_KEY = val
    st.setdefault("portal", {"sig": {}, "next": 0, "full": "", "cmp": ""})["next"] = 0
    audit(st, "portal", "portal kaliti egasidan qabul qilindi (şifrlangan holatda saqlandi)")
    tg("sendMessage", chat_id=m["chat"]["id"],
       text="✅ Portal kaliti qabul qilindi va xavfsiz saqlandi (fayl xabari öçirildi).\n"
            "Postlar portalga yuborila boşlaydi, 18:00 da solişturuv xulosasi faqat sizga keladi.")
    return True


def portal_on(st=None):
    """Ochiq (anon) kalit va manzil — secret bölmasa, portal saytining özidan olinadi (u yerda ochiq turadi).
    Maxfiy PORTAL_KUN_KEY esa faqat GitHub Secrets'dan."""
    global PORTAL_URL, PORTAL_ANON, PORTAL_KEY
    if not PORTAL_KEY and st is not None and st.get("portal_kun_key"):
        PORTAL_KEY = st["portal_kun_key"]
    if PORTAL_KEY and not (PORTAL_URL and PORTAL_ANON) and not getattr(portal_on, "tried", 0) > time.time() - 3600:
        portal_on.tried = time.time()
        try:
            html = requests.get(PORTAL_SITE, timeout=20).text
            if not PORTAL_ANON:
                m = re.search(r"SUPABASE_ANON_KEY\s*[=:]\s*[\"'`]([^\"'`]+)", html)
                PORTAL_ANON = m.group(1) if m else ""
            if not PORTAL_URL:
                m = re.search(r"SUPABASE_URL\s*[=:]\s*[\"'`]([^\"'`]+)", html)
                PORTAL_URL = (m.group(1) if m else "").rstrip("/")
        except Exception:
            traceback.print_exc()
    return bool(PORTAL_URL and PORTAL_ANON and PORTAL_KEY)


def portal_rpc(fn, body, timeout=30):
    r = requests.post(f"{PORTAL_URL}/rest/v1/rpc/{fn}", json=body, timeout=timeout,
                      headers={"apikey": PORTAL_ANON, "Authorization": f"Bearer {PORTAL_ANON}",
                               "Content-Type": "application/json"})
    r.raise_for_status()
    return r.json()


def post_sana(r):
    """Postdagi «Sana: 27.11.2026» (dars kuni); bölmasa — botning kuni."""
    m = re.search(r"Sana\s*[:;]\s*(\d{1,2})[./-](\d{1,2})[./-](\d{4})", r.get("matn") or "")
    if m:
        try:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            pass
    return r["sana"]


def portal_post(r):
    return {"chat_id": r["chat"], "msg_id": r["mid"], "day": post_sana(r), "filial": r["filial"],
            "teacher": cname(r), "subject": fan_of(r) or r.get("fan"),
            "natija": "25 ball, Kun öqituvçisi", "ball": 25, "link": r.get("link"),
            "author": r.get("author"), "posted_at": r.get("posted")}


def portal_tick(st, t, force_day=None):
    """Hisobdagi postlarni portalga yuboradi: yangi/özgarganlari (imzo bo'yiça), 17:55 da bugungi hammasi.
    Portal ishlamasa — bot öz işini davom ettiradi (5 daqiqadan keyin qayta urinadi)."""
    if not portal_on(st):
        return False
    ps = st.setdefault("portal", {"sig": {}, "next": 0, "full": "", "cmp": ""})
    if time.time() < ps.get("next", 0):
        return False
    full = ish_kuni(t) and t.strftime("%H:%M") >= "17:55" and ps.get("full") != t.date().isoformat()
    batch, sigs = [], {}
    for r in st["results"]:
        if r["holat"] != "hisob" or r["chat"] != st.get("group") or r["sana"] < PORTAL_FROM:
            continue
        p = portal_post(r)
        sig = hashlib.md5(json.dumps(p, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
        if ps["sig"].get(str(r["id"])) != sig or (full and r["sana"] == t.date().isoformat()):
            batch.append(p)
            sigs[str(r["id"])] = sig
    if not batch:
        if full:
            ps["full"] = t.date().isoformat()
        return bool(full)
    ok = 0
    try:
        for i in range(0, len(batch), 50):
            res = portal_rpc("kun_push", {"k": PORTAL_KEY, "posts": batch[i:i + 50]})
            ok += int((res or {}).get("ok", 0)) if isinstance(res, dict) else 0
        ps["sig"].update(sigs)
        if full:
            ps["full"] = t.date().isoformat()
        audit(st, "portal", f"kun_push: {len(batch)} ta yuborildi, portal javobi ok={ok}")
        ps["next"] = time.time() + 60
    except Exception as e:
        ps["next"] = time.time() + 300
        audit(st, "portal", f"kun_push xatosi (bot davom etadi): {type(e).__name__}")
    return True


def portal_cmp_tick(st, t):
    """18:00 — portal bilan solişturuv xulosasi, faqat egasiga."""
    if not portal_on(st) or not ish_kuni(t) or t.strftime("%H:%M") < "18:00":
        return False
    ps = st.setdefault("portal", {"sig": {}, "next": 0, "full": "", "cmp": ""})
    d = t.date().isoformat()
    if ps.get("cmp") == d or ps.get("cmp_next", 0) > time.time():
        return False
    try:
        res = portal_rpc("kun_cmp_bot", {"k": PORTAL_KEY, "d": d})
    except Exception as e:
        ps["cmp_next"] = time.time() + 300
        audit(st, "portal", f"kun_cmp_bot xatosi: {type(e).__name__}")
        return True
    ps["cmp"] = d
    owner = st.get("owner")
    if owner:
        tg("sendMessage", chat_id=owner, text=portal_xabar(res, t.date()))
    audit(st, "portal", "solişturuv xulosasi egasiga yuborildi")
    return True


PORTAL_HOLAT = [("guruhga chiqmagan", "⚠️", "Guruhga chiqmagan"), ("portalda yo'q", "❗", "Portalda yöq"),
                ("portalda yo'q (amaliyot)", "❗", "Portalda yöq (amaliyot)"), ("ism topilmadi", "❓", "Ism topilmadi"),
                ("farqli (filial)", "🔀", "Filiali farqli"), ("takror", "♻️", "Takror")]


def portal_xabar(res, d):
    res = res or {}
    jami = res.get("jami") or {}
    farq = res.get("farqlar") or []
    mos = sum(v for k, v in jami.items() if str(k).startswith("mos") and isinstance(v, int))
    head = f"🔎 Portal bilan solişturuv — {d.strftime('%d.%m')}"
    if not farq:
        return f"{head}\n✅ Bugun portal va guruh töliq mos ({mos} ta)"
    lines = [head]
    top = [f"✅ Mos: {mos}"] + [f"{e} {nom}: {jami[k]}" for k, e, nom in PORTAL_HOLAT if jami.get(k)]
    lines.append(" · ".join(top))
    for k, e, nom in PORTAL_HOLAT:
        xs = [f for f in farq if f.get("holat") == k]
        if not xs:
            continue
        lines.append(f"\n{e} {nom}:")
        for f in xs[:25]:
            det = [x for x in (f.get("fan"), f.get("filial")) if x]
            info = []
            if f.get("guruh"):
                info.append(f"guruhda {f['guruh']}")
            if f.get("portal"):
                info.append(f"portalda {f['portal']}")
            if f.get("kiritgan"):
                info.append(f"kiritgan: {f['kiritgan']}")
            if f.get("tashlagan"):
                info.append(f"post: {f['tashlagan']}")
            lines.append(f"• {f.get('ustoz') or '—'}" + (f" ({', '.join(det)})" if det else "") +
                         (" — " + ", ".join(info) if info else ""))
        if len(xs) > 25:
            lines.append(f"… yana {len(xs) - 25} ta")
    rest = [f for f in farq if f.get("holat") not in {k for k, _, _ in PORTAL_HOLAT}]
    for f in rest[:10]:
        lines.append(f"• {f.get('holat')}: {f.get('ustoz') or '—'} ({f.get('filial') or ''})")
    lines.append("\nBatafsil: portal → Öqituvçilar → Kun ustozi → «Guruh bilan solişturuv»")
    return "\n".join(lines)[:4000]


def main():
    if GIT_SYNC:   # navbat kutib turgan bölsa ham — eng oxirgi holatdan boşlaymiz
        subprocess.run(["git", "fetch", "-q", "origin", "main"], check=False)
        subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=False)
    st = load_state()
    tg("deleteWebhook")
    tg("setMyCommands", commands=[{"command": c, "description": d} for c, d in [
        ("bugun", "Bugungi hisob"), ("reyting", "Oylik reyting"), ("rekordlar", "Rekordlar"),
        ("top10", "Tarixiy Top-10"), ("top5", "Kunlik Top-5"), ("kutilmoqda", "Tekşiriş kutilayotganlar"),
        ("tasdiq", "Natijani tasdiqlaş"), ("bekor", "Natijani bekor qiliş"), ("tuzat", "Natijani tuzatiş"),
        ("xodim", "Öqituvçilar soni"), ("oldindan", "Paketni oldindan köriş"), ("yubor", "Paketni yuboriş"),
        ("holat", "Holat"), ("ismlar", "Oçiq ism savollari"), ("royxat", "Rasmiy röyxat"),
        ("ustoz_qosh", "Röyxatga ustoz qöşiş"), ("regmon", "RegMon guruhi")]])
    print("bot ishga tushdi", flush=True)
    resend_certs(st)
    apply_fixes(st)
    dek_reset(st)
    start = time.time()
    deadline = run_deadline(start, RUN_SECONDS)
    if deadline:
        print("navbat tugaşi:", dt.datetime.fromtimestamp(deadline, TZ).isoformat(timespec="minutes"), flush=True)
    while not deadline or time.time() < deadline:
        ups = tg("getUpdates", offset=st["offset"], timeout=50,
                 allowed_updates=["message", "edited_message", "channel_post", "edited_channel_post", "my_chat_member",
                                  "callback_query"])
        changed = False
        for u in ups or []:
            st["offset"] = u["update_id"] + 1
            try:
                m = u.get("message") or u.get("channel_post")
                em = u.get("edited_message") or u.get("edited_channel_post")
                if u.get("callback_query"):
                    changed |= bool(handle_callback(st, u["callback_query"]))
                elif u.get("my_chat_member"):
                    note_chat(st, u["my_chat_member"]["chat"])
                    changed = True
                elif m:
                    if m["chat"]["type"] == "private":
                        changed |= bool(handle_private(st, m))
                    else:
                        if st.get("group") is None and "kun" in _norm(m["chat"].get("title", "")):
                            st["group"] = m["chat"]["id"]
                        if m["chat"]["id"] == st.get("group"):
                            changed |= bool(ingest(st, m))
                        else:                         # RegMon va boşqa guruhlar — manba emas
                            note_chat(st, m["chat"], m.get("from"), m.get("text") or "")
                            if m["chat"]["id"] == st.get("tahrir"):
                                tahrir_shablon(st, m)
                            if (m.get("text") or "").split("@")[0].strip().lower() == "/tahrir" and \
                                    (m.get("from") or {}).get("id") in owners(st):
                                st["tahrir"] = m["chat"]["id"]
                            note_topic(st, m)
                            if m["chat"]["id"] == st.get("regmon") and m.get("reply_to_message"):
                                handle_answer_msg(st, m)
                            changed = True
                elif em and em["chat"]["type"] != "private" and em["chat"]["id"] == st.get("group"):
                    changed |= bool(ingest(st, em, edited=True))
            except Exception:
                traceback.print_exc()
        try:
            if ish_kuni(now()):
                changed |= schedule_tick(st, now())
        except Exception:
            traceback.print_exc()
        try:
            if ish_kuni(now()):
                changed |= tahrir_tick(st, now())
        except Exception:
            traceback.print_exc()
        try:
            if ish_kuni(now()):
                changed |= ustoz_tick(st, now())
        except Exception:
            traceback.print_exc()
        try:
            if ish_kuni(now()):
                changed |= fan_tick(st, now())
        except Exception:
            traceback.print_exc()
        try:
            changed |= portal_tick(st, now())
            changed |= portal_cmp_tick(st, now())
        except Exception:
            traceback.print_exc()
        try:
            changed |= oy_tick(st)
        except Exception:
            traceback.print_exc()
        try:
            changed |= qayta_tick(st)
        except Exception:
            traceback.print_exc()
        try:
            changed |= outbox_clean(st)
        except Exception:
            traceback.print_exc()

        try:
            changed |= site_tick(st)
        except Exception:
            traceback.print_exc()
        try:
            changed |= outbox_tick(st)
        except Exception:
            traceback.print_exc()
        if ups or changed:
            save_state(st, "holat")
        if ups is None:
            time.sleep(5)


if __name__ == "__main__":
    main()
