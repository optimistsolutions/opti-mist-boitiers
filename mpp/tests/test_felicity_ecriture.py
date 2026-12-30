#!/usr/bin/env python3
"""Essai de l'ecriture Felicity (reglage_ecrire 1.9) contre un convertisseur simule sur une liaison serie virtuelle.
Tout le trajet est joue : ordre du tableau de bord -> garde-fous -> fonction 06 -> relecture -> compte rendu. Aucun materiel."""
import datetime as dt, json, os, pty, select, sys, tempfile, threading, time, tty, uuid
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(ICI), os.path.join(os.path.dirname(os.path.dirname(ICI)), "felicity")]
import reglage_ecrire as rg
fc = rg.fc


class Faux(threading.Thread):
    def __init__(self, mode):
        super().__init__(daemon=True)
        self.mode, self.ecrits, self.stop = mode, [], False
        self.R = {a: 0 for b in rg.rd.FELICITY_BLOCS for a in range(b, b + 16)}
        self.R.update({0x211F: 480, 0x2122: 570, 0x2123: 570, 0x212A: 2, 0x212C: 3, 0x212D: 3, 0x212E: 100, 0x2130: 2, 0x2138: 5, 0x213F: 40, 0x2140: 85, 0x2156: 520, 0x2159: 560})
        self.m, s = pty.openpty()
        tty.setraw(s)
        self.port, self.s = os.ttyname(s), s

    def run(self):
        buf = b""
        while not self.stop:
            if not select.select([self.m], [], [], 0.05)[0]:
                continue
            buf += os.read(self.m, 256)
            while len(buf) >= 8:
                q, buf = buf[:8], buf[8:]
                assert fc.crc16(q[:6]) == q[6:], q.hex()
                a, v = q[2] << 8 | q[3], q[4] << 8 | q[5]
                if q[0] != 1 or self.mode == "muet":
                    continue
                if q[1] == 3:
                    t = bytes([1, 3, 2 * v]) + b"".join(self.R.get(a + i, 0).to_bytes(2, "big") for i in range(v))
                    os.write(self.m, t + fc.crc16(t))
                elif q[1] == 6:
                    self.ecrits.append((a, v))
                    if self.mode == "refus":
                        t = bytes([1, 0x86, 3]); os.write(self.m, t + fc.crc16(t)); continue
                    if self.mode == "sourd" or (self.mode == "2e" and len(self.ecrits) == 1):
                        continue
                    self.R[a] = v
                    if self.mode == "voisin":
                        self.R[0x2141] = 7
                    if self.mode != "sans_accuse":
                        os.write(self.m, q)


def jouer(mode, valeur=60, attendu=85, heure_ok=True, reglage="batterie_retour_batterie_pct", expire=20, urgence="essai"):
    d = tempfile.mkdtemp()
    for n in ("JOURNAL", "ORDRE_F", "FAITS_F", "FILE_F", "CURSEUR_F"):
        setattr(rg, n, os.path.join(d, os.path.basename(getattr(rg, n))))
    f = Faux(mode); f.start()
    recus = []
    rg.verrou = lambda: open(os.path.join(d, "v"), "w")
    rg.convertisseurs = lambda: ([("FELICITY1", f.port, "FELICITY")], {})
    rg.code_site = lambda: "OPTI-031"
    fc.horloge_ok = lambda: True
    rg.poster = lambda c: recus.append(json.loads(json.dumps(c))) or True
    rg.TRACE.clear(); rg.DERNIER = ""
    o = {"id": uuid.uuid4().hex, "action": "modifier", "conv": "FELICITY1", "reglage": reglage, "valeur": valeur, "attendu": attendu,
         "qui": "S.S.", "pourquoi": "essai", "urgence": urgence, "confirme": "OPTI-031", "ordre": "MODIFIER MAINTENANT",
         "expire": (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=expire)).isoformat()}
    fc.ecrire_json(rg.ORDRE_F, o)
    rg.distant()
    n = len(f.ecrits)
    fc.ecrire_json(rg.ORDRE_F, o)                      # meme ordre recu une 2e fois : jamais rejoue
    try:
        rg.distant()
    except SystemExit:
        pass
    assert len(f.ecrits) == n, "ordre rejoue"
    f.stop = True
    x = recus[0]["acces"][0]
    print("%-12s %-12s avant=%s apres=%s ecrits=%s | %s" % (mode, x["resultat"], x.get("avant"), x.get("apres"), [("%04X" % a, v) for a, v in f.ecrits], x.get("texte")))
    return x, f, recus


