#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v1.9e (29/12/2026, demande S.S. 00h09) : reglages des FELICITY lus chaque heure (registres 2110-215F, LECTURE SEULE, reglages_dec 1.2) ;
  cause d'une panne du suivi des connexions gardee en clair (sante.acces_erreur). Aucune ecriture Felicity.
v1.9d (28/12/2026, demande S.S. 21h43) : ordre de modification venu du tableau de bord (execute par reglage_ecrire 1.5, jamais ici) ;
  connexions SSH et modifications envoyees hors du boitier (sante.acces), gardees tant que le tableau de bord ne les a pas recues ;
  bornes des reglages modifiables jointes aux reglages lus. Sans reglage_ecrire 1.5 a cote : rien ne change.
v1.9c (28/12/2026, banc OPTI-012) : liaison sure (mpp_probe v1.3) : un adaptateur USB decale d'un paquet de 32 octets est resynchronise
  tout seul ; le nombre de resynchronisations part avec la sante (sante.resync). Avant : « convertisseur absent » a tort (M 20h42-20h56).
v1.9b (28/12/2026, banc OPTI-012, M 20h34) : le SRNE refuse un bloc de 32 registres a partir de 0xE000 (il en accepte 16, M 20/11,
  24/11, 26/11 et 02/12) : reglages lus par blocs de 16. Avant, les tensions batterie du SRNE n'etaient jamais lues.
