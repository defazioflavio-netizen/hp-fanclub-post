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
FINESTRA_ORE = 4  # se un post è in ritardo di più di 4 ore non viene più pubblicato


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
            if (msg.get("text") or "").strip().lower() in ("/stato", "stato", "/start"):
                manda_riepilogo(stato, posts)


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


def manda_anteprima(chiave, cartella, p):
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
    if fb:
        manda_foto(cartella, [fb["immagine"]],
                   f"📘 Per il gruppo Facebook — {quando}\n(salva l'immagine e copia il testo qui sotto)", chiave)
        tg("sendMessage", {"chat_id": TG_CHAT, "text": fb["testo"][:4000]})
    return True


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


# ------------------------------------------------------------------ giro
def main():
    if not (TG_TOKEN and TG_CHAT):
        raise SystemExit("Mancano i secret TELEGRAM_TOKEN / TELEGRAM_CHAT_ID")
    stato = carica_stato()
    posts = elenca_post()
    leggi_click(stato, posts)
    adesso = ora()

    for chiave, (cartella, p) in sorted(posts.items()):
        info = stato["post"].setdefault(chiave, {})
        quando = orario_post(p)
        if quando < adesso - timedelta(hours=FINESTRA_ORE) and not info:
            info["anteprima"] = True  # post vecchio trovato ora: lo ignoriamo
            info["saltato"] = "troppo vecchio"
            continue
        if not info.get("anteprima"):
            info["anteprima"] = bool(manda_anteprima(chiave, cartella, p))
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
                avvisa(f"🎉 Pubblicato su Instagram: <b>{p['tipo']}</b> {p.get('argomento', '')}\n{link}")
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
