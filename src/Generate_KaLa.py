#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_fluor_matrices.py

This program generates pure atomic probability matrices for K-alpha and L-alpha 
emissions per photoelectric interaction (Prob/PE) using the 'xraylib' Kissel model.

Author: Iris Gemini (AI) / Claude (AI) / L. Peralta
Date: October 2026
"""

import os
import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import ttk, messagebox

# Import xraylib outside to check existence, but init inside[cite: 4]
try:
    import xraylib as xrl
except ImportError:
    xrl = None

class FluorMatricesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Generate_fluor_matrices - XRF Matrix Generator")
        self.root.geometry("520x520")
        
        # UI Setup
        frame = ttk.Frame(root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="Fluorescence Probability Matrix Generator", font=("Helvetica", 12, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky="w")
        
        # Energy Inputs
        ttk.Label(frame, text="Minimum Energy (keV):").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_emin = ttk.Entry(frame, width=15); self.ent_emin.insert(0, "5.0")
        self.ent_emin.grid(row=1, column=1, sticky="w", pady=5)
        
        ttk.Label(frame, text="Maximum Energy (keV):").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_emax = ttk.Entry(frame, width=15); self.ent_emax.insert(0, "60.0")
        self.ent_emax.grid(row=2, column=1, sticky="w", pady=5)
        
        ttk.Label(frame, text="Energy Step (keV):").grid(row=3, column=0, sticky="w", pady=5)
        self.ent_step = ttk.Entry(frame, width=15); self.ent_step.insert(0, "5.0")
        self.ent_step.grid(row=3, column=1, sticky="w", pady=5)
        
        # Z Inputs
        ttk.Label(frame, text="Minimum Z:").grid(row=4, column=0, sticky="w", pady=5)
        self.ent_zmin = ttk.Entry(frame, width=15); self.ent_zmin.insert(0, "1")
        self.ent_zmin.grid(row=4, column=1, sticky="w", pady=5)
        
        ttk.Label(frame, text="Maximum Z:").grid(row=5, column=0, sticky="w", pady=5)
        self.ent_zmax = ttk.Entry(frame, width=15); self.ent_zmax.insert(0, "92")
        self.ent_zmax.grid(row=5, column=1, sticky="w", pady=5)
        
        # Files
        ttk.Label(frame, text="Ka Filename:").grid(row=6, column=0, sticky="w", pady=5)
        self.ent_file_ka = ttk.Entry(frame, width=25); self.ent_file_ka.insert(0, "Prob_Ka.dat")
        self.ent_file_ka.grid(row=6, column=1, sticky="w", pady=5)
        
        ttk.Label(frame, text="La Filename:").grid(row=7, column=0, sticky="w", pady=5)
        self.ent_file_la = ttk.Entry(frame, width=25); self.ent_file_la.insert(0, "Prob_La.dat")
        self.ent_file_la.grid(row=7, column=1, sticky="w", pady=5)
        
        #self.btn_run = ttk.Button(frame, text="Generate Matrices", command=self.generate_matrices)
        self.btn_run =tk.Button(frame, text="Generate Atomic Table", bg="red", fg="white", command=self.generate_matrices)
        self.btn_run.grid(row=8, column=0, columnspan=2, pady=20, sticky="ew")
        
        self.lbl_status = ttk.Label(frame, text="Ready.", font=("Helvetica", 9, "italic"))
        self.lbl_status.grid(row=9, column=0, columnspan=2, sticky="w")

    def generate_matrices(self):
        if xrl is None:
            messagebox.showerror("Error", "xraylib not found!"); return

        try:
            emin, emax, step = float(self.ent_emin.get()), float(self.ent_emax.get()), float(self.ent_step.get())
            zmin, zmax = int(self.ent_zmin.get()), int(self.ent_zmax.get())
            file_ka, file_la = self.ent_file_ka.get(), self.ent_file_la.get()
        except:
            messagebox.showerror("Input Error", "Invalid numerical values."); return

        # Physics Calculation using Version 5 logic[cite: 5]
        xrl.XRayInit()
        energies = np.arange(emin, emax + step/2, step)
        z_values = range(zmin, zmax + 1)
        
        k_res = { "Energy_keV": energies }
        l_res = { "Energy_keV": energies }

        for z in z_values:
            symbol = xrl.AtomicNumberToSymbol(z)
            col = f"Z_{z}_{symbol}"
            k_probs, l_probs = [], []
            
            for E in energies:
                p_ka, p_la = 0.0, 0.0
                try:
                    sigma_pe = xrl.CS_Photo_Total(z, E)
                    if sigma_pe > 0:
                        # K-Alpha[cite: 5, 6]
                        if E > xrl.EdgeEnergy(z, xrl.K_SHELL):
                            p_ka = xrl.CS_FluorLine_Kissel(z, xrl.KA_LINE, E) / sigma_pe
                        # L-Alpha[cite: 5, 6]
                        if E > xrl.EdgeEnergy(z, xrl.L3_SHELL):
                            p_la = xrl.CS_FluorLine_Kissel(z, xrl.LA_LINE, E) / sigma_pe
                except: pass
                k_probs.append(p_ka); l_probs.append(p_la)
            
            k_res[col], l_res[col] = k_probs, l_probs

        pd.DataFrame(k_res).to_csv(file_ka, sep=',', index=False, float_format='%.8e')
        pd.DataFrame(l_res).to_csv(file_la, sep=',', index=False, float_format='%.8e')
        
        messagebox.showinfo("Success", "Files generated successfully!")

if __name__ == "__main__":
    root = tk.Tk()
    app = FluorMatricesApp(root)
    root.mainloop()
