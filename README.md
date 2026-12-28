# OPTI-MIST SOLUTIONS — code des boîtiers de supervision

Dépôt **public** contenant uniquement les programmes des boîtiers de supervision posés chez les clients.
- **Aucun secret** : jetons, mots de passe, adresses de service, listes de sites et noms de clients restent dans la configuration de chaque boîtier, jamais ici.
- **Lecture d'abord** (décision de la gérance du 28/12/2026, remplace « lecture seule ») : les collecteurs lisent les mesures et, chaque heure, les réglages des convertisseurs, sans rien écrire. Un seul programme peut modifier un réglage, `mpp/reglage_ecrire.py` : jamais lancé automatiquement, lancé à la main par un administrateur, avec ordre écrit, confirmation, liste fermée de réglages bornés, relecture, journal et retour arrière. Banc d'abord.
- **Mise à jour automatique** : un boîtier n'installe un fichier de ce dépôt que si son empreinte sha256 a été approuvée par la gérance d'OPTI-MIST SOLUTIONS sur un second canal indépendant. Un fichier modifié ici sans approbation n'est jamais installé.

Source de référence et historique complet : dépôt privé interne. Ce dépôt en est une copie publiée.

| Dossier | Rôle |
|---|---|
| sma/ | Collecteur pour centrales à onduleurs SMA (lecture Speedwire, journal d'événements, compteur en écoute passive) |
| sa_relais/ | Relais en lecture seule de sites équipés d'une plateforme de supervision tierce |
| felicity/ | Collecteur pour convertisseurs à batterie |
| maj_auto/ | Mise à jour automatique à double canal (approbation + fichiers), avec retour arrière |
| reseau/ | Bascule Wi-Fi principal / secours selon l'accès internet réel : bascule_wifi.sh v1.1 (NetworkManager), bascule_netplan.sh v1.0 (netplan) |