v1.9a (28/12/2026, GO S.S. 18h41 : la regle « le boitier lit seulement » est remplacee ; etape 1 = LIRE LES REGLAGES) :
  reglages des convertisseurs lus chaque HEURE (au lieu d'une fois par jour), toujours en LECTURE SEULE :
  MPP QPIRI, QFLAG, QVFW, QBEQI + QMCHGCR, QMUCHGCR ; SRNE 0xE000-0xE03F + 0xE200-0xE21F (fonction 03).
  Decodes par reglages_dec v1.0 (source de chaque valeur indiquee) et envoyes avec la sante (sante.reglages :
  decode, non reconnus, brut, empreinte) ; un changement donne toujours l'evenement reglages_modifies.
  Felicity : carte des reglages a etablir (aucun registre de reglage lu pour l'instant). Rien n'est ecrit.
OPTI-MIST SOLUTIONS - Lecteur universel : MPP / Voltronic (PI30), SRNE et Felicity (Modbus) - v1.7 du 27/11/2026
v1.8d (01/12/2026, GO S.S. 10h24) : AUTODIAGNOSTIC a chaque releve complet (sante.autodiag, envoye avec le direct) :
  une ligne par point [point, niveau 0 ok / 1 attention / 2 defaut, texte] : releve, convertisseurs lus / installes
  (nombre installe = reglage a distance « installes », sert seulement a COMPARER, jamais a la detection), signal du
  Wi-Fi utilise, % batterie, mise a jour, tunnel, horloge, temperature, disque, evenements Wi-Fi (bascule, preference).
  Wi-Fi alentour : nom decode (\x20 = espace), Wi-Fi connus du boitier marques (7e colonne du diagnostic).
  RESEAU : direct en echec depuis 30 min -> Wi-Fi relance (reassociation, sans redemarrer), toutes les 30 min ;
  redemarrage apres 2 h au lieu de 6 h, au plus toutes les 6 h au lieu de 12 h (OPTI-098 muet 19 h le 30/11).
v1.8c (01/12/2026, GO S.S. 00h28, audit 48 h : OPTI-112 7,5 releves/h au lieu de 12) : une prise Felicity qui repond sur
  plusieurs adresses avec un bloc IDENTIQUE (empreinte des registres 0x1108-0x1116) est un ECHO d'un seul appareil :
  une seule adresse est lue. Verifie une fois par detection (cle echo_v) ; vraies unites en parallele (blocs
  differents) gardees toutes ; esclaves de envoi.conf toujours prioritaire. Lecture seule.
v1.8b (30/11/2026, GO S.S. 16h45) : LECTURE SEULE inchangee pour les convertisseurs.
  - Wi-Fi alentour : toutes les 15 min, nom, signal, canal, securite de chaque Wi-Fi visible (jamais de mot de passe),
    moyenne et nombre de fois vu, gardes 7 jours (DATA/wifi_alentour.json) et envoyes avec le diagnostic.
    Aucun scan quand le Wi-Fi du boitier est ouvert (type AP).
  - % batterie : ecart entre convertisseurs (soc_ecart_pts) ; reglages a distance recus du tableau de bord
    (/etc/opti061/reglages_distants.json, cles soc_source = ondN, batteries = A:1;B:2,3) : % de reference choisi,
    ou un % par batterie (bat_a_soc...) et le % du site = la batterie la plus basse (alerte sur la plus basse).
    Sans reglage et ecart > 10 points : alerte « source du % a confirmer » (OPTI-098 : 82 / 46 / 46 % le 30/11).
v1.7 (27/11, GO S.S. 26/11 22h50 ; boitiers poses le 28/11 et ne revenant plus au banc ; audit du 26/11) : le boitier
  capte et garde TOUT en brut ; l'interpretation (codes, alertes, rapports) se fait cote serveur et peut evoluer sans
  toucher aux boitiers poses. Toujours LECTURE SEULE (QPIGS..., QPIRI, QFLAG, QVFW, QBEQI ; Modbus fonction 03).
  - MESURE CHAQUE MINUTE (minuteur systemd), releve complet toutes les 5 min ; cadence reglable a distance dans
    envoi.conf (mesure_s, complet_min) ; lignes minute en memoire vive, ecrites sur le disque toutes les 5 min.
  - EVENEMENTS DATES (DATA/evenements.jsonl, numerotes) : demarrage du boitier, heure synchronisee, coupure et
    retour du reseau, changement de mode, avertissement (QPIWS brut), convertisseur absent / de retour, detection
    refaite, nouvelle fiche au journal des defauts, reglage modifie, temperature du boitier, disque presque plein.
    Un changement survenu boitier eteint est marque pendant_arret. Envoyes avec le direct, les plus anciens non
    accuses d'abord (20 au plus) : aucun ne se perd quand le tableau de bord accusera reception (evenements_recus).
  - ENERGIE CALCULEE minute par minute (C) : solaire, consommation, charge et decharge batterie, par jour
    (DATA/energie.json, 730 jours) ; le MPP n'a pas d'historique d'energie (QET/QEY/QEM/QED = NAK, M 26/11).
  - SANTE : temperature du processeur, disque et memoire libres, charge, temps depuis le demarrage, nombre de
    demarrages (DATA/demarrages.json), chien de garde, duree de la mesure.
  - MEMOIRE DES CONVERTISSEURS une fois par jour : journal des defauts SRNE 0xF800-0xF87F (8 fiches, M 26/11) et
    bloc 0xE000-0xE03F, reponses QPIRI / QFLAG / QVFW / QBEQI du MPP, gardes bruts dans DATA/memoire/.
  - SRNE : sens du courant deduit sur batterie sans reseau quand le solaire ne couvre pas la consommation
    (registre 0x0102 sans sens sur le HYP, M 26/11) ; registres bruts gardes dans le releve complet.
  - Ecritures protegees, heure non verifiee puis recalee, purge sur l'age reel : voir felicity_collect v1.8.
  Commandes : --test (sans cable), --complet, --evenements, --sante. Rejeu : rejeu/rejeu_cycle17.py.
v1.7a (27/11 00h, veille forums Solar Assistant / Armbian / Victron, GO S.S. 26/11) : AUTO-GUERISON. Sur les Voltronic, le
  port USB se reinitialise parfois et la carte finit par l'abandonner : plus de lecture jusqu'a un redemarrage manuel
  (forums, S). Convertisseur deja lu dans ce demarrage puis muet 5 min -> le boitier debranche et rebranche SA prise USB
  par logiciel (evenement usb_reinitialise, une fois par 30 min et par convertisseur). Tous muets 30 min -> redemarrage
  du boitier (evenement redemarrage_auto), au plus une fois toutes les 6 h. Rien n'est envoye au convertisseur.
  Nouvelle detection sur convertisseur muet : au plus une fois toutes les 10 min (elle dure 40 a 90 s ; chaque minute,
  elle aurait empeche la mesure des autres convertisseurs, C).
v1.7f (27/11 17h20, OPTI-108 en v1.7d a 16:34 mais sans diagnostic, M) : le diagnostic n'etait envoye que si le releve
  avait dure moins de 25 s ; avec plusieurs convertisseurs absents (essais sans reponse) ce delai etait depasse et le
  diagnostic sautait justement quand il manque quelqu'un. Desormais il part toujours : essais seulement dans le temps
  restant (sinon diagnostic leger : prises, adaptateurs, detection, noms vus), et la duree du releve est jointe.
v1.7e (27/11 17h05, GO S.S. 17h04, cas OPTI-108 « 2 / 8 » et OPTI-098 « 3 / 4 » apres la pose) : NOMS FANTOMES. Un nom
  lu quelques minutes pendant une pose (changements de cablage) restait « attendu » 7 jours (fausses alertes « absent »).
  Desormais un nom n'est attendu que s'il a ete lu au moins 60 fois (60 min) ou s'il fait partie des convertisseurs
  detectes ; vus.json garde le nombre de lectures. Le diagnostic des prises joint aussi la detection (nom, prise, type,
  adresses Modbus) et la memoire des noms vus, pour comprendre a distance un comptage anormal.
v1.7d (27/11 16h, GO S.S. 15h54, cas OPTI-OPTI-098 : Felicity jamais reconnu, 2 convertisseurs sur 3) :
  DIAGNOSTIC DES PRISES A DISTANCE, sans port ouvert : quand un convertisseur attendu manque ou qu'une prise ne donne
  rien, le releve complet joint (sante.diag, au plus toutes les 30 min) pour chaque prise : adaptateur USB (fabricant,
  modele, pilote), convertisseur lu dessus, et pour une prise muette des essais en LECTURE SEULE (QPI a 2400 bauds,
  Modbus fonction 03 registre 0x1100 adresses 1-3 a 9600, adresse 1 a 2400 et 19200) avec les octets recus et un verdict
  (rien recu = cable / port / cablage ; octets illisibles = vitesse ou protocole ; reponse = appareil reconnaissable).
v1.7c (27/11 12h30, banc OPTI-112, M) : (1) au RETOUR d'un convertisseur (cable rebranche), son etat est compare au
  dernier etat connu AVANT l'absence : coupure / retour du reseau, mode et avertissement survenus pendant l'absence sont
  dates (pendant_absence=1) au lieu d'etre perdus (le retour reseau du MPP a 12:13 manquait) ; l'etat d'un convertisseur
  absent garde ses dernieres valeurs valides. (2) L'etat des convertisseurs est ecrit sur le disque A CHAQUE EVENEMENT
  (et non seulement toutes les 5 min) : apres une coupure du boitier, on ne repart plus d'un etat vieux de 5 min
  (le MPP restait « coupe » dans le journal apres le redemarrage de 12:18:49).
v1.7b (27/11 01h, checking etendu : relecture contradictoire independante + veille forums, GO S.S. 26/11 23h52) :
  - un convertisseur muet pendant une detection n'est plus jamais retire de la liste tant que sa prise existe (avant :
    muet 1 min = retire pour toujours, boitier aveugle) ; detection refaite a chaque demarrage ; cache vide jamais repris ;
  - « convertisseur absent » une seule fois (avant : chaque minute) ; mode et avertissements MPP pris seulement sur
    trame controlee (pas de faux evenement sur une trame abimee) ; numeros d'evenements sans doublon ;
  - heure testee AVANT la lecture ; energie comptee avant la synchronisation reportee sur le jour reel ;
  - budget de temps : detection sur muet et memoire du jour seulement dans les 30 premieres secondes du cycle ;
    etat garde avant le reseau ; erreur disque ou d'envoi : le cycle continue et le direct part quand meme ;
  - lignes coupees au milieu d'un caractere tolerees ; evenements et lignes minute ecrits en ASCII ;
  - MPP branche en USB direct (hidraw) detecte en automatique (PI30 seulement sur ces prises) ;
  - aucune detection hors du verrou ; --sante, --show, --evenements ne touchent pas aux cables ;
  - --test joue 3 cycles complets dans un dossier temporaire (une mise a jour cassee est refusee et retiree) ;
  - temperature du boitier : 75 C a la montee, 70 C a la descente ; 6 h sans internet -> redemarrage (1 fois / 12 h).
v1.8i (22/12 21h, GO S.S. 20h30, audit des boitiers etape 2) : (1) reseau_reg / reseau_hz_reg acceptes sur toute la plage
  de la sonde (0x1000-0x3FFF) : hors des blocs deja lus, le registre est lu seul (1 requete, lecture seule) a chaque releve
  complet ; plus besoin d'une nouvelle version quand le bon registre est ailleurs. (2) SONDE AUTOMATIQUE : si le reseau du site
  lu par les Felicity reste <= 50 V pendant 24 h et qu'aucune sonde n'est reglee a distance, les plages 1160-118F, 1200-121F et
  2110-215F (160 registres, lecture seule) sont lues au diagnostic ; autodiagnostic « reseau » niveau 1 avec la duree.
  (3) Autodiagnostic « tunnel » : le service du tunnel est opti-tunnel (install_tunnel.sh), cloudflared seulement en repli
  (le tunnel actif du 061 etait vu « absent »).
v1.8h (22/12 09h30, GO S.S. 09h11) : MISE A JOUR MAINTENANT. Reglage a distance « maj » (jeton horodate) : a chaque nouveau
  jeton, le boitier lance tout de suite son verificateur habituel (opti-maj : approbation + empreinte + retour arriere),
  sans attendre 7h30 / 13h00. Un meme jeton ne relance rien.
v1.8g (22/12 09h, GO S.S. 08h52, OPTI-111 / OPTI-112) : SONDE DE REGISTRES. Les blocs 0x1100-0x115F de ces Felicity ne
  contiennent aucune tension reseau (0x1117 = 0, 0x1118 = 65535) alors que le reseau est present : modele plus recent
  (0x1104 = 46305-47331 contre 62689 au 108) suppose. Reglage a distance « sonde » (ex. 1160-11FF,2100-213F, 512 registres
  au plus, lecture seule, a chaque diagnostic) : les blocs lus partent avec les registres bruts (BRUTS_CONV, « FELICITYn+sonde »).
v1.8f (21/12 21h, GO S.S. 21h07, OPTI-111 / OPTI-112) : TENSION RESEAU DES FELICITY TRIPHASES. Sur ces 2 sites le registre 0x1117
  vaut 0 alors que les 3 ecrans affichent AC IN ~230 V (M S.S. 21/12) ; 061 et 108 le lisent bien. (1) Les registres bruts de chaque
  convertisseur partent avec le diagnostic (sante.bruts, archives BRUTS_CONV) pour reperer le bon registre ; (2) reglages a distance
  reseau_reg / reseau_hz_reg (hex 1100-115F, /10 V et /100 Hz) appliques a chaque Felicity, sans nouvelle mise a jour ; (3) reseau du site
  = present si UNE phase le voit (la nuit, le chargeur deduit etait le convertisseur qui decharge le moins, choix arbitraire). Lecture seule.
v1.8e (02/12 19h, GO S.S., banc 098, SRNE ASP4880S180-H 8 kVA) : TENSIONS AC DU MODELE ASP. Sonde 18h41
  (M = ecran) : 0x0213 et 0x0216 = 0 ; reseau en 0x022B (231,3 V / ecran 232), sortie en 0x022D (233,7 V / ecran 234).
  Si sortie 0x0216 = 0, sortie L2 0x022C < 100 V et 0x022D > 100 V : sortie = 0x022D, reseau = 0x022B, carte_srne = ASP.
  Triphase et HYP inchanges (rejeu vert). Lecture seule, aucun registre ecrit.
v1.6b (26/11 21h, banc, SRNE HYP4860S100-H 6,2 kVA) : ADRESSE MODBUS DU SRNE. Ce SRNE etait regle sur l'adresse 2
  (ecran « Id: 2 », M) ; la detection ne l'essayait qu'a l'adresse 1 -> non reconnu (M 20h56). Desormais, a la
  detection, adresses 1 a 9 essayees une par une (Felicity 0x1100 puis SRNE 0x0100, lecture seule fonction 03) ;
  l'adresse trouvee est gardee dans detection.json (unites) et sert a la lecture et au numero de serie.
  Carte HESP verifiee sur le HYP par la sonde (M 21h02 = ecran) : 51,8 V, +1,2 A, reseau 233,5 V / 49,97 Hz, bus 399,6 V,
  49,0 C, etat 4 = reseau. phase_max_w (0x020C) n'est garde qu'en triphase : sur le HYP il vaut 9729 (autre sens, M).
v1.6a (25/11, GO S.S. boitier universel) : commentaires seulement (aucun nom de client, pour le depot public) ; code identique a v1.6.
v1.6 (24/11 13h30, GO S.S. apres la sonde OPTI-063 du 24/11, carte boitiers/sonde/CARTE_SRNE_OPTI-063_2026-11-24.md) :
  SRNE TRIPHASE A 2 ENTREES PV (OPTI-063, 48 V / 20 kW). En v1.5d : solaire = PV1 seul (moitie du reel) et
  consommation = L1 seule. Desormais, toujours en lecture seule (fonction 03) :
  - pv_w = PV total 0x010A (C : 6951 = PV1 3533 + PV2 ~3418) si present et >= PV1, sinon PV1 ; pv2_tension_v 0x010F (M).
  - phases L2 / L3 lues si le bloc 0x0230 repond et si la sortie L2 (0x022C) depasse 100 V : charge_l1_w / l2 / l3
    (0x021B, 0x0232, 0x0233, S), apparentes (0x021C M, 0x0234, 0x0235 S), sorties L2/L3 (0x022C/0x022D, M),
    reseau L2/L3 (0x022A/0x022B, S). charge_puissance_w = somme des 3 phases (C) ; triphase = 1.
  - puissance max par phase 0x020C (6667 W = 20 kW / 3, S) -> phase_max_w, pour l'analyse d'equilibre des phases.
  - compteurs : pv_jour_kwh 0xF02F /10 (S, coherent C avec l'ecran), pv_total_kwh 0xF038-39 et
    conso_total_kwh 0xF03A-3B (mot bas d'abord, /10, M = ecran 12 619,6 et 13 069,4 kWh).
  - etat 0x0210 = 3 a l'ecran « NORMAL » sur batterie et solaire, reseau 0 A (M) -> mode B (S).
  Un SRNE monophase (banc) ne change pas : blocs absents ou L2 < 100 V -> valeurs v1.5d.
v1.5 (20/11 22h, essai banc S.S. : « les techniciens debranchent et rebranchent les onduleurs ») : IDENTITE PAR NUMERO
  DE SERIE. En v1.4 les noms suivaient l'ordre des prises : un echange de cables changeait l'appareil derriere MPP1
  (M, banc 21h48 : VM III sur l'ancienne prise du MK). Desormais chaque convertisseur est reconnu par son numero de serie
  lu en lecture seule (MPP : QID, M banc VM III = 96342211105916 ; SRNE : registres 0x0035-0x0048 en ASCII, S ;
  Felicity : pas de numero connu -> identite par prise, marquee « incertaine »). Le nom (MPP1, SRNE1...) est attache au
  numero dans DATA/identites.json et ne change plus, quel que soit le port. A chaque releve, le numero des MPP est
  reverifie : s'il ne correspond plus a la prise (cables echanges), detection refaite aussitot. Un convertisseur muet sur
  une prise presente declenche aussi une nouvelle detection. « --detecter » affiche nom, marque, identite et prise.
v1.5a (20/11 22h20, banc) : SRNE - sens du courant batterie : l'ecran affiche 1,1 A EN CHARGE, le registre 0x0102 donne
  -1,2 (M) -> signe inverse pour respecter la convention commune (+ = charge). Etat de marche lu en 0x0210 (S, carte
  publique SRNE : 4 = sur reseau -> mode L, 5 = sur onduleur/batterie -> mode B, autres valeurs gardees telles quelles).
v1.5b (20/11 22h25, banc) : SOLAIRE FANTOME du VM III : la nuit il annonce 19-26 W de PV avec 0 V aux panneaux
  (ecran et QPIGS, M). Ce faux solaire etait additionne et faisait choisir le VM III comme chargeur deduit (M 22h19).
  Regle : puissance PV comptee 0 si la tension PV de la meme entree est sous 30 V (C) ; valeur brute gardee (pv1_brut_w).
v1.5c (20/11 22h40, banc) : CONVERTISSEUR ABSENT. Cable du MK debranche -> le releve affichait 2/2 sans rien signaler (M
  22h36) : un cable arrache chez un client passait inapercu. Desormais le boitier garde la date de derniere lecture de
  chaque convertisseur (DATA/vus.json, par nom) ; « attendus » = ceux lus dans les 7 derniers jours (ou la cle
  convertisseurs_attendus = N de envoi.conf si elle est renseignee). Il manque quelqu'un -> lus/attendus (ex. 2/3),
  champ « absents » et alerte « convertisseur absent : MPP1 ». Au-dela de 7 jours d'absence (appareil retire ou
  remplace), il n'est plus attendu.
v1.5d (21/11 00h20, GO S.S. production des 4 boitiers) : FELICITY EN PARALLELE SUR UN SEUL CABLE (sites clients a
  3 x 8 kVA). En v1.4-1.5c le Felicity detecte n'etait lu qu'a l'adresse 1 (2/3 de la production
  manquants). A la detection, adresses Modbus 1 a 9 essayees sur la prise Felicity (lecture 0x1100, fonction 03) ;
  toutes celles qui repondent sont lues et additionnees par le collecteur Felicity v1.7 (ESCLAVES). Les unites comptent
  dans lus / attendus (ex. 3 Felicity : 3/3 ; une unite muette : 2/3). Cle esclaves = 1,2,3 de envoi.conf prioritaire.
  A valider sur le premier site a 3 Felicity (S).
v1.4 (20/11 19h30, GO S.S.) : DETECTION AUTOMATIQUE et ROLE CHARGEUR.
  envoi.conf : convertisseurs = auto  -> le boitier essaie chaque prise serie (/dev/serial/by-path, ttyUSB et ttyACM) :
  PI30 (QPI, 2400 bauds) -> MPP ; sinon Modbus esclave 1 a 9600 : 0x1100 -> FELICITY, 0x0100 -> SRNE. Resultat garde dans
  DATA/detection.json ; nouvelle detection seulement si les prises branchees changent. Noms : MPP1, MPP2, SRNE1... (ordre
  des prises). Le technicien ne recopie plus aucun nom de prise. « python3 mpp_collect.py --detecter » affiche le resultat.
  chargeur = NOM (facultatif) : batterie (V, %) et reseau pris sur ce convertisseur. Sans la cle : chargeur DEDUIT = celui
  qui a le plus de solaire ou de courant de charge a ce releve. Alerte si un convertisseur declare non chargeur charge
  (> 1 A avec du solaire). Lecture seule partout (QPI/QPIGS..., fonctions Modbus 03).
  Limite connue (M, banc 20/11) : Growatt SPF 6000 ES Plus non reconnu (ni PI30 ni Modbus) sur l'essai du 20/11.
  Correction 20/12 (S.S.) : ce Growatt n'a PAS de port USB ; ports = PAR-IN, PAR-OUT, BMS, RS485. Lecture a reprendre par
  RS485 (FTDI USB-RS232 + convertisseur RS232/RS485 UT-2201) : 0 reponse au banc du 18/12, alimentation 5 V et cablage a verifier.
v1.3 (20/11 16h15, GO S.S.) : SRNE sur le meme boitier. Un convertisseur dont le NOM commence par « SRNE » est lu en
  Modbus RTU (9600 bauds, esclave 1, fonction 03 = lecture seule, fonctions de stockage/liaison de felicity_collect).
  Carte verifiee banc 20/11 16h08 (HESP4860S100-H, sonde) contre l'ecran 16h09-16h11 (M) :
  0x0100 SOC % · 0x0101 batterie /10 V · 0x0102 courant batterie /10 A signe (sens a confirmer, S) · 0x0107-0x0109 PV1
  V/10, A/10, W · 0x0212 bus /10 V · 0x0213 reseau /10 V · 0x0215 reseau /100 Hz · 0x0216 sortie /10 V ·
  0x0218 sortie /100 Hz · 0x021B sortie W · 0x021C sortie VA · 0x021F taux de charge %. Temperatures 0x0220-0x0223 /10 C (S).
v1.2 (20/11 16h, GO S.S. « on commence par les 2 MPP ») : PLUSIEURS CONVERTISSEURS SUR UN BOITIER, un cable chacun.
  envoi.conf : convertisseurs = VM3@platform-5101400.usb-usb-0:1:1.0-port0, MK@platform-5311400.usb-usb-0:1:1.0-port0
  (nom fixe de la prise USB, /dev/serial/by-path : ne s'inverse pas au redemarrage). Chaque convertisseur est lu seul ;
  le releve garde le detail par convertisseur (par_convertisseur) et additionne production et consommation (C).
  Batterie et reseau : ceux du PREMIER convertisseur de la liste (meme batterie pour tous, M banc : 53,0 / 53,1 V).
  Sans la cle « convertisseurs » : comportement v1.1 inchange (un seul port).
  Banc 20/11 15h46-15h47 (M) : ttyUSB0 = VM III (57 C, PV 0,3 A / 30 W affiches aussi a l'ecran), ttyUSB1 = MK
  (5000 VA, 47 C, sortie 3 W / 23 VA = ecran), QPGS0-2 sans reponse valide (pas de parallele), QPIGS2 NAK sur le MK.
v1.1 (19/11 23h45, essai banc) : VERROU - un seul releve a la fois sur le cable (le releve automatique et un releve
manuel lances ensemble melangeaient les reponses : CONVERTISSEUR_MUET a 23h40, OK a 23h42 une fois seul, M).
Banc du bureau (opti-098, 19/11 23h24-23h28, M) : VM III-6000 (VERFW 00060.03) et PIP 5048MK (VERFW 00071.80)
repondent tous deux en PI30, 2400 bauds, cable USB-serie (/dev/ttyUSB0). Systemes vises : sites clients MPP (3 x PIP 5048MK)
et OPTI-046 (3 x PIP 8048MAX).

LECTURE SEULE : uniquement les questions QPIGS, QPIGS2, QMOD, QPIWS, QPGSn (interrogation). Aucune commande de reglage
n'existe dans ce fichier (garde-fou assert ci-dessous).

Stockage local, rattrapage apres coupure, envoi horaire et direct : REPRIS TELS QUELS du collecteur Felicity
(felicity_collect.py v1.7, meme dossier /opt/opti061) - meme format de releve, memes cles de valeurs, meme envoi.conf.

envoi.conf (/etc/opti061/envoi.conf) :
  code = OPTI-045          port = /dev/ttyUSB0 (defaut : essai hidraw0, ttyUSB0, ttyUSB1)
  unites = 3               (convertisseurs en parallele ; defaut 1)
  jours_conserves = 730    rattrapage_jours = 90      url / direct_url / direct_jeton : depuis le coffre

Valeurs (M = verifie sur le banc ; S = a confirmer a l'ecran a la premiere pose) :
  reseau, sortie, batterie (tension, %, courants), charge (W, VA, %) : QPIGS, M (banc, sans charge ni PV)
  pv1_puissance_w : 20e champ QPIGS, S (15 W lu sur le VM III sans panneau : a comparer a l'ecran en journee)
  pv2_puissance_w : QPIGS2 (modeles a 2 entrees panneaux, ex. 8048MAX), S - NAK sur le banc (1 entree)
  unites > 1 : QPGS0..n-1 par convertisseur (production = tension x courant PV, charge = puissance de sortie), S :
  le banc n'a pas de parallele ; a valider a la premiere pose sur site (comparaison a l'ecran a la meme minute).
"""
import datetime as dt, fcntl, glob, json, os, re, subprocess, sys, time, zlib

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import felicity_collect as fc      # stockage, rattrapage, envoi (v1.7)
import mpp_probe as mp             # trame, CRC, liaison serie / USB (v1.1)
try:                               # v1.9a : decodage des reglages ; absent = lecture brute seule (jamais bloquant)
    import reglages_dec as rd
except ImportError:
    rd = None
try:                               # v1.9d : traces des acces et ordres du tableau de bord ; absent ou ancien = sans effet
    import reglage_ecrire as rg
    rg = rg if hasattr(rg, "recevoir_ordre") else None
except Exception:
    rg = None
REGLAGES_LUS = {}                  # v1.9a : {nom: reglages lus dans ce cycle}

if hasattr(mp, "securiser"):       # v1.9c : lecture Modbus qui se resynchronise (mpp_probe v1.3)
    mp.securiser(fc)
VERSION = "mpp 1.9e"
SRNE = [("batterie_soc_pct", 0x0100, False, 1), ("batterie_tension_v", 0x0101, False, 10),
        ("batterie_courant_a", 0x0102, True, 10), ("pv1_tension_v", 0x0107, False, 10),
        ("pv1_courant_a", 0x0108, False, 10), ("pv1_puissance_w", 0x0109, False, 1),
        ("bus_tension_v", 0x0212, False, 10), ("reseau_tension_v", 0x0213, False, 10),
        ("reseau_frequence_hz", 0x0215, False, 100), ("sortie_tension_v", 0x0216, False, 10),
        ("sortie_frequence_hz", 0x0218, False, 100), ("charge_puissance_w", 0x021B, False, 1),
        ("charge_apparente_va", 0x021C, False, 1), ("charge_pct", 0x021F, False, 1),
        ("temperature_c", 0x0220, False, 10)]      # lecture seule : blocs 0x0100 et 0x0210-0x0220
QUESTIONS = ("QMOD", "QPIGS", "QPIGS2", "QPIWS")
Q_SERIE = "QID"                    # v1.5 : numero de serie (interrogation)
for _q in QUESTIONS + ("QPGS0", Q_SERIE):
    assert _q.startswith("Q"), _q          # interrogation seulement
UNITES = 1
PORT = None
CONVERTISSEURS = []                # v1.2 : [(nom, port)] ; v1.4 : [(nom, port, marque)]
CHARGEUR = None                    # v1.4
AUTO = False                       # v1.5 : convertisseurs = auto
ATTENDUS = 0                       # v1.5c : cle convertisseurs_attendus (0 = automatique, 7 jours)
CLES = {}                          # v1.5 : {prise: identite} de la derniere detection
ADR_SRNE = {}                      # v1.6b : {prise SRNE: adresse Modbus trouvee a la detection}
UNITES_PRISE = {}                  # v1.5d : {prise Felicity: [adresses Modbus qui repondent]}
ESCLAVES_CONF = []                 # v1.5d : cle esclaves de envoi.conf (prioritaire)
FC_RELEVE = fc.releve              # v1.4 : releve Felicity d'origine (avant remplacement dans main)
QPGS = ["parallele", "serie", "mode", "defaut", "reseau_tension_v", "reseau_frequence_hz", "sortie_tension_v",
        "sortie_frequence_hz", "charge_apparente_va", "charge_puissance_w", "charge_pct", "batterie_tension_v",
        "batterie_courant_charge_a", "batterie_soc_pct", "pv_tension_v", "charge_totale_a", "total_va", "total_w",
        "total_pct", "etat", "mode_sortie", "priorite_charge", "courant_max", "plage", "courant_max_reseau",
        "pv_courant_a", "batterie_courant_decharge_a"]


def regler():
    global UNITES, PORT, CONVERTISSEURS, CHARGEUR, AUTO, ATTENDUS, ESCLAVES_CONF
    fc.regler()                                   # code, jours_conserves, rattrapage (v1.7)
    cfg = fc.lire_envoi_brut()
    PORT = cfg.get("port") or None
    CHARGEUR = (cfg.get("chargeur") or "").strip() or None
    CONVERTISSEURS = []
    conv = (cfg.get("convertisseurs") or "").strip()
    AUTO = conv.lower() == "auto"
    try:
        ESCLAVES_CONF = [int(x) for x in str(cfg.get("esclaves") or "").replace(" ", "").split(",") if x]
    except ValueError:
        ESCLAVES_CONF = []
    try:
        ATTENDUS = int(cfg.get("convertisseurs_attendus") or 0)
    except ValueError:
        ATTENDUS = 0
    if AUTO:
        CONVERTISSEURS = detecter()               # v1.4
    for x in conv.split(","):
        if "@" in x:
            nom, prise = [y.strip() for y in x.split("@", 1)]
            if nom and prise:
                CONVERTISSEURS.append((nom, prise if prise.startswith("/") else "/dev/serial/by-path/" + prise,
                                       "SRNE" if nom.upper().startswith("SRNE") else
                                       "FELICITY" if nom.upper().startswith("FELICITY") else "MPP"))
    try:
        u = int(cfg.get("unites") or 1)
        UNITES = u if 1 <= u <= 9 else 1
    except ValueError:
        UNITES = 1


def prises():
    """v1.4 : une entree par prise serie branchee (nom fixe by-path si possible), ttyUSB et ttyACM."""
    vues, out = set(), []
    d = "/dev/serial/by-path"
    noms = sorted(os.listdir(d)) if os.path.isdir(d) else []
    noms = [n for n in noms if "usbv" not in n] + [n for n in noms if "usbv" in n]
    for n in noms:
        reel = os.path.realpath(os.path.join(d, n))
        if reel not in vues:
            vues.add(reel)
            out.append(os.path.join(d, n))
    for reel in sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*") + glob.glob("/dev/hidraw*")):   # v1.7b : MPP en USB direct
        if reel not in vues:
            vues.add(reel)
            out.append(reel)
    return out


def identifier(port):
    """v1.4 : MPP (PI30), FELICITY ou SRNE (Modbus), sinon None. Lecture seule."""
    try:
        fd = mp.ouvrir(port)
        time.sleep(0.3)
        r, ok = mp.demander(fd, port, "QPI")
        os.close(fd)
        if ok and r and r.startswith("(PI"):
            return "MPP"
    except OSError:
        pass
    if "hidraw" in port:                               # v1.7b : prise USB directe = PI30 seulement
        return None
    fc.PORT = port
    try:
        fd = fc.ouvrir()
        time.sleep(0.3)
        trouve = None
        for a in range(1, 10):                                # v1.6b : adresses 1 a 9 (SRNE HYP regle sur 2, M)
            if fc.lire(fd, 0x1100, 1, 2, a) is not None:
                trouve = "FELICITY"
                break
            srne = fc.lire(fd, 0x0100, 2, 2, a)
            if srne is not None and 200 <= srne[1] <= 700:   # tension batterie 20-70 V (/10) : garde-fou
                trouve = "SRNE"
                ADR_SRNE[port] = a
                break
            time.sleep(0.05)
        os.close(fd)
    except OSError:
        return None
    return trouve


def serie(port, marque):
    """v1.5 : numero de serie, lecture seule. None si l'appareil n'en donne pas."""
    try:
        if marque == "MPP":
            fd = mp.ouvrir(port)
            time.sleep(0.3)
            r, ok = mp.demander(fd, port, Q_SERIE)
            os.close(fd)
            x = (r or "").strip().lstrip("(").strip()
            return x if ok and len(x) >= 6 and x.isalnum() else None
        if marque == "SRNE":                       # S : registres du numero de serie, a confirmer sur le banc
            fc.PORT = port
            fd = fc.ouvrir()
            time.sleep(0.3)
            r = fc.lire(fd, 0x0035, 20, 2, adresse_srne(port))     # v1.6b
            os.close(fd)
            if r:
                b = b"".join(v.to_bytes(2, "big") for v in r).replace(b"\x00", b"").strip()
                x = b.decode("ascii", "ignore")
                if len(x) >= 6 and all(c.isalnum() or c in "-_/." for c in x):
                    return x
    except OSError:
        pass
    return None


def absents_7j(lus, detectes=()):
    """v1.5c : met a jour DATA/vus.json ; renvoie les noms attendus et absents maintenant.
    v1.7e : vus.json = nom -> {t: derniere lecture, n: nombre de lectures} ; un nom n'est attendu que s'il a ete lu
    au moins VUS_MIN fois (60 min) ou s'il est detecte : les noms de pose (cablage change) ne creent plus d'alerte."""
    p = os.path.join(fc.DATA, "vus.json")
    try:
        vus = json.load(open(p))
    except (OSError, ValueError):
        vus = {}
    vus = {n: (x if isinstance(x, dict) else {"t": x, "n": 0}) for n, x in vus.items()}   # ancien format v1.5c
    maintenant = time.time()
    for n in lus:
        x = vus.get(n) or {"t": maintenant, "n": 0}
        vus[n] = {"t": maintenant, "n": min(int(x.get("n") or 0) + 1, 10 ** 6)}
    vus = {n: x for n, x in vus.items() if maintenant - (x.get("t") or 0) < 7 * 86400}
    try:
        fc.ecrire_json(p, vus)                    # v1.7 : ecriture protegee
    except OSError:
        pass
    return sorted(n for n, x in vus.items() if n not in lus and ((x.get("n") or 0) >= VUS_MIN or n in detectes))


VUS_MIN = 60


def adresses_felicity(port):
    """v1.5d : adresses Modbus 1 a 9 qui repondent sur la prise (lecture seule 0x1100)."""
    if ESCLAVES_CONF:
        return ESCLAVES_CONF
    fc.PORT = port
    vues = []
    try:
        fd = fc.ouvrir()
        time.sleep(0.3)
        for a in range(1, 10):
            if fc.lire(fd, 0x1100, 1, 2, a) is not None:
                vues.append(a)
            time.sleep(0.05)
        os.close(fd)
    except OSError:
        pass
    return vues or [1]


def identites():
    try:
        return json.load(open(os.path.join(fc.DATA, "identites.json")))
    except (OSError, ValueError):
        return {}


def reduire_echo(unites, conv):
    """v1.8c : sur chaque prise Felicity a plusieurs adresses (hors esclaves de envoi.conf), lit le bloc 0x1108 a chaque
    adresse ; si tous les blocs lus sont identiques, c'est un echo -> la premiere adresse seulement. Prudent : en cas de
    doute (une adresse muette, un bloc different, une erreur) rien ne change."""
    if ESCLAVES_CONF:
        return unites, []
    note = []
    for nom, port, marque in conv:
        u = unites.get(port) or []
        if marque != "FELICITY" or len(u) < 2:
            continue
        try:
            r = identite_adresses(port)
        except Exception:
            continue
        emps = [x[1]["emp"] for x in r if isinstance(x[0], int) and isinstance(x[1], dict) and x[0] in u]
        if len(emps) == len([a for a in u if a in (1, 2, 3)]) and len(emps) >= 2 and len(set(emps)) == 1:
            unites[port] = [u[0]]
            note.append("%s:echo->%d" % (nom, u[0]))
    return unites, note


def detecter(forcer=False):
    """v1.4 : detection gardee dans DATA/detection.json ; refaite si les prises changent.
    v1.5 : noms attaches au numero de serie (DATA/identites.json), stables quel que soit le port."""
    global CLES, UNITES_PRISE
    p = os.path.join(fc.DATA, "detection.json")
    liste = prises()
    if not forcer and os.path.exists(p):
        try:
            d = json.load(open(p))
            if d.get("prises") == liste and "cles" in d and "unites" in d and d.get("convertisseurs"):   # v1.7b
                conv = [tuple(c) for c in d["convertisseurs"]]
                if not d.get("echo_v"):                  # v1.8c : verification d'echo une fois par detection
                    d["unites"], d["echo_note"] = reduire_echo(d["unites"], conv)
                    d["echo_v"] = 1
                    try:
                        fc.ecrire_json(p, d)
                    except OSError:
                        pass
                CLES = d["cles"]
                UNITES_PRISE = d["unites"]
                return conv
        except (OSError, ValueError, KeyError):
            pass
    ids = identites()
    conv, cles, unites = [], {}, {}
    for port in liste:
        m = identifier(port)
        if not m:
            continue
        sn = serie(port, m)
        cle = "%s:%s" % (m, sn) if sn else "%s:prise:%s" % (m, port)
        if cle not in ids and not sn:            # sans numero : reprendre le nom d'une prise du meme type debranchee
            libres = [c for c in ids if c.startswith(m + ":prise:") and c.split(":prise:", 1)[1] not in liste
                      and ids[c] not in [x[0] for x in conv]]
            if libres:
                ids[cle] = ids.pop(sorted(libres)[0])
        if cle not in ids:
            pris = set(ids.values())
            k = 1
            while "%s%d" % (m, k) in pris:
                k += 1
            ids[cle] = "%s%d" % (m, k)
        conv.append((ids[cle], port, m))
        cles[port] = cle
        if m == "FELICITY":
            unites[port] = adresses_felicity(port)
        elif m == "SRNE":
            unites[port] = [ADR_SRNE.get(port, 1)]          # v1.6b : adresse gardee pour la lecture
    # v1.7b (relecture contradictoire) : un convertisseur muet au moment d'une detection forcee n'est JAMAIS retire
    # tant que sa prise existe (sinon boitier aveugle pour toujours) ; il reste lu, absent signale, auto-guerison active
    anc = fc.lire_json(p, {}) or {}
    pris_ports = [c[1] for c in conv]
    for c in anc.get("convertisseurs") or []:
        if c[1] in liste and c[1] not in pris_ports and c[0] not in [x[0] for x in conv]:
            conv.append(tuple(c))
            if c[1] in (anc.get("cles") or {}):
                cles[c[1]] = anc["cles"][c[1]]
            if c[1] in (anc.get("unites") or {}):
                unites[c[1]] = anc["unites"][c[1]]
                if c[2] == "SRNE":
                    ADR_SRNE.setdefault(c[1], (anc["unites"][c[1]] or [1])[0])
    conv.sort(key=lambda c: c[0])
    os.makedirs(fc.DATA, exist_ok=True)
    fc.ecrire_json(os.path.join(fc.DATA, "identites.json"), ids)            # v1.7 : ecritures protegees
    unites, note = reduire_echo(unites, conv)                               # v1.8c
    fc.ecrire_json(p, {"horodatage": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "prises": liste,
                       "convertisseurs": conv, "cles": cles, "unites": unites, "echo_v": 1, "echo_note": note})
    CLES, UNITES_PRISE = cles, unites
    return conv


def nombre(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def depuis_qpigs(t):
    q = mp.decoder_qpigs(t)
    if not q:
        return {}
    v = {k: q.get(k) for k in ("reseau_tension_v", "reseau_frequence_hz", "sortie_tension_v", "sortie_frequence_hz",
                                "charge_pct", "batterie_tension_v", "batterie_soc_pct", "temperature_c", "bus_tension_v")}
    v["charge_apparente_va"] = q.get("sortie_apparente_va")
    v["charge_puissance_w"] = q.get("sortie_puissance_w")
    ch, de = q.get("batterie_courant_charge_a") or 0, q.get("batterie_courant_decharge_a") or 0
    v["batterie_courant_a"] = ch - de                                     # + charge, - decharge (C)
    if q.get("batterie_tension_v") is not None:
        v["batterie_puissance_w"] = round(q["batterie_tension_v"] * v["batterie_courant_a"])   # C
    v["pv1_puissance_w"] = q.get("pv_puissance_w")                       # S
    v["pv1_tension_v"] = q.get("pv_tension_v")
    v["etat_bits"] = q.get("etat_bits")
    return {k: x for k, x in v.items() if x is not None}


def depuis_qpgs(t):
    if not t or not t.startswith("(") or t.startswith("(NAK"):
        return None
    xs = t[1:].split()
    if len(xs) < 26:
        return None
    d = dict(zip(QPGS, xs))
    if d.get("parallele") != "1":
        return None                               # unite absente du parallele
    v = {k: nombre(d[k]) for k in ("reseau_tension_v", "sortie_tension_v", "charge_apparente_va", "charge_puissance_w",
                                    "charge_pct", "batterie_tension_v", "batterie_soc_pct", "pv_tension_v", "pv_courant_a")}
    if v["pv_tension_v"] is not None and v["pv_courant_a"] is not None:
        v["pv_w"] = round(v["pv_tension_v"] * v["pv_courant_a"])         # C, S
    v["mode"] = d.get("mode")
    v["defaut"] = d.get("defaut")
    return {k: x for k, x in v.items() if x is not None}


def releve():
    rec = {"site": fc.CODE, "horodatage": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "version": VERSION}
    if CONVERTISSEURS:
        return releve_plusieurs(rec)
    ports = [PORT] if PORT else ["/dev/hidraw0", "/dev/ttyUSB0", "/dev/ttyUSB1"]
    port = next((p for p in ports if os.path.exists(p)), None)
    if not port:
        rec["statut"] = "PORT_INDISPONIBLE"
        return rec
    return lire_port(port, rec, UNITES)


SRNE_TRI = [("pv_total_w", 0x010A, False, 1), ("pv2_tension_v", 0x010F, False, 10),
            ("reseau_l2_tension_v", 0x022A, False, 10), ("reseau_l3_tension_v", 0x022B, False, 10),
            ("sortie_l2_tension_v", 0x022C, False, 10), ("sortie_l3_tension_v", 0x022D, False, 10),
            ("charge_l2_w", 0x0232, False, 1), ("charge_l3_w", 0x0233, False, 1),
            ("charge_l2_va", 0x0234, False, 1), ("charge_l3_va", 0x0235, False, 1),
            ("phase_max_w", 0x020C, False, 1), ("pv_jour_kwh", 0xF02F, False, 10)]     # v1.6, lecture seule
SRNE_BLOCS = ((0x0100, 16), (0x0200, 16), (0x0210, 16), (0x0220, 16), (0x0230, 8), (0xF020, 16), (0xF030, 12))


def srne_valeurs(blocs):
    """v1.6 : decode les blocs SRNE lus (dict adresse -> liste). Separe de la lecture pour le rejeu."""
    def reg(a, signe=False):
        for base, liste in blocs.items():
            if base <= a < base + len(liste):
                x = liste[a - base]
                return x - 0x10000 if signe and x >= 0x8000 else x
        return None
    if reg(0x0100) is None:
        return None
    val = {}
    for nom, a, signe, div in SRNE:
        x = reg(a, signe)
        if x is not None:
            val[nom] = round(x / div, 2) if div != 1 else x
    if val.get("batterie_courant_a") is not None:
        val["batterie_courant_a"] = -val["batterie_courant_a"]    # v1.5a : SRNE negatif en charge (M) -> + = charge
    etat = reg(0x0210)
    if etat is not None:                                          # v1.5a / v1.6 : etat de marche (S)
        val["etat_srne"] = etat
        val["mode_brut"] = {3: "B", 4: "L", 5: "B"}.get(etat, "E%d" % etat)
    pv1 = val.get("pv1_puissance_w") or 0
    tri = {}
    for nom, a, signe, div in SRNE_TRI:
        x = reg(a, signe)
        if x is not None:
            tri[nom] = round(x / div, 2) if div != 1 else x
    pvt = tri.pop("pv_total_w", None)
    val["pv_w"] = pvt if pvt is not None and pvt >= pv1 else pv1
    # v1.7 : SENS DU COURANT. Sur le HYP le registre 0x0102 ne donne pas toujours le sens (M 26/11). Regle physique :
    # sur batterie (mode B), sans reseau, avec moins de solaire que de consommation, la batterie ne peut pas charger
    # -> courant compte en decharge (C). La valeur lue reste dans batterie_courant_lu_a.
    c = val.get("batterie_courant_a")
    if c is not None and c > 0 and val.get("mode_brut") == "B" and (val.get("reseau_tension_v") or 0) < 150 \
            and (val.get("pv_w") or 0) < (val.get("charge_puissance_w") or 0) + 50:
        val["batterie_courant_lu_a"] = c
        val["batterie_courant_a"] = -c
        val["courant_sens"] = "deduit"
    if val.get("batterie_tension_v") is not None and val.get("batterie_courant_a") is not None:
        val["batterie_puissance_w"] = round(val["batterie_tension_v"] * val["batterie_courant_a"])   # C
    for k in ("pv2_tension_v", "pv_jour_kwh"):          # v1.6b : phase_max_w seulement en triphase
        if k in tri:
            val[k] = tri.pop(k)
    for nom, a in (("pv_total_kwh", 0xF038), ("conso_total_kwh", 0xF03A)):
        bas, haut = reg(a), reg(a + 1)
        if bas is not None and haut is not None:
            val[nom] = round((haut * 65536 + bas) / 10, 1)          # mot bas d'abord (M, 24/11)
    # v1.8e : SRNE ASP monophase (banc, M 02/12) : tensions AC aux adresses de phase 3, phase 1 vide.
    # Reconnu par : sortie 0x0216 = 0, sortie L2 0x022C < 100 V et sortie 0x022D > 100 V. Reseau = 0x022B (0 si coupe).
    if not val.get("sortie_tension_v") and (tri.get("sortie_l2_tension_v") or 0) < 100 \
            and (tri.get("sortie_l3_tension_v") or 0) > 100:
        val["sortie_tension_v"] = tri["sortie_l3_tension_v"]
        if not val.get("reseau_tension_v") and tri.get("reseau_l3_tension_v") is not None:
            val["reseau_tension_v"] = tri["reseau_l3_tension_v"]
        val["carte_srne"] = "ASP"
    if (tri.get("sortie_l2_tension_v") or 0) > 100:                 # triphase reel (garde-fou)
        val.update(tri)
        val["triphase"] = 1
        val["charge_l1_w"] = val.get("charge_puissance_w")
        if val["charge_l1_w"] is not None:
            val["charge_puissance_w"] = val["charge_l1_w"] + (tri.get("charge_l2_w") or 0) + (tri.get("charge_l3_w") or 0)   # C
        if val.get("charge_apparente_va") is not None:
            val["charge_l1_va"] = val["charge_apparente_va"]
            val["charge_apparente_va"] = val["charge_l1_va"] + (tri.get("charge_l2_va") or 0) + (tri.get("charge_l3_va") or 0)
    return val


def adresse_srne(port):
    """v1.6b : adresse Modbus du SRNE sur cette prise (detection, sinon cle esclaves de envoi.conf, sinon 1)."""
    return ADR_SRNE.get(port) or (UNITES_PRISE.get(port) or ESCLAVES_CONF or [1])[0]


def lire_srne(port):
    """v1.3 : SRNE en Modbus RTU, fonction 03 uniquement (fc.lire). v1.6 : blocs triphase et compteurs."""
    fc.PORT = port
    try:
        fd = fc.ouvrir()
        blocs = {}
        for a, n in SRNE_BLOCS:
            r = fc.lire(fd, a, n, essais=4 if a in (0x0100, 0x0210) else 1, esclave=adresse_srne(port))   # v1.6b
            if r is not None:
                blocs[a] = r
            time.sleep(0.1)
        os.close(fd)
    except OSError as e:
        return {"statut": "PORT_INDISPONIBLE", "erreur": str(e)}
    val = srne_valeurs(blocs)
    if val is None:
        return {"statut": "CONVERTISSEUR_MUET"}
    return {"statut": "OK", "valeurs": val, "brut": {"%04X" % a: r for a, r in blocs.items()}}    # v1.7 : brut garde


REGL_DIST = "/etc/opti061/reglages_distants.json"   # v1.8b
WIFI_PERIODE_S = 900                                # v1.8b


def reglages_distants():
    """v1.8b : reglages recus du tableau de bord (valides a la reception)."""
    try:
        r = json.load(open(REGL_DIST))
        return r if isinstance(r, dict) else {}
    except (OSError, ValueError):
        return {}


def lire_batteries(txt):
    """v1.8b : « A:1;B:2,3 » -> {"A": [1], "B": [2, 3]} ; None si invalide."""
    out = {}
    for part in str(txt or "").replace(" ", "").split(";"):
        if not part:
            continue
        if ":" not in part:
            return None
        l, inds = part.split(":", 1)
        if l not in ("A", "B", "C", "D") or l in out:
            return None
        try:
            xs = [int(x) for x in inds.split(",") if x]
        except ValueError:
            return None
        if not xs or any(x < 1 or x > 12 for x in xs):
            return None
        out[l] = xs
    return out


def registre_brut(brut, adr):
    """v1.8f : valeur brute d'un registre (hex « 1117 ») dans les blocs gardes d'un Felicity ({bloc: [...]}, ou {esclave: {bloc: [...]}})."""
    if not adr or not isinstance(brut, dict):
        return None
    try:
        a = int(str(adr), 16)
    except ValueError:
        return None
    b = brut
    if b and all(isinstance(x, dict) for x in b.values()):
        b = b[sorted(b)[0]]
    bloc = b.get("%04X" % (a & 0xFFF0))
    if not isinstance(bloc, list) or len(bloc) <= a - (a & 0xFFF0):
        return None
    return bloc[a - (a & 0xFFF0)]


def appliquer_reglages(r):
    """v1.8b : reglages envoyes par le tableau de bord dans la reponse du direct. Seules les cles connues, valeurs
    verifiees ; ecrit seulement si ca change. Retourne un texte court pour le releve."""
    if not isinstance(r, dict):
        return ""
    neuf = {}
    src = str(r.get("soc_source") or "").strip().lower()
    if src and not (src.startswith("ond") and src[3:].isdigit() and 1 <= int(src[3:]) <= 12):
        return "reglages=refuses(soc_source)"
    bat = str(r.get("batteries") or "").strip().upper()
    if bat and lire_batteries(bat) is None:
        return "reglages=refuses(batteries)"
    if r.get("sonde"):                                # v1.8g : plages de registres a sonder (lecture seule)
        if plages_sonde(r.get("sonde")) is None:
            return "reglages=refuses(sonde)"
        neuf["sonde"] = str(r.get("sonde")).strip().upper()
    for k in ("reseau_reg", "reseau_hz_reg"):         # v1.8f : registre Felicity de la tension / frequence reseau (hex)
        x = str(r.get(k) or "").strip().upper()
        if x:
            if not (len(x) == 4 and all(c in "0123456789ABCDEF" for c in x) and 0x1000 <= int(x, 16) <= 0x3FFF):   # v1.8i
                return "reglages=refuses(%s)" % k
            neuf[k] = x
    ins = r.get("installes")                          # v1.8d : nombre installe (comparaison seulement)
    if ins not in (None, ""):
        try:
            ins = int(ins)
        except (TypeError, ValueError):
            return "reglages=refuses(installes)"
        if not 1 <= ins <= 12:
            return "reglages=refuses(installes)"
        neuf["installes"] = ins
    if src:
        neuf["soc_source"] = src
    if bat:
        neuf["batteries"] = bat
    txt_maj = ""
    jeton = str(r.get("maj") or "").strip()            # v1.8h : « mise a jour maintenant » demandee par le tableau de bord
    if jeton:
        if not (8 <= len(jeton) <= 25 and all(c in "0123456789T:-" for c in jeton)):
            return "reglages=refuses(maj)"
        neuf["maj"] = jeton
        if jeton != reglages_distants().get("maj"):
            try:                                      # le verificateur de mises a jour habituel (approbation + empreinte + retour arriere)
                subprocess.Popen(["systemctl", "start", "--no-block", "opti-maj.service"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                txt_maj = " maj=demandee"
            except Exception as e:
                txt_maj = " maj=erreur(%s)" % type(e).__name__
    if neuf == reglages_distants():
        return ""
    os.makedirs(os.path.dirname(REGL_DIST), exist_ok=True)
    fc.ecrire_json(REGL_DIST, neuf)
    return "reglages=mis_a_jour" + txt_maj


def soc_reference(val):
    """v1.8b : ecart entre les % annonces par les convertisseurs, % par batterie et % de reference du site."""
    socs = {i: val["ond%d_soc" % i] for i in range(1, 13) if isinstance(val.get("ond%d_soc" % i), (int, float))}
    if len(socs) >= 2:
        val["soc_ecart_pts"] = round(max(socs.values()) - min(socs.values()), 1)
    R = reglages_distants()
    grp = lire_batteries(R.get("batteries")) if R.get("batteries") else None
    src = R.get("soc_source") or ""
    if grp:
        bats = {}
        for l, inds in sorted(grp.items()):
            xs = [socs[i] for i in inds if i in socs]
            if xs:
                bats[l] = round(sum(xs) / len(xs), 1)
                val["bat_%s_soc" % l.lower()] = bats[l]
        if bats:
            val["batterie_soc_pct"] = min(bats.values())          # alerte sur la batterie la plus basse
        return "batteries " + R.get("batteries")
    if src and int(src[3:]) in socs:
        val["batterie_soc_pct"] = socs[int(src[3:])]
        return "source " + src
    if (val.get("soc_ecart_pts") or 0) > 10:
        a = "ecart de %s points entre les %% batterie des convertisseurs (source du %% a confirmer)" % val["soc_ecart_pts"]
        val["alerte"] = ((val.get("alerte") + " ; ") if val.get("alerte") else "") + a
    return "automatique"


def decoder_ssid(s):
    """v1.8d : iw echappe les octets non imprimables (\\x20 = espace) -> nom reel."""
    try:
        b = re.sub(rb"\\x([0-9a-fA-F]{2})", lambda m: bytes([int(m.group(1), 16)]), s.encode("utf-8"))
        return b.decode("utf-8", "replace").strip()
    except Exception:
        return s


def wifi_connus():
    """v1.8d : noms des Wi-Fi enregistres dans le boitier (wpa_cli ; jamais de mot de passe)."""
    try:
        out = subprocess.run(["wpa_cli", "-i", "wlan0", "list_networks"], capture_output=True, text=True, timeout=8).stdout
    except Exception:
        return []
    noms = []
    for l in out.splitlines()[1:]:
        c = l.split("\t")
        if len(c) >= 2 and c[1]:
            noms.append(decoder_ssid(c[1]))
    return noms


def wifi_alentour():
    """v1.8b : Wi-Fi visibles autour du boitier (nom, signal, canal, securite ; JAMAIS de mot de passe), toutes les
    15 min au plus ; aucun scan si le Wi-Fi du boitier est ouvert. Garde 7 jours, 30 noms au plus."""
    p = p_data("wifi_alentour.json")
    m = fc.lire_json(p, {}) or {}
    if time.time() - (m.get("t") or 0) < WIFI_PERIODE_S:
        return m
    def iw(*a, t=8):
        try:
            return subprocess.run(["iw", "dev", "wlan0"] + list(a), capture_output=True, text=True, timeout=t).stdout or ""
        except Exception:
            return ""
    if "type AP" in iw("info"):
        return m
    lien = iw("link")
    actuel = ""
    for l in lien.splitlines():
        if l.strip().startswith("SSID:"):
            actuel = l.strip()[5:].strip()
    out = iw("scan", t=25)
    if not out:
        time.sleep(2)
        out = iw("scan", t=25)
    vus_now = {}
    blocs, cur = [], None
    for l in out.splitlines():
        x = l.strip()
        if l.startswith("BSS "):
            cur = {"secu": "ouvert"}
            blocs.append(cur)
            continue
        if cur is None:
            continue
        if x.startswith("signal:"):
            try:
                cur["dbm"] = float(x.split()[1])
            except (IndexError, ValueError):
                pass
        elif x.startswith("freq:"):
            try:
                f = int(float(x.split()[1]))
                cur["canal"] = (f - 2407) // 5 if f < 3000 else (f - 5000) // 5
            except (IndexError, ValueError):
                pass
        elif x.startswith("RSN:"):
            cur["secu"] = "WPA2"
        elif x.startswith("WPA:") and cur["secu"] == "ouvert":
            cur["secu"] = "WPA"
        elif x.startswith("SSID:"):
            cur["ssid"] = decoder_ssid(x[5:].strip())   # v1.8d
    for c in blocs:                                   # securite lue apres le nom : on traite le bloc entier
        n = c.get("ssid")
        if n and "\\x00" not in n and "dbm" in c:
            if n not in vus_now or c["dbm"] > vus_now[n]["dbm"]:
                vus_now[n] = c
    maint = time.time()
    vus = m.get("vus") or {}
    for n, c in vus_now.items():
        d = vus.get(n) or {"n": 0}
        d["n"] = d.get("n", 0) + 1
        d["dbm"] = round(c["dbm"])
        d["moy"] = round(c["dbm"] if d["n"] == 1 else 0.8 * d.get("moy", c["dbm"]) + 0.2 * c["dbm"], 1)
        d["max"] = max(d.get("max", -999), round(c["dbm"]))
        d["canal"] = c.get("canal")
        d["secu"] = c["secu"]
        d["vu"] = maint
        vus[n] = d
    for n in list(vus):
        if n not in vus_now:
            vus[n]["dbm"] = None
        if maint - (vus[n].get("vu") or 0) > 7 * 86400:
            del vus[n]
    if len(vus) > 30:
        for n in sorted(vus, key=lambda k: (vus[k].get("vu") or 0, vus[k].get("moy") or -999))[:len(vus) - 30]:
            del vus[n]
    for n in list(vus):                               # v1.8d : anciens noms non decodes (\x20) remplaces
        if "\\x" in n and decoder_ssid(n) != n:
            vus.setdefault(decoder_ssid(n), vus[n])
            del vus[n]
    m = {"t": maint, "actuel": decoder_ssid(actuel), "scans": (m.get("scans") or 0) + 1, "vus": vus, "ok": bool(out),
         "connus": wifi_connus()[:10]}
    try:
        fc.ecrire_json(p, m)
    except OSError:
        pass
    return m


def wifi_pour_diag(m):
    """v1.8b : forme courte pour le diagnostic (10 Wi-Fi les mieux recus en moyenne)."""
    vus = (m or {}).get("vus") or {}
    l = sorted(vus.items(), key=lambda kv: -(kv[1].get("moy") if kv[1].get("moy") is not None else -999))[:10]
    return {"actuel": (m or {}).get("actuel", "")[:32], "scans": (m or {}).get("scans", 0),
            "l": [[n[:24], d.get("dbm"), d.get("moy"), d.get("canal"), d.get("secu"), d.get("n"),
                   1 if n in ((m or {}).get("connus") or []) else 0] for n, d in l],
            "t": round((m or {}).get("t") or 0)}


WIFI_EVTS = "/var/lib/opti-mist/wifi_evenements.json"   # v1.8d : ecrit par wifi_config 1.0n (bascule, preference)
MAJ_JOURNAL = "/var/lib/opti-maj/journal.log"


def derniere_ligne(chemin, motif=None, n=4000):
    try:
        with open(chemin, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - n))
            ls = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""
    ls = [l for l in ls if (motif is None or motif in l)]
    return ls[-1] if ls else ""


def installer_commandes():
    """v1.8d : commandes locales pour le technicien (creees une fois, sans toucher aux autres) :
    optiwifi = Wi-Fi alentour du plus fort au plus faible ; optidiag = autodiagnostic du dernier releve."""
    for nom, opt in (("optiwifi", "--wifi"), ("optidiag", "--autodiag")):
        c = "/usr/local/bin/" + nom
        if not os.path.exists(c):
            try:
                with open(c, "w") as f:
                    f.write("#!/bin/sh\nexec /usr/bin/python3 /opt/opti061/mpp_collect.py %s\n" % opt)
                os.chmod(c, 0o755)
            except OSError:
                pass


def autodiagnostic(rec, s, wifi):
    """v1.8d : le boitier se controle lui-meme. [[point, niveau, texte]] ; niveau 0 ok, 1 attention, 2 defaut.
    Jamais bloquant : un point qui plante est simplement omis."""
    out = []
    v = rec.get("valeurs") or {}
    R = reglages_distants()
    def ajoute(point, niv, txt):
        out.append([point, niv, str(txt)[:90]])
    try:
        ajoute("releve", 0 if rec.get("statut") == "OK" else 2, rec.get("statut") or "?")
    except Exception:
        pass
    try:
        lus = v.get("convertisseurs_lus")
        ins = R.get("installes")
        if ins and lus is not None:
            ajoute("convertisseurs", 0 if lus >= ins else 2, "%s lus / %s installes" % (lus, ins))
        elif lus is not None:
            ajoute("convertisseurs", 1, "%s lus (nombre installe non renseigne)" % lus)
    except Exception:
        pass
    try:
        if wifi and "erreur" not in wifi:
            act = wifi.get("actuel") or ""
            d = (wifi.get("vus") or {}).get(act) or {}
            sig = d.get("moy") if d.get("moy") is not None else d.get("dbm")
            if act and sig is not None:
                ajoute("wifi", 0 if sig > -75 else (1 if sig > -80 else 2), "%s %d dBm" % (act[:24], round(sig)))
            elif not act:
                ajoute("wifi", 1, "pas de Wi-Fi (cable ou Wi-Fi de consultation)")
    except Exception:
        pass
    try:
        e = v.get("soc_ecart_pts")
        if e is not None:
            regle = bool(R.get("soc_source") or R.get("batteries"))
            ajoute("batterie", 0 if (e <= 10 or regle) else 1,
                   "ecart %s pts%s" % (e, " (reglage %s)" % (R.get("soc_source") or R.get("batteries")) if regle else ""))
    except Exception:
        pass
    try:
        l = derniere_ligne(MAJ_JOURNAL)
        if l:
            mauvais = any(x in l for x in ("refus", "retour", "ECHEC", "echec"))
            ajoute("mise_a_jour", 1 if mauvais else 0, l[:90])
    except Exception:
        pass
    try:
        a = subprocess.run(["systemctl", "is-active", "opti-tunnel"], capture_output=True, text=True, timeout=5).stdout.strip()   # v1.8i
        if a != "active":
            a2 = subprocess.run(["systemctl", "is-active", "cloudflared"], capture_output=True, text=True, timeout=5).stdout.strip()
            a = a2 if a2 == "active" else a
        ajoute("tunnel", 0 if a == "active" else 1, a or "absent")
    except Exception:
        pass
    try:
        ajoute("horloge", 0 if rec.get("heure_verifiee") else 1, "synchronisee" if rec.get("heure_verifiee") else "non verifiee")
    except Exception:
        pass
    try:
        c = s.get("cpu_c")
        if c is not None:
            ajoute("temperature", 0 if c < 70 else (1 if c < 80 else 2), "%s C" % c)
    except Exception:
        pass
    try:
        d = s.get("disque_libre_pct")
        if d is not None:
            ajoute("disque", 0 if d >= 20 else (1 if d >= 10 else 2), "%s %% libre" % d)
    except Exception:
        pass
    try:
        ev = fc.lire_json(WIFI_EVTS, []) or []
        if ev:
            x = ev[-1]
            if time.time() - (x.get("t") or 0) < 6 * 3600:
                ajoute("wifi_evt", 0 if x.get("ok") else 1, "%s %s -> %s (%s)" % (
                    x.get("type", "?"), (x.get("de") or "?")[:20], (x.get("vers") or "?")[:20], "ok" if x.get("ok") else "echec"))
    except Exception:
        pass
    return out


def releve_plusieurs(rec, deja=False):
    """v1.2 : un cable par convertisseur ; chacun lu seul, puis additionne."""
    global CONVERTISSEURS
    if AUTO and not deja:                         # v1.5 : les MPP sont-ils toujours sur la meme prise ?
        for nom, port, marque in CONVERTISSEURS:
            if marque == "MPP" and os.path.exists(port) and not CLES.get(port, "").startswith("MPP:prise:"):
                sn = serie(port, "MPP")
                if sn and CLES.get(port) != "MPP:" + sn:
                    CONVERTISSEURS = detecter(forcer=True)
                    rec["detection"] = "refaite (cables echanges)"
                    break
    par, statuts, bruts = {}, {}, {}
    for nom, port, marque in CONVERTISSEURS:
        if not os.path.exists(port):
            r = {"statut": "PORT_INDISPONIBLE"}
        elif marque == "SRNE":
            r = lire_srne(port)                   # v1.3
        elif marque == "FELICITY":
            fc.PORT, fc.ESCLAVES = port, UNITES_PRISE.get(port) or ESCLAVES_CONF or [1]   # v1.4 ; v1.5d : toutes les unites
            r = FC_RELEVE()
        else:
            r = lire_port(port, {}, 1)
        statuts[nom] = r["statut"]
        if r.get("brut"):
            bruts[nom] = r["brut"]                # v1.7 : registres / reponses brutes gardes (releve complet)
        if r["statut"] == "OK":
            par[nom] = r["valeurs"]
        else:
            par[nom] = {"statut": r["statut"]}
    ok = [c[0] for c in CONVERTISSEURS if statuts[c[0]] == "OK"]
    try:                                          # v1.8f : registre reseau choisi a distance (Felicity triphases)
        RR = reglages_distants()
        for nom, port, marque in CONVERTISSEURS:
            if marque != "FELICITY" or nom not in ok or not bruts.get(nom):
                continue
            for k, cle, div in (("reseau_reg", "reseau_tension_v", 10.0), ("reseau_hz_reg", "reseau_frequence_hz", 100.0)):
                x = registre_brut(bruts[nom], RR.get(k))
                if x is None and RR.get(k):           # v1.8i : registre hors des blocs lus -> lu seul (lecture seule)
                    x = lire_registre_seul(port, RR.get(k))
                if x is not None:
                    par[nom][cle] = round(x / div, 2)
    except Exception:
        pass
    marque_det = os.path.join(fc.RUN, "detection_muet")   # v1.7a : au plus une detection toutes les 10 min
    try:
        recent = time.time() - os.path.getmtime(marque_det) < 600
    except OSError:
        recent = False
    if AUTO and not deja and not recent and time.time() - T0 < 30 and any(statuts[c[0]] != "OK" and os.path.exists(c[1]) for c in CONVERTISSEURS):
        try:
            os.makedirs(fc.RUN, exist_ok=True)
            open(marque_det, "w").close()
        except OSError:
            pass
        avant = list(CONVERTISSEURS)              # v1.5 : un muet sur une prise presente -> nouvelle detection
        CONVERTISSEURS = detecter(forcer=True)
        if CONVERTISSEURS != avant:
            rec["detection"] = "refaite (convertisseur muet)"
            return releve_plusieurs(rec, deja=True)
    rec["par_convertisseur"] = par
    rec["statuts"] = statuts
    if bruts:
        rec["brut_par_convertisseur"] = bruts
    if not ok:
        rec["statut"] = "CONVERTISSEUR_MUET" if any(s == "CONVERTISSEUR_MUET" for s in statuts.values()) else "PORT_INDISPONIBLE"
        return rec
    # v1.4 : batterie et reseau pris sur le chargeur (declare, sinon deduit : plus de solaire / courant de charge)
    if CHARGEUR in ok:
        chg, source = CHARGEUR, "declare"
    else:
        chg = max(ok, key=lambda n: ((par[n].get("pv_w") or 0), (par[n].get("batterie_courant_a") or 0)))
        source = "deduit"
    ref = par[chg]
    val = {k: ref[k] for k in ("reseau_tension_v", "reseau_frequence_hz", "sortie_tension_v", "sortie_frequence_hz",
                               "batterie_tension_v", "batterie_soc_pct", "mode_brut") if k in ref}
    if (val.get("reseau_tension_v") or 0) < 150:  # v1.8f : reseau present si UNE phase le voit (la nuit le chargeur deduit est arbitraire)
        vus = [n for n in ok if (par[n].get("reseau_tension_v") or 0) >= 150]
        if vus:
            m = max(vus, key=lambda n: par[n]["reseau_tension_v"])
            val["reseau_tension_v"] = par[m]["reseau_tension_v"]
            if par[m].get("reseau_frequence_hz") is not None:
                val["reseau_frequence_hz"] = par[m]["reseau_frequence_hz"]
    for k in ("pv_w", "charge_puissance_w", "charge_apparente_va", "batterie_courant_a", "batterie_puissance_w"):
        xs = [par[n][k] for n in ok if par[n].get(k) is not None]
        if xs:
            val[k] = round(sum(xs), 1)            # C
    val["avertissements"] = " ".join("%s:%s" % (n, par[n].get("avertissements", "")) for n in ok)
    val["temperature_c"] = max([par[n]["temperature_c"] for n in ok if par[n].get("temperature_c") is not None] or [0]) or None
    val["chargeur"], val["chargeur_source"] = chg, source
    if CHARGEUR:
        autres = [n for n in ok if n != CHARGEUR and (par[n].get("batterie_courant_a") or 0) > 1 and (par[n].get("pv_w") or 0) > 50]
        if autres:
            val["alerte"] = "charge par un convertisseur non chargeur : " + ", ".join(autres)
    # v1.7h (GO S.S. 29/11 02h59, OPTI-112 : « 3/9 lus, 6 absents » faux) : un Felicity repond sur PLUSIEURS adresses
    # Modbus (1/2/3 vues sur chaque prise a OPTI-112) -> la detection le comptait 3 fois. Desormais une prise Felicity
    # compte les unites REELLEMENT lues (dedoublonnees par le lecteur Felicity), 1 si elle est muette ; la cle
    # esclaves de envoi.conf reste prioritaire (vraies unites en parallele sur une meme prise, ex. Katiana).
    fel = [tuple(UNITES_PRISE.get(c[1]) or ()) for c in CONVERTISSEURS if c[2] == "FELICITY"]
    echo = len(fel) >= 2 and len(set(fel)) == 1 and len(fel[0]) > 1     # v1.7j : OPTI-112, 3 prises voient 1/2/3

    def unit(c):
        if c[2] != "FELICITY":
            return 1
        if echo:
            return 1
        if ESCLAVES_CONF:
            return len(ESCLAVES_CONF)
        return (par.get(c[0]) or {}).get("convertisseurs_lus") or 1 if c[0] in ok else 1
    val["convertisseurs_lus"] = sum(((par[c[0]].get("convertisseurs_lus") or 1) if c[2] == "FELICITY" else 1)
                                    for c in CONVERTISSEURS if c[0] in ok)
    val["convertisseurs_attendus"] = sum(unit(c) for c in CONVERTISSEURS)
    if AUTO:                                      # v1.5c : qui manque par rapport aux 7 derniers jours ?
        absents = absents_7j(ok, [c[0] for c in CONVERTISSEURS])
        if absents:
            val["absents"] = ", ".join(absents)
            val["alerte"] = ((val.get("alerte") + " ; ") if val.get("alerte") else "") + \
                "convertisseur absent : " + ", ".join(absents)
        val["convertisseurs_attendus"] = (ATTENDUS if ATTENDUS and not echo else 0) or (val["convertisseurs_attendus"] + len(absents))
    # v1.7g (GO S.S. 28/11 20h25, vue par phase) : detail de chaque convertisseur lu, dans l'ordre des noms
    # (FELICITY1, FELICITY2...) -> ond1..ond12 du direct (Boitiers.gs les accepte deja : _w, _v, _dc_w).
    # ondN_w = puissance de sortie (M), ondN_v = tension de sortie (M), ondN_dc_w = solaire (M ou C selon modele),
    # ondN_soc = % batterie annonce par ce convertisseur (M, pour l'alerte d'ecart). L'intensite est calculee a l'ecran (C).
    for i, n in enumerate(sorted(ok)[:12], 1):
        c = par.get(n) or {}
        for src, dst in (("charge_puissance_w", "w"), ("sortie_tension_v", "v"), ("pv_w", "dc_w"),
                         ("batterie_soc_pct", "soc"), ("charge_apparente_va", "va")):
            if isinstance(c.get(src), (int, float)):
                val["ond%d_%s" % (i, dst)] = c[src]
    try:                                          # v1.8b : % batterie de reference (jamais bloquant)
        rec["soc_reference"] = soc_reference(val)
    except Exception as e:
        rec["soc_reference"] = "erreur %s" % type(e).__name__
    rec["statut"] = "OK"
    rec["valeurs"] = {k: x for k, x in val.items() if x is not None}
    return rec


def lire_port(port, rec, unites):
    brut, ctrl = {}, {}
    try:
        fd = mp.ouvrir(port)
        time.sleep(0.3)
        qs = list(QUESTIONS) + (["QPGS%d" % i for i in range(unites)] if unites > 1 else [])
        for q in qs:
            r, ok = mp.demander(fd, port, q)
            if r is not None:
                brut[q], ctrl[q] = r, bool(ok)
            time.sleep(0.15)
        os.close(fd)
    except OSError as e:
        rec["statut"] = "PORT_INDISPONIBLE"
        rec["erreur"] = str(e)
        return rec
    if not ctrl.get("QPIGS"):
        rec["statut"] = "CONVERTISSEUR_MUET"
        rec["brut"] = brut
        return rec
    val = depuis_qpigs(brut["QPIGS"])
    m = brut.get("QMOD", "") if ctrl.get("QMOD") else ""          # v1.7b : seulement si la trame est controlee
    val["mode_brut"] = m[1:2] if m.startswith("(") and not m.startswith("(NAK") else ""
    q2 = brut.get("QPIGS2", "")
    if q2.startswith("(") and not q2.startswith("(NAK"):
        xs = q2[1:].split()
        if len(xs) >= 3:
            val["pv2_tension_v"], val["pv2_puissance_w"] = nombre(xs[1]), nombre(xs[2])   # S
    for i in ("1", "2"):                          # v1.5b : pas de solaire sans tension aux panneaux
        if (val.get("pv%s_puissance_w" % i) or 0) > 0 and (val.get("pv%s_tension_v" % i) or 0) < 30:
            val["pv%s_brut_w" % i] = val["pv%s_puissance_w" % i]
            val["pv%s_puissance_w" % i] = 0
    val["pv_w"] = round((val.get("pv1_puissance_w") or 0) + (val.get("pv2_puissance_w") or 0))
    w = brut.get("QPIWS", "") if ctrl.get("QPIWS") else ""
    if w.startswith("(") and not w.startswith("(NAK"):
        val["avertissements"] = w[1:]                 # v1.7b : absent si trame abimee (pas de faux evenement)
    if unites > 1:
        par = {}
        for i in range(unites):
            u = depuis_qpgs(brut.get("QPGS%d" % i))
            if u:
                par[str(i + 1)] = u
        val["convertisseurs_lus"] = len(par)
        val["convertisseurs_attendus"] = unites
        if par:
            for k in ("pv_w", "charge_puissance_w", "charge_apparente_va"):
                xs = [u[k] for u in par.values() if u.get(k) is not None]
                if xs:
                    val[k] = round(sum(xs))
            rec["par_convertisseur"] = par
    rec["brut"] = brut
    rec["controle"] = ctrl
    rec["statut"] = "OK"
    rec["valeurs"] = val
    return rec


# ---------------------------------------------------------------------------------------------------------------
# v1.7 (27/11) : MESURE CHAQUE MINUTE, EVENEMENTS DATES, ENERGIE CALCULEE, SANTE, MEMOIRE DES CONVERTISSEURS
# Le minuteur lance ce fichier chaque minute ; la cadence reelle se regle dans envoi.conf (sans toucher au boitier) :
#   mesure_s = 60        (secondes entre deux mesures ; 60 a 900)
#   complet_min = 5      (minutes entre deux releves complets : disque, direct, rattrapage horaire ; 5 a 60)
# Chaque minute : mesure, evenements, energie, ligne courte en memoire vive (/run, pas d'usure du disque).
# Tous les 5 min : lignes de la periode ecrites sur le disque d'un coup, releve complet (avec les reponses brutes),
#   sante du boitier, envoi direct (avec les evenements non encore accuses), historique horaire.
# Une fois par jour : lecture seule de la memoire des convertisseurs (journal des defauts et reglages SRNE,
#   reglages et drapeaux MPP), gardee brute ; un changement produit un evenement.
# ---------------------------------------------------------------------------------------------------------------
MESURE_S, COMPLET_S = 60, 300
T0 = time.time()                                  # v1.7b : debut du cycle (budget de temps)
ETAT_RAM = os.path.join(fc.RUN, "etat.json")
MINUTES_RAM = os.path.join(fc.RUN, "minutes.jsonl")
MPP_MEMOIRE = ("QPIRI", "QFLAG", "QVFW", "QBEQI", "QMCHGCR", "QMUCHGCR")   # v1.9a : choix de courants (questions)
for _q in MPP_MEMOIRE:
    assert _q.startswith("Q"), _q                # interrogation seulement
SRNE_MEMOIRE = ((0xF800, 32), (0xF820, 32), (0xF840, 32), (0xF860, 32), (0xE000, 16), (0xE010, 16), (0xE020, 16),
                (0xE200, 16), (0xE210, 16))   # v1.9b : 16 au plus ;                                  # v1.9a : reglages onduleur (priorites, courants), fonction 03
TYPES_EVENEMENTS = ("demarrage_boitier", "heure_synchronisee", "coupure_reseau", "retour_reseau", "changement_mode",
                    "avertissement", "convertisseur_absent", "convertisseur_retour", "detection_refaite",
                    "journal_defauts", "reglages_modifies", "temperature_boitier", "disque_presque_plein",
                    "usb_reinitialise", "redemarrage_auto", "reseau_perdu")                     # v1.7a / v1.7b


def p_data(n):
    return os.path.join(fc.DATA, n)


def regler_cadence():
    global MESURE_S, COMPLET_S
    cfg = fc.lire_envoi_brut()
    try:
        MESURE_S = min(900, max(60, int(cfg.get("mesure_s") or 60)))
    except ValueError:
        MESURE_S = 60
    try:
        COMPLET_S = 60 * min(60, max(5, int(cfg.get("complet_min") or 5)))
    except ValueError:
        COMPLET_S = 300


def cpu_c():
    t = []
    for f in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            t.append(int(open(f).read().strip()) / 1000.0)
        except (OSError, ValueError):
            pass
    return round(max(t), 1) if t else None


def sante(t0):
    s = {"version": VERSION, "boot": fc.boot_id()[:8], "uptime_s": fc.uptime_s(), "cpu_c": cpu_c(),
         "duree_mesure_s": round(time.time() - t0, 1)}
    try:
        st = os.statvfs(fc.DATA)
        s["disque_libre_mo"] = round(st.f_bavail * st.f_frsize / 1048576)
        s["disque_libre_pct"] = round(100.0 * st.f_bavail / st.f_blocks, 1)
    except OSError:
        pass
    try:
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable:"):
                s["ram_libre_mo"] = round(int(l.split()[1]) / 1024)
        s["charge_1m"] = round(os.getloadavg()[0], 2)
    except (OSError, ValueError):
        pass
    d = fc.lire_json(p_data("demarrages.json"), []) or []
    s["demarrages_total"] = len(d)
    s["banc"] = 1 if os.path.exists(p_data("BANC")) else 0
    s["chien_de_garde"] = 1 if os.path.exists("/etc/systemd/system.conf.d/opti-watchdog.conf") and \
        os.path.exists("/dev/watchdog") else 0
    return {k: v for k, v in s.items() if v is not None}


def evenement_seq():
    """Plus grand numero d'evenement deja ecrit (fin du fichier : un arret brutal ne cree pas de doublon)."""
    p = p_data("evenements.jsonl")
    try:
        with open(p, "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 65536))
            lignes = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return 0
    m = 0
    for l in lignes:
        try:
            m = max(m, int(json.loads(l)["id"]))
        except Exception:
            pass
    return m


def ecrire_evenements(evs, rec, etat):
    """Evenements ecrits tout de suite sur le disque (rares, importants)."""
    if not evs:
        return []
    seq = max(etat.get("seq") or 0, evenement_seq())          # v1.7b : pas de doublon apres cycle interrompu
    out = []
    for e in evs:
        seq += 1
        x = {"id": seq, "t": rec["horodatage"], "hv": rec.get("heure_verifiee", 1), "boot": rec.get("boot"),
             "up": rec.get("uptime_s"), "site": fc.CODE}
        x.update(e)
        out.append(x)
    etat["seq"] = seq
    try:
        fc.ajouter_lignes(p_data("evenements.jsonl"), [json.dumps(x, ensure_ascii=True) for x in out])
    except OSError:
        pass
    return out


def a_envoyer_evenements(n=20):
    """Les plus anciens evenements non encore accuses par le tableau de bord (aucun ne se perd)."""
    ack = (fc.lire_json(p_data("evenements_ack.json"), {}) or {}).get("id", 0)
    p = p_data("evenements.jsonl")
    if not os.path.exists(p):
        return []
    out = []
    try:
        for l in open(p, encoding="utf-8", errors="replace"):
            try:
                e = json.loads(l)
            except ValueError:
                continue
            if int(e.get("id", 0)) > ack:
                out.append(e)
                if len(out) >= n:
                    break
    except OSError:
        pass
    return out


def accuser_evenements():
    """Le tableau de bord renvoie evenements_recus = dernier numero garde (a venir cote serveur)."""
    try:
        n = int(fc.REPONSE_DIRECT.get("evenements_recus") or 0)
    except (TypeError, ValueError):
        return
    ack = (fc.lire_json(p_data("evenements_ack.json"), {}) or {}).get("id", 0)
    if n > ack:
        fc.ecrire_json(p_data("evenements_ack.json"), {"id": n})


def par_conv(rec):
    if rec.get("par_convertisseur") and CONVERTISSEURS:
        return rec["par_convertisseur"]
    if rec.get("statut") == "OK":
        return {"principal": rec.get("valeurs") or {}}
    return {"principal": {"statut": rec.get("statut")}}


def resume(v):
    return {"ok": 0 if v.get("statut") else 1,
            "reseau": 1 if (v.get("reseau_tension_v") or 0) > 150 else 0,
            "mode": v.get("mode_brut"), "avert": v.get("avertissements")}


def detecter_evenements(rec, etat, premier):
    evs = []
    if premier:
        avant = fc.lire_json(p_data("dernier.json"), {}) or {}
        evs.append({"type": "demarrage_boitier", "version": VERSION, "dernier_releve_avant": avant.get("horodatage")})
    if rec.get("heure_verifiee") and not etat.get("hv_vu"):
        etat["hv_vu"] = 1
        if not premier or rec.get("uptime_s", 0) > 300:
            evs.append({"type": "heure_synchronisee"})
    if rec.get("detection"):
        evs.append({"type": "detection_refaite", "raison": rec["detection"]})
    anc = {k: dict(x) for k, x in (etat.get("conv") or {}).items()}
    nouv = {}
    for nom, v in par_conv(rec).items():
        r = resume(v)
        a = anc.get(nom)
        if a and r["ok"]:                             # v1.7b : reponse abimee (pas de mode / d'avertissement valide)
            if not r["mode"]:
                r["mode"] = a.get("mode")
            if r["avert"] is None:
                r["avert"] = a.get("avert")
        nouv[nom] = r
        if not a:
            continue
        if not r["ok"]:                               # v1.7c : un absent garde ses dernieres valeurs valides
            nouv[nom] = dict(a, ok=0)
        pa = {"conv": nom}
        if premier:
            pa["pendant_arret"] = 1               # changement survenu boitier eteint (heure exacte inconnue)
        if a["ok"] and not r["ok"]:
            evs.append(dict(pa, type="convertisseur_absent", statut=v.get("statut")))
            continue
        if not r["ok"]:
            continue
        if not a["ok"]:
            evs.append(dict(pa, type="convertisseur_retour"))
            if a.get("reseau") is None:               # aucun etat valide connu avant l'absence : rien a comparer
                continue
            pa["pendant_absence"] = 1             # v1.7c : survenu pendant l'absence (heure exacte inconnue)
        if a["reseau"] and not r["reseau"]:
            evs.append(dict(pa, type="coupure_reseau", tension_v=v.get("reseau_tension_v")))
        elif r["reseau"] and not a["reseau"]:
            evs.append(dict(pa, type="retour_reseau", tension_v=v.get("reseau_tension_v")))
        if a["mode"] != r["mode"] and r["mode"]:
            evs.append(dict(pa, type="changement_mode", avant=a["mode"], apres=r["mode"]))
        if (a["avert"] or "") != (r["avert"] or "") and r["avert"] is not None:
            evs.append(dict(pa, type="avertissement", avant=a["avert"], apres=r["avert"]))
    for nom in anc:
        if nom not in nouv and anc[nom].get("ok"):
            evs.append({"type": "convertisseur_absent", "conv": nom, "statut": "plus_detecte"})
            anc[nom]["ok"] = 0                        # v1.7b : une seule fois (et non chaque minute)
    etat["conv"] = dict(anc, **nouv) if not premier else nouv
    return evs


def integrer(rec, etat):
    """Energie calculee minute par minute (C) : solaire, consommation, charge et decharge batterie. Un intervalle
    de plus de 6 min (boitier eteint, releve manque) n'est pas compte : jamais d'energie inventee."""
    if rec.get("statut") != "OK":
        etat.pop("e_up", None)
        return
    v = rec["valeurs"]
    w = {"pv_kwh": v.get("pv_w"), "charge_kwh": v.get("charge_puissance_w")}
    b = v.get("batterie_puissance_w")
    if b is not None:
        w["batt_charge_kwh"], w["batt_decharge_kwh"] = max(0, b), max(0, -b)
    up = rec.get("uptime_s") or 0
    jour = rec["horodatage"][:10] if rec.get("heure_verifiee") else "nv-" + (rec.get("boot") or "")[:8]
    E = etat.setdefault("energie", {})
    if jour not in E:
        E[jour] = (fc.lire_json(p_data("energie.json"), {}) or {}).get(jour) or {}
    d = E[jour]
    pu, pw = etat.get("e_up"), etat.get("e_w") or {}
    if pu is not None and 0 < up - pu <= 360:
        h = (up - pu) / 3600.0
        for k, x in w.items():
            if x is not None and pw.get(k) is not None:
                d[k] = round(d.get(k, 0) + (x + pw[k]) / 2.0 * h / 1000.0, 4)
        d["minutes"] = round(d.get("minutes", 0) + (up - pu) / 60.0, 1)
    etat["e_up"], etat["e_w"] = up, w
    for j in sorted(E)[:-3]:
        E.pop(j, None)
    v["energie_jour"] = {k: round(x, 3) for k, x in d.items()}


def reporter_energie_nv(rec, etat):
    """v1.7b : energie comptee avant la synchronisation de l'heure -> ajoutee au jour reel (C)."""
    E = etat.get("energie") or {}
    k = "nv-" + (rec.get("boot") or "")[:8]
    if k in E and rec.get("heure_verifiee"):
        j = E.setdefault(rec["horodatage"][:10], {})
        for x, y in E.pop(k).items():
            j[x] = round(j.get(x, 0) + y, 4)


def sauver_energie(etat):
    p = p_data("energie.json")
    tout = fc.lire_json(p, {}) or {}
    tout.update(etat.get("energie") or {})
    garde = sorted(k for k in tout if k[:2] == "20")[-730:]
    tout = {k: tout[k] for k in tout if k in garde or (k.startswith("nv-") and k in (etat.get("energie") or {}))}
    fc.ecrire_json(p, tout, None)


def memoire_du_jour(rec, etat):
    """Lecture seule, une fois par HEURE (v1.9a, etait une fois par jour) : journal des defauts / reglages SRNE,
    reglages / drapeaux MPP. Les reglages decodes (reglages_dec) partent avec la sante (sante.reglages)."""
    jour = rec["horodatage"][:13] if rec.get("heure_verifiee") else "boot-" + (rec.get("boot") or "")[:8]
    if etat.get("memoire_jour") == jour or time.time() - T0 > 30:     # v1.7b : budget de temps du cycle
        return []
    etat["memoire_jour"] = jour
    evs = []
    os.makedirs(p_data("memoire"), exist_ok=True)
    for nom, port, marque in CONVERTISSEURS:
        if not os.path.exists(port) or marque not in ("SRNE", "MPP", "FELICITY"):
            continue
        brut = {}
        try:
            if marque == "SRNE":
                fc.PORT = port
                fd = fc.ouvrir()
                time.sleep(0.3)
                for a, n in SRNE_MEMOIRE:
                    r = fc.lire(fd, a, n, essais=2, esclave=adresse_srne(port))
                    if r is not None:
                        brut["%04X" % a] = r
                    time.sleep(0.1)
                os.close(fd)
            elif marque == "FELICITY":                    # v1.9e
                if not (rd and hasattr(rd, "FELICITY_BLOCS")):
                    continue
                fc.PORT = port
                fd = fc.ouvrir()
                time.sleep(0.3)
                for a in rd.FELICITY_BLOCS:
                    r = fc.lire(fd, a, 16, 1, 1)
                    if r is not None:
                        brut["%04X" % a] = list(r)
                    time.sleep(0.05)
                os.close(fd)
            else:
                fd = mp.ouvrir(port)
                time.sleep(0.3)
                for q in MPP_MEMOIRE:
                    r, ok = mp.demander(fd, port, q)
                    if r is not None and ok:
                        brut[q] = r
                    time.sleep(0.15)
                os.close(fd)
        except OSError:
            continue
        if not brut:
            continue
        p = p_data("memoire/%s.json" % nom)
        anc = (fc.lire_json(p, {}) or {}).get("brut") or {}
        if anc:
            if marque == "FELICITY":                      # v1.9e : seulement les registres dont le sens est connu
                ch = ["%04X:%s>%s" % (int(k, 16) + i, anc[k][i], v[i]) for k, v in brut.items() if k in anc
                      for i in range(min(len(v), len(anc[k]))) if v[i] != anc[k][i] and int(k, 16) + i in rd.FELICITY_R]
                if ch:
                    evs.append({"type": "reglages_modifies", "conv": nom, "changes": ch[:20]})
            elif marque == "SRNE":
                vieux = set(tuple(x) for x in journal_srne(anc))
                neufs = [x for x in journal_srne(brut) if tuple(x) not in vieux]
                if neufs:
                    evs.append({"type": "journal_defauts", "conv": nom, "nouveaux": neufs[:8]})
                reg = [(k, i, anc[k][i], v[i]) for k, v in brut.items() if k.startswith("E") and k in anc
                       for i in range(min(len(v), len(anc[k]))) if v[i] != anc[k][i]]
                if reg:
                    evs.append({"type": "reglages_modifies", "conv": nom,
                                "changes": ["%04X:%s>%s" % (int(k, 16) + i, a, b) for k, i, a, b in reg[:20]]})
            else:
                ch = [q for q in brut if q in anc and brut[q] != anc[q] and q != "QBEQI"]
                if ch:
                    evs.append({"type": "reglages_modifies", "conv": nom,
                                "changes": ["%s:%s>%s" % (q, anc[q], brut[q]) for q in ch]})
        fc.ecrire_json(p, {"horodatage": rec["horodatage"], "heure_verifiee": rec.get("heure_verifiee"),
                           "marque": marque, "brut": brut})
        try:                                              # v1.9a : reglages decodes pour le tableau de bord (jamais bloquant)
            dec, inconnus = rd.decoder(marque, brut) if rd else ({}, ["reglages_dec.py absent"])
            REGLAGES_LUS[nom] = {"marque": marque, "horodatage": rec["horodatage"], "reglages": dec,
                                 "non_reconnus": inconnus, "brut": brut,
                                 "modifiables": rg.modifiables(marque, dec) if rg else {},   # v1.9d
                                 "empreinte": "%08x" % (zlib.crc32(json.dumps(brut, sort_keys=True).encode()) & 0xffffffff)}
        except Exception as e:
            REGLAGES_LUS[nom] = {"marque": marque, "erreur": type(e).__name__}
    return evs


def journal_srne(brut):
    """Journal SRNE 0xF800-0xF87F : 8 fiches de 16 registres ; on garde les fiches non vides, brutes."""
    regs = []
    for a in ("F800", "F820", "F840", "F860"):
        regs += brut.get(a) or [None] * 32
    out = []
    for i in range(0, len(regs), 16):
        f = regs[i:i + 16]
        if None not in f and any(f):
            out.append(f)
    return out


# v1.7a (27/11, veille forums : port USB des Voltronic qui se reinitialise et que la carte abandonne ; chien de garde
# H6 non fiable sur certaines cartes) : AUTO-GUERISON. Aucune commande n'est envoyee au convertisseur.
MUET_RESET_MIN, MUET_REDEMARRAGE_MIN, REDEMARRAGE_ECART_H = 5, 30, 6


def usb_parent(port):
    """Dossier sysfs du peripherique USB derriere une prise serie (/dev/ttyUSBx, ttyACMx, hidrawx, by-path)."""
    try:
        reel = os.path.basename(os.path.realpath(port))
    except OSError:
        return None
    for classe in ("tty", "hidraw"):
        d = "/sys/class/%s/%s/device" % (classe, reel)
        if os.path.exists(d):
            d = os.path.realpath(d)
            while d and d != "/" and not (os.path.exists(os.path.join(d, "authorized"))
                                          and os.path.exists(os.path.join(d, "idVendor"))):
                d = os.path.dirname(d)
            return d if d and d != "/" else None
    return None


def reinitialiser_usb(port):
    """Debranche puis rebranche la prise USB par logiciel (cote boitier, sysfs authorized 0 -> 1)."""
    d = usb_parent(port)
    if not d:
        return "prise USB introuvable"
    try:
        with open(os.path.join(d, "authorized"), "w") as f:
            f.write("0")
        time.sleep(2)
        with open(os.path.join(d, "authorized"), "w") as f:
            f.write("1")
        time.sleep(3)
        return "ok"
    except OSError as e:
        return "echec %s" % e.__class__.__name__


DIAG_PERIODE_S = 1800


def _lire_sys(d, f):
    try:
        return open(os.path.join(d, f)).read().strip()[:40]
    except (OSError, TypeError):
        return None


def _essai_brut(port, baud, trame, attente):
    """v1.7d : envoie une trame de LECTURE et renvoie les octets recus (au plus 48). Jamais d'ecriture de reglage."""
    import termios, tty, select
    fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    try:
        tty.setraw(fd)
        a = termios.tcgetattr(fd)
        a[4] = a[5] = {2400: termios.B2400, 9600: termios.B9600, 19200: termios.B19200}[baud]
        a[2] = (a[2] & ~(termios.PARENB | termios.CSTOPB | termios.CSIZE)) | termios.CS8 | termios.CLOCAL | termios.CREAD
        termios.tcsetattr(fd, termios.TCSANOW, a)
        termios.tcflush(fd, termios.TCIOFLUSH)
        os.write(fd, trame)
        buf, fin = b"", time.time() + attente
        while time.time() < fin and len(buf) < 48:
            if select.select([fd], [], [], 0.05)[0]:
                try:
                    buf += os.read(fd, 64)
                except BlockingIOError:
                    pass
        return buf[:48]
    finally:
        os.close(fd)


def plages_sonde(txt):
    """v1.8g : « 1160-11FF,2100-213F » → [(0x1160, 0x11FF), ...] ; au plus 4 plages et 512 registres, alignees sur 16. None si invalide."""
    out, total = [], 0
    for m in [x.strip() for x in str(txt or "").upper().split(",") if x.strip()][:4]:
        try:
            a, b = [int(y, 16) for y in m.split("-")]
        except ValueError:
            return None
        a &= 0xFFF0
        if not (0x1000 <= a <= b <= 0x3FFF) or b - a > 0x1FF:
            return None
        out.append((a, b))
        total += b - a + 1
    return out if out and total <= 512 else None


def lire_registre_seul(port, adr):
    """v1.8i : LECTURE SEULE (fonction 03) d'un registre Felicity (hex « 1165 », 0x1000-0x3FFF), esclave 1, un essai. None si refuse."""
    try:
        a = int(str(adr), 16)
    except ValueError:
        return None
    if not 0x1000 <= a <= 0x3FFF:
        return None
    try:
        fc.PORT = port
        fd = fc.ouvrir()
        try:
            time.sleep(0.2)
            r = fc.lire(fd, a, 1, 1, 1)
        finally:
            os.close(fd)
        return list(r)[0] if r else None
    except (OSError, IndexError, TypeError):
        return None


SONDE_AUTO = "1160-118F,1200-121F,2110-215F"      # v1.8i : plages lues si le reseau reste a 0 V 24 h (160 registres)
RESEAU_ZERO_S = 24 * 3600


def suivre_reseau_zero(rec, etat, maint=None):
    """v1.8i : duree (s) depuis laquelle le reseau du site lu par les Felicity reste <= 50 V ; 0 si present ou non lu."""
    maint = time.time() if maint is None else maint
    v = rec.get("valeurs") or {}
    rt = v.get("reseau_tension_v")
    felicity = any(c[2] == "FELICITY" for c in (CONVERTISSEURS or []))
    if not felicity or rt is None or rt > 50:
        etat.pop("r0_depuis", None)
        return 0
    etat.setdefault("r0_depuis", maint)
    return maint - etat["r0_depuis"]


def sonde_registres(txt):
    """v1.8g (GO S.S. 22/12 08h52) : LECTURE SEULE (fonction 03) de plages de registres choisies a distance sur chaque
    Felicity, esclave 1, blocs de 16, un seul essai par bloc. Sert a trouver ou un modele plus recent range la tension
    reseau (0x1117 = 0 et 0x1118 = 65535 sur OPTI-111 / OPTI-112). Un bloc refuse par le convertisseur vaut null."""
    pl = plages_sonde(txt)
    if not pl:
        return {}
    res = {}
    for nom, port, marque in CONVERTISSEURS:
        if marque != "FELICITY":
            continue
        d = {}
        try:
            fc.PORT = port
            fd = fc.ouvrir()
            time.sleep(0.3)
            for a, b in pl:
                for x in range(a, b + 1, 16):
                    r = fc.lire(fd, x, 16, 1, 1)
                    d["%04X" % x] = list(r) if r else None
                    time.sleep(0.05)
            os.close(fd)
        except OSError as e:
            d["erreur"] = type(e).__name__
        res[nom] = d
    return res


def identite_adresses(port):
    """v1.7i (GO S.S. 29/11 03h51) : sur une prise Felicity, lit les adresses 1 a 3 (lecture seule, 1 requete chacune,
    registres 0x1108-0x1116) : SOC, tension et puissance de sortie, courant batterie, + temps de reponse (ms) et une
    empreinte du bloc. Sert a prouver a distance si un seul cable lit les 3 unites en parallele (valeurs differentes
    d'une adresse a l'autre = vraies unites ; identiques = echo d'un seul appareil) et a mesurer le cout d'une requete."""
    out = []
    try:
        fc.PORT = port
        fd = fc.ouvrir()
        time.sleep(0.3)
        for a in (1, 2, 3):
            t = time.time()
            r = fc.lire(fd, 0x1108, 15, 1, a)
            ms = int((time.time() - t) * 1000)
            if not r:
                out.append([a, None, ms])
                continue
            sg = lambda x: x - 0x10000 if x >= 0x8000 else x
            out.append([a, {"soc": r[3], "v_sortie": round(r[4] / 10.0, 1), "w": r[13], "a_bat": sg(r[1]),
                            "emp": "%08x" % (zlib.crc32(bytes(str(r), "ascii")) & 0xffffffff)}, ms])
            time.sleep(0.05)
        os.close(fd)
    except OSError as e:
        out.append(["erreur", type(e).__name__, 0])
    return out


def diagnostic_prises(rec, budget_s=10.0):
    """v1.7d : etat de chaque prise, et essais en lecture seule sur les prises ou rien n'est lu."""
    t0 = time.time()
    par = rec.get("par_convertisseur") or {}
    sur_prise = {}
    for nom, port, marque in CONVERTISSEURS or []:
        sur_prise.setdefault(os.path.realpath(port), []).append(
            "%s:%s" % (nom, "lu" if not (par.get(nom) or {}).get("statut") else (par.get(nom) or {}).get("statut")))
    out = []
    for port in prises():
        reel = os.path.realpath(port)
        u = usb_parent(port)
        drv = None
        try:
            drv = os.path.basename(os.path.realpath("/sys/class/tty/%s/device/driver" % os.path.basename(reel)))
        except OSError:
            pass
        x = {"prise": os.path.basename(port)[-40:], "dev": os.path.basename(reel),
             "usb": "%s:%s" % (_lire_sys(u, "idVendor"), _lire_sys(u, "idProduct")) if u else None,
             "fabricant": _lire_sys(u, "manufacturer"), "modele": _lire_sys(u, "product"), "pilote": drv,
             "conv": sur_prise.get(reel) or []}
        if any(c.endswith(":lu") for c in x["conv"]) or "hidraw" in reel:
            x["verdict"] = "lu" if x["conv"] else "usb_direct"
            if any(os.path.realpath(c[1]) == reel and c[2] == "FELICITY" for c in CONVERTISSEURS or []):
                x["ident"] = identite_adresses(port)      # v1.7i ; v1.7j : hors budget (1 fois / 12 min, 3 requetes)
            out.append(x)
            continue
        essais, recu = [], 0
        plan = [("QPI", 2400, mp.trame("QPI"), 1.5)]
        for adr, baud in ((1, 9600), (2, 9600), (3, 9600), (1, 2400), (1, 19200)):
            q = bytes([adr, 3, 0x11, 0x00, 0, 1])
            plan.append(("MB%d@%d" % (adr, baud), baud, q + fc.crc16(q), 0.8))
        for nom, baud, trame, att in plan:
            if time.time() - t0 > budget_s:
                essais.append({"essai": nom, "saute": "budget"})
                continue
            try:
                b = _essai_brut(port, baud, trame, att)
                recu += len(b)
                essais.append({"essai": nom, "octets": len(b), "hex": b[:24].hex()})
            except (OSError, KeyError) as e:
                essais.append({"essai": nom, "erreur": "%s %s" % (type(e).__name__, getattr(e, "errno", ""))})
        x["essais"] = essais
        ok = [e for e in essais if e.get("octets")]
        if any(e.get("erreur") for e in essais) and not ok:
            x["verdict"] = "prise_inutilisable"
        elif not ok:
            x["verdict"] = "rien_recu"                 # cable, port de l'appareil, cablage RS485 A/B, appareil eteint
        elif any(e["hex"].startswith("28") for e in ok):
            x["verdict"] = "reponse_pi30"
        elif any(len(e["hex"]) >= 10 and e["hex"][2:4] in ("03", "83") for e in ok):
            x["verdict"] = "reponse_modbus"
        else:
            x["verdict"] = "octets_illisibles"         # vitesse ou protocole different
        out.append(x)
    det = [[c[0], os.path.basename(c[1])[-40:], c[2], UNITES_PRISE.get(c[1])] for c in CONVERTISSEURS or []]   # v1.7e
    vus = fc.lire_json(os.path.join(fc.DATA, "vus.json"), {}) or {}
    vus = {n: (x.get("n") if isinstance(x, dict) else "ancien") for n, x in vus.items()}
    v = rec.get("valeurs") or {}
    return {"t": rec.get("horodatage"), "version": VERSION, "duree_s": round(time.time() - t0, 1), "prises": out,
            "detection": det, "vus": vus, "lus": v.get("convertisseurs_lus"), "attendus": v.get("convertisseurs_attendus"),
            "conf": {"esclaves": ESCLAVES_CONF, "attendus": ATTENDUS}}     # v1.7j


def guerir(rec, etat):
    """Convertisseur muet 5 min (lu auparavant dans ce demarrage) -> reinitialisation de sa prise USB (1 fois / 30 min).
    Tous muets 30 min -> redemarrage du boitier, au plus une fois toutes les 6 h (DATA/redemarrage_auto.json)."""
    evs = []
    if not CONVERTISSEURS:
        return evs
    m = etat.setdefault("muet", {})
    vus = etat.setdefault("vus_ok", [])
    pc = rec.get("par_convertisseur") or {}
    up = rec.get("uptime_s") or 0
    for nom, port, marque in CONVERTISSEURS:
        v = pc.get(nom) or {"statut": "absent"}
        if not v.get("statut"):
            m[nom] = 0
            if nom not in vus:
                vus.append(nom)
            continue
        if nom not in vus:
            continue
        m[nom] = m.get(nom, 0) + 1
        dr = etat.setdefault("usb_reset_up", {})
        if m[nom] >= MUET_RESET_MIN and os.path.exists(port) and up - dr.get(nom, -1e9) >= 1800:
            dr[nom] = up
            evs.append({"type": "usb_reinitialise", "conv": nom, "muet_min": m[nom], "resultat": reinitialiser_usb(port)})
    tous = [n for n, _, _ in CONVERTISSEURS if n in vus]
    if tous and all(m.get(n, 0) >= MUET_REDEMARRAGE_MIN for n in tous):
        p = p_data("redemarrage_auto.json")
        dern = (fc.lire_json(p, {}) or {}).get("t", 0)
        if time.time() - dern >= REDEMARRAGE_ECART_H * 3600 or time.time() < dern:
            fc.ecrire_json(p, {"t": time.time(), "horodatage": rec["horodatage"]})
            evs.append({"type": "redemarrage_auto", "muet_min": min(m.get(n, 0) for n in tous)})
            etat["redemarrer"] = 1
    return evs


RESEAU_PERDU_H, RESEAU_REDEMARRAGE_ECART_H = 2, 6   # v1.8d : 6/12 -> 2/6 h (OPTI-098 muet 19 h le 30/11, revenu apres 2 redemarrages manuels)
WIFI_RELANCE_S = 1800                                  # v1.8d : direct en echec depuis 30 min -> Wi-Fi relance (toutes les 30 min)


def surveiller_reseau(rec, etat):
    """v1.7b (forums Armbian : Wi-Fi integre qui tombe au bout de quelques jours, seul un redemarrage le recupere) :
    direct en echec depuis 6 h -> evenement reseau_perdu puis redemarrage, au plus une fois toutes les 12 h.
    Rien ne se perd : les mesures restent sur le disque et partent au rattrapage."""
    d = rec.get("direct") or ""
    up = rec.get("uptime_s") or 0
    if d == "direct=ok" or "non_configure" in d:
        etat.pop("reseau_ko_up", None)
        return
    etat.setdefault("reseau_ko_up", up)
    if up - etat["reseau_ko_up"] >= WIFI_RELANCE_S and up - (etat.get("wifi_relance_up") or -1e9) >= WIFI_RELANCE_S:
        etat["wifi_relance_up"] = up                  # v1.8d : etape douce avant le redemarrage
        try:
            info = subprocess.run(["iw", "dev", "wlan0", "info"], capture_output=True, text=True, timeout=5).stdout
            if "type managed" in info:                # jamais pendant le Wi-Fi de configuration / consultation
                subprocess.run(["wpa_cli", "-i", "wlan0", "reassociate"], capture_output=True, timeout=10)
                time.sleep(2)
                subprocess.run(["networkctl", "reconfigure", "wlan0"], capture_output=True, timeout=20)
                ecrire_evenements([{"type": "wifi_relance", "depuis_min": round((up - etat["reseau_ko_up"]) / 60),
                                    "direct": d}], rec, etat)
        except Exception:
            pass
    if up - etat["reseau_ko_up"] < RESEAU_PERDU_H * 3600:
        return
    p = p_data("redemarrage_reseau.json")
    dern = (fc.lire_json(p, {}) or {}).get("t", 0)
    if time.time() - dern >= RESEAU_REDEMARRAGE_ECART_H * 3600 or time.time() < dern:
        fc.ecrire_json(p, {"t": time.time(), "horodatage": rec["horodatage"]})
        ecrire_evenements([{"type": "reseau_perdu", "depuis_h": round((up - etat["reseau_ko_up"]) / 3600, 1),
                            "direct": d}], rec, etat)
        etat["redemarrer"] = 1


def ligne_minute(rec):
    v = rec.get("valeurs") or {}
    x = {"t": rec["horodatage"], "hv": rec.get("heure_verifiee"), "up": rec.get("uptime_s"), "boot": rec.get("boot"),
         "s": rec.get("statut")}
    for k, c in (("batterie_tension_v", "bv"), ("batterie_soc_pct", "soc"), ("batterie_courant_a", "ba"),
                 ("pv_w", "pv"), ("charge_puissance_w", "w"), ("reseau_tension_v", "rv"), ("mode_brut", "m"),
                 ("convertisseurs_lus", "lus"), ("temperature_c", "tc")):
        if v.get(k) is not None:
            x[c] = v[k]
    pc = rec.get("par_convertisseur")
    if pc and len(pc) > 1:
        x["pc"] = {n: [c.get("statut") or "OK", c.get("reseau_tension_v"), c.get("pv_w"), c.get("charge_puissance_w"),
                       c.get("mode_brut")] for n, c in pc.items()}
    return x


def vider_minutes():
    """Lignes minute de la periode : de la memoire vive vers le disque, d'un coup."""
    try:
        lignes = open(MINUTES_RAM, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return 0
    par = {}
    for l in lignes:
        try:
            x = json.loads(l)
        except ValueError:
            continue
        f = fc.fichier_stock({"horodatage": x["t"], "heure_verifiee": x.get("hv"), "boot": x.get("boot")}, "min-")
        par.setdefault(f, []).append(l)
    for f, ls in par.items():
        fc.ajouter_lignes(f, ls)
    os.remove(MINUTES_RAM)
    return len(lignes)


STANDARD_V = "s2"                  # s2 (30/11) : commande « opti-wifi preparer » ajoutee au raccourci                  # v1.8 (GO S.S. 29/11) : reglages systeme standard, poses par le collecteur lui-meme


def standard_boitier():
    """v1.8 : met le boitier aux reglages standard OPTI-MIST SOLUTIONS, une fois par version (DATA/standard.json).
    Idempotent, jamais bloquant ; seulement des fichiers de reglage (aucun secret, aucun jeton) :
      - delai de lecture 900 s (opti-mpp.service.d/delai.conf) : 3 convertisseurs a la detection (OPTI-112, 4 min 10) ;
      - tunnel en HTTP/2 si un tunnel est installe (le QUIC est bloque par certaines box 4G, M 29/11) ;
      - Wi-Fi sans economie d'energie (service opti-wifi-ps) ;
      - maj_auto.py devient lui-meme une mise a jour approuvable (section ajoutee a /etc/opti-maj/maj.conf)."""
    p = p_data("standard.json")
    d = fc.lire_json(p, {}) or {}
    if d.get("v") == STANDARD_V:
        return d

    def ecrire(chemin, contenu):
        try:
            if open(chemin).read() == contenu:
                return False
        except OSError:
            pass
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        with open(chemin + ".tmp", "w") as f:
            f.write(contenu)
        os.replace(chemin + ".tmp", chemin)
        return True
    fait, erreurs, recharger, ps, cf = [], [], False, False, False
    etapes = [
        ("delai900", "/etc/systemd/system/opti-mpp.service.d/delai.conf", "[Service]\nTimeoutStartSec=900\n", True),
        ("tunnel_http2", "/etc/systemd/system/cloudflared.service.d/protocole.conf",
         "[Service]\nEnvironment=TUNNEL_TRANSPORT_PROTOCOL=http2\n", os.path.exists("/etc/systemd/system/cloudflared.service")),
        ("wifi_sans_veille", "/etc/systemd/system/opti-wifi-ps.service",
         "[Unit]\nDescription=OPTI-MIST SOLUTIONS - Wi-Fi sans economie d'energie\nAfter=network.target\n[Service]\n"
         "Type=oneshot\nExecStart=/bin/sh -c 'iw dev wlan0 set power_save off'\nRemainAfterExit=yes\n[Install]\n"
         "WantedBy=multi-user.target\n", True)]
    for nom, chemin, contenu, oui in etapes:
        if not oui:
            continue
        try:
            if ecrire(chemin, contenu):
                fait.append(nom)
                recharger = True
                ps = ps or nom == "wifi_sans_veille"
                cf = cf or nom == "tunnel_http2"
        except OSError as e:
            erreurs.append("%s %s" % (nom, type(e).__name__))
    try:
        mc = "/etc/opti-maj/maj.conf"
        t = open(mc).read()
        if "[general]" in t and "[composant:maj_auto.py]" not in t and os.path.exists("/opt/opti-maj/maj_auto.py"):
            with open(mc, "a") as f:
                f.write("\n[composant:maj_auto.py]\nsource = maj_auto/maj_auto.py\nchemin = /opt/opti-maj/maj_auto.py\n"
                        "test = /usr/bin/python3 -m py_compile /opt/opti-maj/maj_auto.py\n")
            fait.append("maj_auto_approuvable")
    except FileNotFoundError:                             # boitier sans mise a jour automatique : rien a faire
        pass
    except OSError as e:
        erreurs.append("maj_conf %s" % type(e).__name__)
    try:                                                  # s2 : raccourci opti-wifi (ecrit a l'installation, hors mise a jour)
        ow = "/usr/local/bin/opti-wifi"
        t = open(ow).read()
        if "preparer" not in t and "etiquette|etat|oublier|pose|code)" in t:
            ecrire(ow, t.replace("etiquette|etat|oublier|pose|code)", "etiquette|etat|oublier|pose|code|preparer)")
                   .replace("| info | code\"", "| info | code | preparer [--confirmer]\""))
            os.chmod(ow, 0o755)
            fait.append("raccourci_preparer")
    except OSError as e:
        erreurs.append("raccourci %s" % type(e).__name__)
    for cmd, oui in ((["systemctl", "daemon-reload"], recharger), (["systemctl", "enable", "--now", "opti-wifi-ps.service"], ps),
                     (["systemctl", "restart", "--no-block", "cloudflared"], cf)):
        if oui:
            try:
                subprocess.run(cmd, capture_output=True, timeout=60)
            except (OSError, subprocess.SubprocessError) as e:
                erreurs.append("%s %s" % (cmd[1], type(e).__name__))
    d = {"v": STANDARD_V, "t": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "fait": fait, "erreurs": erreurs}
    if not erreurs:
        try:
            fc.ecrire_json(p, d)
        except OSError:
            pass
    return d


def noter_demarrage(rec):
    p = p_data("demarrages.json")
    d = fc.lire_json(p, []) or []
    if not d or d[-1].get("boot") != rec.get("boot"):
        d.append({"boot": rec.get("boot"), "t": rec["horodatage"], "hv": rec.get("heure_verifiee"),
                  "up": rec.get("uptime_s")})
        fc.ecrire_json(p, d[-200:], None)


def cycle(t0, force=False, envoyer=True):
    """v1.7 : une mesure ; releve complet si la periode est ecoulee (ou force)."""
    regler_cadence()
    os.makedirs(fc.RUN, exist_ok=True)
    etat = fc.lire_json(ETAT_RAM, None)
    premier = etat is None or etat.get("boot") != fc.boot_id()[:8]
    if premier:                                           # memoire vive videe : nouveau demarrage du boitier
        etat = fc.lire_json(p_data("etat_persistant.json"), {}) or {}
        etat = {"conv": etat.get("conv") or {}, "seq": evenement_seq(), "boot": fc.boot_id()[:8],
                "memoire_jour": None}
    global T0, CONVERTISSEURS
    T0 = t0
    up = fc.uptime_s() or 0
    if not force and etat.get("m_up") is not None and up - etat["m_up"] < MESURE_S - 15:
        return None                                       # cadence reglee plus lente que le minuteur
    if premier and AUTO:                                  # v1.7b : detection refaite a chaque demarrage
        CONVERTISSEURS = detecter(forcer=True)
    hv = 1 if fc.horloge_ok() else 0                      # v1.7b : heure testee AVANT la lecture
    t_lect = time.time()
    rec = releve()
    rec["lecture_s"] = round(time.time() - t_lect, 1)     # v1.8 : chronometrage (ou part le temps ?)
    rec["avant_lecture_s"] = round(t_lect - t0, 1)
    rec["heure_verifiee"] = hv
    rec["boot"], rec["uptime_s"] = etat["boot"], fc.uptime_s()
    evs = detecter_evenements(rec, etat, premier)
    evs += guerir(rec, etat)                              # v1.7a
    integrer(rec, etat)
    etat["m_up"] = up
    complet = force or premier or etat.get("c_up") is None or up - etat["c_up"] >= COMPLET_S - 20
    if complet:
        if premier:
            noter_demarrage(rec)
        evs += memoire_du_jour(rec, etat)
        s = sante(t0)
        h = etat.setdefault("alertes_sante", {})
        if s.get("cpu_c") and ((not h.get("cpu") and s["cpu_c"] >= 75) or (h.get("cpu") and s["cpu_c"] < 70)):
            h["cpu"] = s["cpu_c"] >= 75                  # v1.7b : 75 C a la montee, 70 C a la descente
            evs.append({"type": "temperature_boitier", "cpu_c": s["cpu_c"], "etat": "haute" if h["cpu"] else "normale"})
        if s.get("disque_libre_pct") is not None and (s["disque_libre_pct"] < 10) != bool(h.get("disque")):
            h["disque"] = s["disque_libre_pct"] < 10
            evs.append({"type": "disque_presque_plein", "libre_pct": s["disque_libre_pct"], "etat": "oui" if h["disque"] else "non"})
        rec["sante"] = s
        if getattr(mp, "RESYNC_TOT", None):               # v1.9c
            s["resync"] = dict(mp.RESYNC_TOT)
        if REGLAGES_LUS:                                  # v1.9a : reglages des convertisseurs (lus a l'heure, envoyes avec la sante)
            s["reglages"] = dict(REGLAGES_LUS)
        traces = []
        if rg and envoyer:                                # v1.9d : qui s'est connecte, qui a modifie quoi (jamais bloquant)
            try:
                rg.acces_ssh()
            except Exception as e:
                s["acces_erreur"] = ("%s %s" % (type(e).__name__, e))[:120]
            try:
                traces = rg.traces_en_attente()
                if traces:
                    s["acces"] = traces
            except Exception as e:
                s["acces_erreur"] = ("%s %s" % (type(e).__name__, e))[:120]
        try:                                              # v1.8 : reglages standard verifies a chaque releve complet (1 lecture)
            std = standard_boitier()
        except Exception as e:
            std = {"erreur": type(e).__name__}
        try:                                              # v1.8b : Wi-Fi alentour (15 min au plus, jamais bloquant)
            wifi = wifi_alentour()
        except Exception as e:
            wifi = {"erreur": type(e).__name__}
        try:                                              # v1.8d : autodiagnostic (jamais bloquant)
            installer_commandes()
            s["autodiag"] = autodiagnostic(rec, s, wifi)
            etat["r0_s"] = suivre_reseau_zero(rec, etat)  # v1.8i
            if etat["r0_s"] >= RESEAU_ZERO_S:
                s["autodiag"].append(["reseau", 1, "reseau a 0 V depuis %d h : sonde automatique" % (etat["r0_s"] // 3600)])
        except Exception as e:
            s["autodiag_erreur"] = type(e).__name__
        try:                                              # v1.7d : diagnostic des prises si un convertisseur manque
            v = rec.get("valeurs") or {}
            manque = (v.get("convertisseurs_lus") is not None and v.get("convertisseurs_attendus") is not None
                      and v["convertisseurs_lus"] < v["convertisseurs_attendus"]) or rec.get("statut") != "OK" \
                     or len(prises()) > len(CONVERTISSEURS or [])
            if premier or up - (etat.get("diag_up") or -1e9) >= (DIAG_PERIODE_S if manque else 2 * DIAG_PERIODE_S):   # v1.8 : aussi quand tout va bien
                reste = max(0.0, min(10.0, 32.0 - (time.time() - t0)))    # v1.7f : jamais saute, essais dans le temps restant
                s["diag"] = diagnostic_prises(rec, budget_s=reste)
                s["diag"]["releve_s"] = round(time.time() - t0, 1)
                s["diag"]["chrono"] = {"avant_lecture_s": rec.get("avant_lecture_s"), "lecture_s": rec.get("lecture_s")}   # v1.8
                s["diag"]["standard"] = std                                                  # v1.8
                s["diag"]["wifi"] = wifi_pour_diag(wifi) if "erreur" not in wifi else wifi   # v1.8b
                s["diag"]["batterie"] = {"ref": rec.get("soc_reference"), "regl": reglages_distants()}   # v1.8b
                if rec.get("brut_par_convertisseur"):     # v1.8f : registres bruts de chaque convertisseur (archives BRUTS_CONV)
                    s["bruts"] = dict(rec["brut_par_convertisseur"])
                    try:                                  # v1.8g : sonde de registres hors 0x1100-0x115F, plages choisies a distance
                        pl = reglages_distants().get("sonde")
                        if not pl and etat.get("r0_s", 0) >= RESEAU_ZERO_S:   # v1.8i : sonde automatique apres 24 h a 0 V
                            pl = SONDE_AUTO
                        sd = sonde_registres(pl)
                        for n in sd:
                            s["bruts"][n + "+sonde"] = sd[n]
                    except Exception:
                        pass
                s["diag"]["demarrages"] = [[x.get("t", "")[:16], x.get("up"), x.get("hv")] for x in (fc.lire_json(p_data("demarrages.json"), []) or [])[-5:]]
                etat["diag_up"] = up if reste >= 6 else up - DIAG_PERIODE_S + 300   # leger : essais complets 5 min apres
        except Exception as e:
            s["diag_erreur"] = type(e).__name__
    ecrits = ecrire_evenements(evs, rec, etat)
    if ecrits:
        rec["evenements_nouveaux"] = [e["type"] + (":" + e["conv"] if e.get("conv") else "") for e in ecrits]
        try:                                              # v1.7c : etat ecrit sur le disque a chaque evenement
            fc.ecrire_json(p_data("etat_persistant.json"), {"conv": etat.get("conv"), "seq": etat.get("seq"),
                                                             "horodatage": rec.get("horodatage")})
        except OSError:
            pass
    fc.ajouter_lignes(MINUTES_RAM, [json.dumps(ligne_minute(rec), ensure_ascii=True)])
    fc.ecrire_json(os.path.join(fc.RUN, "dernier.json"), rec)
    if complet:
        etat["c_up"] = up
        try:                                              # v1.7b : disque plein ou en lecture seule -> direct quand meme
            vider_minutes()
            if fc.recaler():
                reporter_energie_nv(rec, etat)
            fc.sauver(rec)
            sauver_energie(etat)
            fc.ecrire_json(p_data("etat_persistant.json"), {"conv": etat.get("conv"), "seq": etat.get("seq"),
                                                             "horodatage": rec["horodatage"]})
        except OSError as e:
            rec.setdefault("sante", {})["erreur_disque"] = "%s %s" % (e.__class__.__name__, getattr(e, "errno", ""))
        rec["evenements"] = a_envoyer_evenements()
        fc.ecrire_json(ETAT_RAM, etat)                    # v1.7b : etat garde avant le reseau
        if envoyer:
            try:                                          # v1.7b : une erreur d'envoi ne tue jamais le cycle
                rec["direct"] = fc.envoyer_direct(rec)
                accuser_evenements()
                if rg and rec["direct"] == "direct=ok":   # v1.9d
                    try:
                        if traces and fc.REPONSE_DIRECT.get("acces_recus"):
                            rg.traces_recues(fc.REPONSE_DIRECT["acces_recus"])
                        if fc.REPONSE_DIRECT.get("ordre"):
                            rec["ordre"] = rg.recevoir_ordre(fc.REPONSE_DIRECT["ordre"])
                    except Exception as e:
                        rec["ordre"] = "ordre=erreur(%s)" % type(e).__name__
                try:                                      # v1.8b : reglages a distance (reponse du tableau de bord)
                    x = appliquer_reglages(fc.REPONSE_DIRECT.get("reglages"))
                    if x:
                        rec["reglages"] = x
                except Exception as e:
                    rec["reglages"] = "reglages=erreur(%s)" % type(e).__name__
            except Exception as e:
                rec["direct"] = "direct=erreur(%s)" % e.__class__.__name__
            surveiller_reseau(rec, etat)                  # v1.7b
            try:
                # campagne au banc (fichier DATA/BANC) : pas d'historique horaire sous le code du site client
                rec["envoi"] = "envoi=banc" if os.path.exists(p_data("BANC")) else fc.envoyer(rec)
            except Exception as e:
                rec["envoi"] = "envoi=erreur(%s)" % e.__class__.__name__
        rec.pop("evenements", None)
    if etat.pop("redemarrer", None):                      # v1.7a : dernier recours, tout est deja ecrit
        vider_minutes()
        fc.ecrire_json(ETAT_RAM, etat)
        if not os.environ.get("OPTI_SANS_REDEMARRAGE"):
            os.system("sync; systemctl reboot")
    fc.ecrire_json(ETAT_RAM, etat)
    rec["complet"] = 1 if complet else 0
    return rec


def tester_cycle():
    """v1.7b : --test (mise a jour automatique) joue 3 cycles complets dans un dossier temporaire, sans cable."""
    import tempfile
    global ETAT_RAM, MINUTES_RAM, CONVERTISSEURS
    d = tempfile.mkdtemp(prefix="opti_test_")
    fc.DATA, fc.RUN = os.path.join(d, "data"), os.path.join(d, "run")
    ETAT_RAM, MINUTES_RAM = os.path.join(fc.RUN, "etat.json"), os.path.join(fc.RUN, "minutes.jsonl")
    CONVERTISSEURS = []
    fc.horloge_ok = lambda: True
    globals()["releve"] = lambda: {"site": "TEST", "horodatage": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                                   "version": VERSION, "statut": "OK",
                                   "valeurs": {"pv_w": 100, "charge_puissance_w": 200, "batterie_puissance_w": -100}}
    for _ in range(3):
        r = cycle(time.time(), force=True, envoyer=False)
        assert r and r.get("complet") == 1, r
    assert os.path.exists(os.path.join(fc.DATA, "dernier.json")) and os.path.exists(os.path.join(fc.DATA, "energie.json"))
    import shutil
    shutil.rmtree(d, ignore_errors=True)


def verrou():
    """v1.1 : attend au plus 60 s que le releve en cours se termine ; sinon abandonne (le suivant passera)."""
    f = open("/run/opti-mpp.lock", "w")
    fin = time.time() + 45                        # v1.7 : mesure chaque minute
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except OSError:
            if time.time() > fin:
                sys.exit("releve deja en cours : abandon")
            time.sleep(1)


def main():
    fc.releve = releve                            # le reste du cycle (stockage, envoi, direct) est celui de v1.7
    if "--test" in sys.argv:
        tester_cycle()                     # v1.7 : test apres mise a jour automatique (aucun cable touche)
        v = srne_valeurs({0x0100: [80, 532, 65524] + [0] * 13, 0x0210: [4] + [0] * 15})
        assert v and v["batterie_tension_v"] == 53.2 and v["batterie_courant_a"] == 1.2, v
        v = srne_valeurs({0x0100: [80, 532, 65524] + [0] * 13, 0x0210: [5] + [0] * 15})
        assert v["batterie_courant_a"] == -1.2 and v["courant_sens"] == "deduit", v
        assert depuis_qpigs is not None and fc.ecrire_json and fc.recaler and cycle
        print("test", VERSION, "OK")
        return
    if not any(a in sys.argv for a in ("--show", "--evenements", "--sante", "--autodiag", "--wifi")):
        garde = verrou()                          # v1.7b : aucune detection hors du verrou
        regler()
    if "--detecter" in sys.argv:                 # v1.4 : pour le technicien / l'atelier
        for nom, port, marque in detecter(forcer=True):
            cle = CLES.get(port, "")
            u = UNITES_PRISE.get(port)
            print("%-8s %-9s %-28s %s%s" % (nom, marque, cle.split(":", 1)[1] if ":prise:" not in cle else
                                            "identite incertaine (par prise)", port,
                                            ("  [%d unites : adresses %s]" % (len(u), ",".join(map(str, u)))) if u else ""))
        print("prises vues :", len(prises()))
        return
    if "--show" in sys.argv:
        p = os.path.join(fc.RUN, "dernier.json")          # v1.7 : mesure de la minute (memoire vive)
        p = p if os.path.exists(p) else os.path.join(fc.DATA, "dernier.json")
        if not os.path.exists(p):
            sys.exit("Aucun releve pour l'instant.")
        d = json.load(open(p))
        print(d["horodatage"], d["statut"], d.get("version", ""))
        for k, v in (d.get("valeurs") or {}).items():
            print("  %-24s %s" % (k, v))
        for nom, v in (d.get("par_convertisseur") or {}).items():      # v1.2
            print("  [%s] batterie=%s V pv=%s W charge=%s W temp=%s C %s" % (nom, v.get("batterie_tension_v"),
                  v.get("pv_w"), v.get("charge_puissance_w"), v.get("temperature_c"), v.get("statut", "")))
        return
    if "--evenements" in sys.argv:               # v1.7 : 30 derniers evenements
        p = p_data("evenements.jsonl")
        for l in (open(p, encoding="utf-8", errors="replace").read().splitlines()[-30:] if os.path.exists(p) else []):
            try:
                e = json.loads(l)
            except ValueError:
                continue
            print("%5s %s%s %-22s %s" % (e.get("id"), e.get("t"), "" if e.get("hv", 1) else " (heure non verifiee)",
                  e.get("type"), " ".join("%s=%s" % (k, x) for k, x in e.items()
                                            if k not in ("id", "t", "hv", "type", "boot", "site", "up"))))
        return
    if "--autodiag" in sys.argv:                 # v1.8d : opti111 autodiag (sans envoi)
        r = json.load(open(os.path.join(fc.RUN, "dernier.json"))) if os.path.exists(os.path.join(fc.RUN, "dernier.json")) else {}
        ad = (r.get("sante") or {}).get("autodiag") or autodiagnostic(r, sante(time.time()), fc.lire_json(p_data("wifi_alentour.json"), {}) or {})
        for p_, n_, t_ in ad:
            print("%s %-15s %s" % (["OK ", "ATT", "DEF"][n_], p_, t_))
        return
    if "--wifi" in sys.argv:                     # v1.8d : Wi-Fi alentour, du plus fort au plus faible
        m = fc.lire_json(p_data("wifi_alentour.json"), {}) or {}
        cn = m.get("connus") or wifi_connus()
        print("Scan du %s ; * = Wi-Fi utilise, v = connu du boitier" % time.strftime("%d/%m %H:%M", time.localtime(m.get("t") or 0)))
        for n_, d_ in sorted((m.get("vus") or {}).items(), key=lambda x: -(x[1].get("moy") if x[1].get("moy") is not None else -999)):
            print("%s%s %-28s %5s dBm (moy %5s)  canal %-3s %-6s vu %s fois" % (
                "*" if n_ == m.get("actuel") else " ", "v" if n_ in cn else " ", n_[:28],
                d_.get("dbm") if d_.get("dbm") is not None else "--", d_.get("moy"), d_.get("canal"), d_.get("secu"), d_.get("n")))
        return
    if "--sante" in sys.argv:                    # v1.7
        for k, x in sante(time.time()).items():
            print("  %-20s %s" % (k, x))
        print("  %-20s %s" % ("heure_verifiee", fc.horloge_ok()))
        return
    t0 = time.time()
    rec = cycle(t0, force="--sans-envoi" in sys.argv or "--complet" in sys.argv, envoyer="--sans-envoi" not in sys.argv)
    if rec is None:
        return
    v = rec.get("valeurs", {})
    print("%s %s%s mode=%s batterie=%s V %s %% %s A charge=%s W pv=%s W reseau=%s V convertisseurs=%s/%s %s" % (
        rec["horodatage"], rec["statut"], "" if rec.get("heure_verifiee") else " (heure non verifiee)", v.get("mode_brut"),
        v.get("batterie_tension_v"), v.get("batterie_soc_pct"), v.get("batterie_courant_a"), v.get("charge_puissance_w"),
        v.get("pv_w"), v.get("reseau_tension_v"), v.get("convertisseurs_lus", 1), v.get("convertisseurs_attendus", 1),
        "complet" if rec.get("complet") else "minute"), rec.get("direct", ""), rec.get("envoi", ""),
        ("evenements: " + ", ".join(rec["evenements_nouveaux"])) if rec.get("evenements_nouveaux") else "")

if __name__ == "__main__":
    main()
