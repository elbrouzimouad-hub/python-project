# Gestion des emplois du temps

Dans le dossier contenant main.py, installer les dépendances et lancer l'application.

```sh
python -m pip install -r requirements.txt
python main.py
```

Choisir l’établissement avant de se connecter. Le planning FST reproduit la grille S5 fournie par l’équipe. Les comptes sont des comptes locaux de démonstration.

| Établissement | Administration | Enseignant | Étudiant |
|---|---|---|---|
| Faculté des Sciences et Techniques de Tanger | admin.demo@example.test | prof.demo@example.test | etudiant.demo@example.test |
| Faculté de médecine de Tanger | admin.med@example.test | prof.med@example.test | etudiant.med@example.test |

Mot de passe commun aux six comptes de démonstration : `mot_de_passe_demo_non_reel`.

## Présentation

1. À la FST, afficher le groupe G1 avec Théorie des graphes le lundi à 12:30 (cours) et 14:15 (TD), en E15. Le groupe suit 14 séances sur 5 jours.
2. Se déconnecter. Choisir la faculté de médecine et consulter sa salle Anatomie.
3. Depuis la connexion, choisir « Inscrire mon établissement ». Saisir le nom d'une troisième institution et les coordonnées du premier administrateur. La nouvelle institution démarre avec ce seul compte.
4. Dans « Utilisateurs », son administrateur crée les enseignants et les étudiants. Pour afficher un planning étudiant, créer sa filière et son groupe, puis associer le groupe à son compte.
5. Pour générer, renseigner les salles, les modules et les affectations puis choisir « Génération automatique ». Enregistrer le résultat pour le rendre visible aux enseignants et étudiants.

## Stockage et tests

La FST conserve ses fichiers historiques dans data/. Chaque autre établissement possède ses propres fichiers dans data/etablissements/ et son espace d’export dans exports/. Les identifiants des groupes ou des salles peuvent être identiques dans deux établissements. Le compte et le planning consultés appartiennent à l’établissement sélectionné. La sauvegarde de chaque établissement est accessible depuis son tableau de bord administrateur.

```sh
python -m unittest discover -s tests -q
```

## Jeu de données FST S5

Les sept modules ID_51 à ID_57, les jours, horaires, types et noms de salles proviennent du tableau fourni. Le planning enregistré reproduit ce tableau. Le générateur construit une proposition pour la semaine choisie. Après confirmation, tous les profils de cet établissement peuvent la consulter en choisissant une date de cette semaine. Les semaines sans publication utilisent le planning de référence.

Les quatre comptes étudiants utilisent des noms de démonstration. Les adresses sont etudiant.demo@example.test et etudiant.s5.2@example.test à etudiant.s5.4@example.test. Le compte prof.demo@example.test présente les séances du module Python. Les identifiants de connexion sont fictifs.

Hypothèses de démonstration à confirmer : G1 compte 30 étudiants, les capacités de E15, B11 et Amphi1 sont 40, 40 et 120 ; aucun équipement vérifié. Le champ volume horaire indique les 3 heures de la semaine représentée, pas le total semestriel. Pour ID_54, la grille cite les deux intervenants sans attribution précise : ELYUSUFI (cours) et AIT KBIR (TD) sont des affectations provisoires. TEC est le libellé fourni pour ID_57. Une réservation fictive en attente illustre le circuit de demande.

Les périodes FST sont stockées dans data/creneaux.json. Chaque autre établissement peut posséder son propre fichier de même structure ; en son absence le moteur et les vues utilisent les quatre périodes historiques.

## Matériel mobile

1. Dans l’espace administrateur, ouvrir **Matériel mobile** et ajouter un exemplaire avec un nom et un type. Pour tester, on peut créer « Projecteur démo 1 » de type « projecteur ». Chaque exemplaire dispose de son propre identifiant.
2. Dans **Affectations**, modifier une séance et renseigner « Équipements requis (types) ». Séparer plusieurs types par des virgules. Dans **Salles**, les équipements correspondent au matériel déjà installé.
3. Lancer la génération pour la semaine voulue et publier le résultat. Cliquer sur la séance dans la grille pour voir les exemplaires à apporter. Le moteur utilise d’abord le matériel fixe de la salle. Il attribue chaque appareil mobile à une seule activité par créneau.
4. Un enseignant peut aussi demander un équipement depuis la recherche de salles ou le formulaire de réservation. L’acceptation par l’administration réserve la salle et le matériel disponible pour cette date.

L’inventaire démarre vide dans chaque établissement. Les huit collections JSON d’origine gardent leurs clés. Les besoins sont associés aux séances dans `besoins_equipements.json`, les exemplaires sont dans `materiel.json` et les publications datées dans `plannings_semaines.json`. Ces fichiers sont créés à leur première écriture.

## Indisponibilité d’un enseignant

Depuis **Mes indisponibilités** (enseignant) ou **Disponibilités enseignants** (admin), choisir une date et un créneau. Pour une séance publiée touchée, le moteur cherche un autre placement encore à venir dans la même semaine. Il maintient les autres séances à leur place et contrôle la proposition avant publication. Si aucun déplacement direct ne convient, l’absence est enregistrée et le message demande à l’administration de revoir la semaine. Le planning précédent reste consultable. Supprimer une absence libère le créneau pour les prochaines générations.

## Sauvegarder un établissement

Dans **Tableau de bord**, cliquer sur **Sauvegarder les données**. Le message affiche le chemin du ZIP produit dans `sauvegardes/<identifiant de l’établissement>/`. Il contient les JSON de cet établissement, y compris les comptes, le calendrier, le matériel et les semaines publiées. Garder ce ZIP auprès de l’administration.

Pour vérifier une sauvegarde, extraire son contenu dans un dossier vide. Pour restaurer une copie de l’application, fermer cette copie et remplacer les fichiers JSON de l’établissement concerné par ceux du ZIP. Pour la FST, remplacer uniquement les JSON situés directement dans `data/`. Pour une autre école, utiliser son dossier existant sous `data/etablissements/`. Retirer dans la copie les JSON de cet établissement créés après la sauvegarde afin de retrouver son état exact.
