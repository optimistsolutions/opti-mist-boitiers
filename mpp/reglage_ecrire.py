#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OPTI-MIST SOLUTIONS - MODIFIER UN REGLAGE d'un convertisseur (etape 2, decision S.S. du 28/12/2026)
reglage_ecrire v1.4 du 28/12/2026 (v1.4 : banc SRNE, M 21h14 : commande ignoree car envoyee aussitot apres la lecture de controle ;
0,5 s de silence avant d'ecrire, et une seule repetition si la relecture montre l'ancienne valeur ; v1.3 : liaison sure de mpp_probe v1.3 ; la liaison est verifiee par une lecture JUSTE AVANT
l'ecriture, sur la meme connexion ; seule la relecture decide de « fait » ; v1.2 : banc SRNE, M 20h42 : ecriture acceptee mais relecture muette juste apres ;
relecture repetee pendant 30 s au plus, et --retour possible aussi apres un resultat « non_verifie » ; v1.1 : SRNE lu par blocs de 16 ; MPP : un courant de charge hors de la liste donnee par
le convertisseur est refuse ; v1.0 : ecriture et retour prouves au banc sur MPP 5 kVA, M 20h18-20h21). BANC D'ABORD : aucun site client avant validation au banc.

Ce programme n'est JAMAIS lance tout seul (aucun minuteur, aucune commande a distance automatique). Il est lance a la
main, en root, par un administrateur (S.S. ou Raphaele) connecte au boitier en SSH par sa cle.

Garde-fous (tous obligatoires, dans cet ordre) :
  1. ordre ecrit : --ordre "MODIFIER MAINTENANT" (verrou du registre des changements) ;
  2. confirmation tapee : le code du site (ex. OPTI-098) doit etre retape a l'invite ;
  3. liste fermee : seuls les reglages de REGLAGES ci-dessous existent, chacun avec ses bornes ; tout le reste est refuse ;
  4. bornes adaptees a la tension du systeme lue sur le convertisseur (24 V ou 48 V), jamais devinee ;
  5. le matin seulement (06h-13h), sauf --urgence (note obligatoire) ;
  6. lecture AVANT, ecriture, puis RELECTURE : le reglage n'est declare fait que si la relecture donne la valeur demandee ;
  7. journal DATA/reglages_journal.jsonl (avant, demande, apres, qui, pourquoi) ; --retour remet la valeur d'avant ;
  8. le releve en cours est attendu (meme verrou que mpp_collect) : jamais deux acces en meme temps sur un cable.
Un reglage refuse par le convertisseur (NAK PI30, exception Modbus) est note et rien n'est reessaye.

Commandes :
  reglage_ecrire.py --lister                      reglages autorises et valeurs actuelles de chaque convertisseur
  reglage_ecrire.py --conv MPP1 --reglage priorite_sortie --valeur 2 --ordre "MODIFIER MAINTENANT" --qui SS --pourquoi "..."
  reglage_ecrire.py --conv MPP1 --reglage priorite_sortie --retour --ordre "MODIFIER MAINTENANT" --qui SS --pourquoi "..."
  reglage_ecrire.py --essai                       controle sans materiel (trames et bornes)
