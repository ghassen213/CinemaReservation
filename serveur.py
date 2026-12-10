import socket
import threading

adresseIP = "127.0.0.1"
port = 50000

fichierSalles = "data/salles.txt"
fichierReservations = "data/reservations.txt"


verrou = threading.Lock()


# ---------------------------------------------------------------
# Lecture des fichiers
# ---------------------------------------------------------------
def chargerSalles():
    salles = {}
    f = open(fichierSalles, "r", encoding="utf-8")
    for ligne in f:
        ligne = ligne.strip()
        if ligne == "":
            continue
        champs = ligne.split(";")
        if len(champs) == 3:
            salles[champs[0]] = [champs[1], champs[2].split(",")]
    f.close()
    return salles


def chargerReservations():
    reservations = []
    try:
        f = open(fichierReservations, "r", encoding="utf-8")
    except FileNotFoundError:
        return reservations
    for ligne in f:
        ligne = ligne.strip()
        champs = ligne.split(";")
        if len(champs) == 3:
            reservations.append(champs)
    f.close()
    return reservations


# ---------------------------------------------------------------
# Opérations demandées par les clients
# ---------------------------------------------------------------
def reserverPlace(utilisateur, idSalle, place):
    salles = chargerSalles()
    if idSalle not in salles:
        return "ERREUR;Salle inexistante"
    if place not in salles[idSalle][1]:
        return "ERREUR;Place inexistante"
    if utilisateur == "":
        return "ERREUR;Demande invalide"

    # ===== DEBUT DE LA SECTION CRITIQUE =====
    verrou.acquire()
    try:
        reservations = chargerReservations()
        for r in reservations:
            if r[1] == idSalle and r[2] == place:
                return "ERREUR;Place déjà réservée"
        f = open(fichierReservations, "a", encoding="utf-8")
        f.write(utilisateur + ";" + idSalle + ";" + place + "\n")
        f.close()
    finally:
        verrou.release()
    # ===== FIN DE LA SECTION CRITIQUE =====

    return "OK;Réservation confirmée"


def listerSalles():
    salles = chargerSalles()
    verrou.acquire()
    try:
        reservations = chargerReservations()
    finally:
        verrou.release()
    reponse = "OK"
    for idSalle in salles:
        nom = salles[idSalle][0]
        total = len(salles[idSalle][1])
        prises = 0
        for r in reservations:
            if r[1] == idSalle:
                prises = prises + 1
        reponse = reponse + ";" + idSalle + "," + nom + "," + str(total - prises) + "," + str(total)
    return reponse


def placesDisponibles(idSalle):
    salles = chargerSalles()
    if idSalle not in salles:
        return "ERREUR,Salle inexistante"
    verrou.acquire()
    try:
        reservations = chargerReservations()
    finally:
        verrou.release()
    libres = []
    for place in salles[idSalle][1]:
        prise = False
        for r in reservations:
            if r[1] == idSalle and r[2] == place:
                prise = True
        if not prise:
            libres.append(place)
    return "OK;" + ",".join(libres)


def placesReservees(idSalle):
    salles = chargerSalles()
    if idSalle not in salles:
        return "ERREUR;Salle inexistante"
    verrou.acquire()
    try:
        reservations = chargerReservations()
    finally:
        verrou.release()
    reponse = "OK"
    for r in reservations:
        if r[1] == idSalle:
            reponse = reponse + ";" + r[2] + ":" + r[0]
    return reponse


def reservationsUtilisateur(utilisateur):
    verrou.acquire()
    try:
        reservations = chargerReservations()
    finally:
        verrou.release()
    reponse = "OK"
    for r in reservations:
        if r[0] == utilisateur:
            reponse = reponse + ";" + r[1] + ":" + r[2]
    return reponse


def reinitialiser():
    verrou.acquire()
    try:
        f = open(fichierReservations, "w", encoding="utf-8")
        f.close()
    finally:
        verrou.release()
    return "OK;Réservations effacées"


# ---------------------------------------------------------------
# Analyse d'une demande
# ---------------------------------------------------------------
def traiterDemande(texte):
    champs = texte.split(";")
    commande = champs[0].upper()

    if commande == "RESERVER" and len(champs) == 4:
        return reserverPlace(champs[1].strip(), champs[2].strip(), champs[3].strip().upper())
    if commande == "SALLES" and len(champs) == 1:
        return listerSalles()
    if commande == "DISPONIBLES" and len(champs) == 2:
        return placesDisponibles(champs[1].strip())
    if commande == "RESERVEES" and len(champs) == 2:
        return placesReservees(champs[1].strip())
    if commande == "CONSULTER" and len(champs) == 2:
        return reservationsUtilisateur(champs[1].strip())
    if commande == "REINITIALISER" and len(champs) == 1:
        return reinitialiser()
    return "ERREUR;Demande invalide"


# ---------------------------------------------------------------
# Fonction exécutée par un thread (un thread par client)
# ---------------------------------------------------------------
def traiterClient(client, infosClient):
    try:
        demande = client.recv(255).decode("utf-8").strip()
        reponse = traiterDemande(demande)
        print("[" + threading.current_thread().name + "] " + str(infosClient[1]) + " : " + demande + " -> " + reponse + "\n", end="")
        client.sendall(reponse.encode("utf-8"))
    except Exception as erreur:
        print("Erreur avec le client", infosClient, ":", erreur)
    finally:
        client.close()


# ---------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------
serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)  
serveur.bind((adresseIP, port))
serveur.listen(50)
print("Serveur en écoute sur", adresseIP, port, "(Ctrl+C pour arrêter)")

threadsClients = []

try:
    while True:
        client, infosClient = serveur.accept()
        th = threading.Thread(target=traiterClient, args=(client, infosClient))
        threadsClients.append(th)
        threadsClients[-1].start()
except KeyboardInterrupt:
    print("\nArrêt du serveur")
finally:
    serveur.close()
