"""Genera le immagini e il file post.json di un post a partire da una "scheda" JSON.

Uso:  python generatore/genera.py scheda.json
La scheda descrive testi e illustrazione (SVG); questo script impagina tutto nello
stile del fan club (blu notte e oro, 1080x1350) e salva in post/<data>/<slot>/.
Serve Google Chrome/Chromium (headless) e Pillow.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSS = os.path.join(RADICE, "generatore", "modelli", "base.css")
HANDLE = "@harry_potter_fanclub_italiano"
W, H = 1080, 1350

SFONDI = {
    "notte": "radial-gradient(900px 700px at 50% 30%,#3a2f6b 0%,#1a1438 45%,#0a0816 100%)",
    "candela": "radial-gradient(900px 800px at 50% 25%,#4a3a22 0%,#22180e 50%,#0d0905 100%)",
    "cielo": "radial-gradient(1000px 800px at 50% 20%,#1d3a5c 0%,#0e1b30 50%,#060a14 100%)",
    "rubino": "radial-gradient(1100px 800px at 50% 0%,#4a1420 0%,#220a12 55%,#0e0508 100%)",
    "smeraldo": "radial-gradient(1000px 800px at 50% 20%,#143a2c 0%,#0b1f18 50%,#050c09 100%)",
}


def oro(testo):
    """Il testo tra *asterischi* diventa dorato; tutto il resto viene messo in sicurezza."""
    t = html.escape(testo or "")
    return re.sub(r"\*(.+?)\*", r'<span class="oro">\1</span>', t)


def grassetto(testo):
    t = html.escape(testo or "")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


CTA_CSS = """
.cta{margin-top:auto;display:flex;flex-direction:column;align-items:center;gap:14px;text-align:center}
.cta .grande{font:600 44px/1.2 "Poppins";color:#fff1c1;background:linear-gradient(180deg,#ffffff14,#ffffff08);border:2px solid #e6c26e;border-radius:999px;padding:18px 40px;box-shadow:0 0 50px #e6c26e33;max-width:900px}
.cta .piccolo{font:500 27px "Poppins";color:#cdbf9f}
.cta .piccolo b{color:#e6c26e;font-weight:600}"""


def cta(grande, piccolo):
    stile = ' style="font-size:36px"' if len(grande) > 32 else ""
    return f'<div class="cta"><div class="grande"{stile}>{grande}</div><div class="piccolo">{piccolo}</div></div>'


def pagina(corpo, stile="", sfondo="notte"):
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="file://{CSS}">
<style>.s{{background:{SFONDI.get(sfondo, SFONDI['notte'])}}}{CTA_CSS}{stile}</style></head>
<body><div class="s"><div class="cornice"></div>{corpo}</div></body></html>"""


def svg_sicuro(svg):
    svg = (svg or "").strip()
    if not svg.startswith("<svg"):
        return ""
    # niente script o riferimenti esterni dentro le illustrazioni
    svg = re.sub(r"<script.*?</script>", "", svg, flags=re.S | re.I)
    svg = re.sub(r"\son\w+=\"[^\"]*\"", "", svg)
    svg = re.sub(r"(href|xlink:href)=\"(?!#)[^\"]*\"", "", svg)
    return svg


# ------------------------------------------------------------------ modelli
def quiz_domanda(s, versione):
    opz = "".join(f'<div class="o"><span>{l}</span>{html.escape(t)}</div>'
                  for l, t in zip("ABCD", s["opzioni"]))
    if versione == "facebook":
        piede = cta("💬 Scrivi la lettera nei commenti!", f"📸 La risposta è su Instagram: <b>{HANDLE}</b>")
    else:
        piede = cta("💬 Scrivi la lettera nei commenti!", "poi <b>scorri ➜</b> per scoprire la risposta")
    lunghe = max(len(t) for t in s["opzioni"]) > 16
    stile = f"""
.ill{{height:400px;margin-top:14px;display:flex;justify-content:center;align-items:center}}
.ill svg{{width:400px;height:400px}}
h1{{font-size:{66 if len(s['domanda']) > 60 else 72}px;margin-top:8px;text-align:center}}
.opz{{display:grid;grid-template-columns:{'1fr' if lunghe else '1fr 1fr'};gap:{12 if lunghe else 18}px;margin-top:{26 if lunghe else 36}px}}
.o{{display:flex;align-items:center;gap:20px;padding:{14 if lunghe else 22}px 24px;border-radius:22px;background:#ffffff0d;border:2px solid #ffffff1f;font:500 {32 if lunghe else 36}px "Poppins";white-space:nowrap;overflow:hidden}}
.o span{{width:58px;height:58px;flex:none;border-radius:50%;display:grid;place-items:center;font:700 30px "Cardo",serif;color:#0a0816;background:linear-gradient(180deg,#fff1c1,#c9a24d)}}
.fb{{font:600 26px "Poppins";color:#0a0816;background:#e6c26e;padding:10px 22px;border-radius:999px;white-space:nowrap}}"""
    if lunghe:
        stile += ".ill{height:300px}.ill svg{width:300px;height:300px}.centro .cta{margin-top:32px}"
    if versione == "facebook":
        # una sola riga per "La risposta è su Instagram: @handle", così non esce dalla cornice
        stile += ".centro .cta .piccolo{font-size:25px;white-space:nowrap}"
    stile += """
.centro{flex:1;display:flex;flex-direction:column;justify-content:center}
.centro .cta{margin-top:44px}
.centro .cta .grande{font-size:52px;padding:22px 48px;background:linear-gradient(180deg,#e6c26e,#b8862b);color:#140f05;border:none;box-shadow:0 8px 40px #e6c26e55}
.centro .cta .piccolo{font-size:30px}"""
    corpo = (f'<div class="tag">☕ Quiz del buongiorno <i></i> ✦</div><div class="centro">'
             f'<div class="ill">{svg_sicuro(s.get("illustrazione_svg"))}</div>'
             f'<h1>{oro(s["domanda"])}</h1><div class="opz">{opz}</div>{piede}</div>')
    return pagina(corpo, stile, s.get("sfondo", "notte"))


def quiz_risposta(s):
    lettera = s["corretta"].upper()
    testo_giusto = s["opzioni"]["ABCD".index(lettera)]
    righe = "".join(f'<div class="r">✨ {grassetto(t)}</div>' for t in s.get("spiegazioni", [])[:3])
    stile = """
.lettera{margin-top:56px;width:250px;height:250px;border-radius:50%;display:grid;place-items:center;align-self:center;font:700 160px "Cardo",serif;color:#0a0816;background:radial-gradient(circle at 35% 30%,#fff6d6,#e6c26e 45%,#8a6219);box-shadow:0 0 120px #e6c26e55}
h2{font:700 80px/1.1 "Cardo",serif;text-align:center;margin-top:36px}
.sub{font:400 32px/1.45 "Poppins";color:#ded3bb;text-align:center;margin-top:14px}
.lista{margin-top:34px;display:grid;gap:14px}
.r{font:400 31px/1.4 "Poppins";color:#ded3bb;padding:16px 24px;border-radius:18px;background:#ffffff0a;border:1px solid #ffffff1a}
.r b{color:#fff1c1;font-weight:600}"""
    corpo = (f'<div class="tag">✦ Risposta <i></i> quiz del buongiorno</div><div class="lettera">{lettera}</div>'
             f'<h2 class="oro">{html.escape(testo_giusto)}</h2><div class="sub">{grassetto(s.get("spiegazione", ""))}</div>'
             f'<div class="lista">{righe}</div>'
             + cta("🔔 Segui per il quiz di domani", f"Hai indovinato? Dillo nei commenti ✨ <b>{HANDLE}</b>"))
    return pagina(corpo, stile, s.get("sfondo", "notte"))


SCENA_CSS = """
.s{padding:70px 70px 64px}
.kick{align-self:center;font:700 26px Poppins;letter-spacing:6px;color:#0a0816;background:#e6c26e;border-radius:999px;padding:8px 22px}
.centro{flex:1;display:flex;flex-direction:column;justify-content:center}
.t1{font:700 54px/1.05 Cardo,serif;text-align:center;letter-spacing:1px}
.t2{font:700 78px/1.05 Cardo,serif;text-align:center;color:#fff;margin-top:6px}
.scena{margin-top:26px;border-radius:28px;overflow:hidden;box-shadow:0 20px 60px #0008;border:2px solid #e6c26e55;line-height:0}
.scena svg{width:940px;height:auto;max-height:560px}
.info{font:400 30px/1.45 Poppins;color:#e6dcc4;text-align:center;margin-top:24px}
.info b{color:#fff1c1;font-weight:600}
.centro .cta{margin-top:40px;gap:12px}
.centro .cta .grande{font:700 44px Poppins;color:#140f05;background:linear-gradient(180deg,#e6c26e,#b8862b);border:none;border-radius:999px;padding:18px 44px;box-shadow:0 8px 40px #e6c26e55}
.centro .cta .piccolo{font:600 36px Poppins;color:#f3e9d2}
.handle{text-align:center;font:600 28px Poppins;color:#e6c26e;margin-top:10px}"""

SFONDO_NOTIZIA = "radial-gradient(1000px 800px at 50% 30%,#22305a 0%,#0e1530 55%,#060812 100%)"
SFONDO_CURIOSITA = "radial-gradient(1000px 800px at 50% 30%,#3a2a18 0%,#1c130a 55%,#0b0704 100%)"


def scena(s, etichetta, sopra, titolo_html, extra_css, sfondo):
    dettagli = s.get("dettagli") or s.get("testo") or ""
    if not dettagli and s.get("info"):
        dettagli = " · ".join(f"**{v}** {e}" for v, e in s["info"][:3])
    sopra_html = f'<div class="t1 oro">{html.escape(sopra)}</div>' if sopra else ""
    corpo = (f'<div class="kick">{etichetta}</div><div class="centro">{sopra_html}'
             f'<div class="t2">{titolo_html}</div>'
             f'<div class="scena">{svg_sicuro(s.get("illustrazione_svg"))}</div>'
             + (f'<div class="info">{grassetto(dettagli)}</div>' if dettagli else "")
             + cta(html.escape(s.get("chiusura", "Che ne pensi? 💬")), "Scrivilo nei commenti 👇")
             + f'</div><div class="handle">{HANDLE}</div>')
    pag = pagina(corpo, SCENA_CSS + extra_css)
    return pag.replace(f".s{{background:{SFONDI['notte']}}}", f".s{{background:{sfondo}}}", 1)


def curiosita(s):
    sfondo = SFONDI["rubino"] if s.get("sfondo") == "rubino" else SFONDO_CURIOSITA
    titolo = oro(s["titolo"])
    css = ".t2{font-size:%dpx}" % (70 if len(s["titolo"]) <= 50 else 62)
    return scena(s, s.get("etichetta_grande", "🪄 LO SAPEVI CHE…?"), s.get("sopratitolo", ""), titolo, css, sfondo)


def notizia(s):
    titolo = oro(s["titolo"])
    css = ".t2 .oro{background:none;-webkit-background-clip:initial;background-clip:initial;color:#ff6b6b}"
    css += ".t2{font-size:%dpx}" % (84 if len(s["titolo"]) <= 24 else 70)
    return scena(s, "📰 NOTIZIA", s.get("sopratitolo", ""), titolo, css, SFONDO_NOTIZIA)


# ------------------------------------------------------------------ rendering
def trova_chrome():
    for nome in ("google-chrome", "chromium", "chromium-browser", "google-chrome-stable"):
        p = shutil.which(nome)
        if p:
            return p
    sys.exit("Chrome/Chromium non trovato")


def renderizza(html_testo, uscita_jpg, dim=None):
    W, H = dim or (globals()["W"], globals()["H"])
    with tempfile.TemporaryDirectory() as tmp:
        f_html = os.path.join(tmp, "p.html")
        f_png = os.path.join(tmp, "p.png")
        with open(f_html, "w", encoding="utf-8") as f:
            f.write(html_testo)
        subprocess.run([trova_chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", f"--window-size={W},{H}", "--virtual-time-budget=5000",
                        "--run-all-compositor-stages-before-draw",
                        "--allow-file-access-from-files", f"--screenshot={f_png}", "file://" + f_html],
                       check=True, capture_output=True, timeout=120)
        im = Image.open(f_png).convert("RGB")
        if im.size != (W, H):
            im = im.resize((W, H))
        # controllo: niente zone bianche dovute a testo che esce dai bordi
        bordi = [(x, y) for x in range(W - 30, W, 5) for y in range(0, H, 10)] + \
                [(x, y) for x in range(0, W, 10) for y in range(H - 20, H, 5)]
        bianchi = sum(1 for xy in bordi if im.getpixel(xy) == (255, 255, 255))
        if bianchi > 5:
            raise RuntimeError(f"{uscita_jpg}: {bianchi} punti bianchi, probabilmente un testo troppo lungo")
        im.save(uscita_jpg, "JPEG", quality=92, optimize=True)


TESTI_STORIA = {
    "quiz": ("☕ IL QUIZ DI OGGI", "👆 Rispondi nell'ultimo post!"),
    "notizia": ("📰 NOTIZIA DEL GIORNO", "👆 Leggila nell'ultimo post!"),
    "curiosita": ("🪄 LO SAPEVI CHE…?", "👆 Scoprila nell'ultimo post!"),
}


def storia(s, cartella):
    """Storia Instagram 1080x1920 con il post del giorno al centro.
    Tutto il contenuto sta tra 250 e 1650 px (fuori dalle zone coperte dai pulsanti di Instagram)."""
    titolo, invito = TESTI_STORIA.get(s["tipo"], TESTI_STORIA["curiosita"])
    immagine = "file://" + os.path.join(cartella, "1.jpg")
    stile = """html,body{width:1080px;height:1920px}.s{height:1920px;padding:0}.cornice{inset:40px}
.st{position:absolute;top:255px;left:0;right:0;text-align:center;font:700 34px "Poppins";letter-spacing:6px;color:#e6c26e}
.im{position:absolute;top:330px;left:110px;width:860px;height:1075px;border-radius:30px;overflow:hidden;border:4px solid #e6c26e;box-shadow:0 20px 70px #000a}
.im img{width:100%;height:100%;display:block}
.inv{position:absolute;top:1460px;left:0;right:0;text-align:center}
.inv div{display:inline-block;font:700 46px "Poppins";color:#140f05;background:linear-gradient(180deg,#f0d080,#c9962f);border-radius:999px;padding:22px 52px;box-shadow:0 8px 40px #e6c26e55}
.h{position:absolute;top:1575px;left:0;right:0;text-align:center;font:600 28px "Poppins";color:#cdbf9f}"""
    corpo = (f'<div class="st">{titolo}</div><div class="im"><img src="{immagine}"></div>'
             f'<div class="inv"><div>{invito}</div></div><div class="h">{HANDLE}</div>')
    renderizza(pagina(corpo, stile, s.get("sfondo", "notte")), os.path.join(cartella, "storia.jpg"), (1080, 1920))


def genera(scheda):
    s = scheda
    cartella = os.path.join(RADICE, "post", s["data"], s["slot"])
    os.makedirs(cartella, exist_ok=True)
    risultato = {"data": s["data"], "slot": s["slot"], "orario": s["orario"], "tipo": s["tipo"],
                 "argomento": s.get("argomento", ""), "didascalia": s["didascalia_ig"], "immagini": []}
    if s["tipo"] == "quiz":
        renderizza(quiz_domanda(s, "instagram"), os.path.join(cartella, "1.jpg"))
        renderizza(quiz_risposta(s), os.path.join(cartella, "2.jpg"))
        renderizza(quiz_domanda(s, "facebook"), os.path.join(cartella, "facebook.jpg"))
        risultato["immagini"] = ["1.jpg", "2.jpg"]
        risultato["facebook"] = {"immagine": "facebook.jpg", "testo": s.get("didascalia_fb", "")}
    elif s["tipo"] == "curiosita":
        renderizza(curiosita(s), os.path.join(cartella, "1.jpg"))
        risultato["immagini"] = ["1.jpg"]
    elif s["tipo"] == "notizia":
        renderizza(notizia(s), os.path.join(cartella, "1.jpg"))
        risultato["immagini"] = ["1.jpg"]
        risultato["fonti"] = s.get("fonti", [])
    else:
        sys.exit("tipo sconosciuto: " + s["tipo"])
    storia(s, cartella)
    risultato["storia"] = "storia.jpg"
    if s["tipo"] != "quiz" and s.get("didascalia_fb"):
        risultato["facebook"] = {"immagine": "1.jpg", "testo": s["didascalia_fb"]}
    with open(os.path.join(cartella, "post.json"), "w", encoding="utf-8") as f:
        json.dump(risultato, f, ensure_ascii=False, indent=2)
    with open(os.path.join(cartella, "scheda.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    print("creato:", cartella, risultato["immagini"])


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        genera(json.load(f))
