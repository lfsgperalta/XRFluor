#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
makeXCOMDB.py

Builds a database of photon mass attenuation coefficients (one file per element) by
driving the official NIST XCOM Fortran program (version 3.1, 1999) as a subprocess.
The output has the same structure as the tables produced by build_murho.py, so the
folder XCOMDB can be used in place of XRAYDB.

Nothing from NIST is redistributed: the user must download the zipped XCOM package
from the NIST web site and unzip it. The resulting XCOM folder must contain
XCOM.f, ATWTS.DAT, ENB.DAT, HASH1.DAT, HASH2.DAT, INDEX.DAT and the element
files MDATX3.001 ... MDATX3.100.

Workflow
  1. XCOM.f is compiled (gfortran XCOM.f -o XCOM.exe) if XCOM.exe does not exist.
  2. For the energy grid chosen by the user (keV) a temporary energy file is written
     in the XCOM folder: first line = number of energies, then one energy per line
     in MeV (the unit used by XCOM).
  3. For each element Z a script Z.in (answers to the XCOM questions) is written and
     XCOM.exe is run with it:   XCOM.exe < Z.in   ->  Z.xcom
  4. Z.xcom is stripped of headers/comments, the energies are written back in keV
     (Z.csv, still in the XCOM folder) and the result is copied to XCOMDB/Z.csv.
  All temporary files stay in the XCOM folder (for debugging); the user may delete
  them afterwards. XCOM's screen output for each run is kept in Z.log.

Columns of XCOMDB/Z.csv (no header, CSV):
  1. Energy (keV)                              5. Pair production, nuclear field (cm2/g)
  2. Coherent scattering (cm2/g)               6. Pair production, electron field (cm2/g)
  3. Incoherent scattering (cm2/g)             7. Total attenuation with coherent (cm2/g)
  4. Photoelectric absorption (cm2/g)          8. Total attenuation without coherent (cm2/g)

Notes
  * XCOM 3.1 dates from 1999 and is not necessarily identical to the on-line XCOM.
    For a specific element the user can replace XCOMDB/Z.csv by a table obtained from
    the on-line XCOM (same 8 columns, energy in keV).
  * XCOM prints its results with 4 significant digits (E10.3 format). The energies
    written to the final files are the requested ones, not the printed ones.
  * XCOM is valid from 1 keV to 100 GeV.
  * The Fortran arrays that hold the additional energies are dimensioned for 600
    values, so long grids are split in blocks of 500 energies and re-joined.

