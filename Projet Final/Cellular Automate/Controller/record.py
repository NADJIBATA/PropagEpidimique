from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from Model.Params.constants import n

def save_history_to_pdf(self, filename=None):
    """
    Sauvegarde deux graphiques dans un fichier PDF avec un résumé clair (sans emojis).
    """
    if filename is None:
        today = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"{today}_simulation_result.pdf"

    states = ["S", "I", "R", "V", "Q"]

    try:
        steps = len(next(iter(self.history.values())))
    except (StopIteration, TypeError):
        print("Aucune donnée d’historique à enregistrer.")
        return

    with PdfPages(filename) as pdf:
        # === Page 1: Graphique SIR ===
        fig1, ax1 = plt.subplots(figsize=(10, 6))
        for state in ["S", "I", "R"]:
            color = self.color_map.get(state, "black")
            ax1.plot(self.history[state], label=state, color=color)

        ax1.set_title("Évolution des états S, I, R")
        ax1.set_xlabel("Temps (jours)")
        ax1.set_ylabel("Proportion")
        ax1.set_ylim(0, 1)
        ax1.legend()
        fig1.tight_layout()
        pdf.savefig(fig1)

        # === Page 2: Vaccination + Quarantaine + Résumé ===
        fig2, ax2 = plt.subplots(figsize=(10, 6))
        for state in ["V", "Q"]:
            color = self.color_map.get(state, "black")
            ax2.plot(self.history[state], label=state, color=color)

        ax2.set_title("Vaccination, Quarantaine et Résumé")
        ax2.set_xlabel("Temps (jours)")
        ax2.set_ylabel("Proportion")
        ax2.set_ylim(0, 1)
        ax2.legend()

        # === Résumé texte à droite ===
        text_x = 1.02
        text_y = 0.9
        spacing = 0.06

        param_text = [
            f"Durée totale : {self.step} jours",
            f"Taux d'infection : {self.infection_prob:.2f}",
            f"Temps de rétablissement : {self.recovery_time} jours",
            f"Taux vaccination max : {self.vaccination_rate*100:.0f}% (dès jour {self.vaccine_start_day})",
        ]

        final_counts = {k: int(self.history[k][-1] * n) for k in states}
        final_percents = {k: (self.history[k][-1] * 100) for k in states}

        final_text = [
                f"Population totale : {n}",
                f"Sains : {final_counts['S']} ({final_percents['S']:.1f}%)",
                f"Infectés actuels : {final_counts['I']} ({final_percents['I']:.1f}%)",
                f"Infectés au total : {len(self.total_infected_set)}",
                f"Rétablis : {len(self.total_recovered_set)}",
                f"Vaccinés : {len(self.total_vaccinated_set)}",
                f"En quarantaine : {len(self.total_quarantined_set)}",
            ]


        for i, line in enumerate(param_text + [""] + final_text):
            ax2.text(
                text_x, text_y - i * spacing,
                line,
                transform=ax2.transAxes,
                fontsize=9,
                verticalalignment="top"
            )

        fig2.tight_layout()
        pdf.savefig(fig2)

    print(f"PDF sauvegardé avec succès : {filename}")
