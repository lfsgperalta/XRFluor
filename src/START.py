import tkinter as tk
from tkinter import messagebox
import subprocess
import os
import sys

def executar_script(nome_script):
    """Start a secondary Python script"""
    diretorio_atual = os.path.dirname(os.path.abspath(__file__))
    caminho_script = os.path.join(diretorio_atual, nome_script)
    
    if not os.path.exists(caminho_script):
        messagebox.showerror("Error", f"File {nome_script} not found")
        return

    try:
        subprocess.Popen([sys.executable, caminho_script])
        print(f"Start: {nome_script}")
    except Exception as e:
        messagebox.showerror("Execution Error:", f"Error running {nome_script}:\n{str(e)}")

# --- Configuração da Janela Principal ---
janela = tk.Tk()
janela.title("XRFluor control Panel")
janela.geometry("450x650")  # Aumentada a altura para acomodar os textos

# Rótulo de instrução
label_titulo = tk.Label(janela, text="Select a program:", font=("Arial", 11, "bold"))
label_titulo.pack(pady=4)

# --- CONFIGURAÇÃO DOS BOTÕES E DESCRIÇÕES ---

# --- Button 1a.1 ---
frame1 = tk.Frame(janela)
frame1.pack(pady=4) # Espaçamento entre blocos

btn1 = tk.Button(frame1, text="XRAYDB mu/rho database", width=20, bg="#4CAF50", fg="white",
                 command=lambda: executar_script("MakeXRAYDB.py"))
btn1.pack()

desc1 = tk.Label(frame1, text="Build mass attenuation database from xraydb", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc1.pack(pady=(2, 0)) # Pequeno ajuste de espaço apenas no topo do texto

# --- Button 1a.2 ---
frame1 = tk.Frame(janela)
frame1.pack(pady=4) # Espaçamento entre blocos

btn1 = tk.Button(frame1, text="XCOMDB mu/rho database", width=20, bg="darkgreen", fg="white",
                 command=lambda: executar_script("MakeXCOMDB.py"))
btn1.pack()

desc1 = tk.Label(frame1, text="Build mass attenuation database from XCOM/NIST", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc1.pack(pady=(2, 0)) # Pequeno ajuste de espaço apenas no topo do texto



# --- Button 1b ---
frame1 = tk.Frame(janela)
frame1.pack(pady=4) # Espaçamento entre blocos

btn1 = tk.Button(frame1, text="Fluorescence and binding", width=20, bg="#4CAF50", fg="white",
                 command=lambda: executar_script("Generate_EnergyKL.py"))
btn1.pack()

desc1 = tk.Label(frame1, text="Compute binding and Ka, La energies", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc1.pack(pady=(2, 0)) # Pequeno ajuste de espaço apenas no topo do texto

# --- Button 1c ---
frame1 = tk.Frame(janela)
frame1.pack(pady=16) # Espaçamento entre blocos

btn1 = tk.Button(frame1, text="Ka/La propability", width=20, bg="#4CAF50", fg="white",
                 command=lambda: executar_script("Generate_KaLa.py"))
btn1.pack()

desc1 = tk.Label(frame1, text="Compute probability for Ka and La per photoelectric interaction", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc1.pack(pady=(2, 0)) # Pequeno ajuste de espaço apenas no topo do texto


# --- Button 2a ---
frame2 = tk.Frame(janela)
frame2.pack(pady=4)

btn2 = tk.Button(frame2, text="Detector efficiency", width=20, bg="#008CBA", fg="white",
                 command=lambda: executar_script("Eff_Compute.py"))
btn2.pack()

desc2 = tk.Label(frame2, text="Analytical computation of detector's efficiency'", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc2.pack(pady=(2, 0))


# --- Button 2b ---
frame3 = tk.Frame(janela)
frame3.pack(pady=4)

btn3 = tk.Button(frame3, text="Simulate X-ray spectrum", width=20, bg="#008CBA", fg="white",
                 command=lambda: executar_script("Spectrum_Generator.py"))
btn3.pack()

desc3 = tk.Label(frame3, text="Tool to generate an X-ray tube spectrum", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc3.pack(pady=(2, 0))

# --- Button 3a ---
frame3 = tk.Frame(janela)
frame3.pack(pady=4)

btn3 = tk.Button(frame3, text="FIT spectrum", width=20, bg="orange", fg="white",
                 command=lambda: executar_script("Spectrum_Fitter.py"))
btn3.pack()

desc3 = tk.Label(frame3, text="Tool to analyse and fit experimental x-ray spectrum", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc3.pack(pady=(2, 0))


# --- Button 3b ---
frame3 = tk.Frame(janela)
frame3.pack(pady=4)

btn3 = tk.Button(frame3, text="Periodic Table", width=20, bg="orange", fg="white",
                 command=lambda: executar_script("Energy_PeriodicTable.py"))
btn3.pack()

desc3 = tk.Label(frame3, text="XRF Emission Line Reference Tool with Periodic Table", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc3.pack(pady=(2, 0))

# --- Button 3c ---
frame3 = tk.Frame(janela)
frame3.pack(pady=4)

btn3 = tk.Button(frame3, text="Element finder", width=20, bg="orange", fg="white",
                 command=lambda: executar_script("Element_Finder.py"))
btn3.pack()

desc3 = tk.Label(frame3, text="XRF Element Identifier & Line Matcher", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc3.pack(pady=(2, 0))



# --- Button 4 ---
frame3 = tk.Frame(janela)
frame3.pack(pady=4)

btn3 = tk.Button(frame3, text="Quantitative Analysis", width=20, bg="#f44336", fg="white",
                 command=lambda: executar_script("XRFluor_GUI.py"))
btn3.pack()

desc3 = tk.Label(frame3, text="Tool to compute elemental concentrations ", 
                 font=("Arial", 9, "italic"), fg="#555555")
desc3.pack(pady=(2, 0))

# Iniciar o loop da interface gráfica
janela.mainloop()