"""
import datetime as dt, fcntl, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import felicity_collect as fc      # liaison Modbus 9600, CRC, dossiers
import mpp_probe as mp             # trame PI30, liaison 2400
import reglages_dec as rd          # decodage (lecture avant / apres)

VERSION = "reglage_ecrire 1.4"
mp.securiser(fc)
ORDRE = "MODIFIER MAINTENANT"
JOURNAL = os.path.join(fc.DATA, "reglages_journal.jsonl")

# Bornes donnees pour un systeme 48 V ; divisees par 2 pour 24 V. (cle, commande, format, min, max, pas, libelles)
REGLAGES = {
    "MPP": {
        "priorite_sortie": ("POP", "%02d", 0, 2, 1, "0 reseau d'abord, 1 solaire d'abord, 2 SBU"),
        "priorite_charge": ("PCP", "%02d", 0, 3, 1, "0 reseau d'abord, 1 solaire d'abord, 2 solaire et reseau, 3 solaire seul"),
        "batterie_retour_reseau_v": ("PBCV", "%04.1f", 44.0, 51.0, 0.1, "V : retour sur reseau en SBU"),
        "batterie_retour_batterie_v": ("PBDV", "%04.1f", 48.0, 58.0, 0.1, "V : retour sur batterie (0 = batterie pleine non permis ici)"),
        "batterie_coupure_v": ("PSDV", "%04.1f", 40.0, 48.0, 0.1, "V : coupure batterie"),
        "batterie_absorption_v": ("PCVV", "%04.1f", 48.0, 58.4, 0.1, "V : absorption"),
        "batterie_floating_v": ("PBFT", "%04.1f", 48.0, 58.4, 0.1, "V : floating"),
        "charge_max_reseau_a": ("MUCHGC", "%03d", 2, 120, 1, "A : courant de charge reseau (valeur proposee par QMUCHGCR)"),
        "charge_max_totale_a": ("MNCHGC", "%03d", 10, 120, 1, "A : courant de charge total (valeur proposee par QMCHGCR)"),
    },
    "SRNE": {   # (registre, echelle, min, max, pas, base_12v, libelle) ; ecriture fonction 06, un registre a la fois
        # v1.1 : priorites (E204, E20F) retirees : leur sens n'est pas confirme a l'ecran du SRNE HYP du banc (M 28/12)
        "charge_max_reseau_a": (0xE205, 10, 0, 100, 1, False, "A : courant de charge reseau"),
        "batterie_coupure_v": (0xE00D, 10, 40.0, 48.0, 0.1, True, "V : coupure batterie (decharge)"),
        "batterie_retour_decharge_v": (0xE00B, 10, 44.0, 54.0, 0.1, True, "V : retour apres coupure"),
        "batterie_absorption_v": (0xE008, 10, 48.0, 58.4, 0.1, True, "V : absorption"),
        "batterie_floating_v": (0xE009, 10, 48.0, 58.4, 0.1, True, "V : floating"),
    },
}
SRNE_BLOCS = ((0xE000, 16), (0xE200, 16))        # 16 au plus : 32 refuse par le SRNE du banc (M 28/12)


def sortir(msg, code=1):
    print(msg)
    sys.exit(code)


def verrou():
    f = open("/run/opti-mpp.lock", "w")
    fin = time.time() + 90
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except OSError:
            if time.time() > fin:
                sortir("releve en cours depuis plus de 90 s : abandon, rien n'a ete ecrit")
            time.sleep(1)


def convertisseurs():
    d = fc.lire_json(os.path.join(fc.DATA, "detection.json"), {}) or {}
    return [tuple(c) for c in d.get("convertisseurs") or []], d.get("unites") or {}


def code_site():
    try:
        fc.regler()
    except Exception:
        pass
    return fc.CODE


def lire_mpp(port):
    fd = mp.ouvrir(port)
    time.sleep(0.3)
    brut = {}
    try:
        for q in ("QPIRI", "QFLAG", "QMCHGCR", "QMUCHGCR"):
            r, ok = mp.demander(fd, port, q)
            if r is not None and ok:
                brut[q] = r
            time.sleep(0.15)
    finally:
        os.close(fd)
    return brut


def lire_srne(port, adr):
    fc.PORT = port
    fd = fc.ouvrir()
    time.sleep(0.3)
    brut = {}
    try:
        for a, n in SRNE_BLOCS:
            r = fc.lire(fd, a, n, essais=3, esclave=adr)
            if r is not None:
                brut["%04X" % a] = r
            time.sleep(0.1)
    finally:
        os.close(fd)
    return brut


def ecrire_srne(port, adr, reg, val):
    """Fonction 06 (un registre). Renvoie (ok, texte). v1.4 : 2 envois au plus, le 2e seulement si la valeur n'a pas change."""
    import select, termios
    fc.PORT = port
    fd = fc.ouvrir()
    time.sleep(0.3)
    try:
        req = bytes([adr, 6, reg >> 8, reg & 0xFF, (val >> 8) & 0xFF, val & 0xFF])
        req += fc.crc16(req)
        for envoi in (1, 2):
            r = fc.lire(fd, reg, 1, essais=3, esclave=adr)           # v1.3 : liaison prouvee avant d'ecrire
            if r is None:
                return False, "liaison non sure : rien n'a ete ecrit" if envoi == 1 else "aucune reponse"
            if r[0] == val:
                return True, "relu sur la meme connexion (envoi %d)" % (envoi - 1)
            time.sleep(0.5)                                          # v1.4 : silence entre deux trames
            termios.tcflush(fd, termios.TCIOFLUSH)
            os.write(fd, req)
            buf, fin = b"", time.time() + 2.0
            while time.time() < fin:
                if select.select([fd], [], [], 0.05)[0]:
                    try:
                        buf += os.read(fd, 256)
                    except BlockingIOError:
                        pass
                i = buf.find(bytes([adr, 0x86]))
                if i >= 0 and len(buf) >= i + 5:
                    return False, "exception Modbus %02X (reglage refuse par le convertisseur)" % buf[i + 2]
                i = buf.find(req[:6])
                if i >= 0 and len(buf) >= i + 8 and fc.crc16(buf[i:i + 6]) == buf[i + 6:i + 8]:
                    return True, "echo fonction 06" + (" (envoi 2)" if envoi == 2 else "")
            time.sleep(1)
        r = fc.lire(fd, reg, 1, essais=3, esclave=adr)
        return (True, "relu sur la meme connexion (envoi 2)") if r and r[0] == val else (False, "aucune reponse a 2 envois")
    finally:
        os.close(fd)


