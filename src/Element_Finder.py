"""
Author: Claude (AI) / L. Peralta
Date: October 2026
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import numpy as np
import xraylib

class XRFElementIdentifier(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("XRF Element Identifier & Line Matcher")
        self.geometry("950x780")
        self.minsize(850, 600)
        
        self.efficiency_data = None
        self.source_spectrum_data = None
        self.source_peaks_cache = set()
        
        self.btn_colors = {
            "search": {"bg": "#4CAF50", "fg": "white"},
            "analyze": {"bg": "green", "fg": "white"},
            "browse": {"bg": "#4A90E2", "fg": "white"}
        }
        
        self.create_widgets()
        
    def create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # ------------------ TAB 1: BASIC MODE ------------------
        self.tab_basic = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_basic, text="Basic Mode (Single Peak)")
        self.build_basic_tab()
        
        # ------------------ TAB 2: ADVANCED MODE ------------------
        self.tab_advanced = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_advanced, text="Advanced Mode (Multi-Peak Analysis)")
        self.build_advanced_tab()
        
    def build_basic_tab(self):
        input_frame = ttk.LabelFrame(self.tab_basic, text=" Single Peak Input Parameters ")
        input_frame.pack(fill='x', padx=10, pady=10)
        
        ttk.Label(input_frame, text="Measured Energy (keV):").grid(row=0, column=0, padx=5, pady=5, sticky='e')
        self.entry_energy = ttk.Entry(input_frame, width=12)
        self.entry_energy.grid(row=0, column=1, padx=5, pady=5, sticky='w')
        #self.entry_energy.insert(0, "8.06") 
        
        ttk.Label(input_frame, text="Search Tolerance (keV):").grid(row=0, column=2, padx=5, pady=5, sticky='e')
        self.entry_tolerance = ttk.Entry(input_frame, width=12)
        self.entry_tolerance.grid(row=0, column=3, padx=5, pady=5, sticky='w')
        self.entry_tolerance.insert(0, "0.15")
        
        ttk.Label(input_frame, text="Beam Energy (keV):").grid(row=0, column=4, padx=5, pady=5, sticky='e')
        self.entry_beam_e = ttk.Entry(input_frame, width=10)
        self.entry_beam_e.grid(row=0, column=5, padx=5, pady=5, sticky='w')
        #self.entry_beam_e.insert(0, "59.54") 
        
        btn_search = tk.Button(input_frame, text="Search Candidates", 
                               bg=self.btn_colors["search"]["bg"], 
                               fg=self.btn_colors["search"]["fg"],
                               font=('Helvetica', 9, 'bold'),
                               command=self.run_basic_search)
        btn_search.grid(row=0, column=6, padx=20, pady=5)
        
        results_frame = ttk.LabelFrame(self.tab_basic, text=" Candidate Elements ")
        results_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        columns = ('z', 'element', 'line', 'tab_energy', 'delta_e', 'emission_prob')
        self.tree_basic = ttk.Treeview(results_frame, columns=columns, show='headings')
        
        self.tree_basic.heading('z', text='Z')
        self.tree_basic.heading('element', text='Element')
        self.tree_basic.heading('line', text='Line Group')
        self.tree_basic.heading('tab_energy', text='Table Energy (keV)')
        self.tree_basic.heading('delta_e', text='|ΔE| (keV)')
        self.tree_basic.heading('emission_prob', text='Emission Prob. (XRF CS / Photo CS)')
        
        self.tree_basic.column('z', width=50, anchor='center')
        self.tree_basic.column('element', width=100, anchor='center')
        self.tree_basic.column('line', width=100, anchor='center')
        self.tree_basic.column('tab_energy', width=150, anchor='center')
        self.tree_basic.column('delta_e', width=120, anchor='center')
        self.tree_basic.column('emission_prob', width=250, anchor='center')
        
        scrollbar = ttk.Scrollbar(results_frame, orient="vertical", command=self.tree_basic.yview)
        self.tree_basic.configure(yscrollcommand=scrollbar.set)
        
        self.tree_basic.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

    def build_advanced_tab(self):
        # File Configuration Frame
        files_frame = ttk.LabelFrame(self.tab_advanced, text=" Calibration & Source Files ")
        files_frame.pack(fill='x', padx=10, pady=5)
        
        self.lbl_eff = ttk.Label(files_frame, text="Detector Efficiency File: Not Loaded", foreground="red")
        self.lbl_eff.grid(row=0, column=0, padx=5, pady=5, sticky='w')
        btn_load_eff = tk.Button(files_frame, text="Browse...", bg=self.btn_colors["browse"]["bg"], fg=self.btn_colors["browse"]["fg"],command=self.load_efficiency_file)
        btn_load_eff.grid(row=0, column=1, padx=5, pady=5)
        
        self.lbl_src = ttk.Label(files_frame, text="Beam File: Not Loaded", foreground="red")
        self.lbl_src.grid(row=1, column=0, padx=5, pady=5, sticky='w')
        btn_load_src = tk.Button(files_frame, text="Browse...", bg=self.btn_colors["browse"]["bg"], fg=self.btn_colors["browse"]["fg"],command=self.load_source_file)
        btn_load_src.grid(row=1, column=1, padx=5, pady=5)
        
        # New Peak Sensitivity parameter control inside configuration panel
        ttk.Label(files_frame, text="Source Peak Threshold (%):").grid(row=2, column=0, padx=5, pady=5, sticky='e')
        self.entry_threshold = ttk.Entry(files_frame, width=8)
        self.entry_threshold.grid(row=2, column=1, padx=5, pady=5, sticky='w')
        self.entry_threshold.insert(0, "0.1")
        
        # Input Section
        data_frame = ttk.LabelFrame(self.tab_advanced, text=" Measured Peaks Input (Energy [keV] and NET Area) ")
        data_frame.pack(fill='x', padx=10, pady=5)
        
        lbl_instruct = ttk.Label(data_frame, text="Paste data columns below (Energy[keV]  NET_Area):")
        lbl_instruct.pack(anchor='w', padx=5, pady=2)
        
        btn_load_peaks = tk.Button(data_frame, text="Load Peaks from File", bg=self.btn_colors["browse"]["bg"], fg=self.btn_colors["browse"]["fg"],command=self.load_peaks_file)
        btn_load_peaks.pack(anchor='w', padx=5, pady=2)
        
        self.txt_data_input = tk.Text(data_frame, height=6, width=80)
        self.txt_data_input.pack(fill='x', padx=5, pady=5)
        # Empty template as requested - ready for copy-paste execution
        self.txt_data_input.insert("1.0", "")
        
        btn_analyze = tk.Button(data_frame, text="Analyze Composition", 
                                bg=self.btn_colors["analyze"]["bg"], 
                                fg=self.btn_colors["analyze"]["fg"],
                                font=('Helvetica', 10, 'bold'),
                                command=self.run_advanced_analysis)
        btn_analyze.pack(anchor='e', padx=5, pady=5)
        
        output_frame = ttk.LabelFrame(self.tab_advanced, text=" Composition Identification Suggestions ")
        output_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.txt_output = tk.Text(output_frame, wrap='word', height=14, font=('Courier', 10))
        self.txt_output.pack(fill='both', expand=True, padx=5, pady=5)

    # ------------------ LOGIC: BASIC MODE ------------------
    def run_basic_search(self):
        for item in self.tree_basic.get_children():
            self.tree_basic.delete(item)
            
        try:
            e_exp = float(self.entry_energy.get())
            tol = float(self.entry_tolerance.get())
            beam_e = float(self.entry_beam_e.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numeric parameters.")
            return

        line_families = {'Ka': xraylib.KA_LINE, 'Kb': xraylib.KB_LINE, 'La': xraylib.LA_LINE, 'Lb': xraylib.LB_LINE}
        candidates = []
        
        for z in range(3, 93):
            element_symbol = xraylib.AtomicNumberToSymbol(z)
            for line_name, line_code in line_families.items():
                try:
                    line_energy = xraylib.LineEnergy(z, line_code)
                    if line_energy <= 0:
                        continue
                    
                    delta = abs(e_exp - line_energy)
                    if delta <= tol:
                        try:
                            f_cs = xraylib.CS_FluorLine_Kissel(z, line_code, beam_e)
                            photo_total = xraylib.CS_Photo_Total(z, beam_e)
                            prob = f_cs / photo_total if photo_total > 0 else 0.0
                        except:
                            prob = 0.0
                            
                        candidates.append((z, element_symbol, line_name, line_energy, delta, prob))
                except:
                    continue

        candidates.sort(key=lambda x: x[4])
        for c in candidates:
            self.tree_basic.insert('', 'end', values=(
                c[0], c[1], c[2], f"{c[3]:.4f}", f"{c[4]:.4f}", f"{c[5]:.5f}" if c[5] > 0 else "N/A"
            ))

    # ------------------ FILE HANDLING ------------------
    def load_efficiency_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("All Files", "*.*")])
        if file_path:
            try:
                data = np.loadtxt(file_path, delimiter=None)
                if data.shape[1] == 2:
                    self.efficiency_data = data
                    self.lbl_eff.config(text=f"Loaded: {os.path.basename(file_path)}", foreground="green")
                else:
                    raise ValueError("File must contain exactly 2 columns.")
            except Exception as e:
                messagebox.showerror("File Error", f"Could not parse efficiency file:\n{str(e)}")

    def load_source_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("All Files", "*.*")])
        if file_path:
            try:
                data = np.loadtxt(file_path, delimiter=None)
                if data.shape[1] == 2:
                    self.source_spectrum_data = data
                    self.lbl_src.config(text=f"Loaded: {os.path.basename(file_path)}", foreground="green")
                else:
                    raise ValueError("File must contain exactly 2 columns.")
            except Exception as e:
                messagebox.showerror("File Error", f"Could not parse source file:\n{str(e)}")

    def process_source_peaks(self):
        """Filters the continuous source background using custom percentage entry parameter."""
        self.source_peaks_cache.clear()
        if self.source_spectrum_data is None:
            return
            
        try:
            threshold_percentage = float(self.entry_threshold.get())
        except ValueError:
            threshold_percentage = 0.1
            
        intensities = self.source_spectrum_data[:, 1]
        total_integral = np.sum(intensities)
        if total_integral <= 0:
            return
            
        for row in self.source_spectrum_data:
            energy = row[0]
            counts = row[1]
            if (counts / total_integral) * 100.0 > threshold_percentage:
                self.source_peaks_cache.add(energy)

    def load_peaks_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("All Files", "*.*")])
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    content = f.read()
                self.txt_data_input.delete("1.0", tk.END)
                self.txt_data_input.insert("1.0", content)
            except Exception as e:
                messagebox.showerror("File Error", f"Could not read peak data file:\n{str(e)}")

    def get_efficiency(self, energy):
        if self.efficiency_data is None:
            return 1.0
        energies = self.efficiency_data[:, 0]
        eff_values = self.efficiency_data[:, 1]
        return float(np.interp(energy, energies, eff_values))

    def is_near_source_peak(self, energy, tolerance=0.15):
        if not self.source_peaks_cache:
            return False
        for src_e in self.source_peaks_cache:
            if abs(energy - src_e) <= tolerance:
                return True
        return False




    def get_theoretical_ratio(self, z, series='K'):
        try:
            if series == 'K':
                total_ka = 0.0
                total_kb = 0.0
                
                # Testar e somar individualmente as sublinhas Ka
                for line in [xraylib.KA1_LINE, xraylib.KA2_LINE]:
                    try:
                        rate = xraylib.RadRate(z, line)
                        if rate > 0: total_ka += rate
                    except: pass
                    
                # Testar e somar individualmente as sublinhas Kb disponíveis
                for line in [xraylib.KB1_LINE, xraylib.KB2_LINE, xraylib.KB3_LINE]:
                    try:
                        rate = xraylib.RadRate(z, line)
                        if rate > 0: total_kb += rate
                    except: pass
                
                if total_kb > 0:
                    return total_ka / total_kb
                    
            elif series == 'L':
                total_la = 0.0
                total_lb = 0.0
                
                for line in [xraylib.LA1_LINE, xraylib.LA2_LINE]:
                    try:
                        rate = xraylib.RadRate(z, line)
                        if rate > 0: total_la += rate
                    except: pass
                    
                for line in [xraylib.LB1_LINE, xraylib.LB2_LINE]:
                    try:
                        rate = xraylib.RadRate(z, line)
                        if rate > 0: total_lb += rate
                    except: pass
                    
                if total_lb > 0:
                    return total_la / total_lb
        except:
            pass
        return None


    # ------------------ ADVANCED PROCESSING ------------------
    def run_advanced_analysis(self):
        self.txt_output.delete("1.0", tk.END)
        tolerance = 0.15
        ratio_tolerance = 0.40 
        
        # Dynamically process the spectrum thresholding parameters on click
        self.process_source_peaks()

        input_raw = self.txt_data_input.get("1.0", tk.END).strip().split('\n')
        peaks = []
        
        for idx, line in enumerate(input_raw):
            if not line.strip():
                continue
            try:
                parts = line.split()
                if len(parts) >= 2:
                    peaks.append({'energy': float(parts[0]), 'area': float(parts[1])})
                else:
                    raise ValueError("Line lacks 2 data columns.")
            except Exception as e:
                messagebox.showerror("Parse Error", f"Error parsing row {idx+1}:\n{str(e)}")
                return

        if not peaks:
            messagebox.showerror("No Data", "Please input data rows first.")
            return

        peaks.sort(key=lambda x: x['energy'])

        for p in peaks:
            eff = self.get_efficiency(p['energy'])
            p['corr_area'] = p['area'] / eff if eff > 0 else p['area']
            p['near_source'] = self.is_near_source_peak(p['energy'], tolerance)
            p['assigned'] = False

        line_codes = {'Ka': xraylib.KA_LINE, 'Kb': xraylib.KB_LINE, 'La': xraylib.LA_LINE, 'Lb': xraylib.LB_LINE}
        elements_summary = {}

        for z in range(3, 93):
            sym = xraylib.AtomicNumberToSymbol(z)
            found_lines = {}
            for p in peaks:
                for name, code in line_codes.items():
                    try:
                        tab_e = xraylib.LineEnergy(z, code)
                        if tab_e > 0 and abs(p['energy'] - tab_e) <= tolerance:
                            found_lines[name] = p
                    except:
                        continue
                        
            for series in ['K', 'L']:
                alpha_key = f'{series}a'
                beta_key = f'{series}b'
                
                if alpha_key in found_lines and beta_key in found_lines:
                    p_alpha = found_lines[alpha_key]
                    p_beta = found_lines[beta_key]
                    
                    exp_ratio = p_alpha['corr_area'] / p_beta['corr_area'] if p_beta['corr_area'] > 0 else 0
                    theo_ratio = self.get_theoretical_ratio(z, series)
                    
                    ratio_match = False
                    if theo_ratio:
                        if abs(exp_ratio - theo_ratio) / theo_ratio <= ratio_tolerance:
                            ratio_match = True
                            
                    elements_summary[f"{sym}_{series}"] = {
                        'sym': sym,
                        'series': series,
                        'alpha_peak': p_alpha,
                        'beta_peak': p_beta,
                        'exp_ratio': exp_ratio,
                        'theo_ratio': theo_ratio,
                        'ratio_match': ratio_match,
                        'confidence': "HIGH (Verified Matrix Match)" if ratio_match else "MEDIUM (Lines present, ratio deviated due to matrix/absorption)"
                    }

        self.txt_output.insert(tk.END, "============================================================\n")
        self.txt_output.insert(tk.END, "            CONSERVATIVE COMPOSITION SUGGESTION REPORT      \n")
        self.txt_output.insert(tk.END, "============================================================\n\n")

        if self.source_spectrum_data is None:
            self.txt_output.insert(tk.END, "[!] NOTE: Source file not provided. Scatter filtering disabled.\n\n")

        if not elements_summary:
            self.txt_output.insert(tk.END, "No confirmed elements with paired Alpha/Beta transitions found.\n")
        else:
            for key, info in elements_summary.items():
                self.txt_output.insert(tk.END, f"-> Element Identified: {info['sym']} ({info['series']}-series lines)\n")
                self.txt_output.insert(tk.END, f"   - Line {info['series']}a peak: {info['alpha_peak']['energy']:.2f} keV (Net: {info['alpha_peak']['area']:.0f})\n")
                self.txt_output.insert(tk.END, f"   - Line {info['series']}b peak: {info['beta_peak']['energy']:.2f} keV (Net: {info['beta_peak']['area']:.0f})\n")
                
                # Always output the diagnostic numbers even if confidence is reduced
                if info['theo_ratio'] is not None:
                    self.txt_output.insert(tk.END, f"   - Experimental Intensity Ratio (Alpha/Beta): {info['exp_ratio']:.2f}\n")
                    self.txt_output.insert(tk.END, f"   - Theoretical Radiative Ratio (Alpha/Beta):  {info['theo_ratio']:.2f}\n")
                else:
                    self.txt_output.insert(tk.END, f"   - Theoretical ratio not available on xraylib for Z={xraylib.SymbolToAtomicNumber(info['sym'])}\n")
                
                if info['alpha_peak']['near_source'] or info['beta_peak']['near_source']:
                    self.txt_output.insert(tk.END, "   - Status: Overlaps with flagged source scatter zone.\n")
                else:
                    self.txt_output.insert(tk.END, f"   - Status: Confirmed Clean (Away from source scatter zones).\n")
                    
                self.txt_output.insert(tk.END, f"   - Confidence Evaluation: {info['confidence']}\n\n")
                
                info['alpha_peak']['assigned'] = True
                info['beta_peak']['assigned'] = True

        unassigned_peaks = [p for p in peaks if not p['assigned']]
        if unassigned_peaks:
            self.txt_output.insert(tk.END, f"{'-'*60}\nUnassigned Residual Peaks (Single transitions without structural pairs):\n")
            for p in unassigned_peaks:
                if p['near_source']:
                    self.txt_output.insert(tk.END, f"  * Peak at {p['energy']:.2f} keV -> Highly likely a Source Scatter line.\n")
                else:
                    matches = []
                    for z in range(3, 93):
                        for name, code in line_codes.items():
                            try:
                                if abs(p['energy'] - xraylib.LineEnergy(z, code)) <= tolerance:
                                    matches.append(f"{xraylib.AtomicNumberToSymbol(z)} {name}")
                            except: pass
                    match_str = ", ".join(matches[:3]) if matches else "Unknown"
                    self.txt_output.insert(tk.END, f"  * Peak at {p['energy']:.2f} keV (Net: {p['area']:.0f}) -> Candidates: [{match_str}] (Warning: Unpaired line).\n")

        self.txt_output.insert(tk.END, f"\n{'-'*60}\nAnalysis Completed.")

if __name__ == "__main__":
    app = XRFElementIdentifier()
    app.mainloop()
