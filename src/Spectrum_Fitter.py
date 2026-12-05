"""
Author: Gemini (AI), Claude (AI), L. Peralta
Date: October 2026
"""
import sys
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy.special import erfc
from scipy.special import erfcx

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QComboBox,
    QLabel, QHBoxLayout, QVBoxLayout, QTableWidget, QTableWidgetItem,
    QFileDialog, QLineEdit, QSplitter, QGroupBox, QGridLayout,
    QHeaderView, QScrollArea, QAbstractItemView
)
from PyQt5.QtCore import Qt, QEvent
from matplotlib.backends.backend_qt5agg import (
    FigureCanvasQTAgg as FigureCanvas,
    NavigationToolbar2QT as NavigationToolbar
)
from matplotlib.figure import Figure

# --- Funções Matemáticas Genéricas para Ajuste ---
def gauss(x, A, mu, sigma):
    return A * np.exp(-(x - mu)**2 / (2 * sigma**2))

def emg_left(x, A, mu, sigma, tau):
    """Versão Estável da EMG com cauda à esquerda (Low Energy Tail)."""
    tau = max(tau, 1e-6)
    v = (sigma / (np.sqrt(2) * tau)) + ((x - mu) / (np.sqrt(2) * sigma))
    arg_exp = 0.5 * (sigma / tau)**2 + (x - mu) / tau
    res = (A * sigma / (tau * np.sqrt(2))) * np.sqrt(np.pi) * np.exp(arg_exp - v**2) * erfcx(v)
    return res

