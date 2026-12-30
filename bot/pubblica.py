"""Bot del fan club: anteprime su Telegram e pubblicazione su Instagram.

Gira ogni 15 minuti su GitHub Actions (.github/workflows/pubblica.yml):
1. legge i tuoi click su Telegram (✅ pubblica / ❌ non pubblicare)
2. manda le anteprime dei nuovi post trovati in post/<data>/<slot>/
3. pubblica su Instagram i post arrivati all'orario (se non li hai scartati)
Lo stato è salvato in stato/stato.json.
"""
import json
import os
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

ROMA = ZoneInfo("Europe/Rome")
RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE_STATO = os.path.join(RADICE, "stato", "stato.json")
CARTELLA_POST = os.path.join(RADICE, "post")

TG_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")
IG_TOKEN = os.environ.get("IG_TOKEN", "")
IG_ID = os.environ.get("IG_USER_ID", "17841451857948383")
REPO = os.environ.get("GITHUB_REPOSITORY", "defazioflavio-netizen/hp-fanclub-post")
# usa il commit esatto: evita che GitHub serva una versione vecchia (in cache) delle immagini
RAMO = os.environ.get("GITHUB_SHA") or os.environ.get("GITHUB_REF_NAME", "main")
GRAPH = "https://graph.facebook.com"
FINESTRA_ORE = 4
# Storia automatica (immagine) dopo il post: disattivata, perché l'utente condivide il post vero
# nella storia (cliccabile e con musica), cosa che l'API di Instagram non permette di fare.
STORIA_AUTOMATICA = False
# Su Telegram arriva SOLO il materiale per Facebook: quiz della settimana (domenica) e ogni pomeriggio il post del giorno.
# Instagram si pubblica da solo, senza anteprime né avvisi (restano solo gli avvisi di errore).
SOLO_FACEBOOK = True
ORA_FB_POMERIGGIO = 14  # se un post è in ritardo di più di 4 ore non viene più pubblicato


# ------------------------------------------------------------------ utilità
def ora():
    return datetime.now(ROMA)


def carica_stato():
    if os.path.exists(FILE_STATO):
        with open(FILE_STATO, encoding="utf-8") as f:
            s = json.load(f)
    else:
        s = {}
    s.setdefault("offset", 0)
    s.setdefault("post", {})
    return s


def salva_stato(s):
    os.makedirs(os.path.dirname(FILE_STATO), exist_ok=True)
    # tieni solo gli ultimi 60 post nello stato
    chiavi = sorted(s["post"])[-60:]
    s["post"] = {k: s["post"][k] for k in chiavi}
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1, sort_keys=True)


def tg(metodo, dati=None, files=None):
    for tentativo in range(3):
        try:
            if files:
                for fh in files.values():
                    fh.seek(0)
            r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/{metodo}", data=dati, files=files, timeout=60)
            j = r.json()
            if not j.get("ok"):
                print(f"[telegram] {metodo}: {j.get('description')}")
            return j.get("result")
        except (requests.RequestException, ValueError) as e:
            print(f"[telegram] {metodo} tentativo {tentativo + 1}: {e}")
            time.sleep(3 * (tentativo + 1))
    return None


def avvisa(testo):
    tg("sendMessage", {"chat_id": TG_CHAT, "text": testo, "parse_mode": "HTML", "disable_web_page_preview": True})


def elenca_post():
    """Ritorna {chiave: (cartella, post.json)} per tutti i post presenti."""
    trovati = {}
    if not os.path.isdir(CARTELLA_POST):
        return trovati
    for data in sorted(os.listdir(CARTELLA_POST)):
        d = os.path.join(CARTELLA_POST, data)
        if not os.path.isdir(d) or len(data) != 10:
            continue
        for slot in sorted(os.listdir(d)):
            f = os.path.join(d, slot, "post.json")
            if os.path.isfile(f):
                with open(f, encoding="utf-8") as fh:
                    trovati[f"{data}/{slot}"] = (os.path.join(d, slot), json.load(fh))
    return trovati


def orario_post(p):
    h, m = map(int, p["orario"].split(":"))
    y, mo, g = map(int, p["data"].split("-"))
    return datetime(y, mo, g, h, m, tzinfo=ROMA)


