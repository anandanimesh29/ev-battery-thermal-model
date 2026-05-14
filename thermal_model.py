"""
EV Battery Cell Thermal Model
==============================
Physics-based simulation of lithium-ion cell temperature during
charge/discharge cycling with liquid cold plate cooling.

Author: Animesh Anand
Domain: HV Battery Systems | Thermal Engineering
Standards: GB 38031, UN38.3, ISO 12405-4

Engineering basis:
    Heat generation modeled via simplified Bernardi equation.
    Thermal path modeled as 1D resistance network: cell -> TIM -> cold plate -> coolant.
    Governing ODE: m*Cp*dT/dt = Q_gen - Q_cooling
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os

# ─────────────────────────────────────────────
# CELL PARAMETERS
# ─────────────────────────────────────────────
CELL_CAPACITY_AH    = 100.0      # Ah — representative 100 Ah prismatic
CELL_MASS_KG        = 0.90       # kg
CELL_CP_J_KGK       = 1050.0     # J/kg·K  — NMC chemistry average
CELL_RESISTANCE_OHM = 0.0015     # Ω — internal resistance (mid-life)
ENTROPY_FACTOR      = 0.05       # Fraction of ohmic heat from entropic term

# ─────────────────────────────────────────────
# THERMAL RESISTANCE NETWORK  [K/W]
# Cell core → surface → TIM/contact → cold plate → coolant
# For a 100Ah prismatic cell (~200cm² cooling area):
#   R = thickness / (k * area)  or  1 / (h * area)
# ─────────────────────────────────────────────
R_CELL_KW       = 0.08   # K/W — cell through-plane resistance (k~2 W/mK, 200cm²)
R_CONTACT_KW    = 0.05   # K/W — TIM resistance (k~4 W/mK, thin bondline)
R_COOLANT_KW    = 0.04   # K/W — cold plate convective (h~1000 W/m²K, 200cm²)
R_TOTAL_KW      = R_CELL_KW + R_CONTACT_KW + R_COOLANT_KW

# ─────────────────────────────────────────────
# COOLING SYSTEM
# ─────────────────────────────────────────────
T_COOLANT_C     = 25.0   # °C — coolant inlet temperature
T_INITIAL_C     = 25.0   # °C — cell starting temperature

# ─────────────────────────────────────────────
# SAFETY THRESHOLDS
# ─────────────────────────────────────────────
T_OPERATING_LIMIT_C = 45.0   # °C — recommended max operating temp
T_TRP_ONSET_DELTA   = 40.0   # °C above coolant — conservative TRP proximity flag
T_TRP_THRESHOLD_C   = T_COOLANT_C + T_TRP_ONSET_DELTA  # absolute TRP flag temp

# ─────────────────────────────────────────────
# SIMULATION SETTINGS
# ─────────────────────────────────────────────
C_RATES         = [1, 2, 3, 4]  # Discharge/charge rates to simulate
DURATION_S      = 3600          # Simulate 1 hour (3600 seconds)
DT_S            = 1.0           # Time step: 1 second

THERMAL_MASS    = CELL_MASS_KG * CELL_CP_J_KGK  # m*Cp [J/K]


def compute_heat_generation(c_rate: float) -> float:
    """
    Compute steady-state cell heat generation [W] at a given C-rate.

    Uses simplified Bernardi equation:
        Q = I^2 * R * (1 + entropy_factor)

    Args:
        c_rate: Charge/discharge rate (e.g., 1 = 1C = 100A for 100Ah cell)

    Returns:
        Heat generation in Watts
    """
    current_a = c_rate * CELL_CAPACITY_AH          # Current in Amps
    q_ohmic   = (current_a ** 2) * CELL_RESISTANCE_OHM
    q_total   = q_ohmic * (1 + ENTROPY_FACTOR)
    return q_total


def simulate_thermal(c_rate: float):
    """
    Simulate cell temperature over time using Euler integration of:
        m*Cp * dT/dt = Q_gen - Q_cooling

    Args:
        c_rate: Discharge C-rate

    Returns:
        time_arr: numpy array of time points [s]
        temp_arr: numpy array of cell temperatures [°C]
    """
    time_arr = np.arange(0, DURATION_S + DT_S, DT_S)
    temp_arr = np.zeros(len(time_arr))
    temp_arr[0] = T_INITIAL_C

    q_gen = compute_heat_generation(c_rate)

    for i in range(1, len(time_arr)):
        t_cell     = temp_arr[i - 1]
        q_cooling  = (t_cell - T_COOLANT_C) / R_TOTAL_KW
        dT_dt      = (q_gen - q_cooling) / THERMAL_MASS
        temp_arr[i] = t_cell + dT_dt * DT_S

    return time_arr, temp_arr


def classify_risk(peak_temp: float) -> str:
    """Classify thermal risk based on peak temperature."""
    if peak_temp < T_OPERATING_LIMIT_C:
        return "✅ Safe"
    elif peak_temp < T_TRP_THRESHOLD_C:
        return "⚠️  Monitor"
    else:
        return "🚨 Risk Zone"


def plot_results(results: dict, output_path: str):
    """
    Generate temperature vs. time plot for all C-rate scenarios.

    Args:
        results: dict of {c_rate: (time_arr, temp_arr)}
        output_path: file path to save the plot
    """
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.patch.set_facecolor("#0f1117")
    ax.set_facecolor("#0f1117")

    colors = {1: "#4fc3f7", 2: "#81c784", 3: "#ffb74d", 4: "#ef5350"}
    labels = {1: "1C — Normal driving", 2: "2C — Fast charging",
              3: "3C — Aggressive driving", 4: "4C — Peak regen"}

    for c_rate, (time_arr, temp_arr) in results.items():
        time_min = time_arr / 60  # convert to minutes
        ax.plot(time_min, temp_arr, color=colors[c_rate],
                linewidth=2.2, label=labels[c_rate])

    # Operating limit line
    ax.axhline(T_OPERATING_LIMIT_C, color="yellow", linewidth=1.2,
               linestyle="--", alpha=0.7)
    ax.text(61, T_OPERATING_LIMIT_C + 0.8, "Operating limit (45°C)",
            color="yellow", fontsize=8.5, alpha=0.85)

    # TRP threshold line
    ax.axhline(T_TRP_THRESHOLD_C, color="#ef5350", linewidth=1.2,
               linestyle=":", alpha=0.8)
    ax.text(61, T_TRP_THRESHOLD_C + 0.8, "TRP onset threshold (65°C)",
            color="#ef5350", fontsize=8.5, alpha=0.9)

    # Shaded risk zone
    ax.axhspan(T_TRP_THRESHOLD_C, 90, alpha=0.07, color="#ef5350")

    # Formatting
    ax.set_xlabel("Time (minutes)", color="white", fontsize=11)
    ax.set_ylabel("Cell Temperature (°C)", color="white", fontsize=11)
    ax.set_title("EV Battery Cell Thermal Model\nLiquid Cold Plate Cooling — Multi C-Rate Simulation",
                 color="white", fontsize=13, fontweight="bold", pad=15)

    ax.tick_params(colors="white", labelsize=9)
    for spine in ax.spines.values():
        spine.set_edgecolor("#444")

    ax.set_xlim(0, 62)
    ax.set_ylim(20, 80)
    ax.grid(True, color="#333", linewidth=0.5, alpha=0.6)

    legend = ax.legend(loc="upper left", fontsize=9.5, framealpha=0.2,
                       labelcolor="white", edgecolor="#555")

    # Annotation
    ax.text(0.98, 0.04,
            "Thermal model: Bernardi eq. | 1D resistance network\n"
            "Standards ref: GB 38031 | UN38.3 | ISO 12405-4",
            transform=ax.transAxes, fontsize=7.5, color="#aaa",
            ha="right", va="bottom", style="italic")

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  Plot saved → {output_path}")


def print_summary(results: dict):
    """Print a formatted results summary table to console."""
    print("\n" + "═" * 62)
    print("  EV BATTERY CELL THERMAL MODEL — RESULTS SUMMARY")
    print("═" * 62)
    print(f"  Coolant inlet temp : {T_COOLANT_C}°C")
    print(f"  Cold plate R_total : {R_TOTAL_KW} K/W")
    print(f"  Cell capacity      : {CELL_CAPACITY_AH} Ah (prismatic)")
    print("─" * 62)
    print(f"  {'C-Rate':<10} {'Current':>10} {'Q_gen':>10} {'Peak T':>10} {'ΔT':>8}  {'Risk'}")
    print("─" * 62)

    for c_rate, (time_arr, temp_arr) in results.items():
        current    = c_rate * CELL_CAPACITY_AH
        q_gen      = compute_heat_generation(c_rate)
        peak_temp  = np.max(temp_arr)
        delta_t    = peak_temp - T_COOLANT_C
        risk       = classify_risk(peak_temp)
        print(f"  {c_rate}C{'':<8} {current:>8.0f}A  {q_gen:>8.1f}W  "
              f"{peak_temp:>8.1f}°C  {delta_t:>6.1f}K  {risk}")

    print("═" * 62)
    print("\n  Thresholds:")
    print(f"    Operating limit : {T_OPERATING_LIMIT_C}°C")
    print(f"    TRP onset flag  : {T_TRP_THRESHOLD_C}°C  "
          f"(coolant + {T_TRP_ONSET_DELTA}°C, per GB 38031 margin)")
    print("═" * 62 + "\n")


def main():
    print("\n  Running EV Battery Cell Thermal Simulation...")
    print(f"  Simulating {len(C_RATES)} C-rate scenarios over {DURATION_S//3600} hour(s)...\n")

    results = {}
    for c_rate in C_RATES:
        time_arr, temp_arr = simulate_thermal(c_rate)
        results[c_rate] = (time_arr, temp_arr)
        print(f"  ✓  {c_rate}C simulation complete — peak: {np.max(temp_arr):.1f}°C")

    print_summary(results)

    os.makedirs("plots", exist_ok=True)
    plot_results(results, "plots/temperature_vs_time.png")

    print("  Done. See plots/temperature_vs_time.png for visualization.\n")


if __name__ == "__main__":
    main()
