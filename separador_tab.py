"""
Aba do Separador Inteligente de Documentos
"""

import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import os
import time
import shutil
from datetime import datetime
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import gc
import uuid
import stat

# Importar configurações
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sistema_documentos_unificado import (
    TIPOS_DOCUMENTOS, PASTA_NAO_CLASSIFICADOS, PASTAS_DESTINO_CLEANUP,
    PROMPT_CLASSIFICACAO, GeminiAPIClient, RenomeadorUUID,
    GEMINI_API_KEY, MODELO_GEMINI, MAX_WORKERS
)


class SeparadorTab:
    def __init__(self, parent, cores):
        self.parent = parent
        self.cores = cores
        
        # Variáveis
        self.pasta_origem = tk.StringVar()
        self.tipo_destino_manual = tk.StringVar(value=list(TIPOS_DOCUMENTOS.keys())[0])
        self.pasta_extraida = None
        self.processando = False
        self.interromper = False
        self.api_client = None
        self.modo_automatica = tk.BooleanVar(value=True)
        
        # Mapeamento para cards
        self.PASTAS_DISPLAY_MAP = {
            'Devolução': 'Nota de Devolução',
            'Pedido Certidão': 'Pedido de Certidão',
            'Recibo Certidão': 'Recibo definitivo de certidão',
            'Recibo Registro': 'Recibo Definitivo De Registro',
            'Cancelamento': 'Recibo de cancelamento de prenotação',
            'Registro Título': 'Recibo De Registro De Título'
        }
        
        self.criar_interface()
        self.definir_pasta_origem_inicial()
        self.atualizar_modo()
        
    def criar_interface(self):
        # Canvas com scroll
        self.canvas = tk.Canvas(self.parent, bg=self.cores['fundo'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.parent, orient="vertical", command=self.canvas.yview)
        
        content = tk.Frame(self.canvas, bg=self.cores['fundo'])
        canvas_window = self.canvas.create_window((0, 0), window=content, anchor="nw")
        
        def on_configure(e):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        def on_resize(e):
            self.canvas.itemconfig(canvas_window, width=e.width)
        
        # Função de scroll específica para este canvas
        def on_wheel(e):
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)) if os.name == 'nt' else int(-1 * e.delta), "units")
        
        # Vincular scroll apenas quando o mouse está sobre este canvas
        def bind_scroll(e):
            self.canvas.bind_all("<MouseWheel>", on_wheel)
            self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
            self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))
        
        def unbind_scroll(e):
            self.canvas.unbind_all("<MouseWheel>")
            self.canvas.unbind_all("<Button-4>")
            self.canvas.unbind_all("<Button-5>")
        
        content.bind('<Configure>', on_configure)
        self.canvas.bind('<Configure>', on_resize)
        self.canvas.bind('<Enter>', bind_scroll)
        self.canvas.bind('<Leave>', unbind_scroll)
        
        self.canvas.pack(side='left', fill='both', expand=True, padx=0, pady=0)
        scrollbar.pack(side='right', fill='y')
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        main_content = tk.Frame(content, bg=self.cores['fundo'])
        main_content.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Cabeçalho
        header = tk.Frame(main_content, bg=self.cores['fundo'])
        header.pack(fill='x', pady=(0, 30))
        
        header_left = tk.Frame(header, bg=self.cores['fundo'])
        header_left.pack(side='left')
        
        tk.Label(header_left, text="Bem-vindo ao Separador", bg=self.cores['fundo'],
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 11)).pack(anchor='w')
        tk.Label(header_left, text="Processe seus documentos", bg=self.cores['fundo'],
                 fg=self.cores['texto_primario'], font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        
        # Toggle de modo
        toggle_container = tk.Frame(header, bg='#ffffff', relief='flat', bd=0)
        toggle_container.pack(side='right', padx=10)
        
        toggle_card = tk.Frame(toggle_container, bg='#ffffff', relief='solid', bd=1, 
                               highlightbackground=self.cores['borda_card'], highlightthickness=1)
        toggle_card.pack(padx=15, pady=15)
        
        tk.Label(toggle_card, text="MODO DE OPERAÇÃO", bg='#ffffff',
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 8, 'bold')).pack(pady=(10, 5))
        
        self.label_modo = tk.Label(toggle_card, text="🤖 Automático (IA)", bg='#ffffff',
                                    fg=self.cores['azul_corp'], font=('Segoe UI', 13, 'bold'))
        self.label_modo.pack(pady=5)
        
        toggle_btn_frame = tk.Frame(toggle_card, bg='#ffffff')
        toggle_btn_frame.pack(pady=(5, 10))
        
        self.btn_toggle = tk.Button(toggle_btn_frame, text="⇄ Alternar",
                                    command=self.alternar_modo,
                                    bg='#e9ecef', fg='#343a40',
                                    font=('Segoe UI', 9, 'bold'),
                                    relief='flat', bd=0, padx=20, pady=8,
                                    cursor='hand2', activebackground='#dee2e6')
        self.btn_toggle.pack()
        
        # Card 1: Pasta de Origem
        card1_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card1_container.pack(fill='x', pady=(0, 20))
        
        card1 = self.criar_card_premium(card1_container, "📁 Pasta de Origem", "Selecione ou extraia documentos")
        
        self.entry_pasta = tk.Entry(card1, textvariable=self.pasta_origem,
                                    font=('Segoe UI', 10), bg=self.cores['fundo_input'],
                                    fg=self.cores['texto_primario'], relief='flat', bd=0)
        self.entry_pasta.pack(fill='x', ipady=12, ipadx=15, pady=(0, 12))
        
        btns_origem = tk.Frame(card1, bg='#ffffff')
        btns_origem.pack(fill='x')
        
        self.btn_selecionar = self.criar_botao_moderno(btns_origem, "📂 Selecionar",
                                                        self.selecionar_pasta,
                                                        self.cores['azul_corp'], '#ffffff', self.cores['azul_hover'])
        self.btn_selecionar.pack(side='left', fill='x', expand=True, padx=(0, 8))
        
        self.btn_extrair = self.criar_botao_moderno(btns_origem, "📦 Extrair ZIP",
                                                    self.extrair_zip_manualmente,
                                                    self.cores['cinza_corp'], '#ffffff', self.cores['cinza_hover'])
        self.btn_extrair.pack(side='left', fill='x', expand=True)
        
        # Card 2: Manutenção
        self.card_rename_container = tk.Frame(main_content, bg=self.cores['fundo'])
        
        card_rename = self.criar_card_premium(self.card_rename_container, "🔄 Manutenção", 
                                              "Renomear arquivos nas pastas de destino")
        
        self.btn_renomear_auto = self.criar_botao_moderno(card_rename, "🔄 Renomear TODOS (UUID)",
                                                            self.renomear_destino_automatico,
                                                            self.cores['amarelo_corp'], self.cores['amarelo_texto'], 
                                                            self.cores['amarelo_hover'])
        self.btn_renomear_auto.pack(fill='x')
        
        # Card 3: Modo Automático
        card_auto_container = tk.Frame(main_content, bg=self.cores['fundo'])
        
        self.card_auto = self.criar_card_premium(card_auto_container, "🤖 Modo Automático", 
                                                "Classificação inteligente por IA")
        
        tipos_box = tk.Frame(self.card_auto, bg=self.cores['fundo_input'], relief='flat')
        tipos_box.pack(fill='x', pady=(0, 12))
        
        tk.Label(tipos_box, text="Tipos reconhecidos:", bg=self.cores['fundo_input'],
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=15, pady=(10, 5))
        
        for idx, tipo in enumerate(TIPOS_DOCUMENTOS.keys(), 1):
            tipo_frame = tk.Frame(tipos_box, bg=self.cores['fundo_input'])
            tipo_frame.pack(fill='x', padx=15, pady=2)
            tk.Label(tipo_frame, text=f"{idx}.", bg=self.cores['fundo_input'], fg=self.cores['azul_corp'],
                     font=('Segoe UI', 9, 'bold'), width=3).pack(side='left')
            tk.Label(tipo_frame, text=tipo, bg=self.cores['fundo_input'], fg=self.cores['texto_primario'],
                     font=('Segoe UI', 9), anchor='w').pack(side='left', fill='x')
        
        tk.Label(tipos_box, text="• Não classificados → pasta separada", bg=self.cores['fundo_input'],
                 fg='#9ca3af', font=('Segoe UI', 8, 'italic')).pack(anchor='w', padx=15, pady=(5, 10))
        
        # Card 4: Modo Manual
        card_manual_container = tk.Frame(main_content, bg=self.cores['fundo'])
        
        self.card_manual = self.criar_card_premium(card_manual_container, "📦 Modo Manual",
                                                    "Mover tudo para um destino")
        
        tk.Label(self.card_manual, text="Destino único:", bg='#ffffff',
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 9, 'bold')).pack(anchor='w', pady=(0, 8))
        
        self.combo_destino = ttk.Combobox(self.card_manual,
                                          textvariable=self.tipo_destino_manual,
                                          values=list(TIPOS_DOCUMENTOS.keys()),
                                          state='readonly',
                                          font=('Segoe UI', 10))
        self.combo_destino.pack(fill='x', pady=(0, 12), ipady=8)
        
        self.btn_renomear_manual = self.criar_botao_moderno(self.card_manual, "🔄 Renomear Destino Selecionado (UUID)",
                                                              self.renomear_destino_manual,
                                                              self.cores['amarelo_corp'], self.cores['amarelo_texto'], 
                                                              self.cores['amarelo_hover'])
        self.btn_renomear_manual.pack(fill='x')
        
        # Grid de Controles e Progresso
        grid_row = tk.Frame(main_content, bg=self.cores['fundo'])
        grid_row.pack(fill='x', pady=(0, 20))
        
        left_frame = tk.Frame(grid_row, bg=self.cores['fundo'])
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        card_controles = self.criar_card_premium(left_frame, "⚡ Controles", "Inicie ou pare o processamento")
        
        self.btn_iniciar = self.criar_botao_moderno(card_controles, "▶️ INICIAR",
                                                    self.iniciar_processamento,
                                                    self.cores['verde_corp'], '#ffffff', self.cores['verde_hover'], height=50)
        self.btn_iniciar.pack(fill='x', pady=(0, 10))
        
        self.btn_interromper = self.criar_botao_moderno(card_controles, "⏹️ PARAR",
                                                        self.interromper_processamento,
                                                        self.cores['vermelho_corp'], '#ffffff', self.cores['vermelho_hover'], height=50)
        self.btn_interromper.pack(fill='x')
        self.btn_interromper.config(state='disabled')
        
        right_frame = tk.Frame(grid_row, bg=self.cores['fundo'])
        right_frame.pack(side='left', fill='both', expand=True, padx=(10, 0))
        
        card_progress = self.criar_card_premium(right_frame, "📊 Progresso", "Acompanhe o processamento")
        
        progress_display = tk.Frame(card_progress, bg='#ffffff')
        progress_display.pack(fill='both', expand=True, pady=10)
        
        self.label_progresso = tk.Label(progress_display, text="0%", bg='#ffffff',
                                        fg=self.cores['azul_corp'], font=('Segoe UI', 32, 'bold'))
        self.label_progresso.pack(pady=10)
        
        tk.Label(progress_display, text="Aguardando início", bg='#ffffff',
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 10)).pack()
        
        self.progressbar = ttk.Progressbar(card_progress, orient='horizontal', mode='determinate')
        self.progressbar.pack(fill='x', pady=(10, 0))
        
        # Card Log
        card_log_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card_log_container.pack(fill='both', expand=True)
        
        card_log = self.criar_card_premium(card_log_container, "📝 Log de Atividades", "Histórico em tempo real")
        
        self.log_area = scrolledtext.ScrolledText(card_log, height=12, wrap=tk.WORD,
                                                  font=('Consolas', 9), bg=self.cores['fundo_input'],
                                                  fg=self.cores['texto_primario'], relief='flat', bd=0,
                                                  padx=12, pady=12, state='disabled')
        self.log_area.pack(fill='both', expand=True)
        
        self.log_area.tag_config('sucesso', foreground=self.cores['verde_corp'], font=('Consolas', 9, 'bold'))
        self.log_area.tag_config('erro', foreground=self.cores['vermelho_corp'], font=('Consolas', 9, 'bold'))
        self.log_area.tag_config('info', foreground=self.cores['azul_corp'])
        self.log_area.tag_config('aviso', foreground='#b8860b')
        self.log_area.tag_config('timestamp', foreground='#9ca3af', font=('Consolas', 8))
        
        # Log inicial
        self.adicionar_log("=" * 60, 'info')
        self.adicionar_log("🚀 Separador Inteligente Pronto", 'sucesso')
        self.adicionar_log("=" * 60, 'info')
    
    def criar_card_premium(self, parent, titulo, subtitulo):
        shadow = tk.Frame(parent, bg=self.cores['sombra_card'])
        shadow.pack(fill='x', expand=True, padx=(0, 2), pady=(0, 2))
        
        card = tk.Frame(shadow, bg='#ffffff', relief='solid', bd=1, highlightthickness=0)
        card.config(highlightbackground=self.cores['borda_card'], highlightcolor=self.cores['borda_card'])
        card.pack(fill='both', expand=True)
        
        header = tk.Frame(card, bg='#ffffff')
        header.pack(fill='x', padx=20, pady=(20, 10))
        
        tk.Label(header, text=titulo, bg='#ffffff', fg='#111827',
                 font=('Segoe UI', 13, 'bold')).pack(anchor='w')
        tk.Label(header, text=subtitulo, bg='#ffffff', fg='#6b7280',
                 font=('Segoe UI', 9)).pack(anchor='w', pady=(2, 0))
        
        tk.Frame(card, bg=self.cores['borda_card'], height=1).pack(fill='x', padx=20)
        
        content = tk.Frame(card, bg='#ffffff')
        content.pack(fill='both', expand=True, padx=20, pady=15)
        
        return content
    
    def criar_botao_moderno(self, parent, text, command, bg, fg, hover, height=45):
        btn = tk.Button(parent, text=text, command=command,
                        bg=bg, fg=fg, font=('Segoe UI', 10, 'bold'),
                        relief='flat', bd=0, cursor='hand2',
                        activebackground=hover, activeforeground=fg,
                        height=2 if height == 45 else 3)
        return btn
    
    def atualizar_modo(self):
        container_auto = self.card_auto.master.master.master
        container_manual = self.card_manual.master.master.master
        container_rename = self.card_rename_container
        
        if self.modo_automatica.get():
            container_rename.pack(fill='x', pady=(0, 20))
            container_auto.pack(fill='x', pady=(0, 20))
            container_manual.pack_forget()
            
            self.label_modo.config(text="🤖 Automático (IA)", fg=self.cores['azul_corp'])
            self.adicionar_log("⭐ Modo Automático ativado", 'sucesso')
        else:
            container_rename.pack_forget()
            container_auto.pack_forget()
            container_manual.pack(fill='x', pady=(0, 20))
            
            self.label_modo.config(text="📦 Manual", fg=self.cores['cinza_corp'])
            self.adicionar_log("✋ Modo Manual ativado", 'aviso')
    
    def alternar_modo(self):
        if self.processando:
            messagebox.showwarning("Aviso", "Não é possível alterar durante o processamento.")
            return
        self.modo_automatica.set(not self.modo_automatica.get())
        self.atualizar_modo()
    
    def extrair_zip_manualmente(self):
        if self.processando:
            messagebox.showwarning("Aviso", "Não é possível extrair durante processamento.")
            return
        caminho_downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
        zip_files = [f for f in os.listdir(caminho_downloads) if f.lower().endswith(('.zip', '.rar'))]
        if not zip_files:
            self.adicionar_log("❌ Nenhum ZIP encontrado", 'erro')
            messagebox.showerror("Erro", "Nenhum ZIP/RAR encontrado em Downloads.")
            return
        if len(zip_files) > 1:
            self.adicionar_log("⚠️ Múltiplos ZIPs. Usando o primeiro.", 'aviso')
        zip_file_path = os.path.join(caminho_downloads, zip_files[0])
        self.btn_iniciar.config(state='disabled')
        self.adicionar_log(f"📦 Extraindo: {zip_files[0]}", 'info')
        threading.Thread(target=self._extrair_zip_threaded, args=(zip_file_path, caminho_downloads), daemon=True).start()
    
    def _extrair_zip_threaded(self, zip_file_path, caminho_downloads):
        try:
            nome_pasta = os.path.splitext(os.path.basename(zip_file_path))[0]
            destino = os.path.join(caminho_downloads, nome_pasta)
            pasta_final = destino
            
            if not os.path.isdir(destino):
                os.makedirs(destino, exist_ok=True)
                shutil.unpack_archive(zip_file_path, extract_dir=destino)
                self.adicionar_log("✅ Extração concluída", 'sucesso')
            
            conteudo = os.listdir(destino)
            if len(conteudo) == 1 and os.path.isdir(os.path.join(destino, conteudo[0])):
                subpasta = os.path.join(destino, conteudo[0])
                if any(f.lower().endswith(('.pdf', '.tiff', '.tif')) for f in os.listdir(subpasta)):
                    pasta_final = subpasta
            
            if os.path.exists(zip_file_path):
                pasta_arquivo = os.path.join(caminho_downloads, "_ZIPS_ARQUIVADOS")
                os.makedirs(pasta_arquivo, exist_ok=True)
                shutil.move(zip_file_path, os.path.join(pasta_arquivo, os.path.basename(zip_file_path)))
            
            self.pasta_extraida = destino
            self.parent.after(0, lambda: self.pasta_origem.set(pasta_final))
            self.adicionar_log(f"✅ Origem: {os.path.basename(pasta_final)}", 'sucesso')
        except Exception as e:
            self.adicionar_log(f"❌ Erro: {str(e)}", 'erro')
        finally:
            self.parent.after(0, lambda: self.btn_iniciar.config(state='normal'))
    
    def limpar_pastas_downloads(self):
        try:
            caminho_downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
            pasta_arquivados = os.path.join(caminho_downloads, "_ZIPS_ARQUIVADOS")
            if os.path.isdir(pasta_arquivados):
                shutil.rmtree(pasta_arquivados)
            if self.pasta_extraida and os.path.isdir(self.pasta_extraida):
                shutil.rmtree(self.pasta_extraida)
        except: pass
    
    def definir_pasta_origem_inicial(self):
        try:
            caminho_downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
            if not os.path.isdir(caminho_downloads): return
            for item in os.listdir(caminho_downloads):
                if os.path.isdir(os.path.join(caminho_downloads, item)) and not item.startswith(('_', '.')):
                    self.pasta_origem.set(os.path.join(caminho_downloads, item))
                    self.pasta_extraida = os.path.join(caminho_downloads, item)
                    break
        except: pass
    
    def selecionar_pasta(self):
        pasta = filedialog.askdirectory(title="Selecione a pasta", 
                                        initialdir=os.path.join(os.path.expanduser('~'), 'Downloads'))
        if pasta:
            self.pasta_origem.set(pasta)
            self.adicionar_log(f"📁 Selecionado: {os.path.basename(pasta)}", 'info')
    
    def renomear_destino_automatico(self):
        if self.processando: return
        self.adicionar_log("🔄 Renomeando TODOS...", 'info')
        self.btn_iniciar.config(state='disabled')
        threading.Thread(target=self._renomear_threaded, args=(PASTAS_DESTINO_CLEANUP,), daemon=True).start()
    
    def renomear_destino_manual(self):
        if self.processando: return
        pasta = TIPOS_DOCUMENTOS.get(self.tipo_destino_manual.get())
        if pasta and os.path.isdir(pasta):
            self.adicionar_log(f"🔄 Renomeando: {os.path.basename(pasta)}", 'info')
            threading.Thread(target=self._renomear_threaded, args=([pasta],), daemon=True).start()
    
    def _renomear_threaded(self, pastas):
        try:
            total = RenomeadorUUID(self.adicionar_log).renomear_arquivos(pastas)
            self.adicionar_log(f"✅ Renomeados: {total}", 'sucesso' if total > 0 else 'aviso')
        except Exception as e:
            self.adicionar_log(f"❌ Erro: {str(e)}", 'erro')
        finally:
            self.parent.after(0, lambda: self.btn_iniciar.config(state='normal'))
    
    def adicionar_log(self, mensagem, tipo='info'):
        timestamp = datetime.now().strftime('%H:%M:%S')
        def atualizar():
            self.log_area.config(state='normal')
            self.log_area.insert(tk.END, f"[{timestamp}] ", 'timestamp')
            self.log_area.insert(tk.END, f"{mensagem}\n", tipo)
            self.log_area.see(tk.END)
            self.log_area.config(state='disabled')
        if threading.current_thread() is threading.main_thread():
            atualizar()
        else:
            self.parent.after(0, atualizar)
    
    def atualizar_progresso(self, atual, total):
        def atualizar():
            self.progressbar['value'] = atual
            self.progressbar['maximum'] = total
            perc = int((atual / total * 100)) if total > 0 else 0
            self.label_progresso.config(text=f"{perc}%")
        self.parent.after(0, atualizar)
    
    def validar_inputs(self):
        if not self.pasta_origem.get() or not os.path.exists(self.pasta_origem.get()):
            messagebox.showerror("Erro", "Selecione pasta de origem.")
            return False
        if not self.modo_automatica.get() and not self.tipo_destino_manual.get():
            messagebox.showerror("Erro", "Selecione destino.")
            return False
        return True
    
    def iniciar_processamento(self):
        if not self.validar_inputs() or self.processando: return
        self.processando = True
        self.interromper = False
        self.btn_iniciar.config(state='disabled')
        self.btn_interromper.config(state='normal')
        self.btn_selecionar.config(state='disabled')
        self.btn_extrair.config(state='disabled')
        self.btn_toggle.config(state='disabled')
        self.progressbar['value'] = 0
        threading.Thread(target=self.processar_documentos, daemon=True).start()
    
    def interromper_processamento(self):
        self.interromper = True
        self.adicionar_log("⏸️ Interrompendo...", 'aviso')
        self.btn_interromper.config(state='disabled')
    
    def processar_documentos(self):
        if self.modo_automatica.get():
            self.adicionar_log("=" * 60, 'info')
            self.adicionar_log("⚡ MODO AUTOMÁTICO - INICIANDO", 'sucesso')
            self.adicionar_log("=" * 60, 'info')
            self.processar_automatico_ia()
        else:
            self.adicionar_log("=" * 60, 'info')
            self.adicionar_log("⚡ MODO MANUAL - INICIANDO", 'aviso')
            self.adicionar_log("=" * 60, 'info')
            self.processar_manual_mover()
        self.limpar_pastas_downloads()
        self.finalizar_processamento()
    
    def processar_automatico_ia(self):
        try:
            self.api_client = GeminiAPIClient(GEMINI_API_KEY, MODELO_GEMINI)
            extensoes = ('.pdf', '.tiff', '.tif', '.jpg', '.jpeg', '.png')
            arquivos = [f for f in os.listdir(self.pasta_origem.get()) if f.lower().endswith(extensoes)]
            if not arquivos:
                self.adicionar_log("⚠️ Nenhum documento", 'aviso')
                return
            total = len(arquivos)
            self.progressbar['maximum'] = total
            self.adicionar_log(f"📄 Total: {total}", 'info')
            processados = 0
            resultados = {t: 0 for t in TIPOS_DOCUMENTOS.keys()}
            resultados["Não Classificado"] = 0
            
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {executor.submit(self.processar_arquivo_unico, arq, i+1, total): arq 
                           for i, arq in enumerate(arquivos)}
                for future in as_completed(futures):
                    if self.interromper:
                        executor.shutdown(wait=False, cancel_futures=True)
                        break
                    resultado = future.result()
                    if resultado:
                        processados += 1
                        self.atualizar_progresso(processados, total)
                        if resultado['sucesso']:
                            resultados[resultado['tipo']] += 1
            
            self.adicionar_log("=" * 60, 'info')
            self.adicionar_log(f"📊 CONCLUÍDO: {processados}/{total}", 'sucesso')
            for tipo, qtd in resultados.items():
                if qtd > 0:
                    self.adicionar_log(f" 	• {tipo}: {qtd}", 'sucesso' if tipo != "Não Classificado" else 'aviso')
        except Exception as e:
            self.adicionar_log(f"❌ ERRO: {str(e)}", 'erro')
    
    def processar_manual_mover(self):
        pasta_origem = self.pasta_origem.get()
        pasta_destino = TIPOS_DOCUMENTOS.get(self.tipo_destino_manual.get())
        if not pasta_destino: return
        try:
            extensoes = ('.pdf', '.tiff', '.tif', '.jpg', '.jpeg', '.png')
            arquivos = [f for f in os.listdir(pasta_origem) if f.lower().endswith(extensoes)]
            if not arquivos:
                self.adicionar_log("⚠️ Nenhum documento", 'aviso')
                return
            total = len(arquivos)
            processados = 0
            self.progressbar['maximum'] = total
            
            for arquivo in arquivos:
                if self.interromper: break
                origem = os.path.join(pasta_origem, arquivo)
                destino = os.path.join(pasta_destino, arquivo)
                if os.path.exists(destino):
                    base, ext = os.path.splitext(arquivo)
                    c = 1
                    while os.path.exists(destino):
                        destino = os.path.join(pasta_destino, f"{base}_{c}{ext}")
                        c += 1
                shutil.move(origem, destino)
                processados += 1
                self.atualizar_progresso(processados, total)
            
            self.adicionar_log(f"✅ CONCLUÍDO: {processados}/{total}", 'sucesso')
        except Exception as e:
            self.adicionar_log(f"❌ ERRO: {str(e)}", 'erro')
    
    def processar_arquivo_unico(self, arquivo, idx, total):
        if self.interromper: return None
        caminho = os.path.join(self.pasta_origem.get(), arquivo)
        resultado = {'arquivo': arquivo, 'idx': idx, 'sucesso': False, 'tipo': None}
        
        try:
            resposta = self.api_client.classificar_documento(caminho)
            destino_pasta = None
            tipo_id = None
            
            for tipo, path in TIPOS_DOCUMENTOS.items():
                if tipo.lower() in resposta.lower():
                    destino_pasta = path
                    tipo_id = tipo
                    break
            
            if not destino_pasta:
                destino_pasta = PASTA_NAO_CLASSIFICADOS
                tipo_id = "Não Classificado"
            
            destino = os.path.join(destino_pasta, arquivo)
            if os.path.exists(destino):
                base, ext = os.path.splitext(arquivo)
                c = 1
                while os.path.exists(destino):
                    destino = os.path.join(destino_pasta, f"{base}_{c}{ext}")
                    c += 1
            
            shutil.move(caminho, destino)
            resultado['sucesso'] = True
            resultado['tipo'] = tipo_id
            self.adicionar_log(f"[{idx}/{total}] ✅ {tipo_id}", 'sucesso')
            
        except Exception as e:
            if "RATE_LIMIT" in str(e):
                self.adicionar_log(f"[{idx}/{total}] ⚠️ RATE LIMIT. Aguardando 60s...", 'aviso')
                time.sleep(60)
                try:
                    return self.processar_arquivo_unico(arquivo, idx, total)
                except:
                    self.adicionar_log(f"[{idx}/{total}] ❌ Falha após rate limit", 'erro')
            else:
                self.adicionar_log(f"[{idx}/{total}] ❌ {str(e)}", 'erro')
        finally:
            gc.collect()
        
        return resultado
    
    def finalizar_processamento(self):
        self.processando = False
        self.interromper = False
        self.api_client = None
        
        def restaurar():
            self.btn_iniciar.config(state='normal')
            self.btn_interromper.config(state='disabled')
            self.btn_selecionar.config(state='normal')
            self.btn_extrair.config(state='normal')
            self.btn_toggle.config(state='normal')
        
        self.parent.after(0, restaurar)