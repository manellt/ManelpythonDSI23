# -*- coding: utf-8 -*-
"""
Application Pharmacie Complète avec:
- Pandas pour analyse de données
- Graphiques dynamiques (courbes)
- Menu complet
- Gestion avancée de base de données
- Top médicaments les plus vendus
- Page d'inscription
"""

from tkinter import *
from tkinter import ttk, messagebox, filedialog, simpledialog
import sqlite3
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import numpy as np


# ═══════════════════════════════════════════════════════════
# BASE DE DONNÉES ÉTENDUE
# ═══════════════════════════════════════════════════════════
class Database:
    def __init__(self):
        self.conn = sqlite3.connect('pharmacie_complete.db')
        self.cursor = self.conn.cursor()
        self.creer_tables()

    def creer_tables(self):
        # Table utilisateurs
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS utilisateurs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nom_complet TEXT,
                role TEXT DEFAULT 'pharmacien'
            )
        ''')

        # Table médicaments avec quantité vendue
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS medicaments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                quantite INTEGER NOT NULL,
                quantite_vendue INTEGER DEFAULT 0,
                type TEXT,
                date_expiration TEXT,
                prix REAL,
                date_ajout TEXT
            )
        ''')

        # Table ventes (historique)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS ventes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                medicament_id INTEGER,
                quantite INTEGER,
                prix_total REAL,
                date_vente TEXT,
                FOREIGN KEY (medicament_id) REFERENCES medicaments(id)
            )
        ''')
        
        self.conn.commit()

        # Ajouter admin si n'existe pas
        self.cursor.execute('SELECT * FROM utilisateurs WHERE username=?', ('admin',))
        if not self.cursor.fetchone():
            self.cursor.execute('''
                INSERT INTO utilisateurs (username, password, nom_complet, role)
                VALUES (?, ?, ?, ?)
            ''', ('admin', 'admin', 'Administrateur', 'admin'))
            self.conn.commit()

    def creer_utilisateur(self, username, password, nom_complet, role='pharmacien'):
        """Créer un nouvel utilisateur"""
        try:
            self.cursor.execute('''
                INSERT INTO utilisateurs (username, password, nom_complet, role)
                VALUES (?, ?, ?, ?)
            ''', (username, password, nom_complet, role))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def verifier_connexion(self, username, password):
        self.cursor.execute('''
            SELECT * FROM utilisateurs WHERE username=? AND password=?
        ''', (username, password))
        return self.cursor.fetchone()

    def ajouter_medicament(self, nom, qte, type_med, date_exp, prix):
        date_ajout = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute('''
            INSERT INTO medicaments (nom, quantite, quantite_vendue, type, date_expiration, prix, date_ajout)
            VALUES (?, ?, 0, ?, ?, ?, ?)
        ''', (nom, qte, type_med, date_exp, prix, date_ajout))
        self.conn.commit()
        return self.cursor.lastrowid

    def obtenir_medicaments(self):
        self.cursor.execute('SELECT * FROM medicaments ORDER BY nom')
        return self.cursor.fetchall()

    def obtenir_medicaments_pandas(self):
        """Retourner les médicaments en DataFrame Pandas"""
        df = pd.read_sql_query('SELECT * FROM medicaments ORDER BY nom', self.conn)
        return df

    def obtenir_top_medicaments(self, limite=5):
        """Top médicaments les plus vendus avec Pandas"""
        df = pd.read_sql_query('''
            SELECT nom, quantite_vendue, quantite, prix
            FROM medicaments
            WHERE quantite_vendue > 0
            ORDER BY quantite_vendue DESC
            LIMIT ?
        ''', self.conn, params=(limite,))
        return df

    def obtenir_ventes_pandas(self):
        """Historique des ventes en DataFrame"""
        df = pd.read_sql_query('''
            SELECT v.date_vente, m.nom, v.quantite, v.prix_total
            FROM ventes v
            JOIN medicaments m ON v.medicament_id = m.id
            ORDER BY v.date_vente DESC
        ''', self.conn)
        return df

    def rechercher_medicament(self, terme):
        self.cursor.execute('''
            SELECT * FROM medicaments WHERE nom LIKE ? OR type LIKE ?
        ''', (f'%{terme}%', f'%{terme}%'))
        return self.cursor.fetchall()

    def supprimer_medicament(self, id_med):
        self.cursor.execute('DELETE FROM medicaments WHERE id=?', (id_med,))
        self.conn.commit()

    def modifier_medicament(self, id_med, nom, qte, type_med, date_exp, prix):
        self.cursor.execute('''
            UPDATE medicaments
            SET nom=?, quantite=?, type=?, date_expiration=?, prix=?
            WHERE id=?
        ''', (nom, qte, type_med, date_exp, prix, id_med))
        self.conn.commit()

    def vendre_medicament(self, id_med, quantite):
        """Enregistrer une vente"""
        self.cursor.execute('SELECT quantite, prix FROM medicaments WHERE id=?', (id_med,))
        result = self.cursor.fetchone()

        if result and result[0] >= quantite:
            prix_total = result[1] * quantite

            # Mettre à jour stock et quantité vendue
            self.cursor.execute('''
                UPDATE medicaments
                SET quantite = quantite - ?, quantite_vendue = quantite_vendue + ?
                WHERE id=?
            ''', (quantite, quantite, id_med))

            # Enregistrer la vente
            date_vente = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.cursor.execute('''
                INSERT INTO ventes (medicament_id, quantite, prix_total, date_vente)
                VALUES (?, ?, ?, ?)
            ''', (id_med, quantite, prix_total, date_vente))

            self.conn.commit()
            return True
        return False

    def obtenir_statistiques(self):
        self.cursor.execute('SELECT COUNT(*) FROM medicaments')
        total = self.cursor.fetchone()[0]

        self.cursor.execute('SELECT SUM(quantite) FROM medicaments')
        qte_total = self.cursor.fetchone()[0] or 0

        self.cursor.execute('SELECT SUM(quantite * prix) FROM medicaments')
        valeur = self.cursor.fetchone()[0] or 0

        self.cursor.execute('SELECT SUM(quantite_vendue) FROM medicaments')
        total_vendu = self.cursor.fetchone()[0] or 0

        self.cursor.execute('SELECT SUM(prix_total) FROM ventes')
        chiffre_affaire = self.cursor.fetchone()[0] or 0

        return {
            'total': total,
            'quantite': qte_total,
            'valeur': valeur,
            'vendu': total_vendu,
            'ca': chiffre_affaire
        }

    def exporter_excel(self, chemin):
        """Exporter les données vers Excel avec Pandas"""
        df = self.obtenir_medicaments_pandas()
        df.to_excel(chemin, index=False)


# ═══════════════════════════════════════════════════════════
# PAGE D'INSCRIPTION
# ═══════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════
# PAGE DE CONNEXION (MODIFIÉE AVEC BOUTON INSCRIPTION)
# ═══════════════════════════════════════════════════════════

class PageConnexion:
    def __init__(self, master, db):
        self.master = master
        self.db = db
        
        master.title("Connexion - Pharmacie")
        master.geometry("450x600")
        master.config(bg="#1abc9c")
        self.centrer_fenetre(master, 450, 600)
        
        frame = Frame(master, bg="white", relief=RIDGE, bd=5)
        frame.place(relx=0.5, rely=0.5, anchor=CENTER, width=380, height=530)
        
        canvas = Canvas(frame, width=100, height=100, bg="white", highlightthickness=0)
        canvas.pack(pady=20)
        canvas.create_rectangle(40, 20, 60, 80, fill="#1abc9c", outline="")
        canvas.create_rectangle(25, 40, 75, 60, fill="#1abc9c", outline="")
        canvas.create_oval(10, 10, 90, 90, outline="#1abc9c", width=3)
        
        Label(frame, text="🏥 PHARMACIE", font=('Arial', 24, 'bold'), 
              bg="white", fg="#1abc9c").pack(pady=10)
        Label(frame, text="Gestion de Stock", font=('Arial', 12), 
              bg="white", fg="#7f8c8d").pack()
        
        form = Frame(frame, bg="white")
        form.pack(pady=30, padx=40, fill=BOTH)
        
        Label(form, text="Nom d'utilisateur", font=('Arial', 11), 
              bg="white", fg="#2c3e50").pack(anchor=W, pady=(10,5))
        self.entry_username = Entry(form, font=('Arial', 12), relief=SOLID, bd=1)
        self.entry_username.pack(fill=X, ipady=8)
        self.entry_username.insert(0, "admin")
        
        Label(form, text="Mot de passe", font=('Arial', 11), 
              bg="white", fg="#2c3e50").pack(anchor=W, pady=(20,5))
        self.entry_password = Entry(form, font=('Arial', 12), show="●", relief=SOLID, bd=1)
        self.entry_password.pack(fill=X, ipady=8)
        self.entry_password.insert(0, "admin")
        self.entry_password.bind('<Return>', lambda e: self.connexion())
        
        Button(form, text="Se connecter", font=('Arial', 12, 'bold'),
              bg="#1abc9c", fg="white", cursor="hand2", relief=FLAT,
              command=self.connexion).pack(fill=X, ipady=10, pady=(30,10))
        
        # === NOUVEAU BOUTON INSCRIPTION ===
        Button(form, text="📝 Créer un compte", font=('Arial', 11),
              bg="#3498db", fg="white", cursor="hand2", relief=FLAT,
              command=self.ouvrir_inscription).pack(fill=X, ipady=8, pady=(10,5))
        
        Label(frame, text="✅ admin / admin", font=('Arial', 9, 'italic'),bg="white", fg="#27ae60").pack(pady=5)
    
    def centrer_fenetre(self, fenetre, largeur, hauteur):
        screen_width = fenetre.winfo_screenwidth()
        screen_height = fenetre.winfo_screenheight()
        x = (screen_width - largeur) // 2
        y = (screen_height - hauteur) // 2
        fenetre.geometry(f'{largeur}x{hauteur}+{x}+{y}')
    
    def ouvrir_inscription(self):
        """Ouvrir la page d'inscription"""
        fenetre_inscription = Toplevel(self.master)
        PageInscription(fenetre_inscription, self.db, self.retour_apres_inscription)
    
    def retour_apres_inscription(self):
        """Fermer l'inscription et revenir à la connexion"""
        # Cette fonction est appelée quand l'inscription est terminée
        # On peut rafraîchir la page de connexion si nécessaire
        self.entry_username.delete(0, END)
        self.entry_password.delete(0, END)
        self.entry_username.focus()    

    def connexion(self):
        username = self.entry_username.get().strip()
        password = self.entry_password.get().strip()
        user = self.db.verifier_connexion(username, password)
        
        if user:
            self.master.destroy()
            root_app = Tk()
            GestionStockPharmacie(root_app, self.db, user)
            root_app.mainloop()
        else:
            messagebox.showerror("Erreur", "Identifiants incorrects!")
# ═══════════════════════════════════════════════════════════
# APPLICATION PRINCIPALE (inchangée)
# ═══════════════════════════════════════════════════════════

class GestionStockPharmacie:
    def __init__(self, master, db, user):
        self.master = master
        self.db = db
        self.user = user
        self.medicament_selectionne = None

        master.title("💊 Pharmacie - Gestion Complète avec Analyse")
        master.geometry("1400x800")
        master.config(bg="#ecf0f1")
        self.centrer_fenetre(master, 1400, 800)

        # Créer le menu
        self.creer_menu()

        # Interface
        self.creer_interface()
        self.afficher_statistiques()
        self.charger_medicaments()

    def centrer_fenetre(self, fenetre, largeur, hauteur):
        screen_width = fenetre.winfo_screenwidth()
        screen_height = fenetre.winfo_screenheight()
        x = (screen_width - largeur) // 2
        y = (screen_height - hauteur) // 2
        fenetre.geometry(f'{largeur}x{hauteur}+{x}+{y}')

    # ══════════════════════════════════════════════════════════
    # MENU
    # ══════════════════════════════════════════════════════════
    def creer_menu(self):
        menubar = Menu(self.master)

        # Menu Fichier
        menu_fichier = Menu(menubar, tearoff=0)
        menu_fichier.add_command(label="📊 Exporter vers Excel", command=self.exporter_excel)
        menu_fichier.add_command(label="🔄 Actualiser", command=self.charger_medicaments)
        menu_fichier.add_separator()
        menu_fichier.add_command(label="❌ Quitter", command=self.master.quit)
        menubar.add_cascade(label="Fichier", menu=menu_fichier)

        # Menu Base de Données
        menu_bd = Menu(menubar, tearoff=0)
        menu_bd.add_command(label="📋 Voir toutes les données (Pandas)",
                            command=self.afficher_donnees_pandas)
        menu_bd.add_command(label="🧹 Nettoyer données", command=self.nettoyer_bd)
        menu_bd.add_command(label="💾 Sauvegarde", command=self.sauvegarder_bd)
        menubar.add_cascade(label="Base de Données", menu=menu_bd)

        # Menu Analyse
        menu_analyse = Menu(menubar, tearoff=0)
        menu_analyse.add_command(label="📈 Top Médicaments",
                                 command=self.afficher_top_medicaments)
        menu_analyse.add_command(label="📉 Graphique Évolution",
                                 command=self.afficher_graphique_evolution)
        menu_analyse.add_command(label="💰 Analyse Ventes",
                                 command=self.analyse_ventes_pandas)
        menubar.add_cascade(label="Analyse", menu=menu_analyse)

        # Menu Aide
        menu_aide = Menu(menubar, tearoff=0)
        menu_aide.add_command(label="ℹ️ À propos", command=self.a_propos)
        menu_aide.add_command(label="📚 Aide", command=self.aide)
        menubar.add_cascade(label="Aide", menu=menu_aide)

        self.master.config(menu=menubar)

    def creer_interface(self):
        # Header
        frame_header = Frame(self.master, bg="#2c3e50", height=80)
        frame_header.pack(fill=X)
        frame_header.pack_propagate(False)

        Label(frame_header, text="💊 GESTION PHARMACIE - ANALYSE AVANCÉE",
              font=('Arial', 20, 'bold'), bg="#2c3e50", fg="white").pack(side=LEFT, padx=20, pady=15)

        Label(frame_header, text=f"👤 {self.user[3]}",
              font=('Arial', 11), bg="#2c3e50", fg="white").pack(side=RIGHT, padx=20)

        # Container principal
        container = Frame(self.master, bg="#ecf0f1")
        container.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # Colonne gauche (30%)
        colonne_gauche = Frame(container, bg="#ecf0f1", width=420)
        colonne_gauche.pack(side=LEFT, fill=BOTH, padx=(0,5))
        colonne_gauche.pack_propagate(False)

        self.creer_frame_statistiques(colonne_gauche)
        self.creer_frame_formulaire(colonne_gauche)

        # Colonne droite (70%)
        colonne_droite = Frame(container, bg="#ecf0f1")
        colonne_droite.pack(side=RIGHT, fill=BOTH, expand=True, padx=(5,0))

        self.creer_frame_actions(colonne_droite)
        self.creer_frame_tableau(colonne_droite)

    def creer_frame_statistiques(self, parent):
        frame = LabelFrame(parent, text="📊 STATISTIQUES TEMPS RÉEL",
                            font=('Arial', 12, 'bold'), bg="white",
                            relief=RIDGE, bd=2)
        frame.pack(fill=X, pady=(0,10))

        self.canvas_stats = Frame(frame, bg="white", height=180)
        self.canvas_stats.pack(fill=BOTH, padx=10, pady=10)
        self.canvas_stats.pack_propagate(False)

    def creer_frame_formulaire(self, parent):
        frame = LabelFrame(parent, text="➕ GESTION MÉDICAMENT",
                            font=('Arial', 12, 'bold'), bg="white",
                            relief=RIDGE, bd=2)
        frame.pack(fill=BOTH, expand=True)

        container = Frame(frame, bg="white")
        container.pack(fill=BOTH, expand=True, padx=15, pady=15)

        fields = [
            ("Nom:", "entry_nom"),
            ("Quantité:", "entry_qte"),
            ("Type:", "entry_type"),
            ("Date exp.:", "entry_date"),
            ("Prix (TND):", "entry_prix")
        ]

        for i, (label, var_name) in enumerate(fields):
            Label(container, text=label, font=('Arial', 10), bg="white").grid(
                row=i, column=0, sticky=W, pady=5)
            entry = Entry(container, font=('Arial', 11), relief=SOLID, bd=1)
            entry.grid(row=i, column=1, sticky=EW, pady=5, padx=(10,0))
            setattr(self, var_name, entry)

        container.columnconfigure(1, weight=1)

        # Boutons
        frame_btns = Frame(frame, bg="white")
        frame_btns.pack(fill=X, padx=15, pady=(0,15))

        buttons = [
            ("✅ Ajouter", "#27ae60", self.ajouter_medicament),
            ("✏️ Modifier", "#f39c12", self.modifier_medicament),
            ("🛒 Vendre", "#9b59b6", self.vendre_medicament),
            ("🔄 Nouveau", "#3498db", self.nouveau)
        ]

        for i, (text, color, cmd) in enumerate(buttons):
            Button(frame_btns, text=text, font=('Arial', 9, 'bold'),
                   bg=color, fg="white", cursor="hand2", relief=FLAT,
                   command=cmd).grid(row=i//2, column=i%2, sticky=EW,
                                     padx=2, pady=2)

        frame_btns.columnconfigure(0, weight=1)
        frame_btns.columnconfigure(1, weight=1)

    def creer_frame_actions(self, parent):
        frame = Frame(parent, bg="white", relief=RIDGE, bd=2, height=60)
        frame.pack(fill=X, pady=(0,10))
        frame.pack_propagate(False)

        Label(frame, text="🔍 RECHERCHE", font=('Arial', 11, 'bold'),
              bg="white").pack(side=LEFT, padx=10)

        self.entry_recherche = Entry(frame, font=('Arial', 11),
                                     relief=SOLID, bd=1, width=35)
        self.entry_recherche.pack(side=LEFT, padx=5)
        self.entry_recherche.bind('<KeyRelease>', lambda e: self.rechercher())

        Button(frame, text="🔄", font=('Arial', 12), bg="#3498db", fg="white",
               cursor="hand2", relief=FLAT, width=3,
               command=self.charger_medicaments).pack(side=LEFT, padx=2)

        Button(frame, text="🗑️", font=('Arial', 12), bg="#e74c3c", fg="white",
               cursor="hand2", relief=FLAT, width=3,
               command=self.supprimer_medicament).pack(side=LEFT, padx=2)

        Button(frame, text="📊", font=('Arial', 12), bg="#9b59b6", fg="white",
               cursor="hand2", relief=FLAT, width=3,
               command=self.afficher_top_medicaments).pack(side=LEFT, padx=2)

    def creer_frame_tableau(self, parent):
        frame = Frame(parent, bg="white", relief=RIDGE, bd=2)
        frame.pack(fill=BOTH, expand=True)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Treeview", font=('Arial', 10), rowheight=28)
        style.configure("Treeview.Heading", font=('Arial', 10, 'bold'),
                        background="#34495e", foreground="white")

        scrollbar = Scrollbar(frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        columns = ('ID', 'Nom', 'Stock', 'Vendu', 'Type', 'Date Exp.', 'Prix', 'Date Ajout')
        self.tree = ttk.Treeview(frame, columns=columns, show='headings',
                                 yscrollcommand=scrollbar.set)

        widths = {'ID': 40, 'Nom': 180, 'Stock': 60, 'Vendu': 60,
                  'Type': 100, 'Date Exp.': 90, 'Prix': 70, 'Date Ajout': 130}

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=widths.get(col, 100), anchor=CENTER)

        self.tree.column('Nom', anchor=W)
        self.tree.pack(fill=BOTH, expand=True, padx=5, pady=5)
        scrollbar.config(command=self.tree.yview)

        self.tree.bind('<<TreeviewSelect>>', self.selectionner_medicament)

    # ═══════════════════════════════════════════════════════════
    # STATISTIQUES AVEC GRAPHIQUE
    # ═══════════════════════════════════════════════════════════
    def afficher_statistiques(self):
        stats = self.db.obtenir_statistiques()

        for widget in self.canvas_stats.winfo_children():
            widget.destroy()

        # Créer graphique avec matplotlib
        fig = Figure(figsize=(4, 1.8), dpi=100)
        ax = fig.add_subplot(111)

        categories = ['Méd.', 'Stock', 'Vendu', 'CA (TND)']
        valeurs = [stats['total'], stats['quantite'],
                   stats['vendu'], stats['ca'] / 100]
        couleurs = ['#3498db', '#27ae60', '#f39c12', '#e74c3c']

        bars = ax.bar(categories, valeurs, color=couleurs, alpha=0.7)

        # Ajouter valeurs sur barres
        for bar, val in zip(bars, valeurs):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., height,
                    f'{int(val)}', ha='center', va='bottom', fontsize=9, fontweight='bold')

        ax.set_ylabel('Quantité', fontsize=9)
        ax.set_title('Vue d\'ensemble du stock', fontsize=10, fontweight='bold')
        ax.grid(axis='y', alpha=0.3)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.canvas_stats)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True)

    # ═══════════════════════════════════════════════════════════
    # FONCTIONS PANDAS
    # ═══════════════════════════════════════════════════════════
    def afficher_donnees_pandas(self):
        """Afficher toutes les données avec Pandas"""
        df = self.db.obtenir_medicaments_pandas()

        fenetre = Toplevel(self.master)
        fenetre.title("📋 Données Complètes (Pandas)")
        fenetre.geometry("900x500")

        frame = Frame(fenetre)
        frame.pack(fill=BOTH, expand=True, padx=10, pady=10)

        # Statistiques Pandas
        stats_text = f"""
        📊 STATISTIQUES PANDAS:
        - Nombre total: {len(df)}
        - Stock total: {df['quantite'].sum()}
        - Total vendu: {df['quantite_vendue'].sum()}
        - Valeur moyenne: {df['prix'].mean():.2f} TND
        - Prix max: {df['prix'].max():.2f} TND
        - Prix min: {df['prix'].min():.2f} TND
        """

        Label(frame, text=stats_text, font=('Arial', 10), justify=LEFT, bg="#ecf0f1").pack(fill=X, pady=(0,10))

        # Tableau avec scrollbar
        tree_frame = Frame(frame)
        tree_frame.pack(fill=BOTH, expand=True)

        scrollbar = Scrollbar(tree_frame)
        scrollbar.pack(side=RIGHT, fill=Y)

        tree = ttk.Treeview(tree_frame, columns=list(df.columns), show='headings', yscrollcommand=scrollbar.set)

        for col in df.columns:
            tree.heading(col, text=col)
            tree.column(col, width=100)

        for _, row in df.iterrows():
            tree.insert('', END, values=list(row))

        tree.pack(fill=BOTH, expand=True)
        scrollbar.config(command=tree.yview)

    def afficher_top_medicaments(self):
        """Top 5 médicaments avec Pandas et graphique"""
        df = self.db.obtenir_top_medicaments(5)

        if df.empty:
            messagebox.showinfo("Info", "Aucune vente enregistrée!")
            return

        fenetre = Toplevel(self.master)
        fenetre.title("🏆 Top Médicaments les Plus Vendus")
        fenetre.geometry("700x500")

        # Graphique
        fig = Figure(figsize=(7, 4), dpi=100)
        ax = fig.add_subplot(111)

        bars = ax.barh(df['nom'], df['quantite_vendue'], color='#e74c3c')
        ax.set_xlabel('Quantité Vendue', fontsize=11)
        ax.set_title('Top 5 Médicaments les Plus Vendus', fontsize=13, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)

        # Ajouter valeurs
        for i, (val, nom) in enumerate(zip(df['quantite_vendue'], df['nom'])):
            ax.text(val, i, f'  {val}', va='center', fontsize=10, fontweight='bold')

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=fenetre)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

        # Tableau détails
        frame = LabelFrame(fenetre, text="📊 Détails", font=('Arial', 10, 'bold'))
        frame.pack(fill=X, padx=10, pady=(0,10))

        tree = ttk.Treeview(frame, columns=('Nom', 'Vendu', 'Stock', 'Prix'), show='headings', height=5)

        for col in ['Nom', 'Vendu', 'Stock', 'Prix']:
            tree.heading(col, text=col)
            tree.column(col, width=150, anchor=CENTER)

        for _, row in df.iterrows():
            tree.insert('', END, values=(row['nom'], row['quantite_vendue'],
                                         row['quantite'], f"{row['prix']:.2f} TND"))

        tree.pack(fill=X, padx=5, pady=5)

    def analyse_ventes_pandas(self):
        """Analyse des ventes avec Pandas"""
        df_ventes = self.db.obtenir_ventes_pandas()

        if df_ventes.empty:
            messagebox.showinfo("Info", "Aucune vente!")
            return

        # Préparer les données
        df_ventes['date_vente'] = pd.to_datetime(df_ventes['date_vente'])

        fenetre = Toplevel(self.master)
        fenetre.title("📊 Analyse des Ventes")
        fenetre.geometry("800x600")

        # Stats texte
        total_ventes = len(df_ventes)
        ca_total = df_ventes['prix_total'].sum()

        Label(fenetre, text=f"Total ventes: {total_ventes} | CA: {ca_total:.2f} TND",
              font=('Arial', 12, 'bold'), bg="#27ae60", fg="white").pack(fill=X)

        # Graphique évolution
        fig = Figure(figsize=(8, 5), dpi=100)
        ax = fig.add_subplot(111)

        df_ventes_jour = df_ventes.groupby(df_ventes['date_vente'].dt.date)['prix_total'].sum()

        ax.plot(df_ventes_jour.index, df_ventes_jour.values, marker='o', linewidth=2)
        ax.fill_between(df_ventes_jour.index, df_ventes_jour.values, alpha=0.3)
        ax.set_xlabel('Date', fontsize=10)
        ax.set_ylabel('Chiffre d\'Affaires (TND)', fontsize=10)
        ax.set_title('Évolution du CA', fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        fig.autofmt_xdate()
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=fenetre)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

    def afficher_graphique_evolution(self):
        """Graphique d'évolution du stock"""
        df = self.db.obtenir_medicaments_pandas()

        if df.empty:
            messagebox.showinfo("Info", "Aucune donnée!")
            return

        fenetre = Toplevel(self.master)
        fenetre.title("📈 Évolution Stock vs Ventes")
        fenetre.geometry("900x600")

        fig = Figure(figsize=(9, 5), dpi=100)

        # Graphique 1: Stock par type
        ax1 = fig.add_subplot(121)
        stock_par_type = df.groupby('type')['quantite'].sum()
        ax1.pie(stock_par_type, labels=stock_par_type.index, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Stock par Type', fontweight='bold')

        # Graphique 2: Stock vs Vendu
        ax2 = fig.add_subplot(122)
        top10 = df.nlargest(10, 'quantite_vendue') if not df.empty else df
        x = np.arange(len(top10))
        width = 0.35

        ax2.bar(x - width/2, top10['quantite'], width, label='Stock')
        ax2.bar(x + width/2, top10['quantite_vendue'], width, label='Vendu')

        ax2.set_xlabel('Médicaments', fontsize=9)
        ax2.set_ylabel('Quantité', fontsize=9)
        ax2.set_title('Top 10: Stock vs Ventes', fontweight='bold')
        ax2.set_xticks(x)
        ax2.set_xticklabels(top10['nom'], rotation=45, ha='right', fontsize=8)
        ax2.legend()
        ax2.grid(axis='y', alpha=0.3)

        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=fenetre)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True, padx=10, pady=10)

    # ═══════════════════════════════════════════════════════════
    # FONCTIONS MENU
    # ═══════════════════════════════════════════════════════════
    def exporter_excel(self):
        """Exporter vers Excel avec Pandas"""
        chemin = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
        )

        if chemin:
            try:
                self.db.exporter_excel(chemin)
                messagebox.showinfo("✅ Succès", f"Données exportées vers:\n{chemin}")
            except Exception as e:
                messagebox.showerror("❌ Erreur", f"Erreur d'export:\n{str(e)}")

    def nettoyer_bd(self):
        """Nettoyer la base de données"""
        if messagebox.askyesno("⚠️ Confirmation",
                               "Supprimer tous les médicaments avec stock = 0?"):
            self.db.cursor.execute('DELETE FROM medicaments WHERE quantite = 0')
            self.db.conn.commit()
            self.charger_medicaments()
            messagebox.showinfo("✅", "Base de données nettoyée!")

    def sauvegarder_bd(self):
        """Sauvegarde de la base de données"""
        chemin = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("Database files", "*.db"), ("All files", "*.*")]
        )

        if chemin:
            import shutil
            shutil.copy('pharmacie_complete.db', chemin)
            messagebox.showinfo("✅", f"Sauvegarde créée:\n{chemin}")

    def a_propos(self):
        messagebox.showinfo("ℹ️ À propos",
                            "💊 Gestion Pharmacie v2.0\n\n"
                            "Fonctionnalités:\n"
                            "✅ Gestion stock\n"
                            "✅ Analyse Pandas\n"
                            "✅ Graphiques dynamiques\n"
                            "✅ Export Excel\n"
                            "✅ Top médicaments\n\n"
                            "Développé avec Python + Tkinter + Pandas")

    def aide(self):
        aide_text = """
        📚 GUIDE D'UTILISATION:

        🔹 AJOUTER: Remplir formulaire + ✅ Ajouter
        🔹 MODIFIER: Sélectionner + Modifier + ✏️ Modifier
        🔹 VENDRE: Sélectionner + Quantité + 🛒 Vendre
        🔹 SUPPRIMER: Sélectionner + 🗑️

        📊 MENU ANALYSE:
        - Top Médicaments: Les plus vendus
        - Graphique Évolution: Courbes et stats
        - Analyse Ventes: CA et tendances

        💾 MENU FICHIER:
        - Exporter Excel: Sauvegarde .xlsx
        """
        messagebox.showinfo("📚 Aide", aide_text)

    # ═══════════════════════════════════════════════════════════
    # CRUD
    # ═══════════════════════════════════════════════════════════
    def charger_medicaments(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for med in self.db.obtenir_medicaments():
            self.tree.insert('', END, values=med)

        self.afficher_statistiques()

    def rechercher(self):
        terme = self.entry_recherche.get().strip()

        for item in self.tree.get_children():
            self.tree.delete(item)

        if not terme:
            self.charger_medicaments()
            return

        for med in self.db.rechercher_medicament(terme):
            self.tree.insert('', END, values=med)

    def ajouter_medicament(self):
        nom = self.entry_nom.get().strip()
        qte = self.entry_qte.get().strip()
        type_med = self.entry_type.get().strip()
        date_exp = self.entry_date.get().strip()
        prix = self.entry_prix.get().strip()

        if not nom or not qte or not prix:
            messagebox.showwarning("⚠️", "Nom, Quantité et Prix obligatoires!")
            return

        try:
            self.db.ajouter_medicament(nom, int(qte), type_med, date_exp, float(prix))
            messagebox.showinfo("✅", f"Médicament '{nom}' ajouté!")
            self.nouveau()
            self.charger_medicaments()
        except Exception as e:
            messagebox.showerror("❌", f"Erreur de saisie!\n{e}")

    def modifier_medicament(self):
        if not self.medicament_selectionne:
            messagebox.showwarning("⚠️", "Sélectionnez un médicament!")
            return

        nom = self.entry_nom.get().strip()
        qte = self.entry_qte.get().strip()
        type_med = self.entry_type.get().strip()
        date_exp = self.entry_date.get().strip()
        prix = self.entry_prix.get().strip()

        try:
            self.db.modifier_medicament(self.medicament_selectionne[0],
                                        nom, int(qte), type_med, date_exp, float(prix))
            messagebox.showinfo("✅", "Modifié!")
            self.nouveau()
            self.charger_medicaments()
        except Exception as e:
            messagebox.showerror("❌", f"Erreur!\n{e}")

    def vendre_medicament(self):
        if not self.medicament_selectionne:
            messagebox.showwarning("⚠️", "Sélectionnez un médicament!")
            return

        qte = self.entry_qte.get().strip()
        if not qte:
            messagebox.showwarning("⚠️", "Entrez la quantité à vendre!")
            return

        try:
            if self.db.vendre_medicament(self.medicament_selectionne[0], int(qte)):
                messagebox.showinfo("✅", f"Vente enregistrée: {qte} unité(s)")
                self.nouveau()
                self.charger_medicaments()
            else:
                messagebox.showerror("❌", "Stock insuffisant!")
        except Exception as e:
            messagebox.showerror("❌", f"Erreur de vente!\n{e}")

    def supprimer_medicament(self):
        if not self.medicament_selectionne:
            messagebox.showwarning("⚠️", "Sélectionnez un médicament!")
            return

        if messagebox.askyesno("❓", f"Supprimer '{self.medicament_selectionne[1]}'?"):
            self.db.supprimer_medicament(self.medicament_selectionne[0])
            messagebox.showinfo("✅", "Supprimé!")
            self.nouveau()
            self.charger_medicaments()

    def selectionner_medicament(self, event):
        selection = self.tree.selection()
        if selection:
            values = self.tree.item(selection[0])['values']
            self.medicament_selectionne = values

            self.entry_nom.delete(0, END)
            self.entry_nom.insert(0, values[1])
            self.entry_qte.delete(0, END)
            self.entry_qte.insert(0, values[2])
            self.entry_type.delete(0, END)
            self.entry_type.insert(0, values[4])
            self.entry_date.delete(0, END)
            self.entry_date.insert(0, values[5])
            self.entry_prix.delete(0, END)
            self.entry_prix.insert(0, values[6])

    def nouveau(self):
        self.medicament_selectionne = None
        for entry in [self.entry_nom, self.entry_qte, self.entry_type,
                      self.entry_date, self.entry_prix]:
            entry.delete(0, END)
        self.entry_nom.focus()


# ============================================================
# LANCEMENT APPLICATION
# ============================================================
if __name__ == "__main__":
    root = Tk()
    db = Database()
    PageConnexion(root, db)
    root.mainloop()
    