#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OPTI-MIST SOLUTIONS - Lecture des REGLAGES des convertisseurs (etape 1, decision S.S. du 28/12/2026)
reglages_dec v1.3 du 30/12/2026 (v1.3 : FELICITY 2156 et 2159 renommes retour sur le reseau et retour sur la batterie en V, memes noms que
les MPP : « back to charge » et « back to discharge » designent ces deux seuils (S, a confirmer a l'ecran, menus 12 et 13) ; v1.2, demande S.S. 29/12 00h09 : FELICITY IVEM, registres 2110-215F en lecture seule ; carte publique
github.com/daoudeddy/fsolar_esphome (IVEM6048-II), coherente avec les registres releves le 22/12 sur OPTI-108, 111 et 112 (M) mais pas
encore comparee a l'ecran : chaque valeur est « a_verifier » ; v1.1 : egalisation QBEQI ; SRNE HYP du banc compare a l'ecran, M 20h34 : E001 = charge totale
/10 A, E204 et E20F n'ont pas d'equivalent dans son menu, donc « a_verifier » ; 20 reglages MPP confirmes a l'ecran du banc, M 20h11 ; v1.0) : DECODAGE seulement, aucun acces au materiel dans ce fichier.

Entree : les reponses brutes deja lues en LECTURE SEULE par mpp_collect (memoire des convertisseurs) :
  - MPP / Voltronic (PI30) : QPIRI, QFLAG, QMCHGCR, QMUCHGCR (questions, jamais de commande de reglage)
  - SRNE (Modbus, fonction 03) : blocs 0xE000-0xE03F (batterie) et 0xE200-0xE21F (onduleur)
Sortie : dict {cle: valeur lisible} + liste des champs non reconnus (gardes bruts, rien n'est perdu).

Sources des cartes (S = supposé tant que le banc ne l'a pas confirmé contre l'écran) :
  - PI30 : protocole Voltronic « Infini Solar / Axpert » (QPIRI 25 champs, QFLAG lettres E/D) - S
  - SRNE : « Energy storage inverter MODBUS protocol » V1.7 / V1.92 / V1.96 (E004 type batterie, E005-E00E tensions
    en base 12 V a multiplier par E003/12, E204 priorite de sortie 0 solaire / 1 reseau / 2 SBU, E205 courant de
    charge reseau /10 A, E20F priorite de charge 0 PV / 1 reseau / 2 hybride / 3 PV seul) - S
  Chaque valeur decodee porte sa source (registre ou champ) pour etre verifiee a l'ecran au banc.
"""

PI30_QPIRI = [  # (cle, unite, liste de libelles si code)
    ("reseau_tension_nominale_v", "V", None),
    ("reseau_courant_nominal_a", "A", None),
    ("sortie_tension_nominale_v", "V", None),
    ("sortie_frequence_nominale_hz", "Hz", None),
    ("sortie_courant_nominal_a", "A", None),
    ("sortie_apparente_nominale_va", "VA", None),
    ("sortie_active_nominale_w", "W", None),
    ("batterie_tension_nominale_v", "V", None),
    ("batterie_retour_reseau_v", "V", None),          # « re-charge voltage » : retour sur reseau en SBU
    ("batterie_coupure_v", "V", None),                # « under voltage » : coupure batterie
    ("batterie_absorption_v", "V", None),             # « bulk / CV »
    ("batterie_floating_v", "V", None),
    ("batterie_type", "", ["AGM", "Plomb ouvert", "Personnalise", "Pylontech", "Lithium (autre)", "Lithium (autre)"]),
    ("charge_max_reseau_a", "A", None),
    ("charge_max_totale_a", "A", None),
    ("entree_ac_plage", "", ["Appareils (90-280 V)", "Onduleur UPS (170-280 V)"]),
    ("priorite_sortie", "", ["Reseau d'abord", "Solaire d'abord", "SBU (solaire, batterie, reseau)"]),
    ("priorite_charge", "", ["Reseau d'abord", "Solaire d'abord", "Solaire et reseau", "Solaire seul"]),
    ("parallele_max", "", None),
    ("type_machine", "", None),
    ("topologie", "", None),
    ("mode_sortie", "", ["Seul", "Parallele", "Phase 1", "Phase 2", "Phase 3"]),
    ("batterie_retour_batterie_v", "V", None),        # « re-discharge voltage »
    ("pv_condition_ok", "", None),
    ("pv_equilibre_puissance", "", None),
]

PI30_QFLAG = {"a": "buzzer", "b": "bypass_surcharge", "j": "economie_energie", "k": "retour_ecran_accueil",
              "u": "redemarrage_apres_surcharge", "v": "redemarrage_apres_surchauffe", "x": "retroeclairage",
              "y": "alarme_coupure_source", "z": "enregistrement_defauts"}

SRNE_TYPES = ["Personnalise", "Plomb ouvert", "Plomb scelle", "Gel", "Lithium", "Lithium", "Lithium", "Lithium",
              "Lithium", "Lithium", "Lithium", "Lithium", "Lithium", "Lithium", "Lithium"]
SRNE_E = {  # registre: (cle, echelle, unite, libelles, base_12v)
    0xE001: ("charge_max_totale_a", 10, "A", None, False),
    0xE002: ("batterie_capacite_ah", 1, "Ah", None, False),
    0xE003: ("systeme_tension_v", 1, "V", None, False),
    0xE004: ("batterie_type", 1, "", SRNE_TYPES, False),
    0xE005: ("batterie_surtension_v", 10, "V", None, True),
    0xE006: ("batterie_limite_charge_v", 10, "V", None, True),
    0xE007: ("batterie_egalisation_v", 10, "V", None, True),
    0xE008: ("batterie_absorption_v", 10, "V", None, True),
    0xE009: ("batterie_floating_v", 10, "V", None, True),
    0xE00A: ("batterie_retour_absorption_v", 10, "V", None, True),
    0xE00B: ("batterie_retour_decharge_v", 10, "V", None, True),
    0xE00C: ("batterie_alerte_basse_v", 10, "V", None, True),
    0xE00D: ("batterie_coupure_v", 10, "V", None, True),
    0xE00E: ("batterie_limite_decharge_v", 10, "V", None, True),
    0xE204: ("priorite_sortie", 1, "", ["Solaire d'abord", "Reseau d'abord", "SBU (solaire, batterie, reseau)"], False),
    0xE205: ("charge_max_reseau_a", 10, "A", None, False),
    0xE20D: ("redemarrage_apres_surcharge", 1, "", ["Non", "Oui"], False),
    0xE20E: ("redemarrage_apres_surchauffe", 1, "", ["Non", "Oui"], False),
    0xE20F: ("priorite_charge", 1, "", ["Solaire d'abord", "Reseau d'abord", "Hybride (solaire prioritaire)", "Solaire seul"], False),
}


def _num(x):
    try:
        f = float(x)
    except ValueError:
        return x
    return int(f) if f == int(f) and "." not in x else f


def decoder_mpp(brut):
    """brut = {"QPIRI": "(230.0 21.7 ...", "QFLAG": "(EabjDkuvxyz", ...} -> dict."""
    out, inconnus = {}, []
    q = (brut.get("QPIRI") or "").lstrip("(").split()
    for i, x in enumerate(q):
        if i >= len(PI30_QPIRI):
            inconnus.append("QPIRI[%d]=%s" % (i, x))
            continue
        cle, unite, lib = PI30_QPIRI[i]
        v = _num(x)
        if lib is not None and isinstance(v, int):
            out[cle] = {"valeur": v, "texte": lib[v] if 0 <= v < len(lib) else "code %d" % v, "source": "QPIRI[%d]" % i}
        else:
            out[cle] = {"valeur": v, "unite": unite, "source": "QPIRI[%d]" % i}
    f = (brut.get("QFLAG") or "").lstrip("(")
    actif = None
    for c in f:
        if c in "ED":
            actif = c == "E"
        elif actif is not None and c in PI30_QFLAG:
            out[PI30_QFLAG[c]] = {"valeur": actif, "texte": "Oui" if actif else "Non", "source": "QFLAG"}
        elif actif is not None:
            inconnus.append("QFLAG:%s%s" % ("E" if actif else "D", c))
    for q2, cle in (("QMCHGCR", "choix_charge_max_totale_a"), ("QMUCHGCR", "choix_charge_max_reseau_a")):
        if brut.get(q2):
            out[cle] = {"valeur": [_num(x) for x in brut[q2].lstrip("(").split()], "unite": "A", "source": q2}
    e = (brut.get("QBEQI") or "").lstrip("(").split()      # v1.1 : egalisation (programmes 33 a 37)
    if len(e) >= 8:
        out["egalisation_active"] = {"valeur": e[0] == "1", "texte": "Oui" if e[0] == "1" else "Non", "source": "QBEQI[0]"}
        for i, cle, u in ((1, "egalisation_duree_min", "min"), (2, "egalisation_intervalle_j", "jours"),
                          (5, "egalisation_tension_v", "V"), (7, "egalisation_delai_max_min", "min")):
            out[cle] = {"valeur": _num(e[i]), "unite": u, "source": "QBEQI[%d]" % i}
    return out, inconnus


def decoder_srne(brut):
    """brut = {"E000": [32 registres], "E020": [...], "E200": [...]} -> dict."""
    regs = {}
    for k, v in brut.items():
        if not k.startswith("E") or not isinstance(v, list):
            continue
        base = int(k, 16)
        for i, x in enumerate(v):
            regs[base + i] = x
    out, inconnus = {}, []
    sysv = regs.get(0xE003) or 0
    facteur = sysv / 12.0 if sysv in (12, 24, 36, 48) else None
    for a, (cle, ech, unite, lib, base12) in SRNE_E.items():
        if a not in regs or regs[a] is None:
            continue
        r = regs[a]
        if lib is not None:
            out[cle] = {"valeur": r, "texte": lib[r] if 0 <= r < len(lib) else "code %d" % r, "source": "%04X" % a}
            if a in (0xE204, 0xE20F):                 # v1.1 : sens variable selon la serie (menu HYP different)
                out[cle]["a_verifier"] = "sens non confirme a l'ecran pour cette serie"
            continue
        v = r / ech
        d = {"valeur": round(v, 2), "unite": unite, "source": "%04X" % a}
        if base12:
            d["base_12v"] = round(v, 2)
            if facteur:
                d["valeur"] = round(v * facteur, 2)
            else:
                d["a_verifier"] = "tension systeme E003 inconnue"
        out[cle] = d
    for a in sorted(regs):
        if a not in SRNE_E and regs[a] not in (None, 0):
            inconnus.append("%04X=%s" % (a, regs[a]))
    return out, inconnus[:80]


_ON = ["Non", "Oui"]
FELICITY_R = {   # registre: (cle, diviseur, unite, {code: libelle} ou None)
    0x211F: ("batterie_coupure_v", 10.0, "V", None), 0x2122: ("batterie_absorption_v", 10.0, "V", None),
    0x2123: ("batterie_floating_v", 10.0, "V", None), 0x2156: ("batterie_retour_reseau_v", 10.0, "V", None),
    0x2159: ("batterie_retour_batterie_v", 10.0, "V", None), 0x2138: ("batterie_coupure_pct", 1, "%", None),
    0x213F: ("batterie_retour_reseau_pct", 1, "%", None), 0x2140: ("batterie_retour_batterie_pct", 1, "%", None),
    0x212E: ("charge_max_totale_a", 1, "A", None), 0x2130: ("charge_max_reseau_a", 1, "A", None),
    0x2129: ("sortie_frequence_nominale_hz", 1, "", {0: "50 Hz", 1: "60 Hz"}),
    0x212A: ("priorite_sortie", 1, "", {0: "Reseau d'abord", 1: "Solaire d'abord", 2: "SBU (batterie avant reseau)"}),
    0x212B: ("entree_ac_plage", 1, "", {0: "Appareils (APL)", 1: "Onduleur (UPS)"}),
    0x212C: ("priorite_charge", 1, "", {1: "Solaire d'abord", 2: "Solaire et reseau", 3: "Solaire seul"}),
    0x212D: ("batterie_type", 1, "", {0: "AGM", 1: "Plomb ouvert", 2: "Personnalise", 3: "LiFePO4"}),
    0x2131: ("buzzer", 1, "", _ON), 0x2133: ("redemarrage_apres_surcharge", 1, "", _ON),
    0x2134: ("redemarrage_apres_surchauffe", 1, "", _ON), 0x2135: ("retroeclairage", 1, "", _ON),
    0x2137: ("bypass_surcharge", 1, "", _ON),
}
FELICITY_BLOCS = (0x2110, 0x2120, 0x2130, 0x2140, 0x2150)   # 16 registres chacun, meme lecture que la sonde du 22/12


def decoder_felicity(brut):
    """brut = {"2110": [16 registres], ...} -> dict. Decodage seul ; ecriture : reglage_ecrire 1.8."""
    regs, out, inconnus = {}, {}, []
    for k, v in brut.items():
        if isinstance(v, (list, tuple)):
            for i, x in enumerate(v):
                regs[int(k, 16) + i] = x
    for a, (cle, div, unite, lib) in FELICITY_R.items():
        x = regs.get(a)
        if x is None:
            continue
        d = {"valeur": round(x / div, 2) if div != 1 else x, "source": "%04X" % a, "a_verifier": "a comparer a l'ecran"}
        if lib is None:
            d["unite"] = unite
        else:
            d["texte"] = (lib.get(x) if isinstance(lib, dict) else lib[x] if x < len(lib) else None) or "code %d" % x
        out[cle] = d
    for a in sorted(regs):
        if a not in FELICITY_R and regs[a] not in (None, 0):
            inconnus.append("%04X=%s" % (a, regs[a]))
    return out, inconnus[:80]


def decoder(marque, brut):
    if marque == "FELICITY":
        return decoder_felicity(brut)
    if marque == "MPP":
        return decoder_mpp(brut)
    if marque == "SRNE":
        return decoder_srne(brut)
    return {}, ["marque %s : carte des reglages a etablir au banc" % marque]


if __name__ == "__main__":   # essai sans materiel
    import json
    ex = {"QPIRI": "(230.0 21.7 230.0 50.0 21.7 5000 5000 48.0 46.0 42.0 56.4 54.0 2 30 60 0 2 2 9 01 0 0 52.0 0 1",
          "QFLAG": "(EkxyzDabjuv", "QMCHGCR": "(010 020 030 040 050 060", "QMUCHGCR": "(002 010 020 030"}
    print(json.dumps(decoder_mpp(ex), ensure_ascii=False, indent=1))
    f = {"%04X" % b: [0] * 16 for b in FELICITY_BLOCS}      # OPTI-108, registres du 22/12 (M)
    f["2110"][15] = 480
    f["2120"][10], f["2120"][12], f["2120"][13], f["2120"][14] = 2, 3, 3, 80
    f["2130"][0], f["2130"][15], f["2140"][0] = 10, 30, 60
    d, _ = decoder_felicity(f)
    assert (d["batterie_coupure_v"]["valeur"], d["priorite_charge"]["texte"], d["batterie_type"]["texte"], d["charge_max_totale_a"]["valeur"],
            d["charge_max_reseau_a"]["valeur"], d["batterie_retour_reseau_pct"]["valeur"], d["batterie_retour_batterie_pct"]["valeur"]) == (
            48.0, "Solaire seul", "LiFePO4", 80, 10, 30, 60), d
    s = {"E000": [0, 0, 200, 48, 6] + [0] * 27}
    s["E000"][5:15] = [150, 144, 146, 144, 138, 132, 126, 120, 108, 108]
    s["E200"] = [0] * 32
    s["E200"][4], s["E200"][5], s["E200"][15] = 2, 300, 2
    print(json.dumps(decoder_srne(s), ensure_ascii=False, indent=1))
