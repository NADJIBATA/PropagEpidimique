"""
Auteur     : Selim Kusursuz & Necip Atamnia
Université : Université Paris-Saclay
Projet     : Simulation Épidémique
Date       : 2025
"""

# --- Paramètres globaux ---
n = 1000
quarantine_rate = 0.2
num_hubs = 50

# --- Sliders pour interface graphique ---
SLIDER_CONFIGS = [
    {
        "label": "Taux d'infection",
        "from_": 0.01,
        "to": 1.0,
        "default": 0.40,
        "row": 0,
        "attr": "infection_slider",
    },
    {
        "label": "Temps de guérison",
        "from_": 3,
        "to": 21,
        "default": 8,
        "row": 1,
        "attr": "recovery_slider",
    },
    {
        "label": "Taux de vaccination",
        "from_": 0.0,
        "to": 0.9,
        "default": 0.00,
        "row": 3,
        "attr": "vaccination_slider",
    },
    {
        "label": "Jour de début du vaccin",
        "from_": 0,
        "to": 60,
        "default": 0,
        "row": 4,
        "attr": "vaccine_day_slider",
    },
    {
        "label": "Taux de quarantaine (max)",
        "from_": 0.0,
        "to": 0.9,
        "default": 0,
        "row": 5,
        "attr": "quarantine_slider",
    },
    {
        "label": "Accélération du vaccin",
        "from_": 0.0,
        "to": 0.1,
        "default": 0,
        "row": 6,
        "attr": "vaccination_acceleration_slider",
    },
]

# --- Préréglages (presets) ---
PRESETS = {
    "COVID-19": {
        "infection_slider": 0.2,
        "recovery_slider": 10,
        "vaccination_slider": 0.05,
        "vaccine_day_slider": 15,
    },
    "Grippe espagnole": {
        "infection_slider": 0.35,
        "recovery_slider": 14,
        "vaccination_slider": 0.0,
        "vaccine_day_slider": 60,
    }
}

# --- Stratégies de confinement (Checkboxes) ---
STRATEGY_CONFIGS = [
    {
        "label": "Stratégie 1 : Quarantaine dynamique (infectés)",
        "attr": "strategy_1_active",
        "row": 7,
    }
]
