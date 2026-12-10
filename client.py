import socket

adresseIP = "127.0.0.1"
port = 50000


def envoyerDemande(message):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((adresseIP, port))
        client.send(message.encode("utf-8"))
        morceaux = b""
        while True:
            donnees = client.recv(1024)
            if donnees == b"":
                break
            morceaux = morceaux + donnees
        return morceaux.decode("utf-8")
    except ConnectionRefusedError:
        return "ERREUR;Serveur injoignable (est-il lancé ?)"
    except OSError as erreur:
        return "ERREUR;Problème réseau : " + str(erreur)
    finally:
        client.close()


def afficherSalles():
    reponse = envoyerDemande("SALLES")
    champs = reponse.split(";")
    if champs[0] != "OK":
        print(reponse)
        return
    print("\n--- Salles ---")
    for infos in champs[1:]:
        idSalle, nom, libres, total = infos.split(",")
        print(idSalle + " : " + nom + " (" + libres + "/" + total + " places libres)")
    idSalle = input("Numéro de salle pour voir les places libres (Entrée = retour) : ").strip()
    if idSalle != "":
        reponse = envoyerDemande("DISPONIBLES;" + idSalle)
        champs = reponse.split(";")
        if champs[0] == "OK":
            print("Places libres :", champs[1])
        else:
            print(champs[1])


def reserverPlace(utilisateur):
    idSalle = input("Numéro de salle : ").strip()
    place = input("Place (ex. A3) : ").strip().upper()
    reponse = envoyerDemande("RESERVER;" + utilisateur + ";" + idSalle + ";" + place)
    print("Réponse du serveur :", reponse)


def consulterReservations(utilisateur):
    reponse = envoyerDemande("CONSULTER;" + utilisateur)
    champs = reponse.split(";")
    if champs[0] != "OK":
        print(reponse)
    elif len(champs) == 1:
        print("Aucune réservation pour", utilisateur)
    else:
        print("Réservations de", utilisateur, ":")
        for r in champs[1:]:
            salle, place = r.split(":")
            print("  salle", salle, "- place", place)


utilisateur = input("Votre nom d'utilisateur : ").strip()
while utilisateur == "" or ";" in utilisateur:
    utilisateur = input("Nom invalide (non vide, sans ';') : ").strip()

choix = ""
while choix != "4":
    print("\n===== MENU =====")
    print("1. Afficher les salles et les places disponibles")
    print("2. Réserver une place")
    print("3. Consulter mes réservations")
    print("4. Quitter")
    choix = input("Votre choix : ").strip()

    if choix == "1":
        afficherSalles()
    elif choix == "2":
        reserverPlace(utilisateur)
    elif choix == "3":
        consulterReservations(utilisateur)
    elif choix == "4":
        print("Au revoir")
    else:
        print("Choix invalide")