class SpectrumCanvas(FigureCanvas):
    def __init__(self, main_window=None):
        fig = Figure(figsize=(8, 5))
        self.ax = fig.add_subplot(111)
        super().__init__(fig)
        self.main_window = main_window
        self.raw_counts = None
        self.channels = None
        self.roi_start = None
        self.roi_end = None
        self.view_map = None  # (use_energy, a, b) com que a vista atual foi desenhada
        self.mpl_connect("button_press_event", self.onclick)

    # --- Conversões canal <-> eixo x (canal ou energia) ---
    @staticmethod
    def _ch_to_x(ch, use_energy, a, b):
        return a * ch + b if use_energy else ch

    @staticmethod
    def _x_to_ch(x, use_energy, a, b):
        if not use_energy:
            return x
        return (x - b) / (a if a != 0 else 1.0)

    def clear_fit_lines(self):
        """Remove do gráfico todas as linhas de ajuste anteriores."""
        for ln in list(self.ax.lines):
            if ln.get_label() == "Fit":
                ln.remove()

    def plot_spectrum(self, counts):
        self.raw_counts = np.maximum(np.array(counts), 0)
        self.channels = np.arange(1, len(self.raw_counts) + 1)
        self.update_plot(full_redraw=True)

    def onclick(self, event):
        if event.xdata is None or self.channels is None: return
        # Ignorar cliques enquanto a lupa (zoom) ou o pan estão ativos
        if self.main_window and str(self.main_window.toolbar.mode): return

        use_energy = bool(self.main_window and self.main_window.is_energy_scale())
        a = self.main_window.get_calib_a() if self.main_window else 1.0
        b = self.main_window.get_calib_b() if self.main_window else 0.0
        ch = int(round(self._x_to_ch(event.xdata, use_energy, a, b)))
        ch = max(1, min(ch, len(self.channels)))  # manter dentro do espectro

        # Botão esquerdo -> caixa de ROI selecionada em último lugar (Start/End)
        # Botão direito  -> sempre ROI End
        if event.button == 3:
            target = "end"
        elif event.button == 1:
            target = self.main_window.active_roi if self.main_window else "start"
        else:
            return

        if target == "end":
            self.roi_end = ch
            if self.main_window:
                self.main_window.roi_end_edit.setText(str(ch))
        else:
            self.roi_start = ch
            if self.main_window:
                self.main_window.roi_start_edit.setText(str(ch))
        self.update_plot()

    def update_plot(self, full_redraw=False, keep_view=False):
        if self.raw_counts is None: return

        use_energy = self.main_window.is_energy_scale() if self.main_window else False
        a = self.main_window.get_calib_a() if self.main_window else 1.0
        b = self.main_window.get_calib_b() if self.main_window else 0.0
        if use_energy:
            x_axis = a * self.channels + b
            xlabel = "Energia (keV)"
        else:
            x_axis = self.channels
            xlabel = "Canal"

        restored_view = False
        if full_redraw or not hasattr(self, 'current_xlabel') or self.current_xlabel != xlabel:
            # Guardar a vista atual (em canais) para a repor depois da mudança de escala
            saved = None
            if keep_view and self.view_map is not None:
                old_e, old_a, old_b = self.view_map
                x0, x1 = self.ax.get_xlim()
                saved = (self._x_to_ch(x0, old_e, old_a, old_b),
                         self._x_to_ch(x1, old_e, old_a, old_b),
                         self.ax.get_ylim())

            self.ax.clear()
            self.ax.plot(x_axis, self.raw_counts, color="blue", label="Espectro")
            self.ax.set_xlabel(xlabel)
            self.ax.set_ylabel("Contagens")
            self.current_xlabel = xlabel
            if self.main_window:
                self.ax.set_yscale(self.main_window.scale_box.currentText())

            if saved is not None:
                # Repor a região que estava a ser vista, na nova unidade
                self.ax.set_xlim(self._ch_to_x(saved[0], use_energy, a, b),
                                 self._ch_to_x(saved[1], use_energy, a, b))
                self.ax.set_ylim(saved[2])
                restored_view = True
            else:
                # Vista completa: do canal 0 ao último canal, sem margens
                xl = sorted([self._ch_to_x(0, use_energy, a, b),
                             self._ch_to_x(len(self.raw_counts), use_energy, a, b)])
                self.ax.set_xlim(xl[0], xl[1])
            self.view_map = (use_energy, a, b)
        else:
            while len(self.ax.lines) > 1:
                self.ax.lines[-1].remove()
            for patch in list(self.ax.patches):
                patch.remove()

        if self.roi_start is not None:
            r_start_x = a * self.roi_start + b if use_energy else self.roi_start
            self.ax.axvline(r_start_x, color="green", linestyle="--", alpha=0.7)
        if self.roi_end is not None:
            r_end_x = a * self.roi_end + b if use_energy else self.roi_end
            self.ax.axvline(r_end_x, color="red", linestyle="--", alpha=0.7)
            
        if self.roi_start is not None and self.roi_end is not None:
            r1 = a * self.roi_start + b if use_energy else self.roi_start
            r2 = a * self.roi_end + b if use_energy else self.roi_end
            self.ax.axvspan(min(r1, r2), max(r1, r2), color="yellow", alpha=0.2)
            
        if not restored_view:
            if self.main_window and self.main_window.scale_box.currentText() == "log":
                self.ax.set_ylim(bottom=max(0.1, np.min(self.raw_counts[self.raw_counts > 0]) if np.any(self.raw_counts > 0) else 0.1))
            else:
                self.ax.set_ylim(bottom=0)

        self.draw()

