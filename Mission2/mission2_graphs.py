import os
import numpy as np
import matplotlib.pyplot as plt

# Output directory
OUTPUT_DIR = "mission2_figures"
os.makedirs(OUTPUT_DIR, exist_ok=True)

plt.rcParams.update({
    "figure.figsize": (10, 6),
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.3
})


# ============================================================
# GRAPH 1: ALIASING AND ANTI-ALIAS FILTERING
# ============================================================

frequencies = [
    6351,  # 48 kHz reference
    1649,  # 8 kHz without anti-alias filter
    100    # 8 kHz with anti-alias filter
]

labels = [
    "48 kHz reference",
    "8 kHz without filter",
    "8 kHz with filter"
]

fig, ax = plt.subplots()

bars = ax.bar(labels, frequencies)

ax.set_title("Effect of Downsampling and Anti-Alias Filtering")
ax.set_ylabel("Measured Dominant Frequency (Hz)")
ax.set_ylim(0, 7500)

for bar, value in zip(bars, frequencies):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 120,
        f"{value} Hz",
        ha="center",
        fontweight="bold"
    )

ax.axhline(
    4000,
    linestyle="--",
    label="8 kHz Nyquist frequency (4000 Hz)"
)

ax.legend()
plt.xticks(rotation=10)
plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT_DIR, "mission2_aliasing_comparison.png"),
    bbox_inches="tight"
)
plt.close()


# ============================================================
# GRAPH 2: SQNR COMPARISON
# ============================================================

categories = [
    "on",
    "off",
    "stop",
    "go",
    "_unknown",
    "_silence"
]

sqnr = {
    "int16, S=1.0": [80.01, 77.62, 76.74, 76.26, 77.43, 72.04],
    "int8, S=1.0":  [31.79, 29.36, 28.53, 28.05, 29.10, 23.73],
    "int8, S=0.5":  [34.56, 34.18, 34.51, 34.04, 35.09, 29.82],
    "int8, S=0.25": [13.31, 13.98, 16.73, 18.24, 14.93, 35.82]
}

x = np.arange(len(categories))
width = 0.19

fig, ax = plt.subplots(figsize=(12, 7))

for i, (configuration, values) in enumerate(sqnr.items()):
    offset = (i - 1.5) * width

    bars = ax.bar(
        x + offset,
        values,
        width,
        label=configuration
    )

    ax.bar_label(
        bars,
        fmt="%.1f",
        fontsize=7,
        padding=2
    )

ax.set_title("SQNR Comparison Across Audio Categories")
ax.set_xlabel("Audio Category")
ax.set_ylabel("SQNR (dB)")
ax.set_xticks(x)
ax.set_xticklabels(categories)
ax.legend(title="Quantisation Configuration")
ax.set_ylim(0, 95)

plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT_DIR, "mission2_sqnr_comparison.png"),
    bbox_inches="tight"
)
plt.close()


# ============================================================
# GRAPH 3: SRAM VS PSRAM CAPACITY
# ============================================================

memory_types = ["SRAM", "PSRAM"]
durations = [7.25, 250]

fig, ax = plt.subplots()

bars = ax.bar(memory_types, durations)

ax.set_title("Maximum Tested Audio Recording Duration")
ax.set_ylabel("Recording Duration (seconds)")
ax.set_ylim(0, 280)

for bar, value in zip(bars, durations):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 5,
        f"{value} seconds",
        ha="center",
        fontweight="bold"
    )

plt.tight_layout()

plt.savefig(
    os.path.join(OUTPUT_DIR, "mission2_memory_capacity.png"),
    bbox_inches="tight"
)
plt.close()


print("\nAll Mission 2 graphs generated successfully!")

for filename in os.listdir(OUTPUT_DIR):
    print(os.path.join(OUTPUT_DIR, filename))