def systeme_v(marque, dec):
    k = "batterie_tension_nominale_v" if marque == "MPP" else "systeme_tension_v"
    v = (dec.get(k) or {}).get("valeur")
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if v in (24.0, 48.0) else None


def bornes(marque, cle, sysv):
    r = REGLAGES[marque][cle]
    lo, hi, pas = (r[2], r[3], r[4]) if marque == "MPP" else (r[2], r[3], r[4])
    volt = cle.endswith("_v")
    if volt:
        if sysv is None:
            return None
        f = sysv / 48.0
        lo, hi = round(lo * f, 1), round(hi * f, 1)
    return lo, hi, pas


def valeur_actuelle(dec, cle):
    return (dec.get(cle) or {}).get("valeur")


def preparer(marque, cle, valeur, sysv):
    """Controle bornes et construit la commande (MPP) ou (registre, mot) (SRNE). Renvoie (cmd, valeur_normalisee)."""
    if cle not in REGLAGES[marque]:
        sortir("reglage %s non autorise pour %s. Autorises : %s" % (cle, marque, ", ".join(REGLAGES[marque])))
    b = bornes(marque, cle, sysv)
    if b is None:
        sortir("tension du systeme non lue (24 ou 48 V attendue) : aucune ecriture de tension")
    lo, hi, pas = b
    try:
        v = float(valeur)
    except ValueError:
        sortir("valeur non numerique : %s" % valeur)
    if not (lo <= v <= hi):
        sortir("valeur %s hors bornes [%s ; %s] : refusee" % (valeur, lo, hi))
    if pas == 1:
        if v != int(v):
            sortir("valeur entiere attendue")
        v = int(v)
    else:
        v = round(v, 1)
    if marque == "MPP":
        cmd, fmt = REGLAGES["MPP"][cle][0], REGLAGES["MPP"][cle][1]
        return cmd + (fmt % v), v
    reg, ech, _, _, _, base12, _ = REGLAGES["SRNE"][cle]
    brut = v / (sysv / 12.0) if base12 else v
    return (reg, int(round(brut * ech))), v


