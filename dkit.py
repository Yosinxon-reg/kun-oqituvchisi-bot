"""Story video uçun yordamçi: brend CSS, Registon bargi, gilloş, QR, fan ikonkasi halqasi (generatsiya qilingan)."""
import base64, io, math
import qrcode
import fan_icons as F

BLUE, NAVY, INK = '#3955A1', '#1B2340', '#2A3150'
LEAF = 'M 241.05 0.00 C 239.34 1.53 225.60 12.71 188.14 12.71 C 141.21 12.71 113.78 22.75 111.07 91.72 L 110.82 91.72 C 109.68 68.68 101.39 19.58 51.26 19.58 C 24.45 19.58 8.99 30.80 0.10 44.79 C 0.04 44.89 0.00 45.01 0.00 45.13 L 0.00 86.09 C 0.00 86.22 0.14 86.30 0.25 86.23 C 9.09 80.21 24.21 74.32 49.70 74.32 C 100.52 74.32 108.95 98.88 110.73 103.14 L 110.90 103.14 C 111.77 100.02 121.57 69.93 176.80 69.93 C 234.91 69.93 241.21 37.62 241.24 0.11 C 241.15 0.06 241.15 0.05 241.05 0.00 Z M 0.16 118.87 C 0.07 118.87 0.00 118.95 0.00 119.03 L 0.00 171.97 C 0.00 172.06 0.07 172.14 0.16 172.14 L 221.83 172.14 C 221.92 172.14 221.99 172.06 221.99 171.97 L 221.99 119.03 C 221.99 118.95 221.92 118.87 221.83 118.87 Z'
CSS = '@font-face{font-family:M;src:url(fonts/Montserrat-Light.ttf);font-weight:300}@font-face{font-family:M;src:url(fonts/Montserrat-Regular.ttf);font-weight:400}@font-face{font-family:M;src:url(fonts/Montserrat-Medium.ttf);font-weight:500}@font-face{font-family:M;src:url(fonts/Montserrat-SemiBold.ttf);font-weight:600}@font-face{font-family:M;src:url(fonts/Montserrat-Bold.ttf);font-weight:700}@font-face{font-family:M;src:url(fonts/Montserrat-ExtraBold.ttf);font-weight:800}\n*{margin:0;padding:0;box-sizing:border-box}\nbody{font-family:M;color:#1B2340;background:#fff}\n.page{position:relative;overflow:hidden;background:#fff}\n.a{position:absolute}\n.nm{font-weight:700;line-height:1.1;text-transform:uppercase;letter-spacing:.01em}\n.xu{font-weight:400;color:#2A3150;text-align:justify;hyphens:none}\n.lbl{font:500 10px/1.35 M;color:#5A6385} .sn{font:700 13px/1.3 M;color:#1B2340}\n.cap{font:600 11px/1 M;letter-spacing:.32em;text-transform:uppercase}\n'

def rosette(cx, cy, R, r, d, k=1, color=BLUE, sw=.5, op=.5, rot=0, steps=1400):
    """Gilloş rozetkasi (gipotroxoida)."""
    pts = []
    lim = 2 * math.pi * r / math.gcd(int(R), int(r)) if r else 2 * math.pi
    for i in range(steps + 1):
        a = lim * i / steps
        x = (R - r) * math.cos(a) + d * math.cos((R - r) / r * a)
        y = (R - r) * math.sin(a) - d * math.sin((R - r) / r * a)
        pts.append(f"{cx + x * k:.2f},{cy + y * k:.2f}")
    return f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="{sw}" opacity="{op}" transform="rotate({rot} {cx} {cy})"/>'


def qr(url, px, color=NAVY):
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10)
    q.add_data(url); q.make(fit=True)
    b = io.BytesIO(); q.make_image(fill_color=color, back_color="white").save(b, "PNG")
    return f'<img src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}" style="width:{px}px;height:{px}px;display:block">'

def icon_ring(fk, px, color=BLUE, ring=True, rid="ir", txtc=NAVY, sw=2.4):
    """Çizmali ikonka + atrofida mikromatn halqa."""
    r = px / 2
    s = RING_TXT
    ringsvg = (f'<svg style="position:absolute;left:0;top:0;overflow:visible" width="{px}" height="{px}">'
               f'<path id="{rid}" d="M{r} {r} m-{r-6} 0 a{r-6} {r-6} 0 1 1 {2*(r-6)} 0 a{r-6} {r-6} 0 1 1 -{2*(r-6)} 0" fill="none"/>'
               f'<circle cx="{r}" cy="{r}" r="{r-1}" fill="none" stroke="{color}" stroke-width="1"/>'
               f'<circle cx="{r}" cy="{r}" r="{r-13}" fill="none" stroke="{color}" stroke-width=".6" opacity=".6"/>'
               f'<text font-family="M" font-weight="600" font-size="7.2" letter-spacing="1.6" fill="{txtc}" opacity=".8">'
               f'<textPath href="#{rid}">{s * 3}</textPath></text></svg>') if ring else ""
    ic = px * .56
    return (f'<div style="position:relative;width:{px}px;height:{px}px">{ringsvg}'
            f'<div style="position:absolute;left:{(px-ic)/2}px;top:{(px-ic)/2}px">{F.svg(fk, ic, color, sw)}</div></div>')

RING_TXT = "KUN ÖQITUVÇISI · DEKABR 2026 · REGISTAN SCHOOL · "