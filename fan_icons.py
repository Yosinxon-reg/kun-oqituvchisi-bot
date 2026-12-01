"""Fan ikonkalari — brend-buk uslubi: bitta uzluksiz ingiçka çiziq, yumaloq uçlar, kiçik jingalak (curl)."""
BLUE = "#3955A1"

# viewBox 0 0 100 100
I = {
 'boshlangich': ('Boşlangʼiç taʼlim', '\n   <path d="M14 30 C30 24 42 26 50 34 C58 26 70 24 86 30 L86 76 C70 70 58 72 50 80 C42 72 30 70 14 76 Z"/>\n   <path d="M50 34 L50 80"/>\n   <path d="M22 40 C30 38 36 39 42 42 M22 50 C30 48 36 49 42 52 M58 42 C64 39 70 38 78 40"/>\n   <path d="M66 18 L68 24 L74 25 L69 29 L71 35 L66 31 L61 35 L63 29 L58 25 L64 24 Z"/>\n   <path d="M60 58 C62 52 70 52 72 58 C74 64 66 66 64 62"/>'),
 'ingliz': ('Ingliz tili', '\n   <path d="M16 22 L72 22 C78 22 82 26 82 32 L82 56 C82 62 78 66 72 66 L44 66 L30 80 L32 66 L26 66 C20 66 16 62 16 56 Z"/>\n   <text x="49" y="53" text-anchor="middle" font-family="M" font-weight="600" font-size="26" fill="{c}" stroke="none">Aa</text>\n   <path d="M84 72 C90 70 92 78 86 80 C82 81 82 76 85 76"/>'),
 'rus': ('Rus tili', '\n   <path d="M16 22 L72 22 C78 22 82 26 82 32 L82 56 C82 62 78 66 72 66 L44 66 L30 80 L32 66 L26 66 C20 66 16 62 16 56 Z"/>\n   <text x="49" y="53" text-anchor="middle" font-family="M" font-weight="600" font-size="26" fill="{c}" stroke="none">Бб</text>\n   <path d="M84 72 C90 70 92 78 86 80 C82 81 82 76 85 76"/>'),
 'arab': ('Arab tili', '\n   <path d="M16 22 L72 22 C78 22 82 26 82 32 L82 56 C82 62 78 66 72 66 L44 66 L30 80 L32 66 L26 66 C20 66 16 62 16 56 Z"/>\n   <g transform="translate(24 30) scale(0.0205 -0.0205) translate(-130 -935)"><path d="M1375 935H1525V785H1375ZM1095 180Q1095 270 1044 450Q1044 450 1374 450Q1376 420 1389 380Q1403 335 1439 290Q1543 513 1735 636Q1899 741 2055 741Q2240 741 2359 690Q2590 591 2590 398Q2590 187 2406 91Q2232 0 1830 0Q1830 0 1581 0Q1520 0 1452 30Q1425 42 1404 72Q1404 -111 1326 -229Q1206 -410 971 -474Q875 -500 727 -500Q528 -500 423 -464Q130 -363 130 -22Q130 174 235 354Q235 354 593 354Q485 148 486 -22Q487 -181 630 -222Q668 -233 721 -233Q831 -233 909 -175Q998 -108 1037 -40Q1095 64 1095 180ZM1763 256Q1763 256 1831 256Q1988 256 2114 306Q2232 353 2232 408Q2232 436 2173 463Q2120 485 2071 485Q1996 483 1886 404Q1819 354 1763 256Z" fill="{c}" stroke="none"/></g>\n   <path d="M84 72 C90 70 92 78 86 80 C82 81 82 76 85 76"/>'),
 'ona_tili': ('Ona tili', '\n   <path d="M10 28 C26 22 40 24 50 32 C60 24 74 22 90 28 L90 80 C74 74 60 76 50 84 C40 76 26 74 10 80 Z"/>\n   <path d="M50 32 L50 84"/>\n   <text x="30" y="64" text-anchor="middle" font-family="M" font-weight="700" font-size="24" fill="{c}" stroke="none">Oʻ</text>\n   <path d="M60 46 C66 43 74 43 80 46 M60 56 C66 53 74 53 80 56 M60 66 C66 63 72 63 76 66"/>\n   <path d="M44 14 C46 8 54 8 56 14 C58 20 50 22 49 17"/>'),
 'adabiyot': ('Adabiyot', '\n   <path d="M18 78 L82 78 L82 66 L18 66 Z M22 66 L22 54 L78 54 L78 66 M26 54 L30 40 L76 40 L74 54"/>\n   <path d="M32 72 L62 72 M30 60 L58 60"/>\n   <path d="M40 40 C40 26 52 18 60 24 C66 28 62 36 56 34 C52 32 54 28 57 28"/>'),
 'matematika': ('Matematika', '\n   <path d="M18 18 L82 18 C84 18 86 20 86 22 L86 82 C86 84 84 86 82 86 L18 86 C16 86 14 84 14 82 L14 22 C14 20 16 18 18 18 Z"/>\n   <path d="M50 18 L50 86 M14 52 L86 52"/>\n   <path d="M32 26 L32 44 M23 35 L41 35 M59 35 L77 35 M24 62 L40 78 M40 62 L24 78 M59 66 L77 66 M59 74 L77 74"/>'),
 'tarix': ('Tarix', '\n   <path d="M26 20 L74 20 C80 20 82 28 76 30 L76 74 C82 76 80 84 74 84 L26 84 C20 84 18 76 24 74 L24 30 C18 28 20 20 26 20 Z"/>\n   <path d="M24 30 L76 30 M24 74 L76 74"/>\n   <path d="M50 38 L50 52 L58 58"/>\n   <path d="M50 38 a14 14 0 1 0 0.1 0" stroke-dasharray="3 5"/>'),
 'geografiya': ('Geografiya', '\n   <circle cx="50" cy="46" r="30"/>\n   <path d="M20 46 L80 46 M50 16 C38 30 38 62 50 76 M50 16 C62 30 62 62 50 76 M26 30 C40 34 60 34 74 30 M26 62 C40 58 60 58 74 62"/>\n   <path d="M38 88 L62 88 M50 76 L50 88"/>'),
 'biologiya': ('Biologiya', '\n   <rect x="42" y="10" width="12" height="36" rx="2.5" transform="rotate(-30 48 28)"/>\n   <path d="M33 10 L43 4" transform="rotate(0)"/>\n   <path d="M57 44 L59 50 M38 56 L76 56 M56 30 C70 34 76 48 70 62 C66 72 62 78 62 86 M28 86 L78 86"/>\n   <path d="M20 36 C14 26 20 14 32 16 C30 26 28 32 20 36 Z M20 36 C22 30 25 25 29 20" transform="translate(0 44)"/>'),
 'kimyo': ('Kimyo', '\n   <path d="M40 14 L60 14 M43 14 L43 40 L20 80 C18 84 20 88 24 88 L76 88 C80 88 82 84 80 80 L57 40 L57 14"/>\n   <path d="M28 66 C40 60 52 72 72 64"/>\n   <circle cx="44" cy="76" r="3"/><circle cx="58" cy="78" r="2.2"/><circle cx="52" cy="56" r="2"/>'),
 'fizika': ('Fizika', '\n   <circle cx="50" cy="50" r="5"/>\n   <ellipse cx="50" cy="50" rx="38" ry="14"/>\n   <ellipse cx="50" cy="50" rx="38" ry="14" transform="rotate(60 50 50)"/>\n   <ellipse cx="50" cy="50" rx="38" ry="14" transform="rotate(-60 50 50)"/>'),
 'informatika': ('Informatika · IT', '\n   <path d="M20 22 L80 22 C82 22 84 24 84 26 L84 66 L16 66 L16 26 C16 24 18 22 20 22 Z"/>\n   <path d="M8 74 L92 74 C90 80 86 82 82 82 L18 82 C14 82 10 80 8 74 Z M16 66 L8 74 M84 66 L92 74"/>\n   <path d="M40 36 L30 44 L40 52 M60 36 L70 44 L60 52 M54 32 L46 56"/>'),
 'robototexnika': ('Robototexnika', '\n   <path d="M26 36 L74 36 C78 36 80 38 80 42 L80 74 C80 78 78 80 74 80 L26 80 C22 80 20 78 20 74 L20 42 C20 38 22 36 26 36 Z"/>\n   <path d="M50 36 L50 24 M50 24 C42 22 44 12 50 14 C56 16 52 22 50 20"/>\n   <circle cx="37" cy="54" r="6"/><circle cx="63" cy="54" r="6"/>\n   <path d="M38 68 L62 68 M20 52 L12 52 L12 64 M80 52 L88 52 L88 64"/>'),
 'muhandislik': ('Muhandislik', '\n   <path d="M44 12 L56 12 L58 22 L66 26 L75 20 L83 28 L77 37 L80 44 L90 46 L90 56 L80 58 L77 66 L83 74 L75 82 L66 76 L58 80 L56 90 L44 90 L42 80 L34 76 L25 82 L17 74 L23 66 L20 58 L10 56 L10 46 L20 44 L23 37 L17 28 L25 20 L34 26 L42 22 Z"/>\n   <circle cx="50" cy="51" r="14"/>'),
 'tasviriy': ('Tasviriy sanʼat', '\n   <path d="M50 14 C24 14 10 34 14 54 C18 76 40 88 56 82 C66 78 58 68 64 64 C70 60 82 66 86 56 C92 38 76 14 50 14 Z"/>\n   <circle cx="34" cy="38" r="5"/><circle cx="52" cy="30" r="5"/><circle cx="70" cy="40" r="5"/><circle cx="32" cy="60" r="5"/>\n   <path d="M88 84 L62 54 M62 54 C58 50 54 54 58 58 Z"/>'),
 'texnologiya': ('Texnologiya', '\n   <path d="M22 78 L58 42 M58 42 C54 30 62 18 76 20 L68 30 L72 36 L80 30 C82 44 70 52 58 46"/>\n   <path d="M22 78 C18 82 22 88 26 84 L60 50" opacity="0"/>\n   <path d="M18 74 L26 82 C24 86 18 88 14 84 C10 80 12 76 18 74 Z"/>\n   <path d="M78 78 L44 44 M44 44 L36 40 L30 30 L34 26 L44 32 L48 40 M78 78 C82 82 86 78 82 74 L52 46"/>'),
 'tikuvchilik': ('Tikuvçilik', '\n   <path d="M78 10 L30 80 C28 84 22 82 24 78 L72 8 C74 6 78 6 78 10 Z"/>\n   <path d="M72 14 a2 3 30 1 0 1 -1"/>\n   <path d="M73 12 C90 20 84 44 62 46 C40 48 30 60 46 70 C60 78 74 68 70 60 C66 54 58 60 62 64"/>'),
 'shaxmat': ('Şaxmat', '\n   <path d="M30 86 L72 86 M34 86 L36 76 L68 76 L70 86 M38 76 C38 64 52 58 48 50 C42 54 32 56 28 50 C26 44 40 34 44 24 L42 14 L50 20 C64 20 74 32 72 50 C70 62 66 70 66 76"/>\n   <circle cx="50" cy="32" r="2.4"/>'),
 'gimnastika': ('Gimnastika', '\n   <circle cx="50" cy="18" r="7"/>\n   <path d="M50 26 L50 54 M50 34 L30 22 M50 34 L70 22 M50 54 L32 80 M50 54 L68 80"/>\n   <path d="M70 22 C86 14 92 30 80 38 C66 48 82 62 92 54 C98 48 92 42 88 46"/>'),
 'jismoniy': ('Jismoniy tarbiya', '\n   <circle cx="58" cy="16" r="7"/>\n   <path d="M56 24 L46 50 M54 30 L70 38 L78 30 M54 30 L36 32 L28 42 M46 50 L62 62 L60 82 M46 50 L34 66 L18 66"/>\n   <path d="M10 86 L40 86 M50 86 L90 86" stroke-dasharray="1 6"/>'),
 'taekvondo': ('Taekvondo', '\n   <path d="M8 44 C30 40 70 40 92 44 L92 54 C70 50 30 50 8 54 Z"/>\n   <path d="M42 42 L58 42 L60 56 L40 56 Z"/>\n   <path d="M44 56 L30 88 L40 88 L50 62 M56 56 L70 88 L60 88 L50 62"/>'),
 'kamon': ('Kamondan öq otiş', '\n   <circle cx="44" cy="56" r="32"/><circle cx="44" cy="56" r="20"/><circle cx="44" cy="56" r="8"/>\n   <path d="M44 56 L86 14 M76 14 L86 14 L86 24 M70 18 L76 12 M82 30 L88 24"/>'),
 'suzish': ('Suziş', '\n   <circle cx="66" cy="30" r="9"/>\n   <path d="M18 54 C30 40 44 44 56 46 C62 47 68 44 74 40"/>\n   <path d="M8 66 C18 58 26 74 36 66 C46 58 54 74 64 66 C74 58 82 74 92 66 M8 82 C18 74 26 90 36 82 C46 74 54 90 64 82 C74 74 82 90 92 82"/>'),
 'tarbiya': ('Tarbiya', '\n   <circle cx="34" cy="20" r="8"/><circle cx="68" cy="38" r="6"/>\n   <path d="M34 28 L34 60 M34 60 L26 86 M34 60 L42 86 M34 38 L20 52 M34 38 L52 52 L62 52"/>\n   <path d="M68 44 L68 66 M68 66 L62 86 M68 66 L74 86 M68 50 L62 52 M68 50 L78 60"/>\n   <path d="M82 18 C80 12 88 10 88 16 C88 10 96 12 94 18 C93 22 88 26 88 26 C88 26 83 22 82 18 Z"/>'),
 'musiqa': ('Musiqa', '\n   <path d="M38 72 L38 22 L80 14 L80 64"/>\n   <path d="M38 34 L80 26"/>\n   <ellipse cx="29" cy="72" rx="10" ry="7.5" transform="rotate(-18 29 72)"/>\n   <ellipse cx="71" cy="64" rx="10" ry="7.5" transform="rotate(-18 71 64)"/>'),
 'umumiy': ('Umumiy (fan aniqlanmasa)', '\n   <path d="M8 38 L50 20 L92 38 L50 56 Z"/>\n   <path d="M24 46 L24 70 C34 82 66 82 76 70 L76 46"/>\n   <path d="M84 42 L84 70 C78 72 80 82 86 80 C90 78 88 72 84 72"/>'),
}