# ------------------------------------------------------------------ Telegram
def leggi_click(stato, posts):
    agg = tg("getUpdates", {"offset": stato["offset"], "timeout": 0,
                            "allowed_updates": json.dumps(["callback_query", "message"])}) or []
    for u in agg:
        stato["offset"] = u["update_id"] + 1
        cb = u.get("callback_query")
        msg = u.get("message")
        if cb and str(cb["from"]["id"]) == str(TG_CHAT):
            azione, _, chiave = (cb.get("data") or "").partition("|")
            info = stato["post"].setdefault(chiave, {})
            if info.get("pubblicato"):
                risposta = "Già pubblicato"
            elif azione == "ok":
                info["decisione"] = "ok"
                risposta = "✅ Verrà pubblicato all'orario"
            elif azione == "no":
                info["decisione"] = "no"
                risposta = "❌ Non verrà pubblicato"
            else:
                risposta = "?"
            tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": risposta})
            if cb.get("message"):
                tg("editMessageReplyMarkup", {"chat_id": cb["message"]["chat"]["id"],
                                              "message_id": cb["message"]["message_id"],
                                              "reply_markup": json.dumps({"inline_keyboard": [[
                                                  {"text": risposta, "callback_data": "x|" + chiave}]]})})
        elif msg and str(msg.get("chat", {}).get("id")) == str(TG_CHAT):
            cmd = (msg.get("text") or "").strip().lower().lstrip("/").split("@")[0]
            if cmd in ("stato", "start"):
                manda_riepilogo(stato, posts)
            elif cmd == "instagram":
                comando_instagram(stato, posts)
            elif cmd == "oggi":
                comando_oggi(posts)
            elif cmd in ("aiuto", "help", "comandi"):
                avvisa("🤖 <b>Comandi</b>\n/oggi — quiz e post di oggi per Facebook\n"
                       "/instagram — anteprime Instagram dei prossimi post (una volta sola)\n/stato — elenco dei prossimi post")


def comando_oggi(posts):
    """Manda le versioni Facebook dei post di oggi (quiz, pomeriggio, eventuali extra)."""
    oggi = ora().date().isoformat()
    scelti = [(k, c, p) for k, (c, p) in sorted(posts.items(), key=lambda x: orario_post(x[1][1])) if p["data"] == oggi]
    if not scelti:
        avvisa("📘 Per oggi non c'è ancora nessun post programmato.")
        return
    avvisa(f"📘 <b>FACEBOOK DI OGGI</b>: {len(scelti)} post")
    for k, c, p in scelti:
        if not manda_facebook(k, c, p):
            avvisa(f"(Il post delle {p['orario']} non ha una versione Facebook)")


def comando_instagram(stato, posts):
    """Manda una volta le anteprime Instagram dei post non ancora usciti di oggi e domani (con ✅/❌), poi basta."""
    adesso = ora()
    scelti = [(k, c, p) for k, (c, p) in sorted(posts.items(), key=lambda x: orario_post(x[1][1]))
              if adesso - timedelta(minutes=5) <= orario_post(p) <= adesso + timedelta(hours=36)
              and not stato["post"].get(k, {}).get("pubblicato")]
    if not scelti:
        avvisa("📸 Nessun post Instagram in programma nelle prossime 36 ore.")
        return
    avvisa(f"📸 <b>ANTEPRIME INSTAGRAM</b>: {len(scelti)} post (escono da soli all'orario, tocca ❌ per fermarne uno)")
    for k, c, p in scelti:
        manda_anteprima(k, c, p, fb_gia_inviato=True)


def manda_riepilogo(stato, posts):
    adesso = ora()
    righe = ["📋 <b>Prossimi post</b>"]
    for k, (_, p) in sorted(posts.items()):
        if orario_post(p) < adesso - timedelta(hours=12):
            continue
        info = stato["post"].get(k, {})
        if info.get("pubblicato"):
            st = "✅ pubblicato"
        elif info.get("decisione") == "no":
            st = "❌ scartato"
        else:
            st = "⏳ in programma"
        righe.append(f"• {p['data']} {p['orario']} — {p['tipo']}: {p.get('argomento', '')} — {st}")
    if len(righe) == 1:
        righe.append("Nessun post in programma.")
    avvisa("\n".join(righe))


