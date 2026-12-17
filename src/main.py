# =====================================================================
# main.py - Station-Ambiance connectee
# 420-5A3-UC Application pour objets connectes
# =====================================================================

from machine import Pin, ADC, PWM
import dht
import time
import config
import wifi
import serveur_web

try:
    import requests
except ImportError:
    import urequests as requests


# ---------------------------------------------------------------------
# Materiel
# ---------------------------------------------------------------------
if config.TYPE_CAPTEUR == "DHT11":
    capteur = dht.DHT11(Pin(config.BROCHE_DHT))
else:
    capteur = dht.DHT22(Pin(config.BROCHE_DHT))

del_commandee = Pin(config.BROCHE_DEL, Pin.OUT, value=0)

capteur_lumiere = ADC(Pin(config.BROCHE_LUMIERE))
capteur_lumiere.atten(ADC.ATTN_11DB)

veilleuse = PWM(Pin(config.BROCHE_VEILLEUSE), freq=1000)
veilleuse.duty_u16(0)


# ---------------------------------------------------------------------
# Variables globales
# ---------------------------------------------------------------------
derniere_temp = None
derniere_hum = None
del_allumee = False
dernier_dht_ms = 0
dernier_envoi_ms = 0
serveur = None

derniere_lumiere = None
veilleuse_pct = 0
alerte = False
mode = "auto"
seuil_on = config.SEUIL_ALERTE_ON_C
seuil_off = config.SEUIL_ALERTE_OFF_C
dernier_lumiere_ms = 0


# ---------------------------------------------------------------------
# LIRE
# ---------------------------------------------------------------------
def lire_dht():
    global derniere_temp, derniere_hum

    try:
        capteur.measure()
        derniere_temp = capteur.temperature()
        derniere_hum = capteur.humidity()
    except OSError as e:
        print("DHT : mesure ratee", e)


def lire_lumiere():
    global derniere_lumiere

    # Faire la moyenne de 10 lectures
    total = 0
    for i in range(10):
        total += capteur_lumiere.read_u16()

    brut = total // 10

    # Convertir la valeur en pourcentage
    pct = (brut - config.LUM_MIN) * 100 // (config.LUM_MAX - config.LUM_MIN)

    # Garder une valeur entre 0 et 100
    derniere_lumiere = max(0, min(100, pct))


# ---------------------------------------------------------------------
# AGIR
# ---------------------------------------------------------------------
def decider_alerte(t, alerte_avant):
    if t is None:
        return alerte_avant

    if t >= seuil_on:
        return True

    if t <= seuil_off:
        return False

    return alerte_avant


def decider_veilleuse(lumiere):
    if lumiere is None or lumiere >= config.SEUIL_NUIT_PCT:
        return 0

    return (100 - lumiere) // 10 * 10


def commander_del(allumer):
    global del_allumee

    if allumer == del_allumee:
        return

    del_allumee = allumer
    del_commandee.value(1 if allumer else 0)
    print("DEL :", "ON" if allumer else "OFF")


