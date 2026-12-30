#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OPTI-MIST SOLUTIONS - MODIFIER UN REGLAGE d'un convertisseur (etape 2, decision S.S. du 28/12/2026)
reglage_ecrire v1.9 du 30/12/2026 (v1.9, GO S.S. 30/12 20h33 : ORDRE GROUPE, plusieurs reglages et / ou plusieurs convertisseurs en un seul
ordre ; tout le lot est controle avant la 1re ecriture, une incoherence = rien n'est ecrit ; ensuite un registre a la fois, relu ; arret au
premier echec, choix « A » de S.S. ; v1.8, S.S. 30/12 18h42 « pourquoi pas tous les reglages valides, comme sur les autres » : les reglages
classiques de la decision du 30/12 10h00 sont ouverts sur FELICITY, memes noms et memes tensions que les MPP, plus les seuils en % ; type de
batterie toujours en lecture, choix « A » ; v1.7, ordre S.S. 30/12 18h25 « on le fait a distance justement pour tester » : 1er reglage FELICITY IVEM,
un seul registre, 2140 = retour sur la batterie en %, 10-100 par pas de 5 ; sens confirme par le comportement d'OPTI-031, retour a 85 % les
23-30/12 (M) ; fonction 06, carte publique fsolar_esphome ; les 15 autres registres du bloc sont compares avant et apres ; v1.6 : connexions SSH enfin tracees — journalctl 257 du boitier refuse --since avec --cursor-file, et
l'erreur passait inapercue (M OPTI-012 29/12, aucune ligne recue) ; relecture des Felicity a la demande ; v1.5, demande S.S. 21h43 : ordre donne depuis le tableau de bord par un administrateur identifie,
venu chercher par le boitier (aucune connexion entrante), memes garde-fous ; un ordre n'est execute qu'une fois et expire ; refus si la
valeur a change depuis l'affichage ou si l'ensemble des tensions devient incoherent ; trace de chaque modification et de chaque
connexion SSH gardee puis envoyee hors du boitier ; v1.4 : banc SRNE, M 21h14 : commande ignoree car envoyee aussitot apres la lecture de controle ;
0,5 s de silence avant d'ecrire, et une seule repetition si la relecture montre l'ancienne valeur ; v1.3 : liaison sure de mpp_probe v1.3 ; la liaison est verifiee par une lecture JUSTE AVANT
l'ecriture, sur la meme connexion ; seule la relecture decide de « fait » ; v1.2 : banc SRNE, M 20h42 : ecriture acceptee mais relecture muette juste apres ;
relecture repetee pendant 30 s au plus, et --retour possible aussi apres un resultat « non_verifie » ; v1.1 : SRNE lu par blocs de 16 ; MPP : un courant de charge hors de la liste donnee par
le convertisseur est refuse ; v1.0 : ecriture et retour prouves au banc sur MPP 5 kVA, M 20h18-20h21). BANC D'ABORD : aucun site client avant validation au banc.

Ce programme ne DECIDE jamais seul : il execute l'ordre d'un administrateur (S.S. ou Raphaele), donne soit a la main en SSH, soit
dans le tableau de bord (v1.5 : --distant, lance par mpp_collect quand un ordre nominatif et non expire attend pour ce site).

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
import datetime as dt, fcntl, json, os, re, subprocess, sys, time, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import felicity_collect as fc      # liaison Modbus 9600, CRC, dossiers
import mpp_probe as mp             # trame PI30, liaison 2400
import reglages_dec as rd          # decodage (lecture avant / apres)

