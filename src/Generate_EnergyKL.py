#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate_EnergyKL.py

This program computes atomic parameters using 'xraylib' with the Kissel model.
It calculates binding energies, characteristic line energies (Ka, La), 
and the probability of these emissions per photoelectric interaction (Prob/PE).

The probabilities are calculated for a user-defined reference energy (E_max).

Output columns:
Z, K_Binding_Energy_keV, Ka_Energy_keV, Prob_Ka_per_PE, 
L3_Binding_Energy_keV, La_Energy_keV, Prob_La_per_PE

Author: Iris Gemini (AI) / Claude (AI) / L. Peralta
Date: October 2026
"""

import os
import xraylib
import pandas as pd
import tkinter as tk
from tkinter import ttk, messagebox

class XrayProbApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Atomic Data Generator")
        self.root.geometry("480x400")
        self.root.resizable(False, False)
        
        # Style configuration
        style = ttk.Style()
        style.theme_use('clam')
        
        frame = ttk.Frame(root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        lbl_title = ttk.Label(frame, text="X-Ray Physics Data (xraylib)", font=("Helvetica", 12, "bold"))
        lbl_title.grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky="w")
        
        # Input: Reference Beam Energy (E_max)
        ttk.Label(frame, text="Reference Energy E_max (keV):").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_emax = ttk.Entry(frame, width=15)
        self.ent_emax.insert(0, "60.0")
        self.ent_emax.grid(row=1, column=1, sticky="w", pady=5)
        
        # Input: Z Range (Min)
        ttk.Label(frame, text="Minimum Atomic Number Z:").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_zmin = ttk.Entry(frame, width=15)
        self.ent_zmin.insert(0, "1")
        self.ent_zmin.grid(row=2, column=1, sticky="w", pady=5)
        
        # Input: Z Range (Max)
        ttk.Label(frame, text="Maximum Atomic Number Z:").grid(row=3, column=0, sticky="w", pady=5)
        self.ent_zmax = ttk.Entry(frame, width=15)
        self.ent_zmax.insert(0, "92")
        self.ent_zmax.grid(row=3, column=1, sticky="w", pady=5)
        
        # Output Filename
        ttk.Label(frame, text="Output Filename:").grid(row=4, column=0, sticky="w", pady=5)
        self.ent_filename = ttk.Entry(frame, width=25)
        self.ent_filename.insert(0, "EnergyKL.dat")
        self.ent_filename.grid(row=4, column=1, sticky="w", pady=5)
        
        # Run Button
        #self.btn_run = ttk.Button(frame, text="Generate Atomic Table", command=self.run_generation)
        self.btn_run =tk.Button(frame, text="Generate Atomic Table", bg="red", fg="white", command=self.run_generation)
        self.btn_run.grid(row=5, column=0, columnspan=2, pady=25, sticky="ew")
        
        # Footer / Status
        self.lbl_status = ttk.Label(frame, text="Ready.", font=("Helvetica", 9, "italic"), foreground="gray")
        self.lbl_status.grid(row=6, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def compute_data(self, energy_inc_kev, z_min, z_max):
        """Calculates physics parameters using xraylib Kissel model."""
        results = []
        xraylib.XRayInit()

        for z in range(z_min, z_max + 1):
            # Initialization
            ek_binding = e_ka = prob_total_ka = 0.0
            el3_binding = e_la = prob_total_la = 0.0

            # 1. Obtain Binding Energies (Edges)
            try: ek_binding = xraylib.EdgeEnergy(z, xraylib.K_SHELL)
            except: ek_binding = 0.0
                
            try: el3_binding = xraylib.EdgeEnergy(z, xraylib.L3_SHELL)
            except: el3_binding = 0.0

            # 2. Obtain total photoelectric cross-section at reference energy[cite: 4]
            try:
                sigma_pe_total = xraylib.CS_Photo_Total(z, energy_inc_kev)
            except:
                sigma_pe_total = 0.0

            if sigma_pe_total > 0.0:
                # --- K-SHELL (Kissel model for Ka)[cite: 4] ---
                if ek_binding > 0.0 and energy_inc_kev > ek_binding:
                    try:
                        e_ka = xraylib.LineEnergy(z, xraylib.KA_LINE)
                        # Ka fluorescence production cross-section (includes cascades)[cite: 4]
                        cs_ka_kissel = xraylib.CS_FluorLine_Kissel(z, xraylib.KA_LINE, energy_inc_kev)
                        # Probability per total PE interaction
                        prob_total_ka = cs_ka_kissel / sigma_pe_total
                    except: pass

                # --- L-SHELL (Kissel model for La - includes Coster-Kronig)[cite: 4] ---
                if el3_binding > 0.0 and energy_inc_kev > el3_binding:
                    try:
                        e_la = xraylib.LineEnergy(z, xraylib.LA_LINE)
                        # La production cross-section (includes CK and cascades)[cite: 4]
                        cs_la_kissel = xraylib.CS_FluorLine_Kissel(z, xraylib.LA_LINE, energy_inc_kev)
                        # Probability per total PE interaction
                        prob_total_la = cs_la_kissel / sigma_pe_total
                    except: pass

            results.append({
                "Z": z,
                "K_Binding_Energy_keV": ek_binding,
                "Ka_Energy_keV": e_ka,
                "Prob_Ka_per_PE": prob_total_ka,
                "L3_Binding_Energy_keV": el3_binding,
                "La_Energy_keV": e_la,
                "Prob_La_per_PE": prob_total_la
            })

        return pd.DataFrame(results)

    def run_generation(self):
        try:
            emax = float(self.ent_emax.get())
            zmin = int(self.ent_zmin.get())
            zmax = int(self.ent_zmax.get())
            filename = self.ent_filename.get().strip()
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numbers for Energy and Z range.")
            return

        if zmin < 1 or zmax > 100 or zmin > zmax:
            messagebox.showerror("Range Error", "Z must be between 1 and 100, and Zmin <= Zmax.")
            return

        if not filename:
            filename = "EnergyKL.dat"

        try:
            df = self.compute_data(emax, zmin, zmax)
            # Save to space-separated or tab-separated DAT file (no index, headers included)
            df.to_csv(filename, sep='\t', index=False)
            
            self.lbl_status.config(text=f"Success! {filename} generated.", foreground="green")
            messagebox.showinfo("Success", f"Atomic data table successfully saved to '{filename}'.")
        except Exception as e:
            messagebox.showerror("Execution Error", f"An error occurred:\n{str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = XrayProbApp(root)
    root.mainloop()
