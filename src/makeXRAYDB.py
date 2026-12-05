#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
makeXRAYDB.py

This program generates photon attenuation coefficient tables with an identical
structure to the NIST XCOM tables, using the modern 'xraydb' library.
It includes a simple Tkinter Graphical User Interface (GUI) to configure parameters.

Generated columns (no headers, CSV format):
1. Energy (keV)
2. Coherent scattering / Rayleigh (cm²/g)
3. Incoherent scattering / Compton (cm²/g)
4. Photoelectric effect (cm²/g)
5. Pair production in nuclear field (cm²/g)
6. Pair production in electronic field (cm²/g)
7. Total attenuation with coherent scattering (cm²/g)
8. Total attenuation without coherent scattering (cm²/g)

Author: Iris Gemini (AI) / Claude (AI) / L. Peralta
Date: October 2026
"""

import os
import csv
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox

# Attempt to import xraydb. Warns the user if it is not installed.
try:
    import xraydb
except ImportError:
    xraydb = None

class BuildMuRhoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("build_murho - XRAYDB Data Generator")
        self.root.geometry("450x420")
        self.root.resizable(False, False)
        
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        
        # Content Frame
        frame = ttk.Frame(root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        lbl_title = ttk.Label(frame, text="Database Configuration (XRAYDB)", font=("Helvetica", 12, "bold"))
        lbl_title.grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky="w")
        
        # Input: Minimum Energy
        ttk.Label(frame, text="Minimum Energy (keV):").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_emin = ttk.Entry(frame, width=15)
        self.ent_emin.insert(0, "1.0")  # Default value (1 keV)
        self.ent_emin.grid(row=1, column=1, sticky="w", pady=5)
        
        # Input: Maximum Energy
        ttk.Label(frame, text="Maximum Energy (keV):").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_emax = ttk.Entry(frame, width=15)
        self.ent_emax.insert(0, "60.0")  # Default value (60 keV)
        self.ent_emax.grid(row=2, column=1, sticky="w", pady=5)
        
        # Input: Table Step
        ttk.Label(frame, text="Energy Step (keV):").grid(row=3, column=0, sticky="w", pady=5)
        self.ent_step = ttk.Entry(frame, width=15)
        self.ent_step.insert(0, "0.1")  # 0.1 keV step by default
        self.ent_step.grid(row=3, column=1, sticky="w", pady=5)
        
        # Input: Z Range (Minimum)
        ttk.Label(frame, text="Minimum Atomic Number Z:").grid(row=4, column=0, sticky="w", pady=5)
        self.ent_zmin = ttk.Entry(frame, width=15)
        self.ent_zmin.insert(0, "1")
        self.ent_zmin.grid(row=4, column=1, sticky="w", pady=5)
        
        # Input: Z Range (Maximum)
        ttk.Label(frame, text="Maximum Atomic Number Z:").grid(row=5, column=0, sticky="w", pady=5)
        self.ent_zmax = ttk.Entry(frame, width=15)
        self.ent_zmax.insert(0, "92")
        self.ent_zmax.grid(row=5, column=1, sticky="w", pady=5)
        
        # Option: Create density.csv
        self.var_density = tk.BooleanVar(value=True)
        self.chk_density = ttk.Checkbutton(frame, text="Create density.csv file", variable=self.var_density)
        self.chk_density.grid(row=6, column=0, columnspan=2, sticky="w", pady=15)
        
        # Run Button
        #self.btn_run = ttk.Button(frame, text="Generate Tables and Files", command=self.generate_data)
        self.btn_run =tk.Button(frame, text="Generate Tables and Files", width=30, bg="red", fg="white", command=self.generate_data)

        self.btn_run.grid(row=7, column=0, columnspan=2, pady=10, sticky="ew")
        
        # Footer / Status
        self.lbl_status = ttk.Label(frame, text="Ready.", font=("Helvetica", 9, "italic"), foreground="gray")
        self.lbl_status.grid(row=8, column=0, columnspan=2, sticky="w", pady=(10, 0))

    def generate_data(self):
        if xraydb is None:
            messagebox.showerror("Dependency Error", "The 'xraydb' library is not installed.\nPlease install it via: pip install xraydb")
            return
            
        try:
            emin = float(self.ent_emin.get())
            emax = float(self.ent_emax.get())
            step = float(self.ent_step.get())
            zmin = int(self.ent_zmin.get())
            zmax = int(self.ent_zmax.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numerical values.")
            return
            
        if zmin < 1 or zmax > 98 or zmin > zmax:
            messagebox.showerror("Z Range Error", "The Z range must be between 1 and 98, with Minimum Z <= Maximum Z.")
            return
            
        if emin < 0 or step <= 0 or emax <= emin:
            messagebox.showerror("Energy Error", "Energies must be positive, with Emax > Emin and Step > 0.")
            return

        # Create the XRAYDB directory if it doesn't exist
        output_dir = "./XRAYDB"
        os.makedirs(output_dir, exist_ok=True)
        
        # Define the energy grid in keV
        energies_kev = np.arange(emin, emax + step/2, step)
        # Convert keV to eV for xraydb library calls
        energies_ev = energies_kev * 1e3
        # Convert keV to MeV for the first column of XCOM compatibility
        energies_mev = energies_kev / 1000.0
        
        densities_list = []
        
        # Process each atomic number Z
        for z in range(zmin, zmax + 1):
            try:
                symbol = xraydb.atomic_symbol(z)
            except:
                continue
                
            # Extract standard element density using the native xraydb API
            try:
                density = xraydb.atomic_density(symbol)
                if density is None or density == 0.0:
                    density = 1.0
            except:
                density = 1.0
                
            densities_list.append((z, density))
            
            # Prepare the output Z.csv file
            file_path = os.path.join(output_dir, f"{z}.csv")
            
            # Retrieve mass attenuation coefficients from xraydb (in cm2/g)
            coherent = xraydb.mu_elam(symbol, energies_ev, kind='coherent')
            incoherent = xraydb.mu_elam(symbol, energies_ev, kind='incoherent')
            photo = xraydb.mu_elam(symbol, energies_ev, kind='photo')
            
            try:
                pair_scatt = xraydb.mu_elam(symbol, energies_ev, kind='pair')
            except:
                pair_scatt = np.zeros_like(energies_ev)
                
            pair_nuclear = pair_scatt
            pair_electron = np.zeros_like(energies_ev)
            
            # Calculate totals (With and Without Coherent)
            total_with_coh = coherent + incoherent + photo + pair_nuclear + pair_electron
            total_without_coh = incoherent + photo + pair_nuclear + pair_electron
            
            # Write to CSV file
            with open(file_path, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                for i in range(len(energies_kev)):
                    row = [
                        f"{energies_kev[i]:.6e}",
                        f"{coherent[i]:.6e}",
                        f"{incoherent[i]:.6e}",
                        f"{photo[i]:.6e}",
                        f"{pair_nuclear[i]:.6e}",
                        f"{pair_electron[i]:.6e}",
                        f"{total_with_coh[i]:.6e}",
                        f"{total_without_coh[i]:.6e}"
                    ]
                    writer.writerow(row)
                    
        # Create density.csv file if selected
        if self.var_density.get() and densities_list:
            density_file = os.path.join(output_dir, "density.csv")
            with open(density_file, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                for z_val, dens_val in densities_list:
                    writer.writerow([z_val, f"{dens_val:.4f}"])
                    
        self.lbl_status.config(text="Success! Tables generated in ./XRAYDB", foreground="green")
        messagebox.showinfo("Success", "All attenuation coefficient tables were successfully generated in the ./XRAYDB folder!")

if __name__ == "__main__":
    root = tk.Tk()
    app = BuildMuRhoApp(root)
    root.mainloop()