VERSION = "reglage_ecrire 1.9"
LOT_MAX, LOT_DUREE_S = 36, 600                                # v1.9
mp.securiser(fc)
ORDRE = "MODIFIER MAINTENANT"
JOURNAL = os.path.join(fc.DATA, "reglages_journal.jsonl")
ORDRE_F = os.path.join(fc.DATA, "ordre_reglage.json")        # v1.5 : ordre recu du tableau de bord
FAITS_F = os.path.join(fc.DATA, "ordres_faits.json")         # v1.5 : ordres deja pris (jamais deux fois)
FILE_F = os.path.join(fc.DATA, "acces_a_envoyer.jsonl")      # v1.5 : traces pas encore recues par le tableau de bord
CURSEUR_F = os.path.join(fc.DATA, "acces_ssh.curseur")
FILE_MAX = 500
PARAMS = None                                                # v1.5 : ordre distant (remplace la ligne de commande)
DERNIER = ""                                                 # v1.5 : dernier motif d'arret
TRACE = {}                                                   # v1.5 : derniere ligne du journal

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
REGLAGES["FELICITY"] = {   # v1.7 : (registre, echelle, min, max, pas, base_12v, libelle) ; v1.8 : reglages classiques, un registre a la fois
    "priorite_sortie": (0x212A, 1, 0, 2, 1, False, "0 reseau d'abord, 1 solaire d'abord, 2 SBU"),
    "priorite_charge": (0x212C, 1, 1, 3, 1, False, "1 solaire d'abord, 2 solaire et reseau, 3 solaire seul"),
    "charge_max_reseau_a": (0x2130, 1, 2, 100, 1, False, "A : courant de charge reseau"),
    "charge_max_totale_a": (0x212E, 1, 10, 100, 1, False, "A : courant de charge total"),
    "batterie_retour_reseau_v": (0x2156, 10, 44.0, 54.0, 0.1, False, "V : retour sur reseau en SBU (batterie sans %)"),
    "batterie_retour_batterie_v": (0x2159, 10, 48.0, 58.0, 0.1, False, "V : retour sur batterie en SBU (batterie sans %)"),
    "batterie_coupure_v": (0x211F, 10, 42.0, 48.0, 0.1, False, "V : coupure batterie"),
    "batterie_absorption_v": (0x2122, 10, 48.0, 58.4, 0.1, False, "V : absorption"),
    "batterie_floating_v": (0x2123, 10, 48.0, 58.4, 0.1, False, "V : floating"),
    "batterie_coupure_pct": (0x2138, 1, 0, 90, 5, False, "% : coupure batterie"),
    "batterie_retour_reseau_pct": (0x213F, 1, 5, 95, 5, False, "% : retour sur le reseau en SBU"),
    "batterie_retour_batterie_pct": (0x2140, 1, 10, 100, 5, False, "% : retour sur la batterie en SBU"),
}
SRNE_BLOCS = ((0xE000, 16), (0xE200, 16))        # 16 au plus : 32 refuse par le SRNE du banc (M 28/12)


def sortir(msg, code=1):
    global DERNIER
    DERNIER = msg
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


def ecrire_felicity(port, adr, reg, val):
    """v1.7 : fonction 06, un registre. Le bloc de 16 est lu avant (liaison prouvee) et relu apres : la relecture seule decide.
    2 envois au plus, le 2e seulement si la valeur n'a pas change (cet appareil ecrit parfois sans accuser reception)."""
    import select, termios
    fc.PORT = port
    fd = fc.ouvrir()
    time.sleep(0.3)
    bloc, i = reg & 0xFFF0, reg & 0x0F
    try:
        base = fc.lire(fd, bloc, 16, 3, adr)
        if base is None:
            return False, "liaison non sure : rien n'a ete ecrit"
        req = bytes([adr, 6, reg >> 8, reg & 0xFF, (val >> 8) & 0xFF, val & 0xFF])
        req += fc.crc16(req)
        rep = "sans accuse"
        for envoi in (1, 2):
            time.sleep(0.5)
            termios.tcflush(fd, termios.TCIOFLUSH)
            os.write(fd, req)
            buf, fin = b"", time.time() + 2.0
            while time.time() < fin:
                if select.select([fd], [], [], 0.05)[0]:
                    try:
                        buf += os.read(fd, 256)
                    except BlockingIOError:
                        pass
                k = buf.find(bytes([adr, 0x86]))
                if k >= 0 and len(buf) >= k + 5 and fc.crc16(buf[k:k + 3]) == buf[k + 3:k + 5]:
                    return False, "exception Modbus %02X (reglage refuse par le convertisseur)" % buf[k + 2]
                if req in buf:
                    rep = "echo fonction 06"
                    break
            r = None
            for _ in range(5):
                time.sleep(1)
                r = fc.lire(fd, bloc, 16, 2, adr)
                if r is not None and r[i] == val:
                    break
            if r is None:
                return False, "%s, relecture muette (envoi %d)" % (rep, envoi)
            autres = ["%04X:%d>%d" % (bloc + n, base[n], r[n]) for n in range(16) if n != i and r[n] != base[n]]
            if r[i] == val or autres:
                return r[i] == val, "%s (envoi %d)%s" % (rep, envoi, " ; AUTRES REGISTRES CHANGES " + " ".join(autres) if autres else "")
        return False, "%s, valeur inchangee apres 2 envois" % rep
    finally:
        os.close(fd)