class ResultsTable(QTableWidget):
    """Tabela de resultados: DEL apaga e CTRL+X corta os ajustes selecionados."""
    def __init__(self, rows, cols, main_window):
        super().__init__(rows, cols)
        self.main_window = main_window

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete:
            self.main_window.delete_row()
        elif event.key() == Qt.Key_X and event.modifiers() & Qt.ControlModifier:
            self.main_window.cut_rows()
        else:
            super().keyPressEvent(event)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Spectrum Fitter (6 peaks)")
        self.resize(1300, 850)
        
        self.canvas = SpectrumCanvas(main_window=self)
        self.toolbar = NavigationToolbar(self.canvas, self)

        # Cache na memória para não perder os parâmetros ao mudar opções
        self.params_cache = {}

        main_widget = QWidget()
        layout_final = QVBoxLayout(main_widget)
        
        # --- BLOCO SUPERIOR ---
        controls_group = QGroupBox("General Controls, Calibration & Fitting")

        # Aplica o estilo a todos os QPushButtons que estão dentro do grupo de controlos
        controls_group.setStyleSheet("""
            QPushButton {
                background-color: #0288D1;  /* Azul Indigo (substitua pelo seu código hexadecimal) */
                color: white;               /* Cor do texto */
                font-weight: bold;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QPushButton:hover {
                background-color: #039BE5;  /* Cor ligeiramente mais clara quando o rato passa por cima */
            }
            QPushButton:pressed {
                background-color: #01579B;  /* Cor mais escura ao clicar */
            }
        """)

        controls_layout = QGridLayout()

        self.btn_open = QPushButton("Open Spectrum")
        self.btn_open.clicked.connect(self.open_spectrum)
        self.btn_reset = QPushButton("Reset View")
        self.btn_reset.clicked.connect(self.reset_spectrum)
        self.btn_del = QPushButton("Delete Row")
        self.btn_del.setStyleSheet("background-color: #D32F2F; color: white; font-weight: bold;")
        self.btn_del.clicked.connect(self.delete_row)
        self.btn_exp_res = QPushButton("Export Results")
        self.btn_exp_res.clicked.connect(self.export_results)
        
        self.scale_box = QComboBox()
        self.scale_box.addItems(["linear", "log"])
        self.scale_box.currentTextChanged.connect(self.change_scale)

        self.peak_box = QComboBox()
        self.peak_box.addItems([f"{i} peaks" for i in range(1, 7)])
        self.peak_box.currentTextChanged.connect(self.update_params_ui_grid)
        
        self.shape_box = QComboBox()
        self.shape_box.addItems(["Pure Gaussian", "Exp_Gauss"])
        self.shape_box.currentTextChanged.connect(self.update_params_ui_grid)
        
        self.bg_box = QComboBox()
        self.bg_box.addItems(["Linear", "Quadratic"])
        self.bg_box.currentTextChanged.connect(self.update_params_ui_grid)

        self.calib_a_edit = QLineEdit()
        self.calib_a_edit.setPlaceholderText("a (Slope)")
        self.calib_a_edit.setFixedWidth(70)
        self.calib_a_edit.textChanged.connect(self.update_scale_axis)
        
        self.calib_b_edit = QLineEdit()
        self.calib_b_edit.setPlaceholderText("b (Intercept)")
        self.calib_b_edit.setFixedWidth(70)
        self.calib_b_edit.textChanged.connect(self.update_scale_axis)

        self.unit_box = QComboBox()
        self.unit_box.addItems(["Channel", "Energy"])
        self.unit_box.currentTextChanged.connect(self.update_scale_axis)

        self.btn_fit = QPushButton("FIT SPECTRUM")
        self.btn_fit.setMinimumHeight(30)
        self.btn_fit.setStyleSheet("background-color: #1B5E20; color: white; font-weight: bold; font-size: 15px; border-radius: 5px;")
        self.btn_fit.clicked.connect(self.gaussian_fit)

        roi_label = QLabel("ROI:")
        roi_label.setStyleSheet("font-weight: bold;")
        self.roi_start_edit = QLineEdit()
        self.roi_start_edit.setPlaceholderText("Start")
        self.roi_start_edit.setFixedWidth(60)
        self.roi_start_edit.textChanged.connect(self.roi_text_changed)
        
        roi_sep_label = QLabel("-")
        self.roi_end_edit = QLineEdit()
        self.roi_end_edit.setPlaceholderText("End")
        self.roi_end_edit.setFixedWidth(60)
        self.roi_end_edit.textChanged.connect(self.roi_text_changed)

        # Caixa de ROI que recebe o valor do clique no gráfico (a última com foco)
        self.active_roi = "start"
        self.roi_start_edit.installEventFilter(self)
        self.roi_end_edit.installEventFilter(self)
        
        controls_layout.addWidget(self.btn_open, 0, 0)
        controls_layout.addWidget(self.btn_reset, 0, 1)
        controls_layout.addWidget(self.btn_del, 0, 2)
        controls_layout.addWidget(self.btn_exp_res, 0, 3)
        controls_layout.addWidget(QLabel("Y Scale:"), 0, 4)
        controls_layout.addWidget(self.scale_box, 0, 5)
        
        controls_layout.addWidget(roi_label, 1, 0)
        controls_layout.addWidget(self.roi_start_edit, 1, 1)
        controls_layout.addWidget(roi_sep_label, 1, 2)
        controls_layout.addWidget(self.roi_end_edit, 1, 3)
        controls_layout.addWidget(QLabel("X Scale:"), 1, 5)
        controls_layout.addWidget(self.unit_box, 1, 6)
        
        roi_hint = QLabel("To set ROI disable Zoom")
        roi_hint.setStyleSheet("color: #B71C1C; font-style: italic;")
        controls_layout.addWidget(roi_hint, 2, 0, 1, 5)

        controls_layout.addWidget(QLabel("Peaks:"), 3, 0)
        controls_layout.addWidget(self.peak_box, 3, 1)
        controls_layout.addWidget(QLabel("Shape:"), 3, 2)
        controls_layout.addWidget(self.shape_box, 3, 3)
        controls_layout.addWidget(QLabel("Bg:"), 3, 4)
        controls_layout.addWidget(self.bg_box, 3, 5)
        
        controls_layout.addWidget(QLabel("Calib (E=a*ch+b):"), 0, 6)
        controls_layout.addWidget(self.calib_a_edit, 0, 7)
        controls_layout.addWidget(self.calib_b_edit, 1, 7)
        controls_layout.addWidget(self.btn_fit, 2, 6, 2, 2)

        controls_group.setLayout(controls_layout)

        # --- BLOCO DE PARÂMETROS COM REGULADOR DE ROLAGEM (SCROLL AREA) ---
        self.params_group = QGroupBox("Fit Parameters (Start/Min/Max)")
        self.params_vbox = QVBoxLayout()
        
        p_io_layout = QHBoxLayout()
        btn_imp = QPushButton("Import")
        btn_imp.clicked.connect(self.import_params)
        btn_exp = QPushButton("Export")
        btn_exp.clicked.connect(self.export_params)
        btn_reset_params = QPushButton("Reset Params")
        btn_reset_params.clicked.connect(self.reset_params)
        
        p_io_layout.addWidget(btn_imp)
        p_io_layout.addWidget(btn_exp)
        p_io_layout.addWidget(btn_reset_params)
        self.params_vbox.addLayout(p_io_layout)

        # RESOLUÇÃO PROBLEMA 1: Adição da Scroll Area para conter o Grid de parâmetros
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.grid_container = QWidget()
        self.grid_p = QGridLayout(self.grid_container)
        self.scroll_area.setWidget(self.grid_container)
        
        self.params_vbox.addWidget(self.scroll_area)
        self.params_group.setLayout(self.params_vbox)
        
        self.params_ui = {}
        self.param_list = []
        self.update_params_ui_grid()

        # --- TABELA DE RESULTADOS ---
        self.table = ResultsTable(0, 30, self)
        # ALTERAÇÃO: Chi2/dof definido na primeira posição dos cabeçalhos
        headers = ["Chi2/dof", "ROI_S", "ROI_E"]
        for i in range(1, 7):
            headers += [f"Area{i}", f"Mu{i}", f"S{i}", f"Tau{i}"]
        headers += ["b0 (c)", "b1 (m)", "b2 (q)"]
        self.table.setHorizontalHeaderLabels(headers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setDefaultSectionSize(75)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)

        # --- MONTAGEM FINAL DO LAYOUT ---
        top_container = QWidget()
        top_v = QVBoxLayout(top_container)
        top_v.addWidget(controls_group)

        middle_splitter = QSplitter(Qt.Horizontal)
        middle_splitter.addWidget(self.params_group)
        middle_splitter.addWidget(self.canvas)
        middle_splitter.setSizes([340, 860])

        main_splitter = QSplitter(Qt.Vertical)
        main_splitter.addWidget(top_container)
        main_splitter.addWidget(middle_splitter)
        main_splitter.addWidget(self.table)
        main_splitter.setSizes([220, 450, 180])

        layout_final.addWidget(self.toolbar)
        layout_final.addWidget(main_splitter)
        self.setCentralWidget(main_widget)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.FocusIn:
            if obj is self.roi_start_edit:
                self.active_roi = "start"
            elif obj is self.roi_end_edit:
                self.active_roi = "end"
        return super().eventFilter(obj, event)

    def get_calib_a(self):
        try: return float(self.calib_a_edit.text().strip())
        except: return 1.0

    def get_calib_b(self):
        try: return float(self.calib_b_edit.text().strip())
        except: return 0.0

    def is_energy_scale(self):
        has_calib = bool(self.calib_a_edit.text().strip())
        return has_calib and self.unit_box.currentText() == "Energy"

    def update_scale_axis(self):
        if self.canvas.raw_counts is not None:
            self.canvas.update_plot(full_redraw=True, keep_view=True)

    # --- RESOLUÇÃO PROBLEMA 2: GESTÃO INTELIGENTE DE CACHE DOS INPUTS ---
    def save_current_params_to_cache(self):
        """Varre a interface atual e guarda todos os textos em memória antes de apagar os widgets."""
        for key, line_edit in self.params_ui.items():
            self.params_cache[key] = line_edit.text()

    def update_params_ui_grid(self):
        # 1. Guardar o estado antes de redesenhar o painel
        self.save_current_params_to_cache()

        # 2. Limpar o layout antigo
        for i in reversed(range(self.grid_p.count())): 
            widget = self.grid_p.itemAt(i).widget()
            if widget is not None:
                widget.setParent(None)
                
        self.params_ui.clear()
        num_peaks = int(self.peak_box.currentText().split()[0])
        use_emg = self.shape_box.currentText() == "Exp_Gauss"
        bg_type = self.bg_box.currentText()

        self.param_list = []
        for i in range(1, num_peaks + 1):
            self.param_list += [f"A{i}", f"mu{i}", f"sigma{i}"]
            if use_emg: self.param_list.append(f"tau{i}")
            
        if bg_type == "Linear":
            self.param_list += ["b0", "b1"]
        else:
            self.param_list += ["b0", "b1", "b2"]

        # 3. Gerar os novos inputs e restaurar os dados do cache (caso existam)
        for i, p in enumerate(self.param_list):
            lbl = QLabel(p)
            lbl.setStyleSheet("font-weight: bold;" if "b" in p else "")
            self.grid_p.addWidget(lbl, i, 0)
            
            for j, sfx in enumerate(["_p0", "_min", "_max"]):
                key = p + sfx
                self.params_ui[key] = QLineEdit()
                self.params_ui[key].setFixedWidth(60)
                
                # Restaurar valor se ele existia na sessão de trabalho atual
                if key in self.params_cache:
                    self.params_ui[key].setText(self.params_cache[key])
                    
                self.grid_p.addWidget(self.params_ui[key], i, j+1)

    def roi_text_changed(self):
        try:
            if self.roi_start_edit.text(): self.canvas.roi_start = int(self.roi_start_edit.text())
            if self.roi_end_edit.text(): self.canvas.roi_end = int(self.roi_end_edit.text())
            self.canvas.update_plot()
        except ValueError: pass 

    def get_v(self, key, default):
        val = self.params_ui[key].text().strip() if key in self.params_ui else ""
        try: return float(val) if val else default
        except: return default

    def reset_params(self):
        self.params_cache.clear() # Limpa a memória volátil também
        for p in self.param_list:
            for sfx in ["_p0", "_min", "_max"]:
                if p+sfx in self.params_ui: self.params_ui[p+sfx].clear()
        self.statusBar().showMessage("Tabela e memória de parâmetros limpas.")

    def gaussian_fit(self):
        c = self.canvas
        if c.roi_start is None or c.roi_end is None: 
            self.statusBar().showMessage("Selecione uma região de interesse (ROI).")
            return
            
        x1, x2 = sorted([c.roi_start, c.roi_end])
        x = c.channels[x1-1:x2]
        y = c.raw_counts[x1-1:x2]
        
        num_peaks = int(self.peak_box.currentText().split()[0])
        use_emg = self.shape_box.currentText() == "Exp_Gauss"
        bg_quadratic = self.bg_box.currentText() == "Quadratic"
        params_per_peak = 4 if use_emg else 3

        try:
            p0, low, high = [], [], []

            for i in range(1, num_peaks + 1):
                current_mu = x[np.argmax(y)] if len(y) > 0 else np.mean(x)
                p0 += [self.get_v(f"A{i}_p0", max(y) if len(y)>0 else 100), 
                       self.get_v(f"mu{i}_p0", current_mu), 
                       self.get_v(f"sigma{i}_p0", 5.0)]
                low += [self.get_v(f"A{i}_min", 0), 
                        self.get_v(f"mu{i}_min", min(x)), 
                        self.get_v(f"sigma{i}_min", 0.1)]
                high += [self.get_v(f"A{i}_max", np.inf), 
                         self.get_v(f"mu{i}_max", max(x)), 
                         self.get_v(f"sigma{i}_max", 100.0)]
                if use_emg:
                    p0.append(self.get_v(f"tau{i}_p0", 3.0))
                    low.append(self.get_v(f"tau{i}_min", 0.1))
                    high.append(self.get_v(f"tau{i}_max", 100.0))

            p0 += [self.get_v("b0_p0", min(y) if len(y)>0 else 0.0), self.get_v("b1_p0", 0.0)]
            low += [self.get_v("b0_min", -np.inf), self.get_v("b1_min", -np.inf)]
            high += [self.get_v("b0_max", np.inf), self.get_v("b1_max", np.inf)]
            
            if bg_quadratic:
                p0.append(self.get_v("b2_p0", 0.0))
                low.append(self.get_v("b2_min", -np.inf))
                high.append(self.get_v("b2_max", np.inf))

            p0, low, high = np.array(p0, dtype=float), np.array(low, dtype=float), np.array(high, dtype=float)
            for k in range(len(low)):
                if low[k] >= high[k]: high[k] = low[k] + 1e-5
            p0 = np.clip(p0, low + 1e-8, high - 1e-8)

            def multi_fit(x_data, *params):
                total = np.zeros_like(x_data, dtype=float)
                bg_params = params[-(3 if bg_quadratic else 2):]
                
                for i in range(num_peaks):
                    p = params[i*params_per_peak : (i+1)*params_per_peak]
                    total += emg_left(x_data, *p) if use_emg else gauss(x_data, *p)
                
                if bg_quadratic:
                    return total + (bg_params[0] + bg_params[1]*x_data + bg_params[2]*(x_data**2))
                else:
                    return total + (bg_params[0] + bg_params[1]*x_data)

            popt, pcov = curve_fit(multi_fit, x, y, p0=p0, bounds=(low, high))
            perr = np.sqrt(np.diag(pcov))
            fit_y = multi_fit(x, *popt)
            fit_y = np.maximum(fit_y, 0)

            errors = np.sqrt(y)
            errors[errors == 0] = 1.0
            chi2_red = np.sum(((y - fit_y) / errors)**2) / (len(x) - len(popt)) if len(x) > len(popt) else 0

            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.insertRow(row + 1)
            
            # ALTERAÇÃO: Inicialização de res_params e res_uncert contendo chi2_red na primeira posição
            res_params = [f"{chi2_red:.3f}", str(x1), str(x2)]
            res_uncert = ["", "", ""]
            
            for i in range(6):
                if i < num_peaks:
                    p_idx = i * params_per_peak
                    A, mu, s = popt[p_idx:p_idx+3]
                    A_err, mu_err, s_err = perr[p_idx:p_idx+3]
                    tau_str, tau_err_str = "-", ""
                    
                    if use_emg:
                        tau = popt[p_idx+3]
                        tau_err_str = f"±{perr[p_idx+3]:.2f}"
                        tau_str = f"{tau:.2f}"
                        
                    area = int(round(A * s * np.sqrt(2 * np.pi)))
                    area_err = int(round(np.sqrt((s * np.sqrt(2*np.pi) * A_err)**2 + (A * np.sqrt(2*np.pi) * s_err)**2)))
                    
                    if self.is_energy_scale():
                        a, b = self.get_calib_a(), self.get_calib_b()
                        mu_disp = mu * a + b
                        mu_err_disp = mu_err * a
                        s_disp = s * a
                        s_err_disp = s_err * a
                    else:
                        mu_disp, mu_err_disp, s_disp, s_err_disp = mu, mu_err, s, s_err

                    res_params += [str(area), f"{mu_disp:.2f}", f"{s_disp:.2f}", tau_str]
                    res_uncert += [f"±{area_err}", f"±{mu_err_disp:.2f}", f"±{s_err_disp:.2f}", tau_err_str]
                else:
                    res_params += ["-", "-", "-", "-"]
                    res_uncert += ["", "", "", ""]

            b0_v, b1_v = popt[-(3 if bg_quadratic else 2)], popt[-(2 if bg_quadratic else 1)]
            b0_e, b1_e = perr[-(3 if bg_quadratic else 2)], perr[-(2 if bg_quadratic else 1)]
            b2_str, b2_err_str = ("-", "") if not bg_quadratic else (f"{popt[-1]:.6f}", f"±{perr[-1]:.6f}")

            # ALTERAÇÃO: chi2_red removido do final das listas
            res_params += [f"{b0_v:.2f}", f"{b1_v:.4f}", b2_str]
            res_uncert += [f"±{b0_e:.2f}", f"±{b1_e:.4f}", b2_err_str]

            for col, (val, unc) in enumerate(zip(res_params, res_uncert)):
                it1, it2 = QTableWidgetItem(val), QTableWidgetItem(unc)
                # ALTERAÇÃO: Ajuste de alinhamento numérico (coluna 0 e colunas >= 3)
                if col == 0 or col >= 3:
                    it1.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    it2.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                it2.setForeground(Qt.gray)
                self.table.setItem(row, col, it1)
                self.table.setItem(row + 1, col, it2)

            use_energy = self.is_energy_scale()
            a_c, b_c = self.get_calib_a(), self.get_calib_b()
            x_plot = a_c * x + b_c if use_energy else x
            
            c.clear_fit_lines()  # apagar o ajuste anterior
            c.ax.plot(x_plot, fit_y, color="black", linewidth=2, label="Fit")
            c.draw()
            self.statusBar().showMessage(f"Fit concluído. Chi²/DOF = {chi2_red:.3f}")

        except Exception as e:
            self.statusBar().showMessage(f"Erro no Fit: {e}")
            print(f"Erro detalhado: {e}")

    def open_spectrum(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Open Spectrum", "", "Data (*.txt *.dat *.csv);;All files (*)")
        if fn: 
            try:
                self.canvas.plot_spectrum(np.loadtxt(fn, dtype=float))
                self.statusBar().showMessage(f"Espectro carregado: {fn}")
            except Exception as e:
                self.statusBar().showMessage(f"Erro ao carregar: {e}")

    def export_results(self):
        fn, _ = QFileDialog.getSaveFileName(self, "Save Results", "", "CSV (*.csv)")
        if fn:
            data = []
            for r in range(0, self.table.rowCount(), 2):
                row_data = []
                for c in range(self.table.columnCount()):
                    p_item = self.table.item(r, c)
                    u_item = self.table.item(r + 1, c)
                    val = p_item.text() if p_item else ""
                    if u_item and u_item.text(): val += " " + u_item.text()
                    row_data.append(val)
                data.append(row_data)
            cols = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
            pd.DataFrame(data, columns=cols).to_csv(fn, index=False)
            self.statusBar().showMessage(f"Resultados exportados: {fn}")

    def import_params(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Import Params", "", "CSV (*.csv);;Text (*.txt)")
        if fn:
            try:
                with open(fn, 'r', encoding='utf-8') as f:
                    for line in f:
                        if not line.strip(): continue
                        parts = [x.strip() for x in line.split(",")]
                        if len(parts) >= 4:
                            key_base = parts[0]
                            self.params_cache[key_base + "_p0"] = parts[1]
                            self.params_cache[key_base + "_min"] = parts[2]
                            self.params_cache[key_base + "_max"] = parts[3]
                self.update_params_ui_grid()
                self.statusBar().showMessage(f"Parâmetros importados de {fn}")
            except Exception as e:
                self.statusBar().showMessage(f"Erro ao importar: {e}")

    def export_params(self):
        self.save_current_params_to_cache()
        fn, _ = QFileDialog.getSaveFileName(self, "Export Params", "", "CSV (*.csv);;Text (*.txt)")
        if fn:
            try:
                lines = []
                for p in self.param_list:
                    p0 = self.params_cache.get(p + "_p0", "")
                    pmin = self.params_cache.get(p + "_min", "")
                    pmax = self.params_cache.get(p + "_max", "")
                    lines.append(f"{p}, {p0}, {pmin}, {pmax}")
                with open(fn, 'w', encoding='utf-8') as f:
                    f.write("\n".join(lines))
                self.statusBar().showMessage(f"Parâmetros exportados para {fn}")
            except Exception as e:
                self.statusBar().showMessage(f"Erro ao exportar: {e}")

    def change_scale(self, sc):
        self.canvas.ax.set_yscale(sc)
        self.canvas.update_plot()

    def reset_spectrum(self):
        self.canvas.roi_start = self.canvas.roi_end = None
        self.roi_start_edit.clear()
        self.roi_end_edit.clear()
        self.canvas.update_plot(full_redraw=True)
        self.statusBar().showMessage("Vista restaurada.")

    def _selected_fit_blocks(self):
        """Índices (pares) de início de cada ajuste selecionado; cada ajuste ocupa 2 linhas."""
        rows = {i.row() for i in self.table.selectedIndexes()}
        if not rows and self.table.currentRow() >= 0:
            rows = {self.table.currentRow()}
        return sorted({r - (r % 2) for r in rows})

    def delete_row(self):
        blocks = self._selected_fit_blocks()
        for target in reversed(blocks):
            self.table.removeRow(target + 1)
            self.table.removeRow(target)
        if blocks:
            self.statusBar().showMessage(f"{len(blocks)} ajuste(s) removido(s).")

    def cut_rows(self):
        blocks = self._selected_fit_blocks()
        lines = []
        for t in blocks:
            for r in (t, t + 1):
                cells = [self.table.item(r, c).text() if self.table.item(r, c) else ""
                         for c in range(self.table.columnCount())]
                lines.append("\t".join(cells))
        if lines:
            QApplication.clipboard().setText("\n".join(lines))
        self.delete_row()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())
