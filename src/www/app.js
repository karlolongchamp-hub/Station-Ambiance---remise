// =====================================================================
// app.js - Logique du tableau de bord de la Station-Ambiance
// Execute par le navigateur, sur ordinateur ou telephone.
// =====================================================================

const INTERVALLE_MS = 2000;

// Raccourci pour trouver un element par son id
const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------------
// Afficher les mesures et l'etat de la station
// ---------------------------------------------------------------------
function afficherEtat(donnees) {
  $("nom-objet").textContent = donnees.objet;

  // Temperature et humidite
  $("temperature").textContent =
    donnees.temperature === null ? "--.-" : donnees.temperature.toFixed(1);

  $("humidite").textContent =
    donnees.humidite === null ? "--" : Math.round(donnees.humidite);

  // Lumiere
  $("lumiere").textContent =
    donnees.lumiere === null ? "--" : donnees.lumiere;

  // DEL rouge
  $("voyant").classList.toggle("allume", donnees.del);
  $("etat-del").textContent = donnees.del ? "allumée" : "éteinte";

  // Veilleuse
  $("voyant-veilleuse").classList.toggle("allume", donnees.veilleuse > 0);
  $("etat-veilleuse").textContent = donnees.veilleuse + " %";

  // Mode actuel
  $("mode").textContent = donnees.mode === "auto" ? "AUTO" : "MANUEL";

  // Desactiver les commandes manuelles en mode AUTO
  $("bouton-on").disabled = donnees.mode === "auto";
  $("bouton-off").disabled = donnees.mode === "auto";
  $("veilleuse-on").disabled = donnees.mode === "auto";
  $("veilleuse-off").disabled = donnees.mode === "auto";

  // Seuil de temperature
  $("seuil-actuel").textContent = donnees.seuil_on.toFixed(1);

  // Afficher une bordure rouge pendant une alerte
  document.body.classList.toggle("alerte", donnees.alerte);

  $("maj").textContent = new Date().toLocaleTimeString("fr-CA");
}


function marquerEnLigne(enLigne) {
  $("badge").textContent = enLigne ? "En ligne" : "Hors ligne";
  $("badge").className = "badge " + (enLigne ? "en-ligne" : "hors-ligne");
  document.body.classList.toggle("deconnecte", !enLigne);
}


// ---------------------------------------------------------------------
// Recuperer les mesures toutes les 2 secondes
// ---------------------------------------------------------------------
async function rafraichir() {
  try {
    const reponse = await fetch("/api/mesures");

    if (!reponse.ok) throw new Error("HTTP " + reponse.status);

    const donnees = await reponse.json();
    afficherEtat(donnees);
    marquerEnLigne(true);

  } catch (erreur) {
    console.warn("Carte injoignable :", erreur.message);
    marquerEnLigne(false);
  }
}


// ---------------------------------------------------------------------
// Envoyer une commande a l'ESP32
// ---------------------------------------------------------------------
async function envoyerCommande(url) {
  $("message").textContent = "";

  try {
    const reponse = await fetch(url, { method: "POST" });

    if (!reponse.ok) {
      $("message").textContent = await reponse.text();
      return;
    }

    afficherEtat(await reponse.json());
    marquerEnLigne(true);

  } catch (erreur) {
    marquerEnLigne(false);
  }
}


// ---------------------------------------------------------------------
// Boutons du tableau de bord
// ---------------------------------------------------------------------

// Choix du mode
$("mode-auto").addEventListener("click", () =>
  envoyerCommande("/api/mode?valeur=auto"));

$("mode-manuel").addEventListener("click", () =>
  envoyerCommande("/api/mode?valeur=manuel"));


// DEL rouge
$("bouton-on").addEventListener("click", () =>
  envoyerCommande("/api/actionneur?nom=del&etat=on"));

$("bouton-off").addEventListener("click", () =>
  envoyerCommande("/api/actionneur?nom=del&etat=off"));


// Veilleuse
$("veilleuse-on").addEventListener("click", () =>
  envoyerCommande("/api/actionneur?nom=veilleuse&etat=on"));

$("veilleuse-off").addEventListener("click", () =>
  envoyerCommande("/api/actionneur?nom=veilleuse&etat=off"));


// Modification du seuil
$("bouton-seuil").addEventListener("click", () =>
  envoyerCommande("/api/seuil?valeur=" + encodeURIComponent($("seuil").value)));


// Actualisation automatique
rafraichir();
setInterval(rafraichir, INTERVALLE_MS);