def systeme_v(marque, dec):
    if marque == "FELICITY":                                     # v1.8 : pas de registre « tension du systeme » : deduite de l'absorption lue
        x = (dec.get("batterie_absorption_v") or {}).get("valeur")
        return 48.0 if x and 44 <= x <= 62 else 24.0 if x and 22 <= x <= 31 else None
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
    if pas >= 1:
        if v != int(v) or (pas > 1 and int(v) % pas):            # v1.7 : pas de 5 sur FELICITY
            sortir("valeur entiere attendue" + (", par pas de %d" % pas if pas > 1 else ""))
        v = int(v)
    else:
        v = round(v, 1)
    if marque == "MPP":
        cmd, fmt = REGLAGES["MPP"][cle][0], REGLAGES["MPP"][cle][1]
        return cmd + (fmt % v), v
    reg, ech, _, _, _, base12, _ = REGLAGES[marque][cle]
    brut = v / (sysv / 12.0) if base12 else v
    return (reg, int(round(brut * ech))), v


def journal(ligne):
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, "a") as f:
        f.write(json.dumps(ligne, ensure_ascii=True) + "\n")
    TRACE.clear()
    TRACE.update(ligne)
    tracer(dict({k: ligne.get(k) for k in ("conv", "reglage", "avant", "demande", "apres", "resultat", "qui", "pourquoi",
                                           "urgence", "retour", "version")},
                type="reglage", texte=ligne.get("reponse"), ordre=(PARAMS or {}).get("id"),
                voie="tableau de bord" if PARAMS else "console du boitier"))


# ---------------------------------------------------------------- v1.5 : traces a envoyer hors du boitier
def _file(f):
    """Lit les traces en attente, applique f(liste) -> liste, reecrit. Verrou propre (plusieurs programmes)."""
    os.makedirs(os.path.dirname(FILE_F), exist_ok=True)
    with open(FILE_F + ".verrou", "w") as g:
        fcntl.flock(g, fcntl.LOCK_EX)
        L = []
        try:
            for x in open(FILE_F, encoding="utf-8", errors="replace"):
                try:
                    L.append(json.loads(x))
                except ValueError:
                    pass
        except OSError:
            pass
        N = f(list(L))
        if N != L:
            t = FILE_F + ".tmp"
            with open(t, "w") as h:
                h.write("".join(json.dumps(x, ensure_ascii=True) + "\n" for x in N[-FILE_MAX:]))
                h.flush()
                os.fsync(h.fileno())
            os.replace(t, FILE_F)
        return N