Author: Claude (AI) / L. Peralta
Date: October 2026
"""

import os
import shutil
import subprocess
import datetime
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

try:
    import xraydb
except ImportError:
    xraydb = None

SYMBOLS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn "
           "Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce "
           "Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn "
           "Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm").split()
assert len(SYMBOLS) == 100 and SYMBOLS[12] == "Al" and SYMBOLS[13] == "Si" and SYMBOLS[91] == "U"

MAX_CHUNK = 500          # energies per XCOM run (Fortran arrays are dimensioned for 600)
EXE_NAME = "XCOM.exe"
OUTPUT_DIR_NAME = "XCOMDB"
XCOM_MIN_KEV = 1.0
XCOM_MAX_KEV = 1.0e8     # 100 GeV


class XcomError(Exception):
    pass


# ----------------------------------------------------------------------------
# Energy grid and XCOM input files
# ----------------------------------------------------------------------------
def make_grid(emin, emax, step):
    """Energy grid in keV, emin..emax (inclusive when emax-emin is a multiple of step)."""
    n = int(np.floor((emax - emin) / step + 1e-9)) + 1
    return np.round(emin + step * np.arange(n), 9)


def split_chunks(energies_kev, size=MAX_CHUNK):
    return [energies_kev[i:i + size] for i in range(0, len(energies_kev), size)]


def file_tag(z, k, nchunks):
    return f"{z}" if nchunks == 1 else f"{z}_{k}"


def energy_file_name(k, nchunks):
    return "0_energy.csv" if nchunks == 1 else f"0_energy_{k}.csv"


def write_energy_file(path, energies_kev):
    """First line: number of energies; then one energy per line, in MeV."""
    with open(path, "w", encoding="ascii") as f:
        f.write(f"{len(energies_kev)}\n")
        for e in energies_kev:
            f.write(f"{e / 1000.0:.9g}\n")


def write_input_file(path, symbol, z, energy_file, output_file):
    """Answers to the questions asked by XCOM, one per line."""
    answers = [
        symbol,          # name of substance
        "1",             # elemental substance specified by atomic number
        str(z),          # atomic number
        "3",             # partial interaction coefficients + attenuation, cm2/g
        "3",             # additional energies only (no standard grid)
        "2",             # additional energies read from a prepared file
        energy_file,     # energy file (max. 30 characters)
        output_file,     # output file (max. 30 characters)
        "1",             # no more output
    ]
    with open(path, "w", encoding="ascii") as f:
        f.write("\n".join(answers) + "\n")


# ----------------------------------------------------------------------------
# Compilation and execution of XCOM
# ----------------------------------------------------------------------------
def ensure_executable(folder, force=False):
    """Return the path of XCOM.exe, compiling XCOM.f if needed. Also returns a note."""
    src = os.path.join(folder, "XCOM.f")
    exe = os.path.join(folder, EXE_NAME)
    if not os.path.isfile(src):
        raise XcomError(f"XCOM.f not found in {folder}")
    if os.path.isfile(exe) and not force and os.path.getmtime(exe) >= os.path.getmtime(src):
        return exe, "existing XCOM.exe"

    gfortran = shutil.which("gfortran")
    if gfortran is None:
        raise XcomError("gfortran was not found. Please install a Fortran compiler (gfortran), "
                        "or compile XCOM.f manually with:  gfortran XCOM.f -o XCOM.exe")

    if os.path.isfile(exe):
        os.remove(exe)
    # The plain command works with older gfortran versions (warnings only). Recent
    # versions (>= 10) reject some legacy argument mismatches unless -std=legacy is used.
    attempts = [[gfortran, "XCOM.f", "-o", EXE_NAME],
                [gfortran, "-std=legacy", "XCOM.f", "-o", EXE_NAME]]
    last_err = ""
    for cmd in attempts:
        res = subprocess.run(cmd, cwd=folder, capture_output=True, text=True)
        if res.returncode == 0 and os.path.isfile(exe):
            return exe, "compiled with: " + " ".join(os.path.basename(c) if i == 0 else c
                                                       for i, c in enumerate(cmd))
        last_err = res.stderr[-1500:]
    raise XcomError("Compilation of XCOM.f failed:\n" + last_err)


def run_xcom(folder, exe, in_name, out_name, log_name, timeout=300):
    """Run  XCOM.exe < in_name  in the XCOM folder; return the path of the output file."""
    out_path = os.path.join(folder, out_name)
    if os.path.isfile(out_path):
        os.remove(out_path)  # never read a stale result
    with open(os.path.join(folder, in_name), "rb") as fin, \
            open(os.path.join(folder, log_name), "wb") as flog:
        res = subprocess.run([exe], stdin=fin, stdout=flog, stderr=subprocess.STDOUT,
                             cwd=folder, timeout=timeout)
    with open(os.path.join(folder, log_name), "r", errors="replace") as f:
        log_text = f.read()
    if res.returncode != 0 or "Calculation is finished" not in log_text or not os.path.isfile(out_path):
        raise XcomError(f"XCOM did not finish correctly (see {log_name}).")
    return out_path


# ----------------------------------------------------------------------------
# Reading the XCOM output
# ----------------------------------------------------------------------------
def parse_xcom_output(path):
    """Keep only the data rows (8 numeric columns); headers, page breaks and comments are dropped.

    Returns an (N, 8) array: energy (MeV), coherent, incoherent, photoelectric, pair nuclear,
    pair electron, total with coherent, total without coherent (all in cm2/g).
    """
    rows = []
    with open(path, "r", errors="replace") as f:
        for line in f:
            values = []
            for tok in line.split():
                try:
                    values.append(float(tok))
                except ValueError:
                    pass
            if len(values) == 8:
                rows.append(values)
    return np.array(rows, dtype=float).reshape(-1, 8)


def write_csv(path, table):
    with open(path, "w", encoding="ascii", newline="") as f:
        for row in table:
            f.write(",".join(f"{v:.6e}" for v in row) + "\n")


# ----------------------------------------------------------------------------
# Main driver
# ----------------------------------------------------------------------------
def build_xcomdb(folder, emin, emax, step, zmin, zmax, make_density=True, force_compile=False,
                 output_root=".", progress=None):
    """Build XCOMDB. Returns a dict with: output_dir, written, missing, note."""
    def say(msg):
        if progress:
            progress(msg)

    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        raise XcomError("XCOM folder not found.")
    if emin < XCOM_MIN_KEV or emax > XCOM_MAX_KEV:
        raise XcomError("XCOM is valid from 1 keV to 100 GeV (1e8 keV).")

    energies = make_grid(emin, emax, step)
    chunks = split_chunks(energies)
    nchunks = len(chunks)

    say("Preparing XCOM executable...")
    exe, note = ensure_executable(folder, force=force_compile)

    # Energy files are shared by all elements
    for k, chunk in enumerate(chunks, start=1):
        write_energy_file(os.path.join(folder, energy_file_name(k, nchunks)), chunk)

    output_dir = os.path.abspath(os.path.join(output_root, OUTPUT_DIR_NAME))
    os.makedirs(output_dir, exist_ok=True)

    written, missing = [], []
    for z in range(zmin, zmax + 1):
        symbol = SYMBOLS[z - 1]
        if not os.path.isfile(os.path.join(folder, f"MDATX3.{z:03d}")):
            missing.append(symbol)
            continue
        say(f"Element Z={z} ({symbol})...")

        parts = []
        for k, chunk in enumerate(chunks, start=1):
            tag = file_tag(z, k, nchunks)
            write_input_file(os.path.join(folder, f"{tag}.in"), symbol, z,
                             energy_file_name(k, nchunks), f"{tag}.xcom")
            out_path = run_xcom(folder, exe, f"{tag}.in", f"{tag}.xcom", f"{tag}.log")
            table = parse_xcom_output(out_path)

            if len(table) != len(chunk):
                raise XcomError(f"Z={z}: expected {len(chunk)} rows in {tag}.xcom, found {len(table)}.")
            # XCOM prints energies with 4 significant digits: only a consistency check here
            printed_kev = table[:, 0] * 1000.0
            if np.max(np.abs(printed_kev - chunk) / chunk) > 1.5e-3:
                raise XcomError(f"Z={z}: energies in {tag}.xcom do not match the requested grid.")
            table[:, 0] = chunk  # exact requested energies, in keV
            parts.append(table)

        full = np.vstack(parts)
        csv_tmp = os.path.join(folder, f"{z}.csv")
        write_csv(csv_tmp, full)                                   # temporary copy (XCOM folder)
        shutil.copyfile(csv_tmp, os.path.join(output_dir, f"{z}.csv"))   # final file
        written.append((z, symbol))

    if not written:
        raise XcomError("No element data files (MDATX3.xxx) found for the selected Z range.")

    if make_density and xraydb is not None:
        with open(os.path.join(output_dir, "density.csv"), "w", newline="", encoding="ascii") as f:
            for z, symbol in written:
                try:
                    d = xraydb.atomic_density(symbol)
                    d = 1.0 if (d is None or d == 0.0) else d
                except Exception:
                    d = 1.0
                f.write(f"{z},{d:.4f}\n")

    with open(os.path.join(output_dir, "SOURCE.txt"), "w", encoding="utf-8") as f:
        f.write("Photon mass attenuation coefficients generated with NIST XCOM version 3.1 (1999)\n"
                "using makeXCOMDB.py. This version is not necessarily identical to the on-line XCOM.\n"
                f"Date: {datetime.date.today().isoformat()}\n"
                f"Energy grid: {emin:g} - {emax:g} keV, step {step:g} keV ({len(energies)} points)\n"
                f"Elements: Z = {written[0][0]} - {written[-1][0]} ({len(written)} files)\n"
                f"XCOM executable: {note}\n"
                "Columns: E(keV), coherent, incoherent, photoelectric, pair nuclear, pair electron,\n"
                "         total with coherent, total without coherent (cm2/g)\n")

    return {"output_dir": output_dir, "written": written, "missing": missing, "note": note}


# ----------------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------------
class MakeXcomDbApp:
    def __init__(self, root):
        self.root = root
        self.root.title("makeXCOMDB - XCOM Database Builder")
        self.root.geometry("520x520")
        self.root.resizable(False, False)

        style = ttk.Style()
        style.theme_use('clam')

        frame = ttk.Frame(root, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="XCOM Database (driving XCOM.f)",
                  font=("Helvetica", 12, "bold")).grid(row=0, column=0, columnspan=3, pady=(0, 10), sticky="w")

        ttk.Label(frame, text="XCOM folder:").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_folder = ttk.Entry(frame, width=15)
        self.ent_folder.insert(0, "./XCOM")
        self.ent_folder.grid(row=1, column=1, sticky="w", pady=5)
        ttk.Button(frame, text="Browse...", command=self.browse).grid(row=1, column=2, sticky="w", padx=(5, 0))

        def add_entry(row, label, default):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=5)
            ent = ttk.Entry(frame, width=15)
            ent.insert(0, default)
            ent.grid(row=row, column=1, sticky="w", pady=5)
            return ent

        self.ent_emin = add_entry(2, "Minimum Energy (keV):", "1.0")
        self.ent_emax = add_entry(3, "Maximum Energy (keV):", "60.0")
        self.ent_step = add_entry(4, "Energy Step (keV):", "0.1")
        self.ent_zmin = add_entry(5, "Minimum Atomic Number Z:", "1")
        self.ent_zmax = add_entry(6, "Maximum Atomic Number Z:", "100")

        self.var_density = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="Create density.csv file (needs xraydb)",
                        variable=self.var_density).grid(row=7, column=0, columnspan=3, sticky="w", pady=(10, 0))
        self.var_force = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="Force recompilation of XCOM.f",
                        variable=self.var_force).grid(row=8, column=0, columnspan=3, sticky="w")

        tk.Button(frame, text="Generate XCOMDB", bg="red", fg="white",
                  command=self.generate).grid(row=9, column=0, columnspan=3, pady=15, sticky="ew")

        self.lbl_status = ttk.Label(frame, text="Ready.", font=("Helvetica", 9, "italic"), foreground="gray")
        self.lbl_status.grid(row=10, column=0, columnspan=3, sticky="w")

        ttk.Label(frame, foreground="gray", wraplength=500, justify="left",
                  text="Note: XCOM 3.1 dates from 1999 and is not necessarily the most up-to-date "
                       "version. For specific elements, XCOMDB/Z.csv can be replaced by a table from the "
                       "on-line NIST XCOM (same 8 columns, energy in keV)."
                  ).grid(row=11, column=0, columnspan=3, sticky="w", pady=(15, 0))

    def browse(self):
        folder = filedialog.askdirectory(title="Folder created by unzipping the NIST XCOM package")
        if folder:
            self.ent_folder.delete(0, tk.END)
            self.ent_folder.insert(0, folder)

    def set_status(self, text, color="gray"):
        self.lbl_status.config(text=text, foreground=color)
        self.root.update()

    def generate(self):
        try:
            emin = float(self.ent_emin.get())
            emax = float(self.ent_emax.get())
            step = float(self.ent_step.get())
            zmin = int(self.ent_zmin.get())
            zmax = int(self.ent_zmax.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numerical values.")
            return
        if zmin < 1 or zmax > 100 or zmin > zmax:
            messagebox.showerror("Z Range Error", "The Z range must be between 1 and 100, with Minimum Z <= Maximum Z.")
            return
        if step <= 0 or emax <= emin:
            messagebox.showerror("Energy Error", "Emax must be larger than Emin and Step must be positive.")
            return
        if emin < XCOM_MIN_KEV:
            messagebox.showerror("Energy Error", "XCOM is valid from 1 keV upwards.")
            return

        try:
            result = build_xcomdb(self.ent_folder.get().strip(), emin, emax, step, zmin, zmax,
                                  self.var_density.get(), self.var_force.get(),
                                  progress=self.set_status)
        except Exception as e:
            self.set_status("Error.", "red")
            messagebox.showerror("Error", str(e))
            return

        msg = f"{len(result['written'])} tables written to {result['output_dir']}"
        if result["missing"]:
            msg += "\nNo MDATX3 data file for: " + ", ".join(result["missing"])
        self.set_status(f"Success! {len(result['written'])} tables in XCOMDB", "green")
        messagebox.showinfo("Success", msg)


if __name__ == "__main__":
    root = tk.Tk()
    app = MakeXcomDbApp(root)
    root.mainloop()
