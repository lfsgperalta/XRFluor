"""
Author: Claude (AI) / L. Peralta
Date: October 2026
"""

import customtkinter as ctk
import xraylib as xl

# Visual Theme
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class XRFHelperApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("XRF Emission Line Reference Tool with Periodic Table")
        # Widened window to fit both Periodic Table and Data Display side-by-side
        self.geometry("1250x650")
        self.resizable(False, False)

        # Application State
        self.selected_z = 29  # Default to Copper (Cu)
        self.advanced_mode = False

        # Periodic Table Grid Definition: (Row, Col) from Period 1 to 7, Group 1 to 18
        # Format: Z: (Row, Col, Color_Category)
        # Categories: alkali, alkaline, transition, post_transition, metalloid, nonmetal, noble, lanthanide, actinide
        self.pt_layout = {
            1: (1, 1, "nonmetal"), 2: (1, 18, "noble"),
            3: (2, 1, "alkali"), 4: (2, 2, "alkaline"),
            5: (2, 13, "metalloid"), 6: (2, 14, "nonmetal"), 7: (2, 15, "nonmetal"), 8: (2, 16, "nonmetal"), 9: (2, 17, "nonmetal"), 10: (2, 18, "noble"),
            11: (3, 1, "alkali"), 12: (3, 2, "alkaline"),
            13: (3, 13, "post_transition"), 14: (3, 14, "metalloid"), 15: (3, 15, "nonmetal"), 16: (3, 16, "nonmetal"), 17: (3, 17, "nonmetal"), 18: (3, 18, "noble"),
            19: (4, 1, "alkali"), 20: (4, 2, "alkaline"),
            21: (4, 3, "transition"), 22: (4, 4, "transition"), 23: (4, 5, "transition"), 24: (4, 6, "transition"), 25: (4, 7, "transition"), 26: (4, 8, "transition"), 27: (4, 9, "transition"), 28: (4, 10, "transition"), 29: (4, 11, "transition"), 30: (4, 12, "transition"),
            31: (4, 13, "post_transition"), 32: (4, 14, "metalloid"), 33: (4, 15, "metalloid"), 34: (4, 16, "nonmetal"), 35: (4, 17, "nonmetal"), 36: (4, 18, "noble"),
            37: (5, 1, "alkali"), 38: (5, 2, "alkaline"),
            39: (5, 3, "transition"), 40: (5, 4, "transition"), 41: (5, 5, "transition"), 42: (5, 6, "transition"), 43: (5, 7, "transition"), 44: (5, 8, "transition"), 45: (5, 9, "transition"), 46: (5, 10, "transition"), 47: (5, 11, "transition"), 48: (5, 12, "transition"),
            49: (5, 13, "post_transition"), 50: (5, 14, "post_transition"), 51: (5, 15, "metalloid"), 52: (5, 16, "metalloid"), 53: (5, 17, "nonmetal"), 54: (5, 18, "noble"),
            55: (6, 1, "alkali"), 56: (6, 2, "alkaline"),
            # Lanthanides split (Z=57-71 rendered below)
            72: (6, 4, "transition"), 73: (6, 5, "transition"), 74: (6, 6, "transition"), 75: (6, 7, "transition"), 76: (6, 8, "transition"), 77: (6, 9, "transition"), 78: (6, 10, "transition"), 79: (6, 11, "transition"), 80: (6, 12, "transition"),
            81: (6, 13, "post_transition"), 82: (6, 14, "post_transition"), 83: (6, 15, "post_transition"), 84: (6, 16, "metalloid"), 85: (6, 17, "metalloid"), 86: (6, 18, "noble"),
            57: (9, 4, "lanthanide"), 58: (9, 5, "lanthanide"), 59: (9, 6, "lanthanide"), 60: (9, 7, "lanthanide"), 61: (9, 8, "lanthanide"), 62: (9, 9, "lanthanide"), 63: (9, 10, "lanthanide"), 64: (9, 11, "lanthanide"), 65: (9, 12, "lanthanide"), 66: (9, 13, "lanthanide"), 67: (9, 14, "lanthanide"), 68: (9, 15, "lanthanide"), 69: (9, 16, "lanthanide"), 70: (9, 17, "lanthanide"), 71: (9, 18, "lanthanide"),
            87: (7, 1, "alkali"), 88: (7, 2, "alkaline"),
            # Actinides split (Z=89-92 rendered below)
            89: (10, 4, "actinide"), 90: (10, 5, "actinide"), 91: (10, 6, "actinide"), 92: (10, 7, "actinide")
        }

        # Joyful color mapping for different chemical families
        self.color_map = {
            "nonmetal": ("#2ecc71", "#27ae60"),         # Green
            "noble": ("#9b59b6", "#8e44ad"),            # Purple
            "alkali": ("#e67e22", "#d35400"),           # Orange
            "alkaline": ("#f1c40f", "#f39c12"),         # Yellow
            "metalloid": ("#16a085", "#11dd9a"),        # Teal
            "post_transition": ("#95a5a6", "#7f8c8d"),  # Gray
            "transition": ("#34495e", "#2c3e50"),       # Dark Blue-Gray
            "lanthanide": ("#ecf0f1", "#bdc3c7"),       # Light Gray
            "actinide": ("#e74c3c", "#c0392b")          # Red
        }

        self.pt_buttons = {}
        self.create_layout()
        self.update_data()

    def create_layout(self):
        # Master Layout: Left Frame (Table), Right Frame (Data Control)
        self.left_master = ctk.CTkFrame(self, corner_radius=15, fg_color="transparent")
        self.left_master.pack(side="left", padx=15, pady=15, fill="both", expand=True)

        self.right_master = ctk.CTkFrame(self, corner_radius=15)
        self.right_master.pack(side="right", padx=15, pady=15, fill="both", expand=True)

        # --- Build Left Side: Interactive Periodic Table ---
        self.table_title = ctk.CTkLabel(self.left_master, text="Interactive Periodic Table (Click to Select)", font=("Helvetica", 14, "bold"))
        self.table_title.pack(pady=(0, 10))

        # FIXED: Removed internal padx/pady from CTkFrame initialization
        self.table_frame = ctk.CTkFrame(self.left_master, corner_radius=10)
        self.table_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Configure grid expansion weighting for the periodic table
        for c in range(1, 19):
            self.table_frame.grid_columnconfigure(c, weight=1, minsize=35)
        for r in range(1, 11):
            self.table_frame.grid_rowconfigure(r, weight=1, minsize=35)

        # Render elements based on the defined coordinate mapping
        for z, (row, col, category) in self.pt_layout.items():
            symbol = xl.AtomicNumberToSymbol(z)
            btn_colors = self.color_map[category]

            # Custom tiny tile design for the table element
            btn = ctk.CTkButton(
                self.table_frame,
                text=f"{symbol}\n{z}",
                font=("Helvetica", 10, "bold"),
                fg_color=btn_colors[0],
                hover_color=btn_colors[1],
                text_color="white" if category != "lanthanide" else "black",
                corner_radius=4,
                width=32,
                height=32,
                command=lambda current_z=z: self.select_from_table(current_z)
            )
            btn.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")
            self.pt_buttons[z] = btn

        # Add visual spacers to label Lanthanides/Actinides rows cleanly
        lbl_lanth = ctk.CTkLabel(self.table_frame, text="57-71 ->", font=("Helvetica", 9, "italic"))
        lbl_lanth.grid(row=9, column=2, columnspan=2, sticky="w")
        lbl_actin = ctk.CTkLabel(self.table_frame, text="89-92 ->", font=("Helvetica", 9, "italic"))
        lbl_actin.grid(row=10, column=2, columnspan=2, sticky="w")

        # --- Build Right Side: Controls and Text Display Window ---
        self.top_control_frame = ctk.CTkFrame(self.right_master, corner_radius=10, fg_color="transparent")
        self.top_control_frame.pack(padx=15, pady=15, fill="x")

        self.label_element = ctk.CTkLabel(self.top_control_frame, text="Search (Z or Symbol):", font=("Helvetica", 12, "bold"))
        self.label_element.pack(side="left", padx=5)

        self.entry_element = ctk.CTkEntry(self.top_control_frame, placeholder_text="e.g., 29 or Cu", width=110)
        self.entry_element.pack(side="left", padx=5)
        self.entry_element.insert(0, "Cu")
        self.entry_element.bind("<Return>", lambda event: self.process_input())

        self.btn_apply = ctk.CTkButton(
            self.top_control_frame, text="Apply", width=60, fg_color="#3498db",
            hover_color="#2980b9", font=("Helvetica", 12, "bold"), command=self.process_input
        )
        self.btn_apply.pack(side="left", padx=5)

        self.btn_mode = ctk.CTkButton(
            self.top_control_frame, text="Switch to Advanced Mode", fg_color="#2ecc71",
            hover_color="#27ae60", text_color="white", font=("Helvetica", 11, "bold"), command=self.toggle_mode
        )
        self.btn_mode.pack(side="right", padx=5)

        # Output Text Terminal Box
        self.txt_display = ctk.CTkTextbox(self.right_master, font=("Courier New", 13), activate_scrollbars=True)
        self.txt_display.pack(padx=15, pady=(0, 15), fill="both", expand=True)
        self.txt_display.configure(state="disabled")

    def select_from_table(self, z):
        self.selected_z = z
        symbol = xl.AtomicNumberToSymbol(z)
        self.entry_element.delete(0, ctk.END)
        self.entry_element.insert(0, symbol)
        self.update_data()

    def process_input(self):
        user_input = self.entry_element.get().strip()
        if not user_input:
            return

        # Check if direct Atomic Number
        if user_input.isdigit():
            z = int(user_input)
            if 1 <= z <= 92:
                self.selected_z = z
                self.update_data()
                return

        # Check if Chemical Symbol
        try:
            z = xl.SymbolToAtomicNumber(user_input.title())
            if z > 0 and z <= 92:
                self.selected_z = z
                self.update_data()
                return
        except:
            pass

        self.show_error_message(user_input)

    def show_error_message(self, invalid_input):
        self.txt_display.configure(state="normal")
        self.txt_display.delete("1.0", ctk.END)
        self.txt_display.insert(ctk.END, f"Error: '{invalid_input}' is not recognized.\n\n")
        self.txt_display.insert(ctk.END, "Please use either a valid atomic number (1-92)\nor a standard chemical symbol (e.g., Fe, Ag, Cu).\n\n")
        self.txt_display.insert(ctk.END, "Alternatively, just click an element on the periodic table map!")
        self.txt_display.configure(state="disabled")

    def toggle_mode(self):
        self.advanced_mode = not self.advanced_mode
        if self.advanced_mode:
            self.btn_mode.configure(text="Switch to Basic Mode", fg_color="#e74c3c", hover_color="#c0392b")
        else:
            self.btn_mode.configure(text="Switch to Advanced Mode", fg_color="#2ecc71", hover_color="#27ae60")
        self.update_data()

    def calculate_weighted_energy(self, z, lines):
        total_rate = 0.0
        weighted_energy_sum = 0.0
        for line in lines:
            try:
                energy = xl.LineEnergy(z, line)
                rate = xl.RadRate(z, line)
                if energy > 0 and rate > 0:
                    weighted_energy_sum += energy * rate
                    total_rate += rate
            except: 
                continue
        return (weighted_energy_sum / total_rate, total_rate) if total_rate > 0 else (0.0, 0.0)

    def update_data(self):
        z = self.selected_z
        symbol = xl.AtomicNumberToSymbol(z)

        k_alpha = [xl.KA1_LINE, xl.KA2_LINE]
        k_beta = [xl.KB1_LINE, xl.KB2_LINE, xl.KB3_LINE, xl.KB4_LINE, xl.KB5_LINE]
        l_alpha = [xl.LA1_LINE, xl.LA2_LINE]
        l_beta = [xl.LB1_LINE, xl.LB2_LINE, xl.LB3_LINE, xl.LB4_LINE, xl.LB5_LINE]

        self.txt_display.configure(state="normal")
        self.txt_display.delete("1.0", ctk.END)

        header = f"{'='*55}\n  ELEMENT: {symbol.upper()} | Atomic Number Z = {z}\n{'='*55}\n\n"
        self.txt_display.insert(ctk.END, header)

        if not self.advanced_mode:
            self.txt_display.insert(ctk.END, f"  [ BASIC MODE - Weighted Average Energies ]\n\n")
            self.txt_display.insert(ctk.END, f"  Family     Energy (keV)\n  {'-'*25}\n")
            for name, lines in [("K-Alpha", k_alpha), ("K-Beta", k_beta), ("L-Alpha", l_alpha), ("L-Beta", l_beta)]:
                avg_e, _ = self.calculate_weighted_energy(z, lines)
                status = f"{avg_e:.4f} keV" if avg_e > 0 else "N/A (Below Edge)"
                self.txt_display.insert(ctk.END, f"  {name:<10} : {status}\n")
            self.txt_display.insert(ctk.END, f"\n* Note:\n These values represent the center of mass of the peaks\n as seen by standard resolution detectors.")
        else:
            self.txt_display.insert(ctk.END, f"  [ ADVANCED MODE - Discrete Lines & Rates ]\n\n")
            self.txt_display.insert(ctk.END, f"  Line      Energy (keV)   Transition Rate\n  {'-'*45}\n")
            
            groups = [
                ("K-Alpha Family", [("Ka1", xl.KA1_LINE), ("Ka2", xl.KA2_LINE)]),
                ("K-Beta Family",  [("Kb1", xl.KB1_LINE), ("Kb2", xl.KB2_LINE), ("Kb3", xl.KB3_LINE)]),
                ("L-Alpha Family", [("La1", xl.LA1_LINE), ("La2", xl.LA2_LINE)]),
                ("L-Beta Family",  [("Lb1", xl.LB1_LINE), ("Lb2", xl.LB2_LINE), ("Lb3", xl.LB3_LINE)])
            ]

            for g_name, lines in groups:
                self.txt_display.insert(ctk.END, f"\n  -- {g_name} --\n")
                for lbl, code in lines:
                    try:
                        e, r = xl.LineEnergy(z, code), xl.RadRate(z, code)
                        if e > 0 and r > 0: 
                            self.txt_display.insert(ctk.END, f"    {lbl:<5} :  {e:.4f} keV     {r:.5f}\n")
                    except: 
                        continue

        self.txt_display.configure(state="disabled")

if __name__ == "__main__":
    app = XRFHelperApp()
    app.mainloop()
