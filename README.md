
# Station-Ambiance connectée — tableau de bord

Projet réalisé avec une vraie carte ESP32 sous MicroPython :

- Un capteur DHT11 mesure la température et l'humidité.
- Une photorésistance mesure la luminosité ambiante.
- Une DEL rouge indique une alerte de température.
- Une DEL blanche sert de veilleuse à intensité variable.
- Un tableau de bord permet de consulter les mesures et de contrôler les DEL.
- Deux modes de fonctionnement sont disponibles : AUTO et MANUEL.
- La station continue de fonctionner même sans connexion Wi-Fi.

## Montage

| Composant | Broche du composant | ESP32 |
|---|---|---|
| DHT11 | VCC | 3V3 |
| DHT11 | DATA | GPIO 15 |
| DHT11 | GND | GND |
| Photorésistance | Pont diviseur avec résistance de 10 kΩ | GPIO 34 |
| DEL rouge | Patte longue (+) | GPIO 4 avec résistance de 220 Ω |
| DEL rouge | Patte courte (-) | GND |
| DEL blanche | Patte longue (+) | GPIO 25 avec résistance de 220 Ω |
| DEL blanche | Patte courte (-) | GND |

## Arborescence

```
station-ambiance/
├── README.md
└── src/
    ├── main.py
    ├── config.py
    ├── lib/
    │   ├── wifi.py
    │   └── serveur_web.py
    └── www/
        ├── index.html
        ├── style.css
        └── app.js
```

## Fonctionnement

### Mode AUTO

La DEL rouge s'allume lorsque la température atteint
le seuil supérieur de 27 °C et s'éteint lorsqu'elle
descend sous le seuil inférieur de 26 °C.

La veilleuse ajuste son intensité lorsque la luminosité
est inférieure à 30 %.

### Mode MANUEL

Les deux DEL peuvent être contrôlées directement
depuis le tableau de bord.

### Fonctionnement sans Wi-Fi

Si la connexion Wi-Fi échoue au démarrage, la station
continue de fonctionner en mode AUTO sans tableau de bord.

## Installation

1. Installer MicroPython sur l'ESP32.
2. Ouvrir src/config.py et modifier WIFI_SSID et
   WIFI_MOT_DE_PASSE (réseau 2,4 GHz).
3. Brancher la carte ESP32 à l'ordinateur.
4. Depuis le dossier station-ambiance, exécuter :

```bash
python -m mpremote connect COM3 fs cp -r src/lib :/
python -m mpremote connect COM3 fs cp -r src/www :/
python -m mpremote connect COM3 fs cp src/config.py :config.py
python -m mpremote connect COM3 fs cp src/main.py :main.py
python -m mpremote connect COM3 reset + repl
```

Adapter COM3 selon le port utilisé.

5. Le terminal affiche l'adresse IP de la carte.
6. Ouvrir cette adresse dans un navigateur connecté
   au même réseau Wi-Fi que l'ESP32.

## L'API de l'objet

| Méthode | Chemin | Réponse |
|---|---|---|
| GET | `/` | Affiche le tableau de bord |
| GET | `/api/mesures` | Retourne les mesures et les états en JSON |
| POST | `/api/mode?valeur=auto` | Active le mode AUTO |
| POST | `/api/mode?valeur=manuel` | Active le mode MANUEL |
| POST | `/api/actionneur?nom=del&etat=on` | Allume la DEL rouge |
| POST | `/api/actionneur?nom=del&etat=off` | Éteint la DEL rouge |
| POST | `/api/actionneur?nom=veilleuse&etat=on` | Allume la veilleuse |
| POST | `/api/actionneur?nom=veilleuse&etat=off` | Éteint la veilleuse |
| POST | `/api/seuil?valeur=25.5` | Modifie le seuil de température |
| POST | `/api/del?etat=on` | Allume la DEL rouge en mode MANUEL |
| POST | `/api/del?etat=off` | Éteint la DEL rouge en mode MANUEL |

## Tester sans le tableau de bord

Remplacer l'adresse IP par celle affichée dans le terminal.

```bash
curl.exe -i http://10.0.0.163/api/mesures
curl.exe -i -X POST "http://10.0.0.163/api/mode?valeur=manuel"
curl.exe -i -X POST "http://10.0.0.163/api/actionneur?nom=del&etat=on"
curl.exe -i -X POST "http://10.0.0.163/api/seuil?valeur=25.5"
```

## Codes HTTP

| Code | Signification |
|---|---|
| 200 | Requête réussie |
| 400 | Paramètre invalide |
| 405 | Méthode non autorisée |
| 409 | Commande manuelle interdite en mode AUTO |

## Dépannage rapide

| Symptôme | Solution |
|---|---|
| Échec de connexion Wi-Fi | Vérifier le nom du réseau et le mot de passe |
| Tableau de bord inaccessible | Vérifier que les appareils sont sur le même réseau |
| Erreur ETIMEDOUT du DHT11 | Vérifier les branchements et l'alimentation |
| Luminosité incorrecte | Vérifier le montage et les valeurs de calibration |
| Commande des DEL refusée | Vérifier que le mode MANUEL est activé |
| Page modifiée mais aucun changement | Recopier les fichiers et actualiser le navigateur |

## Membres de l'équipe

- Karl-Audrey Longchamp
- Orden Mensah
- Elie Sanusi

Professeur : Ayman Fakri

Collège Universel

Cours : 420-5A3-UC — Application pour objets connectés