def manda_foto(cartella, nomi, didascalia, chiave):
    """Manda una o più foto caricandole direttamente (sempre la versione aggiornata);
    se il caricamento non riesce, usa l'indirizzo pubblico su GitHub."""
    media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(nomi))]
    media[0]["caption"] = didascalia
    files = {f"f{i}": open(os.path.join(cartella, n), "rb") for i, n in enumerate(nomi)}
    try:
        if len(nomi) == 1:
            ok = tg("sendPhoto", {"chat_id": TG_CHAT, "caption": didascalia}, {"photo": files["f0"]})
        else:
            ok = tg("sendMediaGroup", {"chat_id": TG_CHAT, "media": json.dumps(media)}, files)
    finally:
        for fh in files.values():
            fh.close()
    if ok:
        return True
    media = [{"type": "photo", "media": url_immagine(chiave, n)} for n in nomi]
    media[0]["caption"] = didascalia
    if len(media) == 1:
        return bool(tg("sendPhoto", {"chat_id": TG_CHAT, "photo": media[0]["media"], "caption": didascalia}))
    return bool(tg("sendMediaGroup", {"chat_id": TG_CHAT, "media": json.dumps(media)}))


def manda_anteprima(chiave, cartella, p, fb_gia_inviato=False):
    quando = orario_post(p).strftime("%d/%m alle %H:%M")
    if not manda_foto(cartella, p["immagini"], f"👀 Anteprima Instagram — {quando}", chiave):
        return False
    nota = "🔄 <b>VERSIONE AGGIORNATA</b>\n" if p.get("aggiornato") else ""
    testo = (f"{nota}<b>{p['tipo'].upper()}</b> — {quando}\n\n{_esc(limita_hashtag(p['didascalia']))}\n\n"
             "Se non tocchi niente viene pubblicato da solo all'orario.")
    tasti = {"inline_keyboard": [[{"text": "✅ Pubblica", "callback_data": "ok|" + chiave},
                                  {"text": "❌ Non pubblicare", "callback_data": "no|" + chiave}]]}
    if not tg("sendMessage", {"chat_id": TG_CHAT, "text": testo[:4000], "parse_mode": "HTML",
                              "reply_markup": json.dumps(tasti)}):
        return False
    fb = p.get("facebook")
    if fb and not fb_gia_inviato:
        o = orario_post(p)
        giorno = "OGGI" if o.date() == ora().date() else GIORNI[o.weekday()].upper() + " " + o.strftime("%d/%m")
        manda_foto(cartella, [fb["immagine"]],
                   f"📘 FACEBOOK EXTRA (fuori dal pacchetto) — {giorno} ore {p['orario']}\n"
                   f"{p['tipo'].upper()}: {p.get('argomento', '')}\n(salva l'immagine e copia il testo qui sotto)"[:1000], chiave)
        tg("sendMessage", {"chat_id": TG_CHAT, "text": link_cliccabili(fb["testo"])[:4000]})
    return True


def link_cliccabili(testo):
    """Facebook rende cliccabili solo i link con https:// davanti: lo aggiunge dove manca."""
    return re.sub(r"(?<![\w@/.:])((?:www\.)?[a-z0-9-]+\.(?:com|it|me|org|net|io|ly)(?:/[^\s]*)?)",
                  r"https://\1", testo or "", flags=re.I)


GIORNI = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]


def manda_facebook(chiave, cartella, p):
    fb = p.get("facebook")
    if not fb:
        return False
    o = orario_post(p)
    giorno = "OGGI" if o.date() == ora().date() else GIORNI[o.weekday()].upper() + " " + o.strftime("%d/%m")
    ok = manda_foto(cartella, [fb["immagine"]],
                    f"📘 FACEBOOK — {giorno} ore {p['orario']}\n{p['tipo'].upper()}: {p.get('argomento', '')}"[:1000], chiave)
    tg("sendMessage", {"chat_id": TG_CHAT, "text": link_cliccabili(fb["testo"])[:4000]})
    return bool(ok)