x, f, recus = jouer("normal")
assert x["resultat"] == "fait" and f.ecrits == [(0x2140, 60)] and x["apres"] == 60 and "AUTRES" not in x["texte"]
assert recus[0]["reglages"]["FELICITY1"]["modifiables"]["batterie_retour_batterie_pct"][4] == list(range(10, 101, 5))
assert jouer("sans_accuse")[0]["resultat"] == "fait"
x, f, _ = jouer("2e"); assert x["resultat"] == "fait" and len(f.ecrits) == 2
x, f, _ = jouer("refus"); assert x["resultat"] == "refuse" and len(f.ecrits) == 1 and f.R[0x2140] == 85
x, f, _ = jouer("sourd"); assert x["resultat"] == "refuse" and f.R[0x2140] == 85
assert "2141:0>7" in jouer("voisin")[0]["texte"]
for k in (dict(valeur=62), dict(valeur=105), dict(valeur=40), dict(attendu=80), dict(expire=-1), dict(reglage="batterie_type", valeur=2, attendu=3),
          dict(reglage="batterie_coupure_v", valeur=52, attendu=48), dict(reglage="batterie_absorption_v", valeur=55, attendu=57),
          dict(reglage="batterie_retour_reseau_v", valeur=48, attendu=52), dict(reglage="batterie_coupure_pct", valeur=40, attendu=5),
          dict(reglage="batterie_retour_reseau_pct", valeur=85, attendu=40), dict(reglage="priorite_charge", valeur=0, attendu=3)):
    x, f, _ = jouer("normal", **k); assert x["resultat"] == "refuse" and not f.ecrits, k
for r, v, a, reg, mot in (("priorite_sortie", 1, 2, 0x212A, 1), ("priorite_charge", 2, 3, 0x212C, 2), ("charge_max_reseau_a", 20, 2, 0x2130, 20),
                          ("charge_max_totale_a", 80, 100, 0x212E, 80), ("batterie_retour_reseau_v", 50.5, 52, 0x2156, 505), ("batterie_retour_batterie_v", 54, 56, 0x2159, 540),
                          ("batterie_coupure_v", 47, 48, 0x211F, 470), ("batterie_absorption_v", 57.6, 57, 0x2122, 576), ("batterie_floating_v", 56.5, 57, 0x2123, 565),
                          ("batterie_coupure_pct", 10, 5, 0x2138, 10), ("batterie_retour_reseau_pct", 30, 40, 0x213F, 30)):
    x, f, recus = jouer("normal", reglage=r, valeur=v, attendu=a)
    assert x["resultat"] == "fait" and f.ecrits == [(reg, mot)] and len(recus[0]["reglages"]["FELICITY1"]["modifiables"]) == 13, r
x, f, _ = jouer("muet"); assert x["resultat"] == "refuse" and not f.ecrits