def journal(ligne):
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, "a") as f:
        f.write(json.dumps(ligne, ensure_ascii=True) + "\n")


def derniere_valeur_avant(conv, cle):
    try:
        lignes = [json.loads(x) for x in open(JOURNAL) if x.strip()]
    except OSError:
        return None
    for x in reversed(lignes):
        if x.get("conv") == conv and x.get("reglage") == cle and x.get("resultat") in ("fait", "non_verifie"):
            return x.get("avant")
    return None


def arg(nom, defaut=None):
    if nom in sys.argv:
        i = sys.argv.index(nom)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else defaut
    return defaut


def lire(marque, port, adr):
    brut = lire_mpp(port) if marque == "MPP" else lire_srne(port, adr)
    dec, _ = rd.decoder(marque, brut)
    return brut, dec


def lister():
    conv, unites = convertisseurs()
    g = verrou()
    for nom, port, marque in conv:
        print("== %s (%s, %s)" % (nom, marque, port))
        if marque not in REGLAGES:
            print("   aucun reglage modifiable (carte a etablir au banc)")
            continue
        _, dec = lire(marque, port, (unites.get(port) or [1])[0])
        sysv = systeme_v(marque, dec)
        for cle, r in REGLAGES[marque].items():
            b = bornes(marque, cle, sysv)
            print("   %-28s actuel=%-8s bornes=%-16s %s" % (cle, valeur_actuelle(dec, cle), b and "[%s ; %s]" % b[:2], r[-1]))
    g.close()


