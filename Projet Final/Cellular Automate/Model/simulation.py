import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# === Standard Library ===
import csv
import random
import threading
from datetime import datetime
import tkinter as tk
from tkinter import ttk, BooleanVar, Checkbutton
from itertools import count

# === Third-Party Libraries ===
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.animation as animation



# === Local Imports ===
from Model.Params.constants import (
    SLIDER_CONFIGS,
    PRESETS,
    STRATEGY_CONFIGS,
    n,
    quarantine_rate,
    num_hubs,
)
from Model.Params.utils import create_slider
from Controller.record import save_history_to_pdf
from Controller.update import (
    apply_infection,
    update_states,
    apply_quarantine,
    apply_vaccination,
)

from View.gui import custom_graph



degree_distribution = {
    1: 0.7,
    2: 0.4,
    3: 0.2,
}
G = custom_graph(n=n, degree_distribution=degree_distribution)

# -----------------------------
# Classe principale de l'application
# -----------------------------

class SimulationApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Simulation Épidémique Interactive")

        # === PANNEAU DE CONTRÔLE (À GAUCHE) ===

        control_frame = ttk.Frame(root)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=15, pady=10)

        # === Paramètres (Sliders) ===
        
        params_frame = ttk.LabelFrame(control_frame, text="Paramètres")
        params_frame.grid(row=0, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        for slider in SLIDER_CONFIGS:
            slider_widget = create_slider(
                params_frame,
                slider["label"],
                slider["from_"],
                slider["to"],
                slider["default"],
                slider["row"],
            )
            setattr(self, slider["attr"], slider_widget)

        # === Stratégies de confinement (Checkboxes) ===

        strategy_frame = ttk.LabelFrame(control_frame, text="Stratégies de confinement")
        strategy_frame.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        for strategy in STRATEGY_CONFIGS:
            var = BooleanVar(value=True)

            def on_toggle(s=strategy, v=var):
                status = "activée" if v.get() else "désactivée"
                print(f"{s['label']} : stratégie {status}")

            chk = Checkbutton(
                strategy_frame,
                text=strategy["label"],
                variable=var,
                command=on_toggle
            )
            chk.grid(row=strategy["row"], column=0, sticky="w")
            setattr(self, strategy["attr"], var)

        # === Options de préréglage ===

        preset_frame = ttk.Frame(control_frame)
        preset_frame.grid(row=2, column=0, columnspan=2, pady=(10, 0))

        self.preset_label = ttk.Label(preset_frame, text="Paramètres prédéfinis :")
        self.preset_label.grid(row=0, column=0, columnspan=2, pady=(0, 5))

        self.covid_button = ttk.Button(preset_frame, text="COVID-19", command=self.set_covid_params)
        self.covid_button.grid(row=1, column=0, padx=5)

        self.spanish_flu_button = ttk.Button(preset_frame, text="Grippe espagnole", command=self.set_spanish_flu_params)
        self.spanish_flu_button.grid(row=1, column=1, padx=5)

        # === Valeurs totales en temps réel (étiquettes) ===
        stats_frame = ttk.LabelFrame(control_frame, text="Statistiques Totales")
        stats_frame.grid(row=5, column=0, columnspan=2, pady=10, sticky="ew")

        self.total_infected_label = ttk.Label(stats_frame, text="Infectés : 0")
        self.total_infected_label.pack(anchor="w", padx=5)

        self.total_vaccinated_label = ttk.Label(stats_frame, text="Vaccinés : 0")
        self.total_vaccinated_label.pack(anchor="w", padx=5)

        self.total_quarantined_label = ttk.Label(stats_frame, text="En quarantaine : 0")
        self.total_quarantined_label.pack(anchor="w", padx=5)

        self.total_recovered_label = ttk.Label(stats_frame, text="Guéris : 0")
        self.total_recovered_label.pack(anchor="w", padx=5)

        # === Bouton pour lancer la simulation ===

        self.start_button = ttk.Button(
            control_frame, text="▶ Lancer la simulation", command=self.start_simulation
        )
        self.start_button.grid(row=3, column=0, columnspan=2, pady=15)

        # === PANNEAU DE GRAPHIQUES (À DROITE, EN HAUT ET EN BAS) ===
        self.canvas_frame = ttk.Frame(root, width=900, height=900)
        self.canvas_frame.pack_propagate(False)  # Boyutun dışarıdan değişmesini engelle
        self.canvas_frame.pack(side=tk.RIGHT, padx=10, pady=10)

        
        self.fig, (self.ax1, self.ax2, self.ax3) = plt.subplots(3, 1, figsize=(7, 12))  # 3 grafik
        self.fig.subplots_adjust(hspace=1) 

        
        self.credit_label = tk.Label(
            control_frame,
            text="SELIM KUSURSUZ, NADJIB ATAMNIA\nUNIVERSITÉ PARIS-SACLAY",
            fg="purple", 
            font=("Helvetica", 15, "italic"),
            justify="left"
        )
        self.credit_label.grid(row=4, column=0, columnspan=2, sticky="w", padx=5, pady=(0, 10))

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.canvas_frame)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill=tk.BOTH, expand=True)

        self.ani = None


    def apply_preset(self, preset_name):
        # === Applique un jeu de paramètres prédéfini selon le nom donné ===
        preset = PRESETS.get(preset_name)  # Récupère les valeurs du préréglage
        if preset:
            for attr, value in preset.items():
                if hasattr(self, attr):  # Vérifie que l’attribut existe
                    getattr(self, attr).set(value)  # Applique la valeur via .set (pour les sliders ou contrôles liés)

    def set_covid_params(self):
    # === Charge les paramètres prédéfinis pour une simulation de COVID-19 ===
         self.apply_preset("COVID-19")

    def set_spanish_flu_params(self):
        # === Charge les paramètres prédéfinis pour la grippe espagnole ===
        self.apply_preset("Grippe espagnole")

    def start_simulation(self):
        # === Si une animation précédente est en cours, on l’arrête proprement ===
        if self.ani:
            try:
                self.ani.event_source.stop()
            except Exception:
                pass  # Sécurité au cas où il n’y aurait pas d’animation active

        # === Nettoyage des anciens tracés (graphique réseau & courbes) ===
        self.ax1.clear()
        self.ax2.clear()

        # === Récupération du taux de quarantaine depuis le curseur GUI ===
        self.quarantine_rate_max = self.quarantine_slider.get()

        # === Paramètres récupérés depuis les sliders de l'interface graphique ===
        params = {
            "infection_prob": self.infection_slider.get(),  # Probabilité de contagion
            "recovery_time": int(self.recovery_slider.get()),  # Temps de guérison ou de quarantaine
            "vaccination_rate": self.vaccination_slider.get(),  # % de vaccination par jour
            "vaccination_acceleration": self.vaccination_acceleration_slider.get(),  # Accélération du taux de vaccination
            "vaccine_start_day": int(self.vaccine_day_slider.get()),  # Jour à partir duquel la vaccination commence
        }

        # === Lancement de la simulation dans un thread séparé pour ne pas bloquer l’interface ===
        threading.Thread(target=self.run_simulation, kwargs=params, daemon=False).start()

    def update_stats_labels(self):
        # === Met à jour les étiquettes de statistiques à l'écran ===
        self.total_infected_label.config(text=f"Infectés au total : {len(self.total_infected_set)}")     # Nombre total de personnes infectées
        self.total_vaccinated_label.config(text=f"Vaccinés : {len(self.total_vaccinated_set)}")          # Nombre total de personnes vaccinées
        self.total_quarantined_label.config(text=f"En quarantaine : {len(self.total_quarantined_set)}")  # Nombre total de personnes en quarantaine
        self.total_recovered_label.config(text=f"Rétablis : {len(self.total_recovered_set)}")            # Nombre total de personnes guéries

    def run_simulation(self, infection_prob, recovery_time, vaccination_rate, vaccination_acceleration, vaccine_start_day):
        # === Initialise la simulation avec les paramètres donnés ===
        self.setup_simulation(infection_prob, recovery_time, vaccination_rate, vaccination_acceleration, vaccine_start_day)

        # === Démarre l'animation: appel à update() à chaque "frame" (tous les 300ms) ===
        self.ani = animation.FuncAnimation(self.fig, self.update, frames=count(), interval=300, repeat=False)

        # === Redessine l’interface graphique (matplotlib + tkinter) ===
        self.canvas.draw()

    def setup_simulation(self, infection_prob, recovery_time, vaccination_rate, vaccination_acceleration, vaccine_start_day):
        # === Création du graphe initial avec une distribution de degré personnalisée ===
        self.G = custom_graph(n=n, degree_distribution=degree_distribution)

        # === Positionnement des nœuds pour l'affichage (layout circulaire étiré pour meilleure visibilité) ===
        raw_pos = nx.circular_layout(self.G)
        self.pos = {node: (x * 300, y * 800) for node, (x, y) in raw_pos.items()}  # Mise à l’échelle des positions pour l’affichage

        self.quarantine_edges = {}   # Pour stocker les arêtes supprimées pendant la quarantaine
        self.to_quarantine = []      # File d’attente des nœuds à mettre en quarantaine

        # === Définition des couleurs par état (pour les graphiques) ===
        self.color_map = {
            "S": "blue",     # Susceptible (sain)
            "I": "red",      # Infecté
            "R": "green",    # Rétabli (immunisé naturellement)
            "V": "orange",   # Vacciné
            "Q": "purple",   # En quarantaine
        }

        # === Ensembles pour suivi global de l’épidémie ===
        self.total_infected_set = set()
        self.total_vaccinated_set = set()
        self.total_quarantined_set = set()
        self.total_recovered_set = set()

        # === Stockage dans les métadonnées du graphe (facilement accessible dans d'autres fonctions) ===
        self.G.graph["total_vaccinated_set"] = self.total_vaccinated_set
        self.G.graph["total_quarantined_set"] = self.total_quarantined_set
        self.G.graph["total_recovered_set"] = self.total_recovered_set
        self.G.graph["total_infected_set"] = self.total_infected_set  # ← ajouté pour cohérence

        # === Sélection aléatoire de nœuds hub pour créer une connectivité supplémentaire (réseau plus réaliste) ===
        hub_nodes = random.sample(list(self.G.nodes), num_hubs)
        for node in self.G.nodes:
            self.G.nodes[node].update(state="S", days_infected=0, days_immune=0, days_in_quarantine=0)  # Initialisation de l’état de chaque nœud
            if node not in hub_nodes:
                self.G.add_edge(node, random.choice(hub_nodes))  # Connexion des non-hubs à des hubs (injection d’un peu de structure)

        # === Infection initiale — le "patient zéro" ===
        patient_zero = random.choice(list(self.G.nodes))
        self.G.nodes[patient_zero]["state"] = "I"  # Premier infecté
        self.total_infected_set.add(patient_zero)  # Ajout au suivi

        # === Initialisation de l’historique pour les graphiques (courbes S, I, R, etc.) ===
        self.history = {k: [] for k in self.color_map}

        self.pending_infections = []  # Liste des infections différées (incubation)
        self.vaccine_applied = False  # Drapeau indiquant si la vaccination a commencé

        # === Paramètres de vaccination à stocker ===
        self.vaccination_rate = vaccination_rate
        self.vaccination_acceleration = vaccination_acceleration
        self.vaccine_start_day = vaccine_start_day

        # === Initialisation des variables globales ===
        self.step = 0                          # Jour courant de la simulation
        self.infection_prob = infection_prob  # Probabilité de transmission
        self.recovery_time = recovery_time    # Durée pour se rétablir (ou pour incubation)
    
    def get_colors(self):
        return [self.color_map.get(self.G.nodes[n]["state"], "gray") for n in self.G.nodes]

    def update(self, frame):
        self.step += 1  # Incrémentation du pas de temps (jour par jour)

        # === Contrôle de la stratégie de quarantaine ===
        strategy_1 = self.strategy_1_active.get()  # Vérifie si la stratégie de quarantaine est activée (via une case à cocher GUI)

        if strategy_1:
            apply_quarantine(self.G, self.quarantine_slider.get(), self.quarantine_edges)  # Applique la quarantaine si activée

        # === Gérer les infections différées (incubation ou délai d’apparition) ===
        new_symptomatic = []         # Liste des personnes qui deviennent symptomatiques aujourd'hui
        remaining_pending = []       # Les autres restent en incubation
        for node, days_left in self.pending_infections:
            if self.G.nodes[node]["state"] == "V":
                continue  # Si la personne est vaccinée, elle ne développe pas l'infection

            if days_left - 1 <= 0:
                new_symptomatic.append(node)  # Prête à devenir symptomatique
            else:
                remaining_pending.append((node, days_left - 1))  # Encore en incubation
        self.pending_infections = remaining_pending  # Met à jour la liste d’attente

        # === Déclenche les nouvelles infections symptomatiques ===
        for node in new_symptomatic:
            self.G.nodes[node]["state"] = "I"  # Devient infecté
            self.G.nodes[node]["days_infected"] = 0  # Réinitialise la durée d’infection
            self.G.nodes[node]["days_symptomatic"] = 0
            self.to_quarantine.append(node)  # Marque pour mise en quarantaine
            self.total_infected_set.add(node)  # Ajoute aux statistiques globales

        # === Propagation de l'infection aux voisins selon une probabilité ===
        apply_infection(self.G, self.infection_prob, self.pending_infections, self.total_infected_set)

        # === Application de la stratégie de vaccination si le jour est venu ===
        if self.step >= self.vaccine_start_day:
            applied, num_vaccinated = apply_vaccination(
                self.G, self.step, self.vaccine_start_day, self.vaccination_rate,
                self.vaccination_acceleration, self.total_vaccinated_set, self.pending_infections
            )
            if applied:
                print(f"Aşı uygulandı. Gün: {self.step}, Kişi sayısı: {num_vaccinated}")  # Affiche dans la console

        # === Vérifie si l’épidémie est terminée (plus d’infectés) ===
        if not any(self.G.nodes[n]["state"] == "I" for n in self.G.nodes):
            print(f"Épidémie terminée au jour {frame + 1}")
            if self.ani:
                self.ani.event_source.stop()  # Stoppe l’animation
                save_history_to_pdf(self)    # Sauvegarde les données en PDF
            return

        # === Mise à jour des états (I → R, Q → I, etc.) ===
        new_states = {}
        update_states(self.G, new_states, self.recovery_time, self.quarantine_edges)

        # === Mise à jour du graphe réseau (ax1) ===
        self.ax1.clear()
        nx.draw(self.G, self.pos, node_color=self.get_colors(), node_size=20, ax=self.ax1)  # Affichage du graphe
        self.ax1.set_title(f"Étape {frame + 1}")
        self.ax1.axis("off")

        # === Comptage des états pour le suivi épidémique ===
        total_nodes = len(self.G.nodes)
        count_S = sum(1 for node in self.G.nodes if self.G.nodes[node]["state"] in ("S", "V"))  # Sains (inclut vaccinés pour la courbe S)
        count_I = sum(1 for node in self.G.nodes if self.G.nodes[node]["state"] == "I")         # Infectés
        count_R = sum(1 for node in self.G.nodes if self.G.nodes[node]["state"] == "R")         # Rétablis
        count_V = sum(1 for node in self.G.nodes if self.G.nodes[node]["state"] == "V")         # Vaccinés
        count_Q = sum(1 for node in self.G.nodes if self.G.nodes[node]["state"] == "Q")         # En quarantaine

        total_R = count_R + count_V  # Immunité collective = guéris + vaccinés

        # Enregistrement de l'évolution au fil du temps (historique pour les graphiques)
        self.history["S"].append(count_S / total_nodes)
        self.history["I"].append(count_I / total_nodes)
        self.history["R"].append(total_R / total_nodes)
        self.history["V"].append(count_V / total_nodes)
        self.history["Q"].append(count_Q / total_nodes)

        # === Mise à jour du graphique SIR (ax2) ===
        self.ax2.clear()
        for key in ["S", "I", "R"]:
            self.ax2.plot(self.history[key], label=key, color=self.color_map[key])  # Traces des courbes SIR

        self.ax2.set_ylim(0, 1)
        self.ax2.legend()
        self.ax2.set_title("Évolution SIR")
        self.ax2.set_xlabel("Temps")
        self.ax2.set_ylabel("Proportion")

        # === Mise à jour du graphique quarantaine/vaccination (ax3) ===
        self.ax3.clear()
        for key in ["Q", "V"]:
            self.ax3.plot(self.history[key], label=key, color=self.color_map[key])  # Courbes pour Q et V

        self.ax3.set_ylim(0, 1)
        self.ax3.legend()
        self.ax3.set_title("Évolution de la quarantaine et de la vaccination")
        self.ax3.set_xlabel("Temps")
        self.ax3.set_ylabel("Proportion")

        # === Mise à jour des statistiques à l’écran (textes, étiquettes, etc.) ===
        self.update_stats_labels()