def manda_pacchetto_facebook(stato, posts):
    """La domenica mattina manda tutti i post Facebook della settimana successiva (lun-dom)."""
    adesso = ora()
    if adesso.weekday() != 6 or not (9 <= adesso.hour < 21):
        return
    lunedi = (adesso + timedelta(days=1)).date()
    sett = lunedi.isoformat()
    if stato.get("pacchetto_fb") == sett:
        return
    giorni = {(lunedi + timedelta(days=i)).isoformat() for i in range(7)}
    scelti = [(k, c, p) for k, (c, p) in sorted(posts.items()) if p["data"] in giorni and p.get("facebook")
              and (not SOLO_FACEBOOK or p.get("tipo") == "quiz")]
    if not scelti:
        if stato.get("pacchetto_fb_avviso") != sett:
            avvisa("⚠️ Il pacchetto Facebook della settimana non è pronto: i post non sono ancora stati generati.")
            stato["pacchetto_fb_avviso"] = sett
        return
    fine = lunedi + timedelta(days=6)
    avvisa(f"📘 <b>QUIZ DEL BUONGIORNO DELLA SETTIMANA</b>\n{lunedi.strftime('%d/%m')} – {fine.strftime('%d/%m')}: "
           f"{len(scelti)} quiz.\n\nPer ognuno: salva l'immagine, copia il testo e programmalo nel gruppo "
           "(Crea post → icona calendario → data e ora indicate). Le notizie del pomeriggio ti arrivano giorno per giorno.")
    for k, cartella, p in scelti:
        g = GIORNI[orario_post(p).weekday()]
        quando = f"{g} {orario_post(p).strftime('%d/%m')} ore {p['orario']}"
        manda_foto(cartella, [p["facebook"]["immagine"]], f"📅 {quando} — {p['tipo'].upper()}: {p.get('argomento', '')}"[:1000], k)
        tg("sendMessage", {"chat_id": TG_CHAT, "text": link_cliccabili(p["facebook"]["testo"])[:4000]})
        stato["post"].setdefault(k, {})["fb_inviato"] = True
    avvisa("✅ Fine dei quiz della settimana.")
    stato["pacchetto_fb"] = sett


def _esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------------ Instagram
def ig(metodo, percorso, **dati):
    dati["access_token"] = IG_TOKEN
    r = requests.request(metodo, f"{GRAPH}/{percorso}", data=dati if metodo == "POST" else None,
                         params=dati if metodo == "GET" else None, timeout=120)
    j = r.json()
    if "error" in j:
        raise RuntimeError(j["error"].get("message", str(j["error"])))
    return j


def aspetta_pronto(container_id):
    for _ in range(30):
        st = ig("GET", container_id, fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"elaborazione Instagram fallita ({st})")
        time.sleep(4)
    raise RuntimeError("Instagram non ha finito di elaborare il post in tempo")


def limita_hashtag(testo, massimo=5):
    """Instagram accetta al massimo 5 hashtag per post: tiene i primi 5 e toglie gli altri."""
    visti = []

    def sostituisci(m):
        if len(visti) < massimo:
            visti.append(m.group(0))
            return m.group(0)
        return ""
    t = re.sub(r"#\w+", sostituisci, testo or "")
    return re.sub(r"[ \t]+\n", "\n", re.sub(r"[ \t]{2,}", " ", t)).rstrip()


def url_immagine(chiave, nome):
    return f"https://raw.githubusercontent.com/{REPO}/{RAMO}/post/{chiave}/{nome}"


