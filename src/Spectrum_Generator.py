"""
Compute X-ray tube spectrum using spekpy library
Author: Íris Gemini / L. Peralta
Date: June 2026
Modificado para incluir atenuação no trajeto de Ar.
"""

import os
import inspect
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import spekpy as sp
import matplotlib.pyplot as plt
from matplotlib.widgets import Button  # Required for the interactive plot button

class SpekPyGeneratorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("SpekPy Spectrum Generator for XRFluor")
        self.root.geometry("500x500")  # Aumentado ligeiramente para acomodar o novo campo
        self.root.resizable(False, False)
        
        # Main container padding
        main_frame = ttk.Frame(root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title Label
        title_label = ttk.Label(main_frame, text="X-Ray Tube Spectrum Generator", font=("Helvetica", 14, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20), sticky="W")

        # 1. Target Material Selection
        ttk.Label(main_frame, text="Target Material:").grid(row=1, column=0, sticky="W", pady=5)
        self.target_var = tk.StringVar(value="W")
        self.target_combo = ttk.Combobox(main_frame, textvariable=self.target_var, values=["W", "Rh", "Mo", "Cr", "Ag"], width=10, state="readonly")
        self.target_combo.grid(row=1, column=1, sticky="W", pady=5)
        
        # 2. Acceleration Voltage (kV)
        ttk.Label(main_frame, text="Voltage (kV):").grid(row=2, column=0, sticky="W", pady=5)
        self.kv_var = tk.DoubleVar(value=50.0)
        self.kv_entry = ttk.Entry(main_frame, textvariable=self.kv_var, width=12)
        self.kv_entry.grid(row=2, column=1, sticky="W", pady=5)
        
        # 3. Anode Angle (degrees)
        ttk.Label(main_frame, text="Anode Angle (deg):").grid(row=3, column=0, sticky="W", pady=5)
        self.angle_var = tk.DoubleVar(value=12.0)
        self.angle_entry = ttk.Entry(main_frame, textvariable=self.angle_var, width=12)
        self.angle_entry.grid(row=3, column=1, sticky="W", pady=5)

        # 4. Energy Step Size (dk in keV)
        ttk.Label(main_frame, text="Energy Step (keV):").grid(row=4, column=0, sticky="W", pady=5)
        self.step_var = tk.DoubleVar(value=0.5)
        self.step_combo = ttk.Combobox(main_frame, textvariable=self.step_var, values=[0.1, 0.2, 0.5, 1.0], width=10, state="readonly")
        self.step_combo.grid(row=4, column=1, sticky="W", pady=5)
        
        # 5. Extra Filtration (Be, Al and Air path)
        ttk.Label(main_frame, text="Filtration & Medium:").grid(row=5, column=0, sticky="W", pady=10)
        
        # Beryllium window
        ttk.Label(main_frame, text="Be thickness (mm):").grid(row=6, column=0, sticky="W", pady=2)
        self.be_var = tk.DoubleVar(value=0.1)
        self.be_entry = ttk.Entry(main_frame, textvariable=self.be_var, width=12)
        self.be_entry.grid(row=6, column=1, sticky="W", pady=2)
        
        # Aluminum extra filter
        ttk.Label(main_frame, text="Al thickness (mm):").grid(row=7, column=0, sticky="W", pady=2)
        self.al_var = tk.DoubleVar(value=0.0)
        self.al_entry = ttk.Entry(main_frame, textvariable=self.al_var, width=12)
        self.al_entry.grid(row=7, column=1, sticky="W", pady=2)

        # Air distance path (New field)
        ttk.Label(main_frame, text="Air distance (cm):").grid(row=8, column=0, sticky="W", pady=2)
        self.air_var = tk.DoubleVar(value=0.0)
        self.air_entry = ttk.Entry(main_frame, textvariable=self.air_var, width=12)
        self.air_entry.grid(row=8, column=1, sticky="W", pady=2)
        
        # 6. Output File Name and Path
        ttk.Label(main_frame, text="Output File:").grid(row=9, column=0, sticky="W", pady=(15, 5))
        self.file_path_var = tk.StringVar(value="Source_spectrum.dat")
        self.file_entry = ttk.Entry(main_frame, textvariable=self.file_path_var, width=30)
        self.file_entry.grid(row=9, column=1, sticky="W", pady=(15, 5))
        
        self.browse_btn = tk.Button(main_frame, text="Browse...", bg="green", fg="white", command=self.browse_file)
        self.browse_btn.grid(row=9, column=2, sticky="W", padx=5, pady=(15, 5))
        
        # Generate Button
        self.generate_btn = tk.Button(main_frame, text="Generate Spectrum", bg="red", fg="white", command=self.generate_spectrum)
        self.generate_btn.grid(row=10, column=0, columnspan=3, pady=15, ipady=5)

    def browse_file(self):
        """ Opens a file dialog to select the output destination. """
        file_selected = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("CSV Files", "*.csv"), ("All Files", "*.*")],
            title="Save Spectrum Data As"
        )
        if file_selected:
            self.file_path_var.set(file_selected)

    def plot_spectrum(self, energies, flux, target, kv):
        """ Generates a plot with a button to toggle between Linear and Logarithmic Y-axis scales. """
        fig, ax = plt.subplots(figsize=(7.5, 5))
        plt.subplots_adjust(top=0.88, bottom=0.12, left=0.15, right=0.95) # Make room for the layout
        
        line, = ax.plot(energies, flux, color='crimson', lw=1.5, label=f'{target} Anode @ {kv} kV')
        ax.set_title('Simulated X-Ray Tube Spectrum (SpekPy)', fontsize=12, fontweight='bold')
        ax.set_xlabel('Energy (keV)', fontsize=11)
        ax.set_ylabel('Flux (photons / cm² / mAs at 1m)', fontsize=11)
        ax.grid(True, linestyle='--', alpha=0.6)
        ax.set_xlim(0, kv + 2)
        ax.legend(loc='upper right')

        # Define button position (left, bottom, width, height) in figure coordinates
        ax_button = plt.axes([0.15, 0.91, 0.18, 0.04])
        btn_scale = Button(ax_button, 'Toggle Lin/Log Y', color='lightgray', hovercolor='darkgray')

        def toggle_scale(event):
            """ Callback function to switch axes scales. """
            if ax.get_yscale() == 'log':
                ax.set_yscale('linear')
                max_flux = max(flux) if len(flux) > 0 else 1
                ax.set_ylim(-0.02 * max_flux, max_flux * 1.05)
            else:
                ax.set_yscale('log')
                valid_flux = [f for f in flux if f > 0]
                min_val = min(valid_flux) if valid_flux else 1e-1
                max_val = max(flux) if valid_flux else 1e5
                ax.set_ylim(min_val * 0.5, max_val * 2)
            
            fig.canvas.draw_idle()

        # Attach the click listener event to the Matplotlib button
        btn_scale.on_clicked(toggle_scale)
        
        plt.show()

    def generate_spectrum(self):
        """ Main logic utilizing 'dk' parameter mapping within the constructor init. """
        try:
            # Fetch values from GUI
            target = str(self.target_var.get())
            kv = float(self.kv_var.get())
            angle = float(self.angle_var.get())
            step = float(self.step_var.get())
            be_thick = float(self.be_var.get())
            al_thick = float(self.al_var.get())
            air_dist_cm = float(self.air_var.get())  # Buscar valor em cm
            output_file = self.file_path_var.get()
            
            if kv <= 0 or angle <= 0 or step <= 0:
                raise ValueError("Voltage, Anode Angle, and Energy Step must be positive values.")
            if air_dist_cm < 0:
                raise ValueError("Air distance cannot be negative.")
            
            # Inspect the library's constructor parameters dynamically
            sig = inspect.signature(sp.Spek.__init__)
            params = sig.parameters
            
            kwargs = {}
            if 'kvp' in params: kwargs['kvp'] = kv
            elif 'kv' in params: kwargs['kv'] = kv
                
            if 'angle' in params: kwargs['angle'] = angle
            elif 'th' in params: kwargs['th'] = angle
                
            if 'target' in params: kwargs['target'] = target
            elif 'targ' in params: kwargs['targ'] = target

            if 'dk' in params: kwargs['dk'] = step

            if kwargs:
                s = sp.Spek(**kwargs)
            else:
                s = sp.Spek(kv, angle, target, dk=step)
            
            # Filter processing
            if be_thick > 0: s.filter('Be', be_thick)
            if al_thick > 0: s.filter('Al', al_thick)
            
            # Air attenuation calculation (Convert cm to mm because spekpy uses mm for filters)
            if air_dist_cm > 0:
                air_thick_mm = air_dist_cm * 10.0
                s.filter('Air', air_thick_mm)
                
            # Extract data vector arrays
            energies, flux = s.get_spectrum()
            
            # Save raw structural data (Two Columns)
            with open(output_file, 'w') as f:
                for e, f_val in zip(energies, flux):
                    f.write(f"{e:.3f}\t{f_val:.6e}\n")
            
            # Save metadata reference to a detached .readme summary file
            base_path, _ = os.path.splitext(output_file)
            readme_file = base_path + ".readme"
            
            with open(readme_file, 'w') as f_readme:
                f_readme.write("==================================================\n")
                f_readme.write(" XRFluor Spectrum Generation Metadata Reference\n")
                f_readme.write("==================================================\n\n")
                f_readme.write(f"Associated Data File: {os.path.basename(output_file)}\n")
                f_readme.write(f"Target Material:      {target}\n")
                f_readme.write(f"Voltage (kV):         {kv} kV\n")
                f_readme.write(f"Anode Angle:          {angle} degrees\n")
                f_readme.write(f"Energy Step (Bins):   {step} keV\n")
                f_readme.write(f"Beryllium Filter:     {be_thick} mm\n")
                f_readme.write(f"Aluminum Filter:      {al_thick} mm\n")
                f_readme.write(f"Air Path Distance:    {air_dist_cm} cm ({air_dist_cm*10.0} mm)\n\n")
                f_readme.write("Format: Two tab-separated columns containing [Energy (keV)] and [Flux (photons/cm2/mAs at 1m)]\n")
                    
            # Inform user of success
            messagebox.showinfo("Success", f"Files successfully generated:\n1. Data: {os.path.basename(output_file)}\n2. Info: {os.path.basename(readme_file)}")
            
            # Trigger the interactive plot view window
            self.plot_spectrum(energies, flux, target, kv)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate spectrum.\nDetails: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SpekPyGeneratorGUI(root)
    root.mainloop()
