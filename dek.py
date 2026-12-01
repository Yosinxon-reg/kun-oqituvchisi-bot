"""Kun öqituvçisi taşakkurnomasi — tasdiqlangan B3 dizayn (Dekabr 2026 dan).
Tayyor HTML qolip (dek/b3.html) + ism, fan, filial, raqam, QR, fan ikonkasi, matn (oyda 1/2/3-marta), raqamli tasdiq vaqti."""
import base64, datetime as dt, html, io, json, os, threading
import qrcode
import fan_icons

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "dek")
SITE = "https://yosinxon-reg.github.io/kun-oqituvchisi-bot/"
OYLAR = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]
W, H, SCALE = 1123, 794, 3.125          # A4, 300 dpi (3509 x 2481)
BLUE = "#3955A1"
_lock = threading.Lock()


def _qr(url):
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10)
    q.add_data(url); q.make(fit=True)
    b = io.BytesIO(); q.make_image(fill_color="#1B2340", back_color="white").save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def matn_index(nth):
    """Oy içida nečanči taşakkurnoma: 1 -> 1-matn, 2 -> 2-matn, 3 va undan köp -> 3-matn."""
    return max(0, min(int(nth or 1), 3) - 1)


def build_html(ism, fan_txt, filial, raqam, sana, maktab="registon", nth=1, vaqt=None):
    tpl = open(os.path.join(D, "b3.html"), encoding="utf-8").read()
    lock = json.load(open(os.path.join(D, "lockup.json"), encoding="utf-8"))
    matnlar = json.load(open(os.path.join(D, "matnlar.json"), encoding="utf-8"))
    turk = maktab == "turkiston"
    oy = OYLAR[sana.month - 1]
    vaqt = vaqt or dt.datetime.now()
    fil = filial if "filial" in (filial or "").lower() else f"{filial} filiali"
    fan_cap = (fan_txt or "").strip()
    fan_cap = fan_cap[:1].upper() + fan_cap[1:]
    icon = fan_icons.svg(fan_icons.key_of(fan_txt), 104 * .56, BLUE, 2.2)
    rep = {
        "{{LOCKUP}}": lock["turkiston" if turk else "registon"],
        "{{SEAL}}": "seal_turkiston.png" if turk else "seal_registon.png",
        "{{SCH}}": "TURKISTAN" if turk else "REGISTAN",
        "{{ICON}}": icon, "{{QR}}": _qr(f"{SITE}?n={int(raqam)}"),
        "{{ISM}}": html.escape(ism), "{{FAN}}": html.escape(fan_cap), "{{FILIAL}}": html.escape(fil),
        "{{RAQAM}}": f"{int(raqam):04d}", "{{VAQT}}": vaqt.strftime("%d.%m.%Y · %H:%M"),
        "{{OYU}}": oy.upper(), "{{OY}}": oy.capitalize(), "{{YIL}}": str(sana.year),
        "{{MATN}}": matnlar[matn_index(nth)],
    }
    for k, v in rep.items():
        tpl = tpl.replace(k, v)
    return tpl


def render(ism, fan_txt, filial, raqam, sana, maktab="registon", nth=1, vaqt=None):
    """JPG baytlari (A4, 300 dpi)."""
    from playwright.sync_api import sync_playwright
    from PIL import Image
    doc = build_html(ism, fan_txt, filial, raqam, sana, maktab, nth, vaqt)
    with _lock:
        p = os.path.join(D, f"_r{os.getpid()}_{threading.get_ident()}.html")
        open(p, "w", encoding="utf-8").write(doc)
        try:
            with sync_playwright() as pw:
                try:
                    br = pw.chromium.launch()
                except Exception:
                    br = pw.chromium.launch(channel="chrome")
                pg = br.new_page(viewport={"width": W, "height": H}, device_scale_factor=SCALE)
                pg.goto("file://" + p); pg.wait_for_selector("body[data-ok]", timeout=30000); pg.wait_for_timeout(200)
                png = pg.screenshot(); br.close()
        finally:
            if os.path.exists(p):
                os.remove(p)
    im = Image.open(io.BytesIO(png)).convert("RGB")
    out = io.BytesIO(); im.save(out, "JPEG", quality=92, optimize=True, dpi=(300, 300))
    return out.getvalue()
