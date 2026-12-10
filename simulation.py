import socket
import threading
import random

adresseIP = "127.0.0.1"
port = 50000

idSalle = "1"           
lignes = ["F", "E", "D", "C", "B", "A"]   
nbColonnes = 14


# ---------------------------------------------------------------
# Partie réseau 
# ---------------------------------------------------------------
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


# ---------------------------------------------------------------
# Partie concurrente 
# ---------------------------------------------------------------
def clientSimulation(numero, place, resultats, verrouResultats):
    reponse = envoyerDemande("RESERVER;client" + str(numero) + ";" + idSalle + ";" + place)
    verrouResultats.acquire()
    resultats.append([numero, place, reponse])
    verrouResultats.release()


def lancerClients(places):
    resultats = []
    verrouResultats = threading.Lock()
    threads = []
    for i in range(len(places)):
        th = threading.Thread(target=clientSimulation,
                              args=(i + 1, places[i], resultats, verrouResultats))
        threads.append(th)
    for th in threads:
        th.start()         
    return threads, resultats, verrouResultats


def lireReservees():
    reponse = envoyerDemande("RESERVEES;" + idSalle)
    champs = reponse.split(";")
    reservees = {}
    if champs[0] == "OK":
        for element in champs[1:]:
            place, utilisateur = element.split(":")
            reservees[place] = utilisateur
    return reservees


