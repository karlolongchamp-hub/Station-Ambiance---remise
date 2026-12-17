# =====================================================================
#  serveur_web.py  -  Un mini serveur HTTP pour l'ESP32
#  420-5A3-UC  Application pour objets connectes
# ---------------------------------------------------------------------
#  Ce module sait faire quatre choses :
#    creer_serveur()     ouvrir le port 80 et attendre des clients
#    accepter_client()   prendre UN client s'il y en a un, sans bloquer
#    lire_requete()      decouper la requete : methode, chemin, parametres
#    envoyer_*()         renvoyer une reponse (texte, JSON ou fichier)
#
#  Il ne sait RIEN de la DEL ni du capteur : c'est main.py qui decide
#  quoi repondre a chaque chemin (le "routeur").
# =====================================================================

import socket
import json
import os

STATUTS = {
    200: "OK",
    400: "Bad Request",
    404: "Not Found",
    405: "Method Not Allowed",
    409: "Conflict",
    500: "Internal Server Error",
}

TYPES = {
    "html": "text/html; charset=utf-8",
    "css":  "text/css; charset=utf-8",
    "js":   "application/javascript; charset=utf-8",
    "json": "application/json",
    "txt":  "text/plain; charset=utf-8",
}


def creer_serveur(port=80):
    """Ouvre un socket d'ecoute NON BLOQUANT sur le port demande."""
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Permet de relancer le programme (Ctrl-D) sans "EADDRINUSE".
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind(socket.getaddrinfo("0.0.0.0", port)[0][-1])
    serveur.listen(2)               # au plus 2 clients en file d'attente
    serveur.setblocking(False)      # accept() ne fige plus la boucle
    return serveur


def accepter_client(serveur):
    """Renvoie le socket d'un client qui attend, ou None s'il n'y en a pas."""
    try:
        client, _adresse = serveur.accept()
    except OSError:                 # EAGAIN : personne n'attend, on repart
        return None
    client.settimeout(2)            # un client lent ne bloque pas plus de 2 s
    return client


def lire_requete(client):
    """Lit l'en-tete de la requete.
    Renvoie (methode, chemin, parametres), ex. ("POST", "/api/del", {"etat": "on"})."""
    donnees = b""
    while b"\r\n\r\n" not in donnees and len(donnees) < 2048:
        morceau = client.recv(512)
        if not morceau:             # le client a ferme la connexion
            break
        donnees += morceau

    # Premiere ligne : "GET /api/mesures?x=1 HTTP/1.1"
    premiere_ligne = donnees.split(b"\r\n", 1)[0].decode()
    morceaux = premiere_ligne.split(" ")
    if len(morceaux) < 2:
        return None, None, {}
    methode, cible = morceaux[0], morceaux[1]

    # Separer le chemin de la "chaine de requete" (apres le ?)
    if "?" in cible:
        chemin, chaine = cible.split("?", 1)
    else:
        chemin, chaine = cible, ""

    parametres = {}
    for paire in chaine.split("&"):
        if "=" in paire:
            cle, valeur = paire.split("=", 1)
            parametres[cle] = valeur
    return methode, chemin, parametres


def envoyer_reponse(client, statut, type_contenu, corps):
    """Envoie la ligne de statut, les en-tetes, une ligne vide, puis le corps."""
    if isinstance(corps, str):
        corps = corps.encode()      # le reseau transporte des octets
    entete = (
        "HTTP/1.1 {} {}\r\n"
        "Content-Type: {}\r\n"
        "Content-Length: {}\r\n"
        "Cache-Control: no-store\r\n"   # toujours la valeur fraiche
        "Connection: close\r\n"
        "\r\n"                          # ligne vide = fin des en-tetes
    ).format(statut, STATUTS.get(statut, ""), type_contenu, len(corps))
    client.sendall(entete.encode())
    client.sendall(corps)


def envoyer_json(client, objet, statut=200):
    """Transforme un dictionnaire Python en JSON et l'envoie."""
    envoyer_reponse(client, statut, TYPES["json"], json.dumps(objet))


def envoyer_texte(client, statut, texte):
    envoyer_reponse(client, statut, TYPES["txt"], texte)


def envoyer_fichier(client, chemin_fichier):
    """Envoie un fichier de la carte (ex. www/index.html) par morceaux de 512 octets."""
    try:
        taille = os.stat(chemin_fichier)[6]     # [6] = taille en octets
    except OSError:
        envoyer_texte(client, 404, "404 Not Found : " + chemin_fichier)
        return
    extension = chemin_fichier.split(".")[-1]
    type_contenu = TYPES.get(extension, "application/octet-stream")
    entete = (
        "HTTP/1.1 200 OK\r\n"
        "Content-Type: {}\r\n"
        "Content-Length: {}\r\n"
        "Cache-Control: no-store\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).format(type_contenu, taille)
    client.sendall(entete.encode())
    with open(chemin_fichier, "rb") as f:
        while True:
            morceau = f.read(512)               # jamais tout le fichier en RAM
            if not morceau:
                break
            client.sendall(morceau)