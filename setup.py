"""
setup.py
--------
Script d'initialisation complet pour ChatBot-UQAC.
À lancer UNE SEULE FOIS avant le premier usage.

Ce script :
1. Initialise la base de données SQLite (crée les tables)
2. Vérifie que les dossiers nécessaires existent
3. Scrape les documents du site UQAC
4. Crée l'index vectoriel

Après ce script, tu n'as plus qu'à lancer :
    streamlit run app.py
"""

from pathlib import Path
from db import init_db, DB_PATH
from config import PERSIST_DIR
import scraper
import indexer
import sys

def main():
    print("Initialisation complète de ChatBot-UQAC...\n")
    
    # Vérifier si la base existe déjà
    if DB_PATH.exists():
        print("Une base de données existe déjà!")
        print("   Options:")
        print("   1. Migrer la base existante (recommandé)")
        print("   2. Supprimer et recréer tout")
        print("   3. Annuler")
        
        choice = input("\n   Choix (1/2/3): ").strip()
        
        if choice == "1":
            import migrate_db
            migrate_db.migrate()
            print("\nTu peux maintenant lancer l'application avec:")
            print("   streamlit run app.py")
            return
        elif choice == "2":
            DB_PATH.unlink()
            print("Ancienne base supprimée\n")
        else:
            print("Annulé")
            return
    
    # 1. Créer les tables SQLite
    print("Étape 1/4 : Création des tables SQLite...")
    init_db()
    print("Base de données initialisée (uqac.db)\n")
    
    # 2. Créer les dossiers nécessaires
    print("Étape 2/4 : Création des dossiers...")
    persist_dir = Path(PERSIST_DIR)
    if not persist_dir.exists():
        persist_dir.mkdir(parents=True, exist_ok=True)
        print(f"Dossier créé : {PERSIST_DIR}")
    else:
        print(f"Dossier existe déjà : {PERSIST_DIR}")
    
    models_dir = Path("models")
    if not models_dir.exists():
        models_dir.mkdir(parents=True, exist_ok=True)
        print(f"Dossier créé : models/")
    else:
        print(f"Dossier existe déjà : models/")
    
    # 3. Scraper les documents
    print("\nÉtape 3/4 : Scraping des documents UQAC...")
    print("   (Cela peut prendre quelques minutes...)")
    scraper.main()
    
    # 4. Indexer les documents
    print("\nÉtape 4/4 : Indexation vectorielle...")
    indexer.main()
    
    print("\n" + "="*60)
    print("Configuration complète terminée !")
    print("="*60)
    print("\nTu peux maintenant lancer l'application avec :")
    print("   streamlit run app.py")
    print("="*60)
    print("="*60)

if __name__ == "__main__":
    main()