# ---------------------------------------------------------------
# Version graphique
# ---------------------------------------------------------------
def modeGraphique():
    import tkinter as tk

    fond = "#1b1b24"
    jaune = "#ffe9a8"
    contourJaune = "#d9a441"
    gris = "#4a4a56"
    taille = 40
    pas = 48
    margeX = 40
    margeY = 30

    fenetre = tk.Tk()
    fenetre.title("Simulation de réservations concurrentes - Salle 1")
    fenetre.configure(bg=fond)

    largeur = margeX * 2 + nbColonnes * pas
    hauteur = margeY + len(lignes) * pas + 70
    zone = tk.Canvas(fenetre, width=largeur, height=hauteur, bg=fond, highlightthickness=0)
    zone.pack(padx=10, pady=10)

    etat = {
        "cible": "A3",
        "reservees": {},
        "resultats": None,      
        "verrou": None,
        "attendus": 0,
        "affiches": 0,
        "modeMemePlace": True,
        "enCours": False,
    }

    def dessinerSalle():
        zone.delete("all")
        for i in range(len(lignes)):
            for j in range(nbColonnes):
                place = lignes[i] + str(j + 1)
                x = margeX + j * pas
                y = margeY + i * pas
                if place in etat["reservees"]:
                    couleur = gris
                    contour = "#777788"
                else:
                    couleur = jaune
                    contour = contourJaune
                epaisseur = 2
                if place == etat["cible"]:
                    contour = "#ff5a5a"
                    epaisseur = 4
                # dossier + assise du fauteuil
                zone.create_rectangle(x, y, x + taille, y + taille - 8, fill=couleur,
                                      outline=contour, width=epaisseur, tags=("siege", place))
                zone.create_rectangle(x + 5, y + 14, x + taille - 5, y + taille,
                                      fill=couleur, outline=contour, width=epaisseur,
                                      tags=("siege", place))
                if place in etat["reservees"]:
                    texte = etat["reservees"][place].replace("client", "c")
                    zone.create_text(x + taille / 2, y + taille / 2, text=texte,
                                     fill="white", font=("Arial", 10, "bold"), tags=("siege", place))
                else:
                    zone.create_text(x + taille / 2, y + taille / 2 + 2, text=place,
                                     fill="#8a6a1f", font=("Arial", 8), tags=("siege", place))
        
        yEcran = margeY + len(lignes) * pas + 20
        zone.create_line(margeX, yEcran, largeur - margeX, yEcran, fill=contourJaune, width=4)
        zone.create_text(largeur / 2, yEcran + 22, text="Écran", fill=contourJaune,
                         font=("Arial", 14, "bold"))
        
        for i in range(len(lignes)):
            for j in range(nbColonnes):
                place = lignes[i] + str(j + 1)
                zone.tag_bind(place, "<Button-1>", lambda evenement, p=place: choisirPlace(p))

    def choisirPlace(place):
        etat["cible"] = place
        etiquetteCible.config(text="Place visée : " + place)
        dessinerSalle()

    def rafraichir():
        etat["reservees"] = lireReservees()
        dessinerSalle()

    def ecrire(texte):
        journal.config(state="normal")
        journal.insert("end", texte + "\n")
        journal.see("end")
        journal.config(state="disabled")

    def lancer(memePlace):
        if etat["enCours"]:
            return
        nb = int(spinNb.get())
        if memePlace:
            places = [etat["cible"]] * nb
        else:
            libres = []
            for i in range(len(lignes)):
                for j in range(nbColonnes):
                    p = lignes[i] + str(j + 1)
                    if p not in etat["reservees"]:
                        libres.append(p)
            places = random.sample(libres, min(nb, len(libres)))
        etat["modeMemePlace"] = memePlace
        etat["attendus"] = len(places)
        etat["affiches"] = 0
        etat["enCours"] = True
        ecrire("--- " + str(len(places)) + " clients, " +
               ("tous sur " + etat["cible"] if memePlace else "places différentes") + " ---")
        threads, resultats, verrouResultats = lancerClients(places)
        etat["resultats"] = resultats
        etat["verrou"] = verrouResultats
        fenetre.after(100, surveiller)

    def surveiller():
        etat["verrou"].acquire()
        nouveaux = etat["resultats"][etat["affiches"]:]
        etat["verrou"].release()
        for r in nouveaux:
            ecrire("client" + str(r[0]) + "  " + r[1] + "  ->  " + r[2])
        etat["affiches"] = etat["affiches"] + len(nouveaux)
        if etat["affiches"] < etat["attendus"]:
            fenetre.after(100, surveiller)
            return
        etat["verrou"].acquire()
        tous = list(etat["resultats"])
        etat["verrou"].release()
        nbOk = 0
        for r in tous:
            if r[2].startswith("OK"):
                nbOk = nbOk + 1
        compteur.config(text="Acceptées : " + str(nbOk) + "   Refusées : " + str(len(tous) - nbOk))
        rafraichir()
        if etat["modeMemePlace"]:
            if nbOk == 1:
                ecrire("Bilan : 1 seule réservation pour " + etat["cible"] + "  -> aucune double réservation")
            else:
                ecrire("Bilan : " + str(nbOk) + " réservations pour " + etat["cible"] + " ??? (place déjà prise avant le test ?)")
        else:
            ecrire("Bilan : " + str(nbOk) + " acceptées sur " + str(len(tous)))
        etat["enCours"] = False

    def reinitialiser():
        if etat["enCours"]:
            return
        ecrire(envoyerDemande("REINITIALISER"))
        compteur.config(text="Acceptées : 0   Refusées : 0")
        rafraichir()

    # --- panneau de commande ---
    panneau = tk.Frame(fenetre, bg=fond)
    panneau.pack(fill="x", padx=10)
    tk.Label(panneau, text="Nombre de clients :", bg=fond, fg="white").pack(side="left")
    spinNb = tk.Spinbox(panneau, from_=2, to=50, width=4)
    spinNb.delete(0, "end")
    spinNb.insert(0, "5")
    spinNb.pack(side="left", padx=5)
    tk.Button(panneau, text="Tous sur la place visée",
              command=lambda: lancer(True)).pack(side="left", padx=5)
    tk.Button(panneau, text="Places différentes",
              command=lambda: lancer(False)).pack(side="left", padx=5)
    tk.Button(panneau, text="Réinitialiser", command=reinitialiser).pack(side="left", padx=5)
    etiquetteCible = tk.Label(panneau, text="Place visée : A3", bg=fond, fg="#ff8a8a")
    etiquetteCible.pack(side="right")

    compteur = tk.Label(fenetre, text="Acceptées : 0   Refusées : 0", bg=fond, fg="white",
                        font=("Arial", 12, "bold"))
    compteur.pack(pady=4)

    journal = tk.Text(fenetre, height=9, width=100, bg="#10101a", fg="#d0d0e0", state="disabled")
    journal.pack(padx=10, pady=(0, 10))

    ecrire("Cliquez sur un siège pour choisir la place visée, puis lancez les clients.")
    rafraichir()
    fenetre.mainloop()


modeGraphique()