def lot(modes, items, relances=0):
    """v1.9 : ordre groupe sur plusieurs convertisseurs simules."""
    d = tempfile.mkdtemp()
    for n in ("JOURNAL", "ORDRE_F", "FAITS_F", "FILE_F", "CURSEUR_F"):
        setattr(rg, n, os.path.join(d, os.path.basename(getattr(rg, n))))
    F = [Faux(m) for m in modes]
    for f in F:
        f.start()
    recus = []
    rg.convertisseurs = lambda: ([("FELICITY%d" % (i + 1), f.port, "FELICITY") for i, f in enumerate(F)], {})
    rg.poster = lambda c: recus.append(json.loads(json.dumps(c))) or True
    rg.TRACE.clear(); rg.DERNIER = ""
    fc.ecrire_json(rg.ORDRE_F, {"id": uuid.uuid4().hex, "action": "lot", "items": [dict(zip(("conv", "reglage", "valeur", "attendu"), x)) for x in items],
                   "qui": "S.S.", "pourquoi": "essai", "urgence": "essai", "confirme": "OPTI-031", "ordre": "MODIFIER MAINTENANT",
                   "expire": (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=20)).isoformat()})
    t = time.time(); rg.distant()
    for f in F:
        f.stop = True
    T = [x for c in recus for x in c["acces"]]
    b = [x for x in T if x["type"] == "lot"][0]
    print("LOT %-9s %s/%s en %d s, %d envoi(s) | %s" % (b["resultat"], b["faits"], b["total"], time.time() - t, len(recus), b.get("texte", "")))
    return b, [x for x in T if x["type"] == "reglage"], F


C3 = ["FELICITY1", "FELICITY2", "FELICITY3"]
RB, RR, AB, FL = "batterie_retour_batterie_pct", "batterie_retour_reseau_pct", "batterie_absorption_v", "batterie_floating_v"
b, T, F = lot(["normal"] * 3, [(c, RB, 60, 85) for c in C3])                              # 1 reglage, 3 convertisseurs
assert b["resultat"] == "fait" and all(f.ecrits == [(0x2140, 60)] for f in F) and [x["conv"] for x in T] == C3
b, T, F = lot(["normal"] * 2, [(c, r, v, a) for c in C3[:2] for r, v, a in ((FL, 57.6, 57), (AB, 57.6, 57), (RR, 85, 40), (RB, 95, 85))])
assert b["resultat"] == "fait" and all([a for a, _ in f.ecrits] == [0x2122, 0x2123, 0x2140, 0x213F] for f in F), [f.ecrits for f in F]   # ordre coherent trouve seul
b, T, F = lot(["normal", "refus", "normal"], [(c, RB, 60, 85) for c in C3])               # echec au 2e : arret, le 3e n'est pas touche
assert b["resultat"] == "partiel" and b["faits"] == 1 and not F[2].ecrits and F[0].R[0x2140] == 60 and [x["resultat"] for x in T] == ["fait", "refuse"]
for modes, it in ((["normal", "muet"], [(c, RB, 60, 85) for c in C3[:2]]), (["normal"] * 2, [(C3[0], RB, 60, 85), (C3[1], RB, 60, 80)]),
                  (["normal"] * 2, [(C3[0], RB, 60, 85), (C3[1], RB, 40, 85)]), (["normal"] * 2, [(C3[0], RB, 60, 85), (C3[1], "batterie_type", 2, 3)]),
                  (["normal"], [(C3[0], RB, 60, 85), ("MPP9", RB, 60, 85)]), (["normal"], [(C3[0], RB, 60, 85)] * 2), (["normal"], [])):
    b, T, F = lot(modes, it)
    assert b["resultat"] == "refuse" and not any(f.ecrits for f in F) and not T, it         # un seul defaut : rien n'est ecrit
tout = [("priorite_sortie", 1, 2), ("priorite_charge", 2, 3), ("charge_max_reseau_a", 20, 2), ("charge_max_totale_a", 80, 100), ("batterie_retour_reseau_v", 50.5, 52),
        ("batterie_retour_batterie_v", 54, 56), ("batterie_coupure_v", 47, 48), (AB, 57.6, 57), (FL, 56.5, 57), ("batterie_coupure_pct", 10, 5), (RR, 30, 40), (RB, 60, 85)]
b, T, F = lot(["normal"] * 3, [(c,) + x for c in C3 for x in tout])                       # lot maximum : 12 reglages x 3
assert b["resultat"] == "fait" and b["faits"] == 36 and len(T) == 36
print("ESSAI ECRITURE FELICITY OK")
