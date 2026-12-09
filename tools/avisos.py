"""Avisos das demandas por Telegram ou WhatsApp (CallMeBot).
Telegram: secret TELEGRAM_USER (@usuario, autorizado no @CallMeBot_txtbot). WhatsApp: WHATS_FONE + WHATS_APIKEY. Roda no GitHub Actions a cada 15 min.
Secrets: ESCALA_SENHA, WHATS_FONE (ex. 5511999999999), WHATS_APIKEY.
- 30 min antes de cada demanda com hora: aviso.
- Primeira execução depois das 07h: resumo do dia.
Guarda o que já foi enviado em avisos-enviados.json (só ids e datas)."""
import os, json, sys, urllib.parse, urllib.request, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from agenda import ler

TZ = ZoneInfo("America/Sao_Paulo")
ANTES = int(os.environ.get("AVISO_MIN", "30"))
ST = "avisos-enviados.json"

def enviar(txt):
    tg = os.environ.get("TELEGRAM_USER", "").strip()
    if tg:
        q = urllib.parse.urlencode({"user": tg if tg.startswith("@") else "@" + tg, "text": txt})
        url = "https://api.callmebot.com/text.php?" + q
    else:
        q = urllib.parse.urlencode({"phone": os.environ["WHATS_FONE"], "text": txt, "apikey": os.environ["WHATS_APIKEY"]})
        url = "https://api.callmebot.com/whatsapp.php?" + q
    with urllib.request.urlopen(url, timeout=30) as r:
        corpo = r.read().decode(errors="replace")
    if r.status != 200 or "ERROR" in corpo.upper():
        raise RuntimeError(corpo[:300])

def main():
    canal = os.environ.get("TELEGRAM_USER") or (os.environ.get("WHATS_FONE") and os.environ.get("WHATS_APIKEY"))
    if not (canal and os.environ.get("ESCALA_SENHA")):
        print("Segredos do WhatsApp ainda não configurados; nada a fazer."); return
    agora = dt.datetime.now(TZ)
    hoje = agora.date().isoformat()
    dados = ler(os.environ["ESCALA_SENHA"], "agenda.enc.json")
    itens = sorted(dados.get("itens", []), key=lambda x: (x["data"], x.get("hora") or ""))
    st = json.load(open(ST)) if os.path.exists(ST) else {"itens": {}, "resumo": ""}
    mudou = False
    if agora.hour >= 7 and st.get("resumo") != hoje:
        doDia = [x for x in itens if x["data"] == hoje]
        if doDia:
            linhas = [f"• {x.get('hora') or 'Dia todo'} {x['titulo']}" for x in doDia]
            enviar("📌 Demandas de hoje (" + agora.strftime("%d/%m") + "):\n" + "\n".join(linhas))
        st["resumo"] = hoje; mudou = True
    for x in itens:
        if not x.get("hora"):
            continue
        ini = dt.datetime.fromisoformat(f"{x['data']}T{x['hora']}").replace(tzinfo=TZ)
        chave = f"{x['id']}|{x['data']}T{x['hora']}"
        falta = (ini - agora).total_seconds() / 60
        if 0 <= falta <= ANTES and chave not in st["itens"]:
            enviar(f"⏰ {x['hora']} — {x['titulo']}" + (f"\n{x['obs']}" if x.get("obs") else "") + f"\n(em {round(falta)} min)")
            st["itens"][chave] = agora.isoformat(timespec="minutes"); mudou = True
    corte = (agora - dt.timedelta(days=3)).date().isoformat()
    st["itens"] = {k: v for k, v in st["itens"].items() if v[:10] >= corte}
    if mudou:
        json.dump(st, open(ST, "w"), indent=1)
    print("ok", mudou)

if __name__ == "__main__":
    main()