def commander_veilleuse(pct):
    global veilleuse_pct

    if pct == veilleuse_pct:
        return

    veilleuse_pct = pct
    veilleuse.duty_u16(pct * 65535 // 100)
    print("VEILLEUSE :", pct, "%")


def mettre_a_jour():
    global alerte

    nouvelle = decider_alerte(derniere_temp, alerte)

    if nouvelle != alerte:
        alerte = nouvelle
        print("ALERTE :", "ON" if alerte else "OFF")

    # En mode AUTO, les capteurs commandent les DEL
    if mode == "auto":
        commander_del(alerte)
        commander_veilleuse(decider_veilleuse(derniere_lumiere))


def changer_mode(nouveau):
    global mode

    if nouveau == mode:
        return

    mode = nouveau
    print("MODE :", mode.upper())
    mettre_a_jour()


def changer_seuil(valeur):
    global seuil_on, seuil_off

    seuil_on = valeur
    seuil_off = valeur - 1

    print("SEUIL :", seuil_on, seuil_off)
    mettre_a_jour()


# ---------------------------------------------------------------------
# Etat de l'objet
# ---------------------------------------------------------------------
def etat_objet():
    return {
        "objet": config.OBJET_NOM,
        "temperature": derniere_temp,
        "humidite": derniere_hum,
        "lumiere": derniere_lumiere,
        "del": del_allumee,
        "veilleuse": veilleuse_pct,
        "alerte": alerte,
        "mode": mode,
        "seuil_on": seuil_on,
        "seuil_off": seuil_off,
        "uptime_s": time.ticks_ms() // 1000,
    }


# ---------------------------------------------------------------------
# SERVIR
# ---------------------------------------------------------------------
FICHIERS_WEB = ("/style.css", "/app.js")


def servir_client(client):
    try:
        methode, chemin, params = serveur_web.lire_requete(client)
        print("HTTP :", methode, chemin)

        # Fichiers du tableau de bord
        if methode == "GET" and chemin == "/":
            serveur_web.envoyer_fichier(client, "www/index.html")

        elif methode == "GET" and chemin in FICHIERS_WEB:
            serveur_web.envoyer_fichier(client, "www" + chemin)

        # Recuperer les mesures
        elif chemin == "/api/mesures":
            serveur_web.envoyer_json(client, etat_objet())

        # Ancienne commande de la DEL
        elif chemin == "/api/del":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")

            elif params.get("etat") not in ("on", "off"):
                serveur_web.envoyer_texte(
                    client, 400, "etat doit valoir on ou off"
                )

            elif mode != "manuel":
                serveur_web.envoyer_texte(
                    client, 409, "Passez en mode manuel d’abord"
                )

            else:
                commander_del(params["etat"] == "on")
                serveur_web.envoyer_json(client, etat_objet())

        # Changer le mode
        elif chemin == "/api/mode":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")

            elif params.get("valeur") in ("auto", "manuel"):
                changer_mode(params["valeur"])
                serveur_web.envoyer_json(client, etat_objet())

            else:
                serveur_web.envoyer_texte(
                    client, 400, "valeur doit valoir auto ou manuel"
                )

        # Commander les DEL en mode MANUEL
        elif chemin == "/api/actionneur":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")

            elif params.get("nom") not in ("del", "veilleuse"):
                serveur_web.envoyer_texte(
                    client, 400, "nom doit valoir del ou veilleuse"
                )

            elif params.get("etat") not in ("on", "off"):
                serveur_web.envoyer_texte(
                    client, 400, "etat doit valoir on ou off"
                )

            elif mode != "manuel":
                serveur_web.envoyer_texte(
                    client, 409, "Passez en mode manuel d’abord"
                )

            else:
                if params["nom"] == "del":
                    commander_del(params["etat"] == "on")
                else:
                    commander_veilleuse(
                        100 if params["etat"] == "on" else 0
                    )

                serveur_web.envoyer_json(client, etat_objet())

        # Modifier le seuil de temperature
        elif chemin == "/api/seuil":
            if methode != "POST":
                serveur_web.envoyer_texte(client, 405, "Utilisez POST")

            else:
                try:
                    valeur = float(params.get("valeur", ""))
                except ValueError:
                    serveur_web.envoyer_texte(
                        client, 400, "valeur doit être un nombre"
                    )
                else:
                    if not config.SEUIL_MIN_C <= valeur <= config.SEUIL_MAX_C:
                        serveur_web.envoyer_texte(
                            client, 400, "valeur doit être entre 10 et 40"
                        )
                    else:
                        changer_seuil(valeur)
                        serveur_web.envoyer_json(client, etat_objet())

        # Adresse inconnue
        else:
            serveur_web.envoyer_texte(
                client, 404, "404 Not Found : " + str(chemin)
            )

    except OSError as e:
        print("HTTP : erreur", e)

    finally:
        client.close()


# ---------------------------------------------------------------------
# ENVOYER
# ---------------------------------------------------------------------
def envoyer_mesures():
    if not wifi.est_connecte():
        print("Envoi : pas de Wi-Fi, envoi saute")
        return

    reponse = None

    try:
        reponse = requests.post(config.URL_SERVICE, json=etat_objet(),
                                timeout=config.DELAI_ENVOI_S)

        print("Envoi : statut", reponse.status_code)

        if reponse.status_code == 200:
            print("Envoi : le service a recu", reponse.json().get("json"))

    except Exception as e:
        print("Envoi : echec", e)

    finally:
        if reponse is not None:
            reponse.close()


# ---------------------------------------------------------------------
# Demarrage
# ---------------------------------------------------------------------
def demarrer():
    global serveur

    print()
    print("=====================================")
    print("Objet    :", config.OBJET_NOM, config.OBJET_VERSION)
    print("=====================================")

    lire_dht()

    ip = wifi.connecter_wifi(config.WIFI_SSID, config.WIFI_MOT_DE_PASSE,
                             config.WIFI_DELAI_MAX_S)

    if ip is None:
        print("Pas de reseau : l'objet continue sans tableau de bord.")
        return

    serveur = serveur_web.creer_serveur(config.PORT_HTTP)
    print("Tableau de bord : http://" + ip + "/")


# ---------------------------------------------------------------------
# Boucle principale
# ---------------------------------------------------------------------
def boucle():
    global dernier_dht_ms, dernier_envoi_ms, dernier_lumiere_ms

    maintenant = time.ticks_ms()

    # Lecture de la temperature et de l'humidite
    if time.ticks_diff(maintenant, dernier_dht_ms) >= config.INTERVALLE_DHT_MS:
        dernier_dht_ms = maintenant
        lire_dht()
        mettre_a_jour()

    # Lecture de la lumiere
    if time.ticks_diff(maintenant, dernier_lumiere_ms) >= config.INTERVALLE_LUMIERE_MS:
        dernier_lumiere_ms = maintenant
        lire_lumiere()
        mettre_a_jour()

    # Serveur web
    if serveur is not None:
        client = serveur_web.accepter_client(serveur)

        if client is not None:
            servir_client(client)

    # Envoi des mesures
    if config.ENVOI_ACTIF and serveur is not None:
        if time.ticks_diff(maintenant, dernier_envoi_ms) >= config.INTERVALLE_ENVOI_MS:
            dernier_envoi_ms = maintenant
            envoyer_mesures()

    time.sleep_ms(10)


# ---------------------------------------------------------------------
# Point d'entree
# ---------------------------------------------------------------------
demarrer()

while True:
    boucle()