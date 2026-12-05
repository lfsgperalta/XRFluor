#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
eff_compute.py

Computes the analytical intrinsic efficiency of a Si-PIN or SDD detector
with a Beryllium window, accounting for photon attenuation in an intermediate air layer.
The output is saved as a headerless text file with two columns: Energy (keV) and Efficiency.

The attenuation coefficients can be taken from one of two sources:
  - xraydb (called directly, Elam tables)
  - XCOMDB: the per-element tables Z.csv built with makeXCOMDB.py (NIST XCOM). Any folder
    with the same structure (e.g. XRAYDB built with build_murho.py) can also be used.

XCOMDB files (Z.csv, no header, CSV, 8 columns, all coefficients in cm2/g):
    1: energy (keV)   2: coherent   3: incoherent   4: photoelectric
    5: pair (nuclear) 6: pair (electron)   7: total with coherent   8: total without coherent
Files used: 4.csv (Be), 14.csv (Si) and 6.csv, 7.csv, 8.csv, 18.csv (C, N, O, Ar for air).
Values at the requested energies are obtained by log-log interpolation.

Formula used:
eff = exp(-mu_air * rho_air * x_air) * exp(-mu_Be * rho_Be * x_Be)
      * (1 - exp(-mu_photo_Si * rho_Si * x_Si))
where mu_air is the mass-fraction-weighted sum of the mass attenuation coefficients of
C, N, O and Ar (NIST dry air composition).