def modifier():
    if arg("--ordre") != ORDRE:
        sortir('ordre ecrit absent : --ordre "%s" obligatoire' % ORDRE)
    qui, pourquoi = arg("--qui"), arg("--pourquoi")
    if not qui or not pourquoi:
        sortir("--qui et --pourquoi obligatoires (journal)")
    h = dt.datetime.now().hour
    urgence = arg("--urgence")
    if not (6 <= h < 13) and not urgence:
        sortir("modification le matin seulement (06h-13h) ; sinon --urgence \"raison\"")
    nom, cle = arg("--conv"), arg("--reglage")
    conv, unites = convertisseurs()
    trouve = [c for c in conv if c[0] == nom]
    if not trouve:
        sortir("convertisseur %s inconnu. Detectes : %s" % (nom, ", ".join(c[0] for c in conv)))
    _, port, marque = trouve[0]
    if marque not in REGLAGES:
        sortir("%s : aucun reglage modifiable pour %s (carte a etablir au banc)" % (nom, marque))
    adr = (unites.get(port) or [1])[0]
    site = code_site()
    g = verrou()
    try:
        _, avant = lire(marque, port, adr)
        if not avant:
            sortir("lecture des reglages impossible : rien n'est ecrit")
        sysv = systeme_v(marque, avant)
        v_avant = valeur_actuelle(avant, cle)
        if "--retour" in sys.argv:
            valeur = derniere_valeur_avant(nom, cle)
            if valeur is None:
                sortir("aucune modification precedente de %s sur %s dans le journal" % (cle, nom))
        else:
            valeur = arg("--valeur")
            if valeur is None:
                sortir("--valeur obligatoire (ou --retour)")
        cmd, v = preparer(marque, cle, valeur, sysv)
        choix = valeur_actuelle(avant, "choix_" + cle)           # v1.1
        if choix and v not in choix:
            sortir("valeur %s non proposee par le convertisseur. Choix : %s" % (v, ", ".join(str(x) for x in choix)))
        if v_avant is not None and abs(float(v_avant) - float(v)) < 0.001:
            sortir("%s vaut deja %s : rien a faire" % (cle, v), 0)
        print("Site %s, %s (%s) : %s  %s -> %s   commande %s" % (site, nom, marque, cle, v_avant, v, cmd))
        if input("Retapez le code du site pour confirmer : ").strip().upper() != str(site).upper():
            sortir("confirmation differente : rien n'est ecrit")
        if marque == "MPP":
            fd = mp.ouvrir(port)
            time.sleep(0.3)
            try:
                if not (mp.demander(fd, port, "QMOD")[0] or "").startswith("("):   # v1.3
                    sortir("liaison non sure : rien n'a ete ecrit")
                time.sleep(0.5)                                  # v1.4
                rep, ok = mp.demander(fd, port, cmd)
            finally:
                os.close(fd)
            ok_ecr, texte = (bool(ok) and (rep or "").startswith("(ACK")), "reponse %s" % rep
        else:
            ok_ecr, texte = ecrire_srne(port, adr, cmd[0], cmd[1])
        time.sleep(1.5)
        fin, v_apres = time.time() + 30, None
        while True:                                             # v1.2 : le SRNE peut rester muet apres une ecriture
            _, apres = lire(marque, port, adr)
            v_apres = valeur_actuelle(apres, cle)
            if (v_apres is not None and abs(float(v_apres) - float(v)) < 0.051) or "non sure" in texte or time.time() > fin:
                break
            time.sleep(3)
        verifie = v_apres is not None and abs(float(v_apres) - float(v)) < 0.051
        resultat = "fait" if verifie else ("refuse" if (not ok_ecr and v_apres is not None) or "non sure" in texte else "non_verifie")
        journal({"horodatage": dt.datetime.now().isoformat(timespec="seconds"), "site": site, "conv": nom,
                 "marque": marque, "reglage": cle, "avant": v_avant, "demande": v, "apres": v_apres,
                 "commande": cmd if marque == "MPP" else ["%04X" % cmd[0], cmd[1]], "reponse": texte,
                 "resultat": resultat, "qui": qui, "pourquoi": pourquoi, "urgence": urgence,
                 "retour": "--retour" in sys.argv, "version": VERSION})
        print("%s : %s (relu %s, %s)" % (cle, resultat.upper(), v_apres, texte))
        if resultat == "non_verifie":
            print("ATTENTION : la commande a ete acceptee mais n'a pas pu etre relue. Verifier l'ecran, puis --lister ; --retour remet %s." % v_avant)
        sys.exit(0 if verifie else 2)
    finally:
        g.close()


def essai():
    """Sans materiel : trames et bornes."""
    assert preparer("MPP", "priorite_sortie", "2", 48.0) == ("POP02", 2)
    assert preparer("MPP", "batterie_coupure_v", "44", 48.0) == ("PSDV44.0", 44.0)
    assert preparer("MPP", "batterie_coupure_v", "22", 24.0) == ("PSDV22.0", 22.0)
    assert preparer("SRNE", "batterie_coupure_v", "44", 48.0) == ((0xE00D, 110), 44.0)
    assert preparer("SRNE", "charge_max_reseau_a", "30", 48.0) == ((0xE205, 300), 30)
    for mauvais in (("MPP", "priorite_sortie", "5", 48.0), ("MPP", "batterie_coupure_v", "39", 48.0),
                    ("MPP", "inexistant", "1", 48.0), ("MPP", "batterie_coupure_v", "44", None), ("SRNE", "priorite_charge", "3", 48.0)):
        try:
            preparer(*mauvais)
        except SystemExit:
            continue
        raise AssertionError("aurait du etre refuse : %s" % (mauvais,))
    req = bytes([1, 6, 0xE2, 0x0F, 0, 3])
    assert len(req + fc.crc16(req)) == 8
    print("essai %s OK" % VERSION)


if __name__ == "__main__":
    if "--essai" in sys.argv:
        essai()
    elif "--lister" in sys.argv:
        lister()
    elif "--conv" in sys.argv:
        modifier()
    else:
        print(__doc__)
