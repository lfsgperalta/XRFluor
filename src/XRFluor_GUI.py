#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
XRFluor.py - Main Simulation Engine with Real-Time GUI
Calculates elemental concentrations using iterative matrix inversion,
accounting for primary and secondary fluorescence with flexible geometry.

Author: L. Peralta / Gemini (AI)
Date: June 2026
"""

import os
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# --- GLOBAL UTILS & PARSING FUNCTIONS ---

def smart_split(line):
    """Splits a line by comma or whitespace, removing empty strings."""
    normalized = line.replace(',', ' ')
    return normalized.split()

class XRFluorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("XRFluor - Quantitative Analysis Engine")
        self.root.geometry("680x820")
        self.root.resizable(True, True)
        
        # Style Configuration
        style = ttk.Style()
        style.theme_use('clam')
        
        # Main Container to simulate padding outside the notebook safely
        main_container = ttk.Frame(root, padding=10)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Main Notebook for layout
        notebook = ttk.Notebook(main_container)
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # Tab 1: Inputs & Settings
        self.tab_inputs = ttk.Frame(notebook, padding=15)
        notebook.add(self.tab_inputs, text="Configuration & Files")
        
        self.build_inputs_tab()
        
    def build_inputs_tab(self):
        grid = self.tab_inputs
        
        # --- SECTION 1: FILES ---
        lbl_sec1 = ttk.Label(grid, text="File Path Configurations", font=("Helvetica", 11, "bold"))
        lbl_sec1.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        
        # File fields matched to standard naming scheme
        self.files_vars = {}
        file_fields = [
            ("Source Spectrum File:", "BEAM_FILE", "Source_spectrum.dat"),
            ("Detector Efficiency File:", "EFF_FILE", "Eff_det.dat"),
            ("Atomic Parameters File:", "FYIELDS_FILE", "EnergyKL.dat"),
            ("Ka Probability File:", "PROB_KA_FILE", "Prob_Ka.dat"),
            ("La Probability File:", "PROB_LA_FILE", "Prob_La.dat"),
            ("Experimental Data (Input):", "EXPERIMENTAL_FILE", "mat.txt"),
            ("Results Output File:", "OUT_FILE", "results.out")
        ]
        
        for idx, (label_text, key, default_val) in enumerate(file_fields):
            r = idx + 1
            ttk.Label(grid, text=label_text).grid(row=r, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=default_val)
            self.files_vars[key] = var
            ent = ttk.Entry(grid, textvariable=var, width=35)
            ent.grid(row=r, column=1, sticky="w", pady=3, padx=5)

            btn = tk.Button(grid, text="Browse", command=lambda v=var: self.browse_file(v),
                            bg="#2b579a", fg="white", activebackground="#1e3d6b", activeforeground="white",
                            relief="flat", bd=1, padx=5)
            btn.grid(row=r, column=2, sticky="w", pady=3, padx=5)
            
        # Attenuation coefficients folder: XRAYDB (xraydb) or XCOMDB (NIST XCOM), or any folder
        # with the same structure (Z.csv files + density.csv)
        ttk.Label(grid, text="Attenuation Coefficients Folder:").grid(row=8, column=0, sticky="w", pady=3)
        var_db = tk.StringVar(value="./XRAYDB")
        self.files_vars["MURHO_FOLDER"] = var_db
        cmb_db = ttk.Combobox(grid, textvariable=var_db, values=["./XRAYDB", "./XCOMDB"], width=32)
        cmb_db.grid(row=8, column=1, sticky="w", pady=3, padx=5)
        btn_db = tk.Button(grid, text="Browse", command=lambda v=var_db: self.browse_folder(v),
                           bg="#2b579a", fg="white", activebackground="#1e3d6b", activeforeground="white",
                           relief="flat", bd=1, padx=5)
        btn_db.grid(row=8, column=2, sticky="w", pady=3, padx=5)

        # --- SECTION 2: PARAMETERS ---
        lbl_sec2 = ttk.Label(grid, text="Physics & Geometry Parameters", font=("Helvetica", 11, "bold"))
        lbl_sec2.grid(row=9, column=0, columnspan=3, sticky="w", pady=(15, 10))
        
        # Parameter fields using requested defaults
        self.param_vars = {}
        param_fields = [
            ("Sample Thickness Lmat (cm):", "LMAT", "0.05"),
            ("Incident Angle theta (deg):", "THETA", "45."),
            ("Emergent Angle phi (deg):", "PHI", "45."),
            ("Sample Density (g/cm³, -1=Auto):", "DENSITY", "-1"),
            ("Secondary Fluorescence (1=ON, 0=OFF):", "SECOND", "1"),
            ("Convergence Precision Limit (%):", "PRECISION", "0.1")
        ]
        
        for idx, (label_text, key, default_val) in enumerate(param_fields):
            r = idx + 10
            ttk.Label(grid, text=label_text).grid(row=r, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=default_val)
            self.param_vars[key] = var
            ent = ttk.Entry(grid, textvariable=var, width=15)
            ent.grid(row=r, column=1, sticky="w", pady=3, padx=5)
            

        # --- RUN BUTTON ---

        self.btn_run = tk.Button(grid, text="EXECUTE XRFLUOR ENGINE", command=self.run_simulation,
                                 bg="#107c41", fg="white", activebackground="#0b5930", activeforeground="white",
                                 font=("Helvetica", 10, "bold"), relief="flat", bd=1)
        self.btn_run.grid(row=16, column=0, columnspan=3, pady=15, sticky="ew")        

        # --- REAL-TIME ITERATION MONITOR (TEXT BOX) ---
        ttk.Label(grid, text="Iteration Progress Console:", font=("Helvetica", 10, "bold")).grid(row=17, column=0, sticky="w")
        self.txt_console = tk.Text(grid, height=12, width=80, font=("Courier", 9))
        self.txt_console.grid(row=18, column=0, columnspan=3, sticky="nsew", pady=5)
        
        # Scrollbar for console
        scrl = ttk.Scrollbar(grid, command=self.txt_console.yview)
        scrl.grid(row=18, column=3, sticky="ns")
        self.txt_console.config(yscrollcommand=scrl.set)

    def browse_file(self, stringvar):
        filename = filedialog.askopenfilename()
        if filename:
            stringvar.set(filename)
            
    def browse_folder(self, stringvar):
        folder = filedialog.askdirectory()
        if folder:
            stringvar.set(folder)

    def log_message(self, message):
        """Appends text directly into the GUI console in real-time."""
        self.txt_console.insert(tk.END, message + "\n")
        self.txt_console.see(tk.END)
        self.root.update_idletasks() # Force Tkinter window visually to refresh

    def run_simulation(self):
        self.txt_console.delete("1.0", tk.END)
        self.log_message("Initializing XRFluor Core System...")
        
        MAX_ELEM = 99
        N_ENERGY = 10000
        MURHO_FOLDER = self.files_vars["MURHO_FOLDER"].get().strip() or './XRAYDB'
        DENSITY_FILE = os.path.join(MURHO_FOLDER, 'density.csv')
        
        # Read paths from GUI
        BEAM_FILE = self.files_vars["BEAM_FILE"].get()
        EFF_FILE = self.files_vars["EFF_FILE"].get()
        FYIELDS_FILE = self.files_vars["FYIELDS_FILE"].get()
        PROB_KA_FILE = self.files_vars["PROB_KA_FILE"].get()
        PROB_LA_FILE = self.files_vars["PROB_LA_FILE"].get()
        EXPERIMENTAL_FILE = self.files_vars["EXPERIMENTAL_FILE"].get()
        OUT_FILE = self.files_vars["OUT_FILE"].get()
        
        try:
            Lmat = float(self.param_vars["LMAT"].get())
            theta_deg = float(self.param_vars["THETA"].get())
            phi_deg = float(self.param_vars["PHI"].get())
            SAMPLE_DENSITY_SETTING = float(self.param_vars["DENSITY"].get())
            SECOND = int(self.param_vars["SECOND"].get())
            precision_pct = float(self.param_vars["PRECISION"].get())
        except ValueError:
            messagebox.showerror("Input Error", "Please verify all numerical parameters are valid.")
            return
            
        # Geometrical configurations using dynamic GUI angles
        COST = np.cos(np.radians(theta_deg))
        COSF = np.cos(np.radians(phi_deg))
        precision_limit = precision_pct / 100.0
        
        # Path safety check
        for fpath in [BEAM_FILE, EFF_FILE, FYIELDS_FILE, PROB_KA_FILE, PROB_LA_FILE, EXPERIMENTAL_FILE]:
            if not os.path.exists(fpath):
                messagebox.showerror("File Missing", f"Required input file missing:\n{fpath}")
                return

        if not os.path.isdir(MURHO_FOLDER):
            messagebox.showerror("Folder Missing", f"Attenuation coefficients folder not found:\n{MURHO_FOLDER}")
            return
        if SAMPLE_DENSITY_SETTING < 0.0 and not os.path.exists(DENSITY_FILE):
            messagebox.showerror("File Missing", f"Sample density is set to Auto (-1) but the file is missing:\n{DENSITY_FILE}\n"
                                 "Create it (density option in build_murho / makeXCOMDB) or enter the density manually.")
            return
        self.log_message(f"Attenuation coefficients folder: {MURHO_FOLDER}")

        # --- DATA STORAGE ALLOCATION ---
        E_beam, W_beam = [], []
        EbeamMax = 0.0
        EKaTable, ELaTable = np.zeros(MAX_ELEM + 1), np.zeros(MAX_ELEM + 1)
        EKbTable, ELbTable = np.zeros(MAX_ELEM + 1), np.zeros(MAX_ELEM + 1)
        
        Eprobtable = []
        Kprobtable = np.zeros((MAX_ELEM + 1, N_ENERGY))
        Lprobtable = np.zeros((MAX_ELEM + 1, N_ENERGY))
        
        E_Efftable, Efftable = [], []
        rho_data = np.zeros(MAX_ELEM + 1)

        # --- DATA LOADERS ---
        # 1. Detector Efficiency Table
        with open(EFF_FILE, 'r') as f:
            for line in f:
                if line.strip().startswith('#'): continue
                parts = smart_split(line)
                if parts:
                    E_Efftable.append(float(parts[0]))
                    Efftable.append(float(parts[1]))

        # 2. Source Incident Beam Table
        with open(BEAM_FILE, 'r') as f:
            for line in f:
                if line.strip().startswith('#'): continue
                parts = smart_split(line)
                if parts:
                    E, W = float(parts[0]), float(parts[1])
                    E_beam.append(E)
                    W_beam.append(W)
                    if E > EbeamMax: EbeamMax = E
        W_beam = np.array(W_beam) / sum(W_beam)
        nbeam = len(E_beam)

        # 3. Sample Matrix Configuration (Experimental Peaks)
        Zmat, PeakArea = [], []
        with open(EXPERIMENTAL_FILE, 'r') as f:
            for line in f:
                parts = smart_split(line)
                if parts:
                    Zmat.append(int(parts[0]))
                    PeakArea.append(float(parts[1]))
        nmat = len(Zmat)
        Zmat = np.array(Zmat)
        PeakArea = np.array(PeakArea)

        # 4. Fundamental Parameters Database
        with open(FYIELDS_FILE, 'r') as f:
            next(f)
            for line in f:
                parts = smart_split(line)
                if parts:
                    z = int(parts[0])
                    EKbTable[z] = float(parts[1])
                    EKaTable[z] = float(parts[2])
                    ELbTable[z] = float(parts[4])
                    ELaTable[z] = float(parts[5])

        # 5 & 6. Prob Matrices
        with open(PROB_KA_FILE, 'r') as f:
            next(f)
            idx_e = 0
            for line in f:
                parts = smart_split(line)
                if parts:
                    Eprobtable.append(float(parts[0]))
                    for i in range(1, len(parts)):
                        Kprobtable[i, idx_e] = float(parts[i])
                    idx_e += 1

        with open(PROB_LA_FILE, 'r') as f:
            next(f)
            idx_e = 0
            for line in f:
                parts = smart_split(line)
                if parts:
                    for i in range(1, len(parts)):
                        Lprobtable[i, idx_e] = float(parts[i])
                    idx_e += 1

        # 7. Element Densities
        if os.path.exists(DENSITY_FILE):
            with open(DENSITY_FILE, 'r') as f:
                for line in f:
                    parts = smart_split(line)
                    if len(parts) >= 2:
                        z_rho = int(parts[0])
                        if 1 <= z_rho <= MAX_ELEM:   # density.csv may contain Z > MAX_ELEM (e.g. from XCOMDB)
                            rho_data[z_rho] = float(parts[1])

        # --- RECURSIVE INTERPOLATORS ---
        def interpolate_ynKL(opt, z, energy):
            if energy <= Eprobtable[0]: return Kprobtable[z, 0] if opt == 1 else Lprobtable[z, 0]
            if energy >= Eprobtable[-1]: return Kprobtable[z, len(Eprobtable)-1] if opt == 1 else Lprobtable[z, len(Eprobtable)-1]
            idx = max(0, min(np.searchsorted(Eprobtable, energy) - 1, len(Eprobtable) - 2))
            E1, E2 = Eprobtable[idx], Eprobtable[idx+1]
            y1 = Kprobtable[z, idx] if opt == 1 else Lprobtable[z, idx]
            y2 = Kprobtable[z, idx+1] if opt == 1 else Lprobtable[z, idx+1]
            return y1 + (energy - E1) * (y2 - y1) / (E2 - E1)

        def comp_efficiency(energy):
            if energy <= E_Efftable[0]: return Efftable[0]
            if energy >= E_Efftable[-1]: return Efftable[-1]
            idx = max(0, min(np.searchsorted(E_Efftable, energy) - 1, len(E_Efftable) - 2))
            logE, logE1, logE2 = np.log(energy), np.log(E_Efftable[idx]), np.log(E_Efftable[idx+1])
            logEff1, logEff2 = np.log(Efftable[idx]), np.log(Efftable[idx+1])
            return np.exp(logEff1 + (logE - logE1) * (logEff2 - logEff1) / (logE2 - logE1))

        def interpolate_murho(mat_idx, energy, mu_matrix, E_mutab_mat, n_values):
            E_tab = E_mutab_mat[mat_idx][:n_values]
            mu_tab = mu_matrix[mat_idx][:n_values]
            if energy <= E_tab[0]: return mu_tab[0]
            if energy >= E_tab[-1]: return mu_tab[-1]
            idx = max(0, min(np.searchsorted(E_tab, energy) - 1, n_values - 2))
            logE, logE1, logE2 = np.log(energy), np.log(E_tab[idx]), np.log(E_tab[idx+1])
            logmu1, logmu2 = np.log(mu_tab[idx]), np.log(mu_tab[idx+1])
            return np.exp(logmu1 + (logE - logE1) * (logmu2 - logmu1) / (logE2 - logE1))

        # --- FLUORESCENCE PRE-CALCULATIONS ---
        EFluor = np.zeros(nmat)
        ymjKL = np.zeros((nmat, nbeam))
        for m in range(nmat):
            z = Zmat[m]
            if EbeamMax >= EKbTable[z]:
                EFluor[m] = EKaTable[z]
                for j in range(nbeam): ymjKL[m, j] = interpolate_ynKL(1, z, E_beam[j])
            else:
                EFluor[m] = ELaTable[z]
                for j in range(nbeam): ymjKL[m, j] = interpolate_ynKL(2, z, E_beam[j])

        ynKL = np.zeros((nmat, nmat))
        for n in range(nmat):
            z1 = Zmat[n]
            for m in range(nmat):
                z2 = Zmat[m]
                if EFluor[m] >= EKbTable[z1]: ynKL[n, m] = interpolate_ynKL(1, z1, EFluor[m])
                elif EFluor[m] >= ELbTable[z1]: ynKL[n, m] = interpolate_ynKL(2, z1, EFluor[m])

        EFlu, EbFlu, EffFlu, Wmat = np.zeros(nmat), np.zeros(nmat), np.zeros(nmat), np.zeros(nmat)
        for n in range(nmat):
            z = Zmat[n]
            if EbeamMax >= EKbTable[z]:
                EFlu[n], EbFlu[n] = EKaTable[z], EKbTable[z]
            else:
                EFlu[n], EbFlu[n] = ELaTable[z], ELbTable[z]
            EffFlu[n] = comp_efficiency(EFlu[n])
            Wmat[n] = PeakArea[n] / EffFlu[n]
        Wmat = Wmat / sum(Wmat)

        # Loading Element Cross Sections (keV structured)
        Emutab = np.zeros((nmat, N_ENERGY))
        murhotabtot = np.zeros((nmat, N_ENERGY))
        murhotabph = np.zeros((nmat, N_ENERGY))
        nmurhotab = np.zeros(nmat, dtype=int)

        for n in range(nmat):
            z = Zmat[n]
            xraydbfile = os.path.join(MURHO_FOLDER, f"{z}.csv")
            if not os.path.isfile(xraydbfile):
                messagebox.showerror("File Missing", f"No attenuation table for Z={z}:\n{xraydbfile}")
                return
            i = 0
            with open(xraydbfile, 'r') as f:
                for line in f:
                    parts = smart_split(line)
                    if parts:
                        if i >= N_ENERGY:
                            messagebox.showerror("Table Too Long", f"{xraydbfile} has more than {N_ENERGY} energy points.")
                            return
                        Emutab[n, i] = float(parts[0])
                        murhotabph[n, i] = float(parts[3])
                        murhotabtot[n, i] = float(parts[6])
                        i += 1
            nmurhotab[n] = i

        def comp_density(W_curr):
            if SAMPLE_DENSITY_SETTING < 0.0:
                return 1.0 / sum(W_curr[n] / rho_data[Zmat[n]] for n in range(nmat))
            return SAMPLE_DENSITY_SETTING

        # --- LOG INITIAL GUESS ---
        self.log_message("\nInitial Estimate (1st Guess):")
        for m in range(nmat):
            self.log_message(f"  Z: {Zmat[m]:2d} -> {Wmat[m]*100:6.2f} %")

        # --- ITERATIVE MATRIX INVERSION LOOP ---
        Maxvar = 1.0
        pass_count = 1

        while Maxvar > precision_limit:
            pass_count += 1
            Wmatmp = Wmat.copy()
            rhomat = comp_density(Wmat)
            
            murhomat = np.zeros(nbeam)
            murhoPhElem = np.zeros((nmat, nbeam))
            for j in range(nbeam):
                beamEnergy = E_beam[j]
                for m in range(nmat):
                    mu_tot = interpolate_murho(m, beamEnergy, murhotabtot, Emutab, nmurhotab[m])
                    mu_ph_val = interpolate_murho(m, beamEnergy, murhotabph, Emutab, nmurhotab[m])
                    murhomat[j] += mu_tot * Wmat[m]
                    murhoPhElem[m, j] = mu_ph_val
                    
            murhomat_i = np.zeros(nmat)
            murhoPhn = np.zeros((nmat, nmat))
            for m in range(nmat):
                fluorEnergy = EFlu[m]
                for n in range(nmat):
                    mu_tot = interpolate_murho(n, fluorEnergy, murhotabtot, Emutab, nmurhotab[n])
                    mu_ph = interpolate_murho(n, fluorEnergy, murhotabph, Emutab, nmurhotab[n])
                    murhomat_i[m] += mu_tot * Wmat[n]
                    murhoPhn[n, m] = mu_ph * Wmat[n]

            # Primary Term
            WmN1 = np.zeros(nmat)
            for m in range(nmat):
                for j in range(nbeam):
                    if E_beam[j] > EbFlu[m]:
                        ym = ymjKL[m, j]
                        muj = murhomat[j] * rhomat
                        muphm = murhoPhElem[m, j] * rhomat
                        mui = murhomat_i[m] * rhomat
                        
                        term_geom = (muj / COST) / ((muj / COST) + (mui / COSF))
                        term_thick = 1.0 - np.exp(-((muj / COST) + (mui / COSF)) * Lmat)
                        WmN1[m] += (muphm / muj) * W_beam[j] * EffFlu[m] * ym * term_geom * term_thick

            # Secondary Term
            WmN2 = np.zeros(nmat)
            if SECOND != 0:
                # Upward component
                for n in range(nmat):
                    for m in range(nmat):
                        if m != n:
                            for j in range(nbeam):
                                if E_beam[j] > EbFlu[m]:
                                    ym = ymjKL[m, j]
                                    yn = ynKL[n, m]
                                    muj = murhomat[j] * rhomat
                                    muphm = murhoPhElem[m, j] * rhomat
                                    mui = murhomat_i[m] * rhomat
                                    muk = murhomat_i[n] * rhomat
                                    muphn = murhoPhn[n, m] * rhomat
                                    
                                    factor = 0.5 * (muphm / muj) * W_beam[j] * Wmat[m] * EffFlu[n] * ym * (muphn / mui) * yn
                                    num_denom = (muj * mui / COST /COSF) / (mui/COSF - muk/COSF)
                                    bracket = ((1.0 - np.exp(-(muj / COST + muk/COSF ) * Lmat)) / (muj / COST + muk/COSF ) - 
                                               (1.0 - np.exp(-(muj / COST + mui/COSF) * Lmat)) / (muj / COST + mui/COSF))
                                    WmN2[n] += factor * num_denom * bracket

                # Downward component
                for n in range(nmat):
                    for m in range(nmat):
                        if m != n:
                            for j in range(nbeam):
                                if E_beam[j] > EbFlu[m]:
                                    ym = ymjKL[m, j]
                                    yn = ynKL[n, m]
                                    muj = murhomat[j] * rhomat
                                    muphm = murhoPhElem[m, j] * rhomat
                                    mui = murhomat_i[m] * rhomat
                                    muk = murhomat_i[n] * rhomat
                                    muphn = murhoPhn[n, m] * rhomat
                                    
                                    if (muj / COST - mui / COSF) != 0.0:
                                        factor = 0.5 * (muphm / muj) * W_beam[j] * Wmat[m] * EffFlu[n] * ym * (muphn / mui) * yn
                                        num_denom = (muj * mui / COST / COSF) / (mui / COSF + muk/COSF )
                                        bracket = ((1.0 - np.exp(-(muj / COST + muk/COSF ) * Lmat)) / (muj / COST + muk/COSF ) - 
                                                   (np.exp(-(mui / COSF + muk/COSF ) * Lmat) - np.exp(-(muj / COST + muk/COSF ) * Lmat)) / (muj / COST - mui / COSF))
                                        WmN2[n] += factor * num_denom * bracket

            N0 = sum(PeakArea[m] / (WmN1[m] + WmN2[m]) for m in range(nmat))
            for m in range(nmat):
                Wmat[m] = (PeakArea[m] / (WmN1[m] + WmN2[m])) / N0

            variations = np.zeros(nmat)
            for n in range(nmat):
                variations[n] = abs(Wmatmp[n] - Wmat[n]) / Wmat[n] if Wmat[n] > 0.0 else 0.0
            Maxvar = np.max(variations)

            # Update real-time console log
            self.log_message(f"\nIteration Pass {pass_count} (Max Δ: {Maxvar*100:.4f}%):")
            for m in range(nmat):
                self.log_message(f"  Z: {Zmat[m]:2d} -> {Wmat[m]*100:6.2f} %")

        # --- WRITE OUTPUT FILE ---
        with open(OUT_FILE, 'w') as f:
            for m in range(nmat):
                f.write(f" {Zmat[m]:4d}  {Wmat[m]*100:10.2f}\n")
                
        self.log_message(f"\nConvergence achieved! Results saved to '{OUT_FILE}'.")
        messagebox.showinfo("Success", f"Analysis completed smoothly!\nOutput file: {OUT_FILE}")

if __name__ == "__main__":
    root = tk.Tk()
    app = XRFluorGUI(root)
    root.mainloop()