Author: Íris Gemini (AI) / Claude (AI) / L. Peralta
Date: October 2026 (data sources revised October 2026)
"""

import os
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# Attempt to import xraydb
try:
    import xraydb
except ImportError:
    xraydb = None

# Material densities (NIST standard) in g/cm3
RHO_AIR = 0.001205
RHO_BE = 1.848
RHO_SI = 2.33

# NIST dry air composition (MASS fractions), by atomic number
AIR_MASS_FRACTIONS_Z = {6: 0.000124, 7: 0.755268, 8: 0.231781, 18: 0.012827}
Z_BE, Z_SI = 4, 14
SYMBOLS = {4: 'Be', 6: 'C', 7: 'N', 8: 'O', 14: 'Si', 18: 'Ar'}

DB_XRAYDB = "xraydb (direct)"
DB_XCOMDB = "XCOMDB (NIST XCOM files)"
DATABASES = [DB_XRAYDB, DB_XCOMDB]


# ----------------------------------------------------------------------------
# Source 1: xraydb called directly
# ----------------------------------------------------------------------------
def mu_xraydb(z, energies_kev, kind):
    """Mass attenuation coefficient (cm2/g) of element Z; kind = 'total' or 'photo'."""
    return np.asarray(xraydb.mu_elam(SYMBOLS[z], energies_kev * 1e3, kind=kind))


# ----------------------------------------------------------------------------
# Source 2: XCOMDB files
# ----------------------------------------------------------------------------
class ElementTable:
    """Z.csv of XCOMDB with log-log interpolation of the total and photoelectric columns."""

    def __init__(self, folder, z):
        self.path = os.path.join(folder, f"{z}.csv")
        if not os.path.isfile(self.path):
            raise FileNotFoundError(self.path)
        data = np.loadtxt(self.path, delimiter=',', ndmin=2)
        if data.shape[1] < 8:
            raise ValueError(f"{os.path.basename(self.path)}: expected 8 columns, found {data.shape[1]}.")
        data = data[np.argsort(data[:, 0], kind='stable')]
        e = data[:, 0].copy()
        # Repeated energies (absorption edges, e.g. in tables replaced by hand): nudge the post-edge point
        for i in range(1, len(e)):
            if e[i] <= e[i - 1]:
                e[i] = e[i - 1] * (1.0 + 1e-6)
        self.e = e
        self.total = np.clip(data[:, 6], 1e-30, None)   # total with coherent scattering
        self.photo = np.clip(data[:, 3], 1e-30, None)   # photoelectric absorption

    def _interp(self, energies_kev, y):
        tol = 1e-9
        if energies_kev.min() < self.e[0] * (1 - tol) or energies_kev.max() > self.e[-1] * (1 + tol):
            raise ValueError(f"{os.path.basename(self.path)}: table covers {self.e[0]:g}-{self.e[-1]:g} keV, "
                             f"requested {energies_kev.min():g}-{energies_kev.max():g} keV.")
        x = np.clip(energies_kev, self.e[0], self.e[-1])
        return np.exp(np.interp(np.log(x), np.log(self.e), np.log(y)))

    def mu_total(self, energies_kev):
        return self._interp(energies_kev, self.total)

    def mu_photo(self, energies_kev):
        return self._interp(energies_kev, self.photo)


def load_tables(folder):
    """Load the tables needed by the calculation; report all missing files at once."""
    if not folder or not os.path.isdir(folder):
        raise ValueError("Select the XCOMDB folder.")
    needed = [Z_BE, Z_SI] + list(AIR_MASS_FRACTIONS_Z)
    missing = [f"{z}.csv ({SYMBOLS[z]})" for z in needed if not os.path.isfile(os.path.join(folder, f"{z}.csv"))]
    if missing:
        raise FileNotFoundError("Missing in " + folder + ": " + ", ".join(missing))
    return {z: ElementTable(folder, z) for z in needed}


# ----------------------------------------------------------------------------
# Efficiency
# ----------------------------------------------------------------------------
def compute_efficiency_curve(db, energies_kev, x_air_cm, x_be_cm, x_si_cm, xcomdb_dir=None):
    """Return the efficiency array for the chosen attenuation source."""
    if db == DB_XCOMDB:
        tables = load_tables(xcomdb_dir)
        mu_air = sum(w * tables[z].mu_total(energies_kev) for z, w in AIR_MASS_FRACTIONS_Z.items())
        mu_be = tables[Z_BE].mu_total(energies_kev)
        mu_si_photo = tables[Z_SI].mu_photo(energies_kev)
    elif db == DB_XRAYDB:
        if xraydb is None:
            raise ImportError("The 'xraydb' library is not installed.\n"
                              "Please install it via: pip install xraydb")
        mu_air = sum(w * mu_xraydb(z, energies_kev, 'total') for z, w in AIR_MASS_FRACTIONS_Z.items())
        mu_be = mu_xraydb(Z_BE, energies_kev, 'total')
        mu_si_photo = mu_xraydb(Z_SI, energies_kev, 'photo')
    else:
        raise ValueError(f"Unknown database: {db}")

    term_air = np.exp(-mu_air * RHO_AIR * x_air_cm)
    term_be = np.exp(-mu_be * RHO_BE * x_be_cm)
    term_si = 1.0 - np.exp(-mu_si_photo * RHO_SI * x_si_cm)
    return term_air * term_be * term_si


# ----------------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------------
class EffComputeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("eff_compute - Detector Efficiency Calculator")
        self.root.geometry("560x560")
        self.root.resizable(False, False)

        style = ttk.Style()
        style.theme_use('clam')

        frame = ttk.Frame(root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        lbl_title = ttk.Label(frame, text="Analytical Detector Efficiency Computation",
                              font=("Helvetica", 12, "bold"))
        lbl_title.grid(row=0, column=0, columnspan=3, pady=(0, 15), sticky="w")

        ttk.Label(frame, text="Minimum Energy (keV):").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_emin = ttk.Entry(frame, width=15)
        self.ent_emin.insert(0, "1.0")
        self.ent_emin.grid(row=1, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Maximum Energy (keV):").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_emax = ttk.Entry(frame, width=15)
        self.ent_emax.insert(0, "60.0")
        self.ent_emax.grid(row=2, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Energy Step (keV):").grid(row=3, column=0, sticky="w", pady=5)
        self.ent_step = ttk.Entry(frame, width=15)
        self.ent_step.insert(0, "0.1")
        self.ent_step.grid(row=3, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Air Distance x(air) [cm]:").grid(row=4, column=0, sticky="w", pady=5)
        self.ent_xair = ttk.Entry(frame, width=15)
        self.ent_xair.insert(0, "1.0")
        self.ent_xair.grid(row=4, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Be Window Thickness [micron]:").grid(row=5, column=0, sticky="w", pady=5)
        self.ent_xbe = ttk.Entry(frame, width=15)
        self.ent_xbe.insert(0, "12.5")
        self.ent_xbe.grid(row=5, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Si Crystal Thickness [micron]:").grid(row=6, column=0, sticky="w", pady=5)
        self.ent_xsi = ttk.Entry(frame, width=15)
        self.ent_xsi.insert(0, "500.0")
        self.ent_xsi.grid(row=6, column=1, sticky="w", pady=5)

        # Attenuation database
        ttk.Label(frame, text="Attenuation database:").grid(row=7, column=0, sticky="w", pady=5)
        self.cmb_db = ttk.Combobox(frame, values=DATABASES, state="readonly", width=26)
        self.cmb_db.current(0)
        self.cmb_db.grid(row=7, column=1, columnspan=2, sticky="w", pady=5)
        self.cmb_db.bind("<<ComboboxSelected>>", self.on_db_change)

        # XCOMDB folder (enabled only for XCOMDB)
        ttk.Label(frame, text="XCOMDB folder:").grid(row=8, column=0, sticky="w", pady=5)
        self.ent_xcomdb = ttk.Entry(frame, width=25)
        self.ent_xcomdb.insert(0, "./XCOMDB")
        self.ent_xcomdb.config(state="disabled")
        self.ent_xcomdb.grid(row=8, column=1, sticky="w", pady=5)
        self.btn_browse = ttk.Button(frame, text="Browse...", command=self.browse_xcomdb, state="disabled")
        self.btn_browse.grid(row=8, column=2, sticky="w", padx=(5, 0), pady=5)

        ttk.Label(frame, text="Output Filename:").grid(row=9, column=0, sticky="w", pady=5)
        self.ent_filename = ttk.Entry(frame, width=25)
        self.ent_filename.insert(0, "Eff_det.dat")
        self.ent_filename.grid(row=9, column=1, sticky="w", pady=5)

        self.btn_run = tk.Button(frame, text="Compute and Save Efficiency", bg="red", fg="white",
                                 command=self.compute_efficiency)
        self.btn_run.grid(row=10, column=0, columnspan=3, pady=20, sticky="ew")

        self.lbl_status = ttk.Label(frame, text="Ready.", font=("Helvetica", 9, "italic"), foreground="gray")
        self.lbl_status.grid(row=11, column=0, columnspan=3, sticky="w", pady=(5, 0))

    def on_db_change(self, _event=None):
        state = "normal" if self.cmb_db.get() == DB_XCOMDB else "disabled"
        self.ent_xcomdb.config(state=state)
        self.btn_browse.config(state=state)

    def browse_xcomdb(self):
        folder = filedialog.askdirectory(title="XCOMDB folder (Z.csv files)")
        if folder:
            self.ent_xcomdb.delete(0, tk.END)
            self.ent_xcomdb.insert(0, folder)

    def compute_efficiency(self):
        try:
            emin = float(self.ent_emin.get())
            emax = float(self.ent_emax.get())
            step = float(self.ent_step.get())
            x_air_cm = float(self.ent_xair.get())
            x_be_mu = float(self.ent_xbe.get())
            x_si_mu = float(self.ent_xsi.get())
            filename = self.ent_filename.get().strip()
        except ValueError:
            messagebox.showerror("Input Error", "Please ensure all parameters are valid numerical values.")
            return

        if emin <= 0 or step <= 0 or emax <= emin or x_air_cm < 0 or x_be_mu < 0 or x_si_mu <= 0:
            messagebox.showerror("Validation Error",
                                 "Please verify the parameters (thicknesses must be positive, "
                                 "Emin > 0 and Emax > Emin).")
            return

        if not filename:
            filename = "eff-det.dat"

        db = self.cmb_db.get()
        xcomdb_dir = self.ent_xcomdb.get().strip()

        x_be_cm = x_be_mu * 1e-4
        x_si_cm = x_si_mu * 1e-4

        energies_kev = np.arange(emin, emax + step / 2, step)

        try:
            efficiency = compute_efficiency_curve(db, energies_kev, x_air_cm, x_be_cm, x_si_cm, xcomdb_dir)

            with open(filename, mode='w', encoding='utf-8') as f:
                for i in range(len(energies_kev)):
                    f.write(f"{energies_kev[i]:.4f}\t{efficiency[i]:.6e}\n")

            self.lbl_status.config(text=f"Success! Generated {filename} [{db}]", foreground="green")
            messagebox.showinfo("Success", f"Efficiency table successfully saved to '{filename}'!\n"
                                           f"Database: {db}")

        except Exception as e:
            self.lbl_status.config(text="Error.", foreground="red")
            messagebox.showerror("Calculation Error", f"An error occurred during computation:\n{str(e)}")


if __name__ == "__main__":
    root = tk.Tk()
    app = EffComputeApp(root)
    root.mainloop()
