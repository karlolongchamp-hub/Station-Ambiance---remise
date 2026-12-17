# =====================================================================
#  wifi.py  -  Connexion de l'ESP32 a un reseau Wi-Fi
#  420-5A3-UC  Application pour objets connectes
# =====================================================================

import network
import time

_wlan = network.WLAN(network.STA_IF)    # STA = "station" : l'ESP32 se
                                        # connecte a un routeur existant


def connecter_wifi(ssid, mot_de_passe, delai_max_s=15):
    """Connecte la carte au Wi-Fi.
    Renvoie l'adresse IP (texte) si tout va bien, None sinon."""
    _wlan.active(True)

    if _wlan.isconnected():                     # deja connecte (Ctrl-D)
        return _wlan.ifconfig()[0]

    print("Wi-Fi : connexion a", ssid, end="")
    _wlan.connect(ssid, mot_de_passe)

    debut = time.ticks_ms()
    while not _wlan.isconnected():
        if time.ticks_diff(time.ticks_ms(), debut) > delai_max_s * 1000:
            print("\nWi-Fi : echec, statut", _wlan.status())
            _wlan.active(False)
            return None
        print(".", end="")
        time.sleep_ms(500)

    ip = _wlan.ifconfig()[0]                    # (ip, masque, passerelle, dns)
    print("\nWi-Fi : connecte, adresse IP", ip)
    return ip


def est_connecte():
    """True si la carte est toujours connectee au reseau."""
    return _wlan.isconnected()
