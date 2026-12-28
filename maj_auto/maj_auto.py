#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OPTI-MIST SOLUTIONS - Mise a jour automatique des boitiers (v1.4 du 28/12/2026, passation reglages : les fichiers reglages_dec.py et
reglage_ecrire.py deviennent approuvables sur les boitiers DEJA POSES sans toucher a leur maj.conf (COMPLEMENTS) ; v1.3 du 22/12/2026, GO S.S. 22/12 20h30, audit des boitiers : CONTROLE DE
SANTE apres installation - le test « --test » valide du code qui tourne, pas des chiffres justes ; apres un test OK, le verificateur attend
le premier vrai releve de la nouvelle version (7 min au plus) et le compare au dernier releve d'avant : statut OK, convertisseurs lus et
champs renseignes au moins egaux (80 % des champs). Sinon, ou sans releve : RETOUR AUTOMATIQUE a la version precedente, signale au tableau
de bord (« sante » dans le resultat). Fichier de releve : cle « sante » du composant, ou /run/opti061/dernier.json pour le lecteur.
PALIERS : une approbation peut porter « ref » (empreinte complete de commit du depot public, 40 caracteres hexadecimaux) : le fichier est
alors pris a ce commit et non sur main -> deux versions peuvent coexister (banc OPTI-098, puis 1 client, puis tous) ;
v1.2a du 30/11/2026 : tableau de bord injoignable (4G instable, erreur SSL M 30/11 10h09) -> 2 essais puis
sortie propre, sans trace d'erreur ; v1.2 du 29/11/2026 : telechargement limite a 60 s, une 4G
qui ne repond plus bloquait la mise a jour sans fin, M 29/11 03h10 sur OPTI-111 ; v1.1 du 16/11/2026 : retour arriere aussi si le test depasse le delai ; v1.0 GO S.S. 15/11/2026 22h35)

Le boitier cherche lui-meme ses mises a jour, une fois par jour. AUCUN port ouvert, aucune connexion entrante :
le boitier sort vers internet comme pour l'envoi de ses releves.

DEUX CANAUX INDEPENDANTS (un pirate devrait compromettre les deux) :
  1. APPROBATION : le tableau de bord (Apps Script, meme adresse et meme jeton que le direct) renvoie, pour ce
     boitier, la liste des fichiers APPROUVES par S.S. avec leur empreinte sha256 (propriete MAJ_APPROUVEES).
  2. FICHIERS : telecharges depuis le depot de code (adresse depot_url).
  Un fichier n'est installe QUE si son empreinte est exactement celle approuvee. Sinon : rien n'est touche.

SECURITE DE L'INSTALLATION :
  - controle de syntaxe Python avant installation ;
  - copie de l'ancienne version (.precedent) ;
  - test apres installation (commande "test" du composant) ; en cas d'echec : RETOUR AUTOMATIQUE a l'ancienne version ;
  - journal : /var/lib/opti-maj/journal.log ; le resultat part aussi au tableau de bord (statut du boitier, mode "maj").
Configuration : /etc/opti-maj/maj.conf (root, 600)
Usage : maj_auto.py --verifier (montre ce qui serait fait, n'installe rien) | --appliquer
"""
import argparse
import configparser
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

VERSION = "1.4 (28/12/2026)"
CONF = "/etc/opti-maj/maj.conf"
JOURNAL = "/var/lib/opti-maj/journal.log"
# v1.4 : composants ajoutes d'office quand le lecteur universel est declare (installes seulement si leur empreinte est approuvee)
COMPLEMENTS = {"reglages_dec.py": "%(py)s %(d)s/reglages_dec.py >/dev/null", "reglage_ecrire.py": "%(py)s %(d)s/reglage_ecrire.py --essai >/dev/null 2>&1"}


def log(msg):
    ligne = "%s %s" % (dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(ligne)
    try:
        os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
        with open(JOURNAL, "a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    except OSError:
        pass


def lire_conf():
    c = configparser.ConfigParser(interpolation=None)
    if not c.read(CONF, encoding="utf-8"):
        sys.exit("Configuration absente : %s" % CONF)
    g = c["general"]
    envoi = configparser.ConfigParser(interpolation=None)
    try:
        envoi.read(g.get("fichier_envoi"), encoding="utf-8")
    except configparser.Error:
        pass
    sect = g.get("section_envoi", "")
    src = dict(envoi[sect]) if sect and envoi.has_section(sect) else {}
    if not src:   # format cle = valeur sans section (boitier OPTI-061)
        src = {}
        try:
            for l in open(g.get("fichier_envoi"), encoding="utf-8"):
                if "=" in l and not l.strip().startswith("#"):
                    k, v = l.split("=", 1)
                    src[k.strip()] = v.strip()
        except OSError:
            pass
    comps = {}
    for s in c.sections():
        if s.startswith("composant:"):
            comps[s.split(":", 1)[1]] = dict(c[s])
    if "mpp_collect.py" in comps:                         # v1.4 : a cote du lecteur universel
        d = os.path.dirname(comps["mpp_collect.py"].get("chemin", "")) or "/opt/opti061"
        for n, t in COMPLEMENTS.items():
            comps.setdefault(n, {"source": "mpp/" + n, "chemin": os.path.join(d, n), "test": t % {"py": "/usr/bin/python3", "d": d}})
    return {"code": g.get("code"), "depot_url": g.get("depot_url").rstrip("/"),
            "direct_url": src.get("direct_url", ""), "direct_jeton": src.get("direct_jeton", ""), "composants": comps}


def poster(cfg, corps):
    req = urllib.request.Request(cfg["direct_url"], data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))


def approbations(cfg):
    r = poster(cfg, {"jeton": cfg["direct_jeton"], "direct": {"code": cfg["code"], "mode": "maj", "statut": "MAJ_DEMANDE",
                                                             "horodatage": dt.datetime.now().isoformat(timespec="seconds"), "valeurs": {}}})
    if r.get("status") != "ok":
        raise RuntimeError("tableau de bord : %s" % r.get("status"))
    return r.get("maj") or {}


SANTE_DEFAUT = {"mpp_collect.py": "/run/opti061/dernier.json", "felicity_collect.py": "/run/opti061/dernier.json"}   # v1.3
SANTE_ATTENTE_S, SANTE_PAS_S, SANTE_PART = 420, 20, 0.8


def etat_sante(chemin):
    """v1.3 : resume du dernier releve : {t, version, statut, lus, n} (n = valeurs numeriques renseignees). None si illisible."""
    try:
        with open(chemin, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    v = d.get("valeurs") or {}
    n = sum(1 for x in v.values() if isinstance(x, (int, float)) and not isinstance(x, bool))
    return {"t": d.get("horodatage"), "version": str(d.get("version") or ""), "statut": d.get("statut"),
            "lus": v.get("convertisseurs_lus", v.get("onduleurs_lus")), "n": n}


def verdict_sante(avant, apres):
    """v1.3 : (ok, texte). Compare le premier releve de la nouvelle version au dernier releve d'avant."""
    if apres is None:
        return False, "aucun releve de la nouvelle version en %d min" % (SANTE_ATTENTE_S // 60)
    if apres.get("statut") != "OK" and (avant or {}).get("statut") == "OK":
        return False, "statut %s (avant OK)" % apres.get("statut")
    if avant:
        if avant.get("lus") is not None and (apres.get("lus") or 0) < avant["lus"]:
            return False, "convertisseurs lus %s (avant %s)" % (apres.get("lus"), avant["lus"])
        if apres["n"] < SANTE_PART * avant["n"]:
            return False, "champs renseignes %d (avant %d)" % (apres["n"], avant["n"])
    return True, "sante ok (%s lus, %d champs)" % (apres.get("lus"), apres["n"])


def attendre_releve(chemin, avant, attente=None, pas=None):
    """v1.3 : attend un releve plus recent que « avant » ; retourne son etat, ou None a l'echeance."""
    fin = time.time() + (SANTE_ATTENTE_S if attente is None else attente)
    while True:
        e = etat_sante(chemin)
        if e and e.get("t") and e.get("t") != (avant or {}).get("t"):
            return e
        if time.time() >= fin:
            return None
        time.sleep(SANTE_PAS_S if pas is None else pas)


def url_depot(base, ref):
    """v1.3 : adresse du depot a un commit donne (paliers) ; base si ref absent ou invalide."""
    r = str(ref or "").strip().lower()
    if not (len(r) == 40 and all(c in "0123456789abcdef" for c in r)):   # empreinte complete (les adresses brutes exigent les 40 caracteres)
        return base
    return base.rstrip("/").rsplit("/", 1)[0] + "/" + r


def sha(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def appliquer(cfg, essai):
    appr = None
    for k in range(2):                                    # v1.2a : reseau instable -> 2 essais, puis sortie propre
        try:
            appr = approbations(cfg)
            break
        except (OSError, ValueError, RuntimeError) as e:
            log("tableau de bord injoignable (%s), essai %d/2." % (type(e).__name__, k + 1))
            time.sleep(20 if k == 0 else 0)
    if appr is None:
        log("Mise a jour reportee a la prochaine verification.")
        return 0
    if not appr:
        log("Aucune mise a jour approuvee pour %s." % cfg["code"])
        return 0
    bilan = []
    for nom, a in appr.items():
        comp = cfg["composants"].get(nom)
        if not comp:
            log("%s : approuve mais inconnu sur ce boitier -> ignore." % nom)
            continue
        cible, attendu = comp["chemin"], str(a.get("sha256", "")).lower()
        if len(attendu) != 64:
            log("%s : empreinte approuvee invalide -> ignore." % nom)
            continue
        if os.path.exists(cible) and sha(cible) == attendu:
            continue
        url = "%s/%s" % (url_depot(cfg["depot_url"], a.get("ref")), comp["source"])   # v1.3 : paliers
        if essai:
            log("[verification] %s : version %s a installer depuis %s" % (nom, a.get("version", "?"), url))
            continue
        tmp = tempfile.NamedTemporaryFile(delete=False, dir=os.path.dirname(cible))
        tmp.close()
        remplace = False
        try:
            with urllib.request.urlopen(url, timeout=60) as rep, open(tmp.name, "wb") as f:   # v1.2 : delai maximum
                shutil.copyfileobj(rep, f)
            recu = sha(tmp.name)
            if recu != attendu:
                log("%s : REFUS - empreinte recue %s differente de l'approuvee %s. Rien n'est installe." % (nom, recu[:12], attendu[:12]))
                bilan.append("%s refus empreinte" % nom)
                continue
            if cible.endswith(".py"):
                subprocess.run([sys.executable, "-m", "py_compile", tmp.name], check=True, capture_output=True)
            fs = comp.get("sante") or SANTE_DEFAUT.get(nom)   # v1.3 : releve de reference avant installation
            avant_s = etat_sante(fs) if fs else None
            if os.path.exists(cible):
                shutil.copy2(cible, cible + ".precedent")
            mode = os.stat(cible).st_mode if os.path.exists(cible) else 0o755
            os.chmod(tmp.name, mode & 0o777)
            os.replace(tmp.name, cible)
            remplace = True
            ok = True
            if comp.get("test"):
                r = subprocess.run(comp["test"], shell=True, capture_output=True, text=True, timeout=240)
                ok = r.returncode == 0
            txt_s = ""
            if ok and fs and avant_s:                     # v1.3 : controle de sante sur un vrai releve
                ok, txt_s = verdict_sante(avant_s, attendre_releve(fs, avant_s))
                log("%s : controle de sante : %s." % (nom, txt_s))
                if not ok:
                    txt_s = "sante: " + txt_s
            if not ok:
                if os.path.exists(cible + ".precedent"):
                    shutil.copy2(cible + ".precedent", cible)
                log("%s : %s apres installation -> RETOUR a la version precedente." % (nom, txt_s or "test en ECHEC"))
                bilan.append("%s retour arriere%s" % (nom, (" (" + txt_s[:40] + ")") if txt_s else ""))
            else:
                log("%s : version %s installee (empreinte %s), test OK%s." % (nom, a.get("version", "?"), attendu[:12], (", " + txt_s) if txt_s else ""))
                bilan.append("%s %s ok%s" % (nom, a.get("version", "?"), " sante" if txt_s else ""))
        except Exception as e:
            if remplace and os.path.exists(cible + ".precedent"):   # v1.1 (audit N13 add. 2, B#2) : retour aussi si le test depasse le delai ou plante
                shutil.copy2(cible + ".precedent", cible)
                log("%s : echec du test (%s) apres installation -> RETOUR a la version precedente." % (nom, type(e).__name__))
                bilan.append("%s retour arriere" % nom)
            else:
                log("%s : echec (%s) -> rien n'est change." % (nom, type(e).__name__))
                bilan.append("%s echec" % nom)
        finally:
            if os.path.exists(tmp.name):
                os.remove(tmp.name)
    if bilan and not essai:
        try:
            poster(cfg, {"jeton": cfg["direct_jeton"], "direct": {"code": cfg["code"], "mode": "maj", "statut": "MAJ " + " ; ".join(bilan)[:80],
                                                                  "horodatage": dt.datetime.now().isoformat(timespec="seconds"), "valeurs": {}}})
        except Exception:
            pass
    return 0


def main():
    ap = argparse.ArgumentParser(description="Mise a jour automatique " + VERSION)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--verifier", action="store_true")
    g.add_argument("--appliquer", action="store_true")
    a = ap.parse_args()
    if os.geteuid() != 0:
        sys.exit("Lancer en root.")
    cfg = lire_conf()
    sys.exit(appliquer(cfg, a.verifier))


if __name__ == "__main__":
    main()