def pubblica_instagram(chiave, p):
    p = dict(p, didascalia=limita_hashtag(p["didascalia"]))
    urls = [url_immagine(chiave, n) for n in p["immagini"]]
    if len(urls) == 1:
        c = ig("POST", f"{IG_ID}/media", image_url=urls[0], caption=p["didascalia"])["id"]
    else:
        figli = [ig("POST", f"{IG_ID}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for f in figli:
            aspetta_pronto(f)
        c = ig("POST", f"{IG_ID}/media", media_type="CAROUSEL", children=",".join(figli),
               caption=p["didascalia"])["id"]
    aspetta_pronto(c)
    pub = ig("POST", f"{IG_ID}/media_publish", creation_id=c)
    try:
        link = ig("GET", pub["id"], fields="permalink").get("permalink", "")
    except Exception:
        link = ""
    return pub["id"], link


def pubblica_storia(chiave, p):
    """Pubblica la storia (storia.jpg) che accompagna il post. Gli adesivi link non sono permessi dall'API."""
    c = ig("POST", f"{IG_ID}/media", image_url=url_immagine(chiave, p["storia"]), media_type="STORIES")["id"]
    aspetta_pronto(c)
    return ig("POST", f"{IG_ID}/media_publish", creation_id=c)["id"]


# Storie con link da pubblicare a mano (l'API non permette l'adesivo link)
STORIE_MANUALI = [
    # (ora, minuto, file, titolo, link)
    (12, 30, "storie/telegram.jpg", "📲 Storia di oggi: canale Telegram Radar Magico", "https://t.me/radarmagico"),
    (20, 0, "storie/pampling-{n}.jpg", "🧦 Storia di oggi: Pampling codice FLAVIODEE", "https://www.pampling.com"),
]


def manda_storie_manuali(stato):
    adesso = ora()
    fatte = stato.setdefault("storie_manuali", {})
    oggi = adesso.strftime("%Y-%m-%d")
    for h, m, file, titolo, link in STORIE_MANUALI:
        chiave = f"{oggi}-{h}"
        inizio = adesso.replace(hour=h, minute=m, second=0, microsecond=0)
        if chiave in fatte or not (inizio <= adesso < inizio + timedelta(hours=2)):
            continue
        if "{n}" in file:  # più versioni: ne usa una diversa ogni giorno, a rotazione
            versioni = sorted(f for f in os.listdir(os.path.join(RADICE, os.path.dirname(file)))
                              if f.startswith(os.path.basename(file).split("{n}")[0]))
            file = os.path.join(os.path.dirname(file), versioni[adesso.toordinal() % len(versioni)]) if versioni else file
        percorso = os.path.join(RADICE, file)
        if not os.path.isfile(percorso):
            continue
        didascalia = (f"{titolo}\n\n1️⃣ Salva l'immagine\n2️⃣ Pubblicala come storia\n"
                      "3️⃣ Aggiungi l'adesivo «Link» sotto la scritta, col link qui sotto 👇")
        with open(percorso, "rb") as fh:
            ok = tg("sendPhoto", {"chat_id": TG_CHAT, "caption": didascalia}, {"photo": fh})
        if ok:
            tg("sendMessage", {"chat_id": TG_CHAT, "text": f"<code>{link}</code>\n(tocca il link per copiarlo)",
                               "parse_mode": "HTML", "disable_web_page_preview": True})
            fatte[chiave] = True
    for k in sorted(fatte)[:-20]:
        fatte.pop(k)


# ------------------------------------------------------------------ giro
def main():
    if not (TG_TOKEN and TG_CHAT):
        raise SystemExit("Mancano i secret TELEGRAM_TOKEN / TELEGRAM_CHAT_ID")
    stato = carica_stato()
    posts = elenca_post()
    if stato.get("comandi") != 1:  # menu dei comandi nella chat del bot
        if tg("setMyCommands", {"commands": json.dumps([
                {"command": "oggi", "description": "Quiz e post di oggi per Facebook"},
                {"command": "instagram", "description": "Anteprime Instagram dei prossimi post"},
                {"command": "stato", "description": "Elenco dei prossimi post"}])}):
            stato["comandi"] = 1
    leggi_click(stato, posts)
    for rimanda in [k.strip() for k in os.environ.get("RIMANDA_FB", "").split(",") if k.strip()]:
        if rimanda in posts and manda_facebook(rimanda, *posts[rimanda]):
            stato["post"].setdefault(rimanda, {})["fb_inviato"] = True
    if not SOLO_FACEBOOK:
        manda_storie_manuali(stato)
    manda_pacchetto_facebook(stato, posts)
    adesso = ora()

    for chiave, (cartella, p) in sorted(posts.items()):
        info = stato["post"].setdefault(chiave, {})
        quando = orario_post(p)
        if quando < adesso - timedelta(hours=FINESTRA_ORE) and not info:
            info["anteprima"] = True  # post vecchio trovato ora: lo ignoriamo
            info["saltato"] = "troppo vecchio"
            continue
        # anteprima Instagram: dalle 20 ore prima (di giorno), così i post della settimana non arrivano tutti insieme
        vicino = adesso >= quando - timedelta(hours=20) and (8 <= adesso.hour or adesso >= quando - timedelta(hours=2))
        if SOLO_FACEBOOK:
            # quiz: arrivano col pacchetto della domenica (se mancano, la sera prima); altri post: il giorno stesso dal pomeriggio
            if p.get("tipo") == "quiz":
                da = quando - timedelta(hours=11)
            else:
                da = min(quando - timedelta(hours=1), quando.replace(hour=ORA_FB_POMERIGGIO, minute=0))
            if not info.get("fb_inviato") and da <= adesso <= quando + timedelta(hours=2) and 7 <= adesso.hour:
                info["fb_inviato"] = manda_facebook(chiave, cartella, p) or info.get("fb_inviato", False)
        elif not info.get("anteprima") and vicino:
            info["anteprima"] = bool(manda_anteprima(chiave, cartella, p, info.get("fb_inviato", False)))
        if STORIA_AUTOMATICA and info.get("pubblicato") and p.get("storia") and not info.get("storia") and not info.get("storia_errore") \
                and adesso <= quando + timedelta(hours=FINESTRA_ORE) and IG_TOKEN \
                and os.path.isfile(os.path.join(cartella, p["storia"])):
            # post già uscito ma senza storia (es. post precedenti a questa funzione): la pubblica ora
            try:
                info["storia"] = pubblica_storia(chiave, p)
                avvisa(f"📱 Pubblicata la storia del post {chiave}.")
            except Exception as e:
                info["storia_errore"] = str(e)[:300]
                avvisa(f"⚠️ Storia del post {chiave} non pubblicata: {_esc(str(e)[:200])}")
        if info.get("pubblicato") or info.get("decisione") == "no" or info.get("saltato"):
            continue
        if adesso >= quando:
            if adesso > quando + timedelta(hours=FINESTRA_ORE):
                info["saltato"] = "fuori orario"
                avvisa(f"⚠️ Il post {chiave} non è stato pubblicato: troppo in ritardo.")
                continue
            if not IG_TOKEN:
                avvisa("⚠️ Manca il secret IG_TOKEN: non posso pubblicare su Instagram.")
                break
            try:
                media_id, link = pubblica_instagram(chiave, p)
                info["pubblicato"] = media_id
                if not SOLO_FACEBOOK:
                    avvisa(f"🎉 Pubblicato su Instagram: <b>{p['tipo']}</b> {p.get('argomento', '')}\n{link}")
                if link and not SOLO_FACEBOOK:
                    tg("sendMessage", {"chat_id": TG_CHAT, "parse_mode": "HTML", "disable_web_page_preview": True,
                                       "text": ("📱 <b>Condividi il post nella storia</b>\n"
                                                f"1️⃣ Apri il post: {link}\n"
                                                "2️⃣ Tocca l'aeroplanino ✈️ → «Aggiungi alla storia»\n"
                                                "3️⃣ Aggiungi la musica 🎵 e pubblica")})
                if STORIA_AUTOMATICA and p.get("storia") and os.path.isfile(os.path.join(cartella, p["storia"])):
                    try:
                        info["storia"] = pubblica_storia(chiave, p)
                        avvisa("📱 Pubblicata anche la storia del post.")
                    except Exception as e:
                        info["storia_errore"] = str(e)[:300]
                        avvisa(f"⚠️ Post pubblicato, ma la storia non è andata: {_esc(str(e)[:200])}")
            except Exception as e:
                tentativi = info.get("tentativi", 0) + 1
                info["tentativi"] = tentativi
                info["errore"] = str(e)[:300]
                print(f"[instagram] errore {chiave}: {e}")
                if tentativi in (1, 3):
                    avvisa(f"⚠️ Errore pubblicando {chiave} (tentativo {tentativi}): {_esc(str(e)[:300])}")
                if tentativi >= 4:
                    info["saltato"] = "errori ripetuti"
    salva_stato(stato)


if __name__ == "__main__":
    main()