def tracer(ligne):
    ligne = {k: (v[:200] if isinstance(v, str) else v) for k, v in ligne.items() if v not in (None, "")}
    ligne.setdefault("id", uuid.uuid4().hex[:16])
    ligne.setdefault("t", dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    _file(lambda L: L + [ligne])


def traces_en_attente(n=20):
    """Les reglages d'abord : une rafale de tentatives SSH ne retarde jamais la trace d'une modification."""
    L = _file(lambda L: L)
    return sorted(L, key=lambda x: {"reglage": 0, "lot": 1}.get(x.get("type"), 2))[:n]


def traces_recues(ids):
    ids = set(ids)
    _file(lambda L: [x for x in L if x.get("id") not in ids])


def cles_connues():
    """Empreinte -> nom de la cle (commentaire du fichier authorized_keys, ex. ssoul@HP-PAVILLON-OPTI)."""
    out = {}
    for p in ("/home/optimist/.ssh/authorized_keys", "/root/.ssh/authorized_keys"):
        try:
            r = subprocess.run(["ssh-keygen", "-lf", p], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        for x in r.splitlines():
            m = re.match(r"\d+ (SHA256:\S+) (.*) \(\w[\w-]*\)$", x.strip())
            if m:
                out[m.group(1)] = m.group(2)
    return out


def lignes_ssh(textes, cles):
    """[(horodatage ISO, message sshd)] -> traces : une par connexion acceptee, une par adresse pour les refus."""
    out, refus = [], {}
    for t, m in textes:
        a = re.match(r"Accepted (\S+) for (\S+) from (\S+) port \d+(?: ssh2)?(?:: \S+ (SHA256:\S+))?", m)
        if a:
            emp = a.group(4) or ""
            out.append({"type": "ssh", "t": t, "methode": a.group(1), "compte": a.group(2), "ip": a.group(3),
                        "cle": emp, "nom_cle": cles.get(emp, "cle non reconnue" if emp else "")})
            continue
        a = re.match(r"(?:Failed \S+ for|Invalid user|Connection (?:closed|reset) by (?:authenticating|invalid) user)\b.*? (?:from )?"
                     r"([0-9A-Fa-f:.]+) port \d+", m)
        if a:
            r = refus.setdefault(a.group(1), {"type": "ssh_refus", "t": t, "ip": a.group(1), "n": 0})
            r["n"] += 1
            r["fin"] = t
    return out + list(refus.values())[:10]


def acces_ssh():
    """Connexions SSH depuis le dernier passage (journal du systeme) -> file des traces. Lecture seule, jamais bloquant."""
    cmd = ["journalctl", "-t", "sshd", "-t", "sshd-session", "-o", "json", "--no-pager", "--cursor-file", CURSEUR_F]
    debut = None
    if not os.path.exists(CURSEUR_F):                            # 1er passage : les 500 dernieres lignes, 24 h au plus
        cmd += ["-n", "500"]
        debut = time.time() - 86400
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, errors="replace")
    if r.returncode:
        raise OSError("journalctl code %d : %s" % (r.returncode, r.stderr.strip()[:80]))
    L = []
    for x in r.stdout.splitlines()[-2000:]:
        try:
            j = json.loads(x)
            if debut and int(j["__REALTIME_TIMESTAMP"]) / 1e6 < debut:
                continue
            t = dt.datetime.fromtimestamp(int(j["__REALTIME_TIMESTAMP"]) / 1e6).astimezone().isoformat(timespec="seconds")
            L.append((t, str(j.get("MESSAGE") or "")))
        except (ValueError, KeyError, TypeError):
            continue
    T = lignes_ssh(L, cles_connues() if any(m.startswith("Accepted") for _, m in L) else {})
    for x in T:
        tracer(x)
    return len(T)


# ---------------------------------------------------------------- v1.5 : ordre du tableau de bord
def modifiables(marque, dec):
    """Ce que le tableau de bord peut proposer : {cle: [min, max, pas, aide, choix ou null]} (memes bornes qu'ici, une seule source)."""
    out = {}
    if marque not in REGLAGES:
        return out
    out["_lot"] = LOT_MAX                                        # v1.9 : ce boitier sait executer un ordre groupe
    sysv = systeme_v(marque, dec)
    for cle, r in REGLAGES[marque].items():
        b = bornes(marque, cle, sysv)
        if b and valeur_actuelle(dec, cle) is not None:
            choix = list(range(b[0], b[1] + 1, b[2])) if marque == "FELICITY" and (b[2] > 1 or cle.startswith("priorite_")) else valeur_actuelle(dec, "choix_" + cle)
            out[cle] = [b[0], b[1], b[2], r[-1], choix]
    return out


def coherent(dec, cle, v):
    """Tensions batterie dans le bon ordre apres modification. Renvoie un motif de refus, ou ''."""
    if cle.endswith("_pct"):                                     # v1.8 : coupure < retour reseau < retour batterie
        noms = ("batterie_coupure_pct", "batterie_retour_reseau_pct", "batterie_retour_batterie_pct")
        x = [v if k == cle else valeur_actuelle(dec, k) for k in noms]
        if None in x:
            return "un des trois seuils en % n'a pas ete lu"
        return "" if x[0] < x[1] < x[2] else "ordre a respecter : coupure (%s %%) < retour reseau (%s %%) < retour batterie (%s %%)" % tuple(x)
    if not cle.endswith("_v"):
        return ""
    x = {k: valeur_actuelle(dec, k) for k in ("batterie_coupure_v", "batterie_retour_reseau_v", "batterie_retour_batterie_v", "batterie_retour_decharge_v",
                                              "batterie_floating_v", "batterie_absorption_v")}
    x[cle] = v
    for bas, haut, strict in (("batterie_coupure_v", "batterie_retour_reseau_v", True), ("batterie_coupure_v", "batterie_retour_decharge_v", True),
                              ("batterie_coupure_v", "batterie_floating_v", True), ("batterie_floating_v", "batterie_absorption_v", False),
                              ("batterie_retour_reseau_v", "batterie_retour_batterie_v", True), ("batterie_retour_batterie_v", "batterie_absorption_v", False)):
        if cle in (bas, haut) and x.get(bas) and x.get(haut) and (x[bas] > x[haut] or (strict and x[bas] == x[haut])):
            return "%s (%s V) doit rester %s %s (%s V)" % (bas, x[bas], "sous" if strict else "au plus egal a", haut, x[haut])
    return ""


def recevoir_ordre(o):
    """Appele par mpp_collect avec la reponse du tableau de bord. Ecrit l'ordre et lance l'execution a part (le releve se termine d'abord)."""
    if not isinstance(o, dict) or not re.fullmatch(r"[0-9a-f]{16,40}", str(o.get("id") or "")) or o.get("action") not in ("modifier", "lire", "lot"):
        return "ordre=refuse(format)"
    if o["id"] in (fc.lire_json(FAITS_F, []) or []):
        return "ordre=deja_pris"
    fc.ecrire_json(ORDRE_F, o)
    subprocess.run(["systemd-run", "--collect", "--quiet", "--unit=opti-reglage", "--property=RuntimeMaxSec=900",
                    sys.executable or "/usr/bin/python3", os.path.abspath(__file__), "--distant"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)   # attendu : sinon tue a la fin du releve
    return "ordre=recu"


def poster(corps):
    cfg = fc.lire_envoi()
    if not cfg.get("direct_url") or not cfg.get("direct_jeton"):
        return False
    d = dict(corps, code=fc.CODE, mode="reglage", horodatage=dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    try:
        req = urllib.request.Request(cfg["direct_url"], data=json.dumps({"jeton": cfg["direct_jeton"], "direct": d}).encode(),
                                     headers={"Content-Type": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8")).get("status") == "ok"
    except Exception:
        return False


def envoyer_traces(lus=None):
    """v1.9 : 20 traces par envoi ; un ordre groupe peut en demander plusieurs."""
    ok = _envoyer_traces(lus)
    for _ in range(3):
        if not ok or not traces_en_attente(1):
            break
        ok = _envoyer_traces()
    return ok


def _envoyer_traces(lus=None):
    """Envoi immediat ; en cas d'echec les traces restent en file et partent avec le prochain releve complet."""
    T = traces_en_attente()
    corps = {"acces": T}
    if lus:
        corps["reglages"] = lus
    for essai_n in range(2):
        if poster(corps):
            traces_recues([x["id"] for x in T])
            return True
        time.sleep(5)
    return False


def tout_relire():
    lus, (conv, unites) = {}, convertisseurs()
    for nom, port, marque in conv:
        if marque not in REGLAGES and marque != "FELICITY":
            continue
        try:
            _, dec = lire(marque, port, (unites.get(port) or [1])[0])
        except OSError:
            continue
        if dec:
            lus[nom] = {"marque": marque, "horodatage": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                        "reglages": dec, "modifiables": modifiables(marque, dec)}
    return lus


def ordonner(dec, L):
    """v1.9 : range les modifications d'un convertisseur pour que chaque etape reste coherente. Renvoie (liste, motif)."""
    etat, reste, out, motif = {k: dict(x) for k, x in dec.items() if isinstance(x, dict)}, list(L), [], ""
    while reste:
        for x in reste:
            motif = coherent(etat, x["reglage"], x["v"])
            if not motif:
                break
        else:
            return [], motif
        reste.remove(x)
        out.append(x)
        etat.setdefault(x["reglage"], {})["valeur"] = x["v"]
    return out, ""


def preparer_lot(o):
    """v1.9 : controle TOUT le lot avant la premiere ecriture. Renvoie la liste ordonnee ; sort (rien d'ecrit) au premier defaut."""
    L = o.get("items")
    if not isinstance(L, list) or not 1 <= len(L) <= LOT_MAX or not all(isinstance(x, dict) for x in L):
        sortir("ordre groupe illisible : rien n'a ete ecrit")
    if len({(x.get("conv"), x.get("reglage")) for x in L}) != len(L):
        sortir("un reglage est demande deux fois : rien n'a ete ecrit")
    conv, unites = convertisseurs()
    par = {c[0]: c for c in conv}
    rangs = []
    for nom in dict.fromkeys(x.get("conv") for x in L):
        if nom not in par or par[nom][2] not in REGLAGES:
            sortir("%s : convertisseur absent ou non modifiable, rien n'a ete ecrit" % nom)
        _, port, marque = par[nom]
        g = verrou()
        try:
            _, dec = lire(marque, port, (unites.get(port) or [1])[0])
        finally:
            g.close()
        if not dec:
            sortir("%s : lecture impossible, rien n'a ete ecrit" % nom)
        M = []
        for x in [y for y in L if y.get("conv") == nom]:
            cle, va = str(x.get("reglage")), valeur_actuelle(dec, x.get("reglage"))
            _, v = preparer(marque, cle, str(x.get("valeur")), systeme_v(marque, dec))
            try:
                ok = va is not None and abs(float(va) - float(x.get("attendu"))) <= 0.051
            except (TypeError, ValueError):
                ok = False
            if not ok:
                sortir("%s, %s : la valeur a change depuis l'affichage (%s vu, %s lu), rien n'a ete ecrit" % (nom, cle, x.get("attendu"), va))
            choix = valeur_actuelle(dec, "choix_" + cle)
            if choix and v not in choix:
                sortir("%s, %s : %s non propose par le convertisseur, rien n'a ete ecrit" % (nom, cle, v))
            M.append(dict(x, v=v))
        M, motif = ordonner(dec, M)
        if motif:
            sortir("%s : %s ; rien n'a ete ecrit" % (nom, motif))
        rangs.append(M)
    return [M[i] for i in range(max(len(M) for M in rangs)) for M in rangs if i < len(M)]   # meme reglage sur tous, puis le suivant


def executer_lot(o):
    """v1.9 : ecrit le lot un reglage a la fois (modifier : memes garde-fous) ; arret au premier echec. Renvoie (faits, total, motif)."""
    commun = dict(PARAMS)
    L, faits, debut = preparer_lot(o), 0, time.time()
    for x in L:
        if time.time() - debut > LOT_DUREE_S:
            return faits, len(L), "temps depasse"
        PARAMS.clear()
        PARAMS.update(commun, **{"--conv": x["conv"], "--reglage": x["reglage"], "--valeur": str(x["v"]), "attendu": x["attendu"]})
        TRACE.clear()
        try:
            modifier()
            code = 0
        except SystemExit as e:
            code = e.code or 0
        except Exception as e:
            code = 1
            globals()["DERNIER"] = "erreur %s" % type(e).__name__
        if not TRACE:                                            # arrete avant l'ecriture, ou deja a la bonne valeur
            tracer({"type": "reglage", "ordre": o["id"], "conv": x["conv"], "reglage": x["reglage"], "avant": x["attendu"], "demande": x["v"],
                    "apres": x["v"] if code == 0 else None, "resultat": "inchange" if code == 0 else "refuse", "texte": DERNIER,
                    "qui": o.get("qui"), "pourquoi": o.get("pourquoi"), "voie": "tableau de bord", "version": VERSION})
        if code:
            return faits, len(L), "%s, %s : %s" % (x["conv"], x["reglage"], TRACE.get("reponse") or DERNIER)
        faits += 1
    return faits, len(L), ""


def distant():
    """v1.5 : execute l'ordre en attente, une seule fois, puis rend compte."""
    global PARAMS
    o = fc.lire_json(ORDRE_F, None)
    if not o:
        sortir("aucun ordre en attente", 0)
    site, faits = code_site(), fc.lire_json(FAITS_F, []) or []
    if o.get("id") in faits:
        sortir("ordre deja pris", 0)
    fc.ecrire_json(FAITS_F, (faits + [o["id"]])[-50:])          # AVANT d'agir : jamais deux fois, meme apres une coupure
    try:
        os.remove(ORDRE_F)
    except OSError:
        pass
    motif, code, faits, total = "", 0, 0, len(o.get("items") or [])
    PARAMS = {"id": o["id"]}
    try:
        try:
            fin = dt.datetime.fromisoformat(str(o.get("expire")).replace("Z", "+00:00"))
        except ValueError:
            fin = None
        if fin is None or not fc.horloge_ok() or dt.datetime.now(dt.timezone.utc) > fin:
            sortir("ordre expire ou heure du boitier non verifiee : rien n'a ete ecrit")
        if o["action"] == "lot":                                 # v1.9
            PARAMS.update({"--ordre": o.get("ordre"), "--qui": o.get("qui"), "--pourquoi": o.get("pourquoi"),
                           "--urgence": o.get("urgence") or None, "confirme": o.get("confirme")})
            faits, total, motif = executer_lot(o)
        if o["action"] == "modifier":
            PARAMS.update({"--ordre": o.get("ordre"), "--conv": o.get("conv"), "--reglage": o.get("reglage"),
                           "--valeur": str(o.get("valeur")), "--qui": o.get("qui"), "--pourquoi": o.get("pourquoi"),
                           "--urgence": o.get("urgence") or None, "confirme": o.get("confirme"), "attendu": o.get("attendu")})
            modifier()
    except SystemExit as e:
        code = e.code or 0
        motif = DERNIER
    except Exception as e:
        code, motif = 1, "erreur %s" % type(e).__name__
    if o["action"] == "modifier" and not TRACE:                 # arrete avant toute ecriture
        tracer({"type": "reglage", "ordre": o["id"], "conv": o.get("conv"), "reglage": o.get("reglage"), "demande": o.get("valeur"),
                "avant": o.get("attendu"), "resultat": "inchange" if code == 0 else ("erreur" if motif.startswith("erreur") else "refuse"),
                "texte": motif, "qui": o.get("qui"), "pourquoi": o.get("pourquoi"), "voie": "tableau de bord", "version": VERSION})
    if o["action"] == "lot":                                     # v1.9 : bilan du lot, apres le detail
        tracer({"type": "lot", "ordre": o["id"], "faits": faits, "total": total, "qui": o.get("qui"), "pourquoi": o.get("pourquoi"),
                "resultat": "fait" if total and faits == total and not motif else ("partiel" if faits else "refuse"), "texte": motif, "version": VERSION})
    lus = {}
    try:
        g = verrou()
        try:
            lus = tout_relire()
        finally:
            g.close()
    except SystemExit:
        pass
    if o["action"] == "lire":
        tracer({"type": "lecture", "ordre": o["id"], "resultat": "fait" if lus else "refuse", "qui": o.get("qui"),
                "texte": "%d convertisseur(s) relu(s)" % len(lus) if lus else (motif or "aucune lecture")})
    print("compte rendu", "envoye" if envoyer_traces(lus) else "en attente (partira avec le prochain releve)")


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
    if PARAMS is not None:                                       # v1.5 : ordre du tableau de bord
        x = PARAMS.get(nom)
        return defaut if x is None else x
    if nom in sys.argv:
        i = sys.argv.index(nom)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else defaut
    return defaut


def lire_felicity(port):
    """v1.6 : registres 2110-215F, fonction 03 (lecture), esclave 1. Ecriture : ecrire_felicity (v1.7), un seul registre."""
    fc.PORT = port
    fd = fc.ouvrir()
    try:
        time.sleep(0.3)
        out = {}
        for a in rd.FELICITY_BLOCS:
            r = fc.lire(fd, a, 16, 2, 1)
            if r:
                out["%04X" % a] = list(r)
            time.sleep(0.05)
        return out
    finally:
        os.close(fd)


def lire(marque, port, adr):
    brut = lire_mpp(port) if marque == "MPP" else lire_felicity(port) if marque == "FELICITY" else lire_srne(port, adr)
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
    if not (6 <= h < 13) and not (urgence and str(urgence).strip()):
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
        att = (PARAMS or {}).get("attendu")                      # v1.5 : la valeur vue par l'administrateur doit etre encore la bonne
        if PARAMS is not None and (v_avant is None or att is None or abs(float(v_avant) - float(att)) > 0.051):
            sortir("la valeur a change depuis l'affichage (%s vu, %s lu) : rien n'a ete ecrit" % (att, v_avant))
        motif = coherent(avant, cle, v)                          # v1.5
        if motif:
            sortir("reglages incoherents : " + motif)
        choix = valeur_actuelle(avant, "choix_" + cle)           # v1.1
        if choix and v not in choix:
            sortir("valeur %s non proposee par le convertisseur. Choix : %s" % (v, ", ".join(str(x) for x in choix)))
        if v_avant is not None and abs(float(v_avant) - float(v)) < 0.001:
            sortir("%s vaut deja %s : rien a faire" % (cle, v), 0)
        print("Site %s, %s (%s) : %s  %s -> %s   commande %s" % (site, nom, marque, cle, v_avant, v, cmd))
        confirme = PARAMS.get("confirme") if PARAMS is not None else input("Retapez le code du site pour confirmer : ")
        if str(confirme or "").strip().upper() != str(site).upper():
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
        elif marque == "FELICITY":                               # v1.7 : meme adresse que la lecture (1)
            ok_ecr, texte = ecrire_felicity(port, 1, cmd[0], cmd[1])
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
        if PARAMS is None and TRACE:                             # v1.5 : modification a la console : trace envoyee aussi
            envoyer_traces()


def essai():
    """Sans materiel : trames et bornes."""
    assert preparer("MPP", "priorite_sortie", "2", 48.0) == ("POP02", 2)
    assert preparer("MPP", "batterie_coupure_v", "44", 48.0) == ("PSDV44.0", 44.0)
    assert preparer("MPP", "batterie_coupure_v", "22", 24.0) == ("PSDV22.0", 22.0)
    assert preparer("SRNE", "batterie_coupure_v", "44", 48.0) == ((0xE00D, 110), 44.0)
    assert preparer("SRNE", "charge_max_reseau_a", "30", 48.0) == ((0xE205, 300), 30)
    assert preparer("FELICITY", "batterie_retour_batterie_pct", "60", None) == ((0x2140, 60), 60)     # v1.7
    f = {"batterie_coupure_pct": {"valeur": 5}, "batterie_retour_reseau_pct": {"valeur": 40}, "batterie_retour_batterie_pct": {"valeur": 85}}
    assert not coherent(f, "batterie_retour_batterie_pct", 60) and coherent(f, "batterie_retour_batterie_pct", 40)
    assert coherent({}, "batterie_retour_batterie_pct", 60)
    assert modifiables("FELICITY", f)["batterie_retour_batterie_pct"][4][:3] == [10, 15, 20] and len(modifiables("FELICITY", f)) == 4
    for mauvais in (("FELICITY", "batterie_retour_batterie_pct", "62", None), ("FELICITY", "batterie_retour_batterie_pct", "105", None),
                    ("FELICITY", "batterie_type", "2", 48.0), ("FELICITY", "priorite_charge", "0", 48.0), ("FELICITY", "batterie_coupure_v", "46", None),("MPP", "priorite_sortie", "5", 48.0), ("MPP", "batterie_coupure_v", "39", 48.0),
                    ("MPP", "inexistant", "1", 48.0), ("MPP", "batterie_coupure_v", "44", None), ("SRNE", "priorite_charge", "3", 48.0)):
        try:
            preparer(*mauvais)
        except SystemExit:
            continue
        raise AssertionError("aurait du etre refuse : %s" % (mauvais,))
    d48 = {"batterie_coupure_v": {"valeur": 48.0}, "batterie_floating_v": {"valeur": 54.0}, "batterie_absorption_v": {"valeur": 56.0}}   # v1.5
    assert coherent(d48, "batterie_floating_v", 57.0) and not coherent(d48, "batterie_floating_v", 56.0)
    assert coherent(d48, "batterie_absorption_v", 53.0) and not coherent(d48, "charge_max_reseau_a", 10)
    L = lignes_ssh([("T", "Accepted publickey for root from ::1 port 36284 ssh2: ED25519 SHA256:abc/W0"), ("T", "Failed password for x from 1.2.3.4 port 5 ssh2"),
                    ("T", "Invalid user a from 1.2.3.4 port 6"), ("T", "Connection closed by ::1 port 41152")], {"SHA256:abc/W0": "pc"})
    assert [x["type"] for x in L] == ["ssh", "ssh_refus"] and L[0]["nom_cle"] == "pc" and L[1]["n"] == 2, L
    req = bytes([1, 6, 0xE2, 0x0F, 0, 3])
    assert len(req + fc.crc16(req)) == 8
    print("essai %s OK" % VERSION)


if __name__ == "__main__":
    if "--essai" in sys.argv:
        essai()
    elif "--distant" in sys.argv:
        distant()
    elif "--lister" in sys.argv:
        lister()
    elif "--conv" in sys.argv:
        modifier()
    else:
        print(__doc__)
