"""Agenda criptografada do app Escala (agenda.enc.json).

Uso:
  python3 agenda.py ler    <senha> [arquivo]            -> imprime o JSON
  python3 agenda.py gravar <senha> <itens.json> [arquivo] -> grava (mantém "conta")

Formato dos itens: [{"id","data":"AAAA-MM-DD","hora":"HH:MM","fim":"HH:MM","titulo","obs","origem":"email"|"app","link"}]
"""
import sys, json, os, base64
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

IT = 250000
b = lambda x: base64.b64encode(x).decode()
u = base64.b64decode


def key(pw, salt):
    return PBKDF2HMAC(hashes.SHA256(), 32, salt, IT).derive(pw.encode())


def ler(pw, f):
    if not os.path.exists(f):
        return {"conta": "", "itens": []}
    P = json.load(open(f))
    return json.loads(AESGCM(key(pw, u(P["s"]))).decrypt(u(P["i"]), u(P["c"]), None))


def gravar(pw, dados, f):
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(key(pw, salt)).encrypt(iv, json.dumps(dados, ensure_ascii=False).encode(), None)
    json.dump({"s": b(salt), "i": b(iv), "c": b(ct), "n": IT}, open(f, "w"))


if __name__ == "__main__":
    cmd, pw = sys.argv[1], sys.argv[2]
    if cmd == "ler":
        f = sys.argv[3] if len(sys.argv) > 3 else "agenda.enc.json"
        print(json.dumps(ler(pw, f), ensure_ascii=False, indent=1))
    elif cmd == "gravar":
        f = sys.argv[4] if len(sys.argv) > 4 else "agenda.enc.json"
        atual = ler(pw, f)
        novo = json.load(open(sys.argv[3]))
        if isinstance(novo, list):
            novo = {"conta": atual.get("conta", ""), "itens": novo}
        novo.setdefault("conta", atual.get("conta", ""))
        novo["itens"] = sorted(novo["itens"], key=lambda x: (x["data"], x.get("hora") or ""))
        gravar(pw, novo, f)
        print("ok", len(novo["itens"]), "itens")