# posttagi fan matnidan ikonka kaliti
KEYS = [("boşlang", "boshlangich"), ("boşlanğ", "boshlangich"), ("boshlang", "boshlangich"), ("ingliz", "ingliz"), ("rus", "rus"), ("arab", "arab"),
        ("ona tili", "ona_tili"), ("adabiyot", "adabiyot"), ("matemat", "matematika"), ("tarix", "tarix"),
        ("geograf", "geografiya"), ("biolog", "biologiya"), ("kimyo", "kimyo"), ("fizika", "fizika"),
        ("informat", "informatika"), ("it ", "informatika"), ("robot", "robototexnika"), ("muhandis", "muhandislik"),
        ("tasviriy", "tasviriy"), ("texnolog", "texnologiya"), ("texnalog", "texnologiya"), ("tikuv", "tikuvchilik"),
        ("şaxmat", "shaxmat"), ("shaxmat", "shaxmat"), ("gimnast", "gimnastika"), ("jismoniy", "jismoniy"),
        ("taekv", "taekvondo"), ("kamon", "kamon"), ("suzi", "suzish"), ("tarbiya", "tarbiya"), ("musiqa", "musiqa")]


def key_of(fan):
    f = (fan or "").lower() + " "
    for k, v in KEYS:
        if k in f:
            return v
    return "umumiy"


def svg(key, px=80, color=BLUE, sw=3.2):
    inner = I.get(key, I["umumiy"])[1].replace("{c}", color)
    return (f'<svg viewBox="0 0 100 100" width="{px}" height="{px}" style="display:block;overflow:visible" fill="none" '
            f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')
