# Informations sur la station
OBJET_NOM = "Station-Ambiance"
OBJET_VERSION = "5.0.0"

# Configuration Wi-Fi
WIFI_SSID = "VOTRE_RESEAU_WIFI"
WIFI_MOT_DE_PASSE = "VOTRE_MOT_DE_PASSE"
WIFI_DELAI_MAX_S = 15

# Broches des composants
BROCHE_DHT = 15
BROCHE_DEL = 4
BROCHE_VEILLEUSE = 25
BROCHE_LUMIERE = 34

# Type de capteur
TYPE_CAPTEUR = "DHT11"

# Serveur web
PORT_HTTP = 80

# Intervalles de mesure
INTERVALLE_DHT_MS = 2000
INTERVALLE_LUMIERE_MS = 500

# Calibration de la photorésistance
LUM_MIN = 19764
LUM_MAX = 62703

# Seuil de luminosité pour la veilleuse
SEUIL_NUIT_PCT = 30

# Seuils de température pour l'alerte
SEUIL_ALERTE_ON_C = 27.0
SEUIL_ALERTE_OFF_C = 26.0

# Limites du seuil de température
SEUIL_MIN_C = 10
SEUIL_MAX_C = 40

# Envoi des données vers le service externe
INTERVALLE_ENVOI_MS = 30000
ENVOI_ACTIF = False
URL_SERVICE = "https://httpbin.org/post"
DELAI_ENVOI_S = 5