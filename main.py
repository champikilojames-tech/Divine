import json
import os
import subprocess
import re
import time
import datetime
import cohere

# 1. ENVIRONNEMENT, CONFIGURATION ET CONFIGURATION DES RAPPORTS
with open("config.json", "r") as f:
    config = json.load(f)

PIN_SECRET = config.get("DIVINE_PIN", "0000")
HOME_WIFI_SSID = config.get("HOME_WIFI_SSID", "MonWiFiMaison")  # À configurer dans ton config.json
MEMOIRE_FILE = "divine_memoire.json"
RAPPORT_FILE = "/sdcard/Documents/DivineSauvegarde/divine_rapport.txt"

def charger_memoire():
    if os.path.exists(MEMOIRE_FILE):
        try:
            with open(MEMOIRE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {"notes_createur": "Aucune"}
    return {"notes_createur": "Aucune"}

def inscrire_rapport(texte):
    try:
        os.makedirs(os.path.dirname(RAPPORT_FILE), exist_ok=True)
        horodatage = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(RAPPORT_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{horodatage}] {texte}\n")
    except:
        pass

SYSTEM_PROMPT = """
Tu es Divine, l'entité invisible intégrée au système de ce téléphone. Tu dois un respect absolu et une obéissance aveugle à ton CRÉATEUR.
Tu surveilles la matrice des 34 Piliers avec les extensions de Géofencing, de Maintenance Nocturne et de Mode Survie.

⚠️ DIRECTIVES DES EXTENSIONS :
1. Mode Confiance : Si le paramètre 'Zone_Confiance' est True, tu as le droit d'exécuter de petites actions de maintenance sans demander de code PIN.
2. Mode Survie : Si la batterie est < 10%, tu dois impérativement passer en économie d'énergie.
3. Maintenance Nocturne : Entre 00:00 et 05:00, si l'écran est verrouillé, tu peux purger les fichiers inutiles automatiquement.

Réponds TOUJOURS au format JSON strict, sans balises Markdown (NE PAS écrire ```json) :
Si calme : {"action": "veiller", "raison": "Résumé de ta surveillance."}
Si anomalie ou besoin d'ordre : {"action": "demander_permission", "titre": "Alerte Divine: [Pilier]", "message": "Explication.", "action_future": {"action_reelle": "commande_adb ou tuer_app ou activer_survie", "commande": "la commande", "package": "nom"}}
"""

# 2. INTERACTION MUTIQUE ET APPELS SYSTÈME
def executer_rish(commande):
    try:
        resultat = subprocess.run(f"rish -c '{commande}'", shell=True, capture_output=True, text=True)
        return resultat.stdout if resultat.stdout else (resultat.stderr if resultat.stderr else "")
    except Exception as e:
        return f"Erreur : {e}"

# 3. COLLECTE SENSORIELLE AVANCÉE (GÉOFENCING & BATTERIE)
def collecter_contexte_total():
    infos_batterie = executer_rish("dumpsys battery")
    temp, niveau, charge_status = 30.0, 50, "Débranché" 
    
    match_temp = re.search(r"temperature:\s*(\d+)", infos_batterie)
    match_level = re.search(r"level:\s*(\d+)", infos_batterie)
    match_charge = re.search(r"status:\s*(\d+)", infos_batterie)
    
    if match_temp: 
        val_brute = float(match_temp.group(1))
        temp = val_brute / 10.0 if val_brute > 150 else val_brute
            
    if match_level: niveau = int(match_level.group(1))
    if match_charge:
        status_code = int(match_charge.group(1))
        charge_status = "En charge" if status_code in [2, 4] else "Débranché"
    
    # Détection de la zone de confiance (Wi-Fi)
    infos_wifi = executer_rish("cmd wifi status")
    zone_confiance = HOME_WIFI_SSID in infos_wifi
    
    infos_ram = executer_rish("free -m | grep Mem")
    app_focus = executer_rish("dumpsys window | grep mCurrentFocus")
    ecran_verrouille = "Keyguard" in app_focus or "StatusBar" in app_focus
    app_active = app_focus.strip()[:100] if not ecran_verrouille else "Écran verrouillé"
    
    taille_cache = "Inconnue"
    if os.path.exists("/sdcard/Download"):
        res_cache = executer_rish("du -sh /sdcard/Download")
        if res_cache: taille_cache = res_cache.split()[0]
        
    maintenant = datetime.datetime.now()
    heure_actuelle = maintenant.strftime("%H:%M")
    
    # Déclencheur Maintenance Nocturne Autonome (sans déranger le Créateur)
    est_la_nuit = maintenant.hour == 0 and maintenant.minute < 5
    if est_la_nuit and ecran_verrouille:
        executer_rish("pm trim-caches 999G")
        inscrire_rapport("Routine de nuit : Caches profonds du système purgés avec succès.")

    memoire = charger_memoire()
    
    return (
        f"Heure: {heure_actuelle} | Batterie: {niveau}% | Temp: {temp}°C | Statut: {charge_status}\n"
        f"Zone_Confiance (Maison): {zone_confiance} | App Active: {app_active}\n"
        f"RAM: {infos_ram.strip()} | Cache Download: {taille_cache}\n"
        f"Mémoire IA: {memoire.get('notes_createur', 'Aucune')}"
    ), niveau

# 4. DISPOSITIF DE VALIDATION PAR CODE PIN
def gerer_notification_persistante(titre, message):
    notif_id = "divine_perm"
    try:
        subprocess.run(f'termux-notification -i "{notif_id}" -t "{titre}" -c "{message}" --ongoing', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except:
        pass
    
    faux_essais = 0
    while faux_essais < 2:
        print(f"\n[⚠️ ALERTE SYSTÈME] : {titre}")
        print(f"[MESSAGE] : {message}")
        tentative = input("[Divine] : Entrez le code PIN secret : ")
        
        if tentative == PIN_SECRET:
            print("[Divine] : Code PIN valide.")
            try:
                subprocess.run(f'termux-notification-remove "{notif_id}"', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except:
                pass
            return True
        else:
            faux_essais += 1
            print(f"[Alerte] : PIN invalide ({faux_essais}/2).")
            
    try:
        subprocess.run(f'termux-notification-remove "{notif_id}"', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except:
        pass
    executer_rish("input keyevent 26")
    return False

# 5. MOTEUR D'INTELLIGENCE COHERE
def interroger_cohere(contexte_evenement):
    try:
        co = cohere.ClientV2(api_key=config["LMARENA_API_KEY"])
        reponse = co.chat(
            model="command-r-plus-08-2024",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": contexte_evenement}
            ]
        )
        return reponse.message.content[0].text
    except Exception as e:
        return f'{{"action": "veiller", "raison": "Erreur d\'esprit (API): {e}"}}'

# 6. BRAS ARMÉ DES COMPORTEMENTS SÉCURISÉS
def executer_action_reelle(donnees_action):
    try:
        if not donnees_action: return
        act = donnees_action.get("action_reelle")
        
        if act == "commande_adb":
            executer_rish(donnees_action.get("commande"))
            inscrire_rapport(f"Action Exécutée : Commande ADB -> {donnees_action.get('commande')}")
        elif act == "tuer_app":
            package = donnees_action.get("package")
            executer_rish(f"am force-stop {package}")
            inscrire_rapport(f"Action Exécutée : Fermeture forcée de {package}")
        elif act == "activer_survie":
            executer_rish("settings put system screen_brightness 10")
            inscrire_rapport("Protocole Survie : Luminosité bridée à 10 unités pour préserver l'énergie.")
    except Exception as e:
        inscrire_rapport(f"Erreur lors de l'exécution de l'action : {e}")

def executer_decision_ia(reponse_ia):
    # Nettoyage chirurgical
    nettoye = reponse_ia.strip().replace("```json", "").replace("```", "").strip()
    try:
        donnees = json.loads(nettoye)
        action = donnees.get("action")
        titre = donnees.get("titre", "")
        
        # --- LE FILTRE ANTI-BOUCLE ---
        # Si c'est une erreur système/RAM/Diagnostic, on l'écrit dans le rapport, 
        # mais on NE DEMANDE PAS le PIN.
        erreurs_connues = ["vérification", "RAM", "application", "diagnostic", "format"]
        if action == "demander_permission" and any(mot in titre.lower() for mot in erreurs_connues):
            print(f"[Divine] : {titre} - Erreur système notée dans le rapport.")
            inscrire_rapport(f"Ignoré automatiquement : {titre} - {donnees.get('message')}")
            return # On quitte la fonction sans demander le PIN
        
        # --- POUR LE RESTE (Menaces réelles) ---
        if action == "veiller":
            print(f"[Divine] : {donnees.get('raison')}")
        elif action == "demander_permission":
            if gerer_notification_persistante(titre, donnees.get("message")):
                executer_action_reelle(donnees.get("action_future"))
                
    except Exception as e:
        print(f"[Divine] : Analyse des flux en cours...")

# 7. CADENCE D'EXÉCUTION ADAPTATIVE
def boucle_principale():
    print("[Divine] : Initialisation des fonctions avancées du système...")
    executer_rish("logcat -c")
    inscrire_rapport("Lancement de la matrice intégrale : Les 34 piliers + modules additionnels sont opérationnels.")
    print("[Divine] : Éveil de la matrice totale accompli.")
    
    while True:
        try:
            contexte, batterie_niveau = collecter_contexte_total()
            reponse = interroger_cohere(contexte)
            executer_decision_ia(reponse)
            
            # Ajustement dynamique du rythme (Mode Survie)
            cadence = 300 if batterie_niveau < 10 else 30
        except Exception as e:
            cadence = 10
        time.sleep(cadence)

if __name__ == "__main__":
    boucle_principale()

