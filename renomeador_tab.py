"""
Aba do Renomeador Automático de Arquivos TIFF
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
import re

# Importar configurações
import sys
sys.path.insert(0, os.path.dirname(__file__))

from sistema_documentos_unificado import (
    TIPOS_DOCUMENTO, PASTA_PROCESSADAS, PASTA_DUPLICADOS, ARQUIVO_RELATORIO,
    CAMINHOS_FIXOS, API_KEYS, MODELOS_DISPONIVEIS, GeminiAPIClient,
    MAX_WORKERS, GENERATION_CONFIG, TAMANHO_PADRAO, formatar_numero_com_zeros
)


class RenomeadorTab:
    def __init__(self, parent, cores):
        self.parent = parent
        self.cores = cores
        
        # Variáveis
        self.pasta_origem = tk.StringVar()
        self.tipo_documento = tk.StringVar()
        self.modelo_selecionado = tk.StringVar(value=list(MODELOS_DISPONIVEIS.keys())[0])
        self.api_key_selecionada = tk.StringVar(value=API_KEYS[0])
        self.processando = False
        self.interromper = False
        self.api_client = None
        
        self.criar_interface()
        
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
        
        self.canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        main_content = tk.Frame(content, bg=self.cores['fundo'])
        main_content.pack(fill='both', expand=True, padx=30, pady=30)
        
        # Cabeçalho
        header = tk.Frame(main_content, bg=self.cores['fundo'])
        header.pack(fill='x', pady=(0, 30))
        
        header_left = tk.Frame(header, bg=self.cores['fundo'])
        header_left.pack(side='left')
        
        tk.Label(header_left, text="Bem-vindo ao Renomeador", bg=self.cores['fundo'],
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 11)).pack(anchor='w')
        tk.Label(header_left, text="Renomeie seus arquivos TIFF", bg=self.cores['fundo'],
                 fg=self.cores['texto_primario'], font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        
        # Card 1: Tipo de Documento
        card1_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card1_container.pack(fill='x', pady=(0, 20))
        
        card1 = self.criar_card_premium(card1_container, "📋 Tipo de Documento", 
                                        "Selecione o tipo para processamento")
        
        self.combo_tipo = ttk.Combobox(card1, textvariable=self.tipo_documento,
                                       values=list(TIPOS_DOCUMENTO.keys()),
                                       state='readonly', font=('Segoe UI', 10))
        self.combo_tipo.pack(fill='x', ipady=8, pady=(0, 12))
        self.combo_tipo.bind('<<ComboboxSelected>>', self.on_tipo_documento_selecionado)
        
        # Card 2: Pasta de Origem
        card2_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card2_container.pack(fill='x', pady=(0, 20))
        
        card2 = self.criar_card_premium(card2_container, "📁 Pasta de Origem", 
                                        "Automática ou manual")
        
        self.entry_pasta = tk.Entry(card2, textvariable=self.pasta_origem,
                                        font=('Segoe UI', 10), bg=self.cores['fundo_input'],
                                        fg=self.cores['texto_primario'], relief='flat', bd=0)
        self.entry_pasta.pack(fill='x', ipady=12, ipadx=15, pady=(0, 12))
        
        self.btn_selecionar = self.criar_botao_moderno(card2, "📂 Selecionar Pasta",
                                                      self.selecionar_pasta,
                                                      self.cores['azul_corp'], '#ffffff', self.cores['azul_hover'])
        self.btn_selecionar.pack(fill='x')
        
        # Card 3: Configurações IA
        card3_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card3_container.pack(fill='x', pady=(0, 20))
        
        card3 = self.criar_card_premium(card3_container, "🤖 Configurações IA", 
                                        "Modelo e chave API")
        
        tk.Label(card3, text="Modelo:", bg='#ffffff', fg=self.cores['texto_secundario'],
                 font=('Segoe UI', 9, 'bold')).pack(anchor='w', pady=(0, 5))
        
        self.combo_modelo = ttk.Combobox(card3, textvariable=self.modelo_selecionado,
                                             values=list(MODELOS_DISPONIVEIS.keys()),
                                             state='readonly', font=('Segoe UI', 10))
        self.combo_modelo.pack(fill='x', ipady=8, pady=(0, 12))
        
        tk.Label(card3, text="Chave API:", bg='#ffffff', fg=self.cores['texto_secundario'],
                 font=('Segoe UI', 9, 'bold')).pack(anchor='w', pady=(0, 5))
        
        self.combo_api = ttk.Combobox(card3, textvariable=self.api_key_selecionada,
                                          values=API_KEYS, state='readonly', font=('Segoe UI', 10))
        self.combo_api.pack(fill='x', ipady=8)
        self.combo_api.current(0)
        
        # Grid: Controles e Progresso
        grid_row = tk.Frame(main_content, bg=self.cores['fundo'])
        grid_row.pack(fill='x', pady=(0, 20))
        
        left_frame = tk.Frame(grid_row, bg=self.cores['fundo'])
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        card_controles = self.criar_card_premium(left_frame, "⚡ Controles", 
                                                 "Inicie ou pare")
        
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
        
        card_progress = self.criar_card_premium(right_frame, "📊 Progresso", 
                                                "Acompanhe")
        
        progress_display = tk.Frame(card_progress, bg='#ffffff')
        progress_display.pack(fill='both', expand=True, pady=10)
        
        self.label_progresso = tk.Label(progress_display, text="0%", bg='#ffffff',
                                        fg=self.cores['azul_corp'], font=('Segoe UI', 32, 'bold'))
        self.label_progresso.pack(pady=10)
        
        self.label_progresso_texto = tk.Label(progress_display, text="Aguardando início", bg='#ffffff',
                                              fg=self.cores['texto_secundario'], font=('Segoe UI', 10))
        self.label_progresso_texto.pack()
        
        self.progressbar = ttk.Progressbar(card_progress, orient='horizontal', mode='determinate')
        self.progressbar.pack(fill='x', pady=(10, 0))
        
        # Card Log
        card_log_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card_log_container.pack(fill='both', expand=True)
        
        card_log = self.criar_card_premium(card_log_container, "📝 Log de Atividades", 
                                           "Histórico em tempo real")
        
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
        self.adicionar_log("🚀 Renomeador Automático Pronto", 'sucesso')
        self.adicionar_log("📋 Selecione o tipo de documento para começar", 'info')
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
    
    def on_tipo_documento_selecionado(self, event=None):
        tipo_selecionado = self.tipo_documento.get()
        if tipo_selecionado in CAMINHOS_FIXOS:
            caminho_fixo = CAMINHOS_FIXOS[tipo_selecionado]
            self.pasta_origem.set(caminho_fixo)
            self.entry_pasta.config(state='disabled')
            self.btn_selecionar.config(state='disabled')
            self.adicionar_log(f"📋 Tipo: {tipo_selecionado}", 'info')
            self.adicionar_log(f"📁 Pasta automática: {os.path.basename(caminho_fixo)}", 'sucesso')
        else:
            self.pasta_origem.set("")
            self.entry_pasta.config(state='normal')
            self.btn_selecionar.config(state='normal')
    
    def selecionar_pasta(self):
        pasta = filedialog.askdirectory(title="Selecione a pasta")
        if pasta:
            self.pasta_origem.set(pasta)
            self.adicionar_log(f"📁 Selecionado: {os.path.basename(pasta)}", 'info')
    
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
            self.label_progresso_texto.config(text=f"{atual}/{total} arquivos")
        self.parent.after(0, atualizar)
    
    def validar_inputs(self):
        if not self.pasta_origem.get() or not os.path.exists(self.pasta_origem.get()):
            messagebox.showerror("Erro", "Selecione pasta de origem.")
            return False
        if not self.tipo_documento.get():
            messagebox.showerror("Erro", "Selecione tipo de documento.")
            return False
        return True
    
    def iniciar_processamento(self):
        if not self.validar_inputs() or self.processando: return
        self.processando = True
        self.interromper = False
        self.btn_iniciar.config(state='disabled')
        self.btn_interromper.config(state='normal')
        self.btn_selecionar.config(state='disabled')
        self.entry_pasta.config(state='disabled')
        self.combo_tipo.config(state='disabled')
        self.combo_modelo.config(state='disabled')
        self.combo_api.config(state='disabled')
        self.progressbar['value'] = 0
        threading.Thread(target=self.processar_arquivos, daemon=True).start()
    
    def interromper_processamento(self):
        self.interromper = True
        self.adicionar_log("⏸️ Interrompendo...", 'aviso')
        self.btn_interromper.config(state='disabled')
    
    def processar_arquivos(self):
        try:
            modelo_key = self.modelo_selecionado.get()
            modelo_name = MODELOS_DISPONIVEIS[modelo_key]
            self.api_client = GeminiAPIClient(self.api_key_selecionada.get(), modelo_name)
            
            self.adicionar_log("=" * 60, 'info')
            self.adicionar_log("⚡ INICIANDO PROCESSAMENTO", 'sucesso')
            self.adicionar_log(f"🤖 Modelo: {modelo_key}", 'info')
            self.adicionar_log("=" * 60, 'info')
            
            config_doc = TIPOS_DOCUMENTO[self.tipo_documento.get()]
            arquivos_tiff = [f for f in os.listdir(self.pasta_origem.get()) 
                             if f.lower().endswith(('.tiff', '.tif'))]
            
            if not arquivos_tiff:
                self.adicionar_log("⚠️ Nenhum arquivo TIFF", 'aviso')
                self.finalizar_processamento()
                return
            
            total = len(arquivos_tiff)
            self.adicionar_log(f"📄 Total: {total} arquivos", 'info')
            self.progressbar['maximum'] = total
            
            processados = 0
            falhados = 0
            contador = 0
            
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                futures = {executor.submit(self.processar_arquivo_unico, arq, idx+1, total, config_doc): arq 
                           for idx, arq in enumerate(arquivos_tiff)}
                
                for future in as_completed(futures):
                    if self.interromper:
                        executor.shutdown(wait=False, cancel_futures=True)
                        break
                    
                    resultado = future.result()
                    if resultado:
                        contador += 1
                        self.atualizar_progresso(contador, total)
                        if resultado['sucesso']:
                            processados += 1
                        else:
                            falhados += 1
                            self.registrar_falha(resultado['arquivo'], resultado['mensagem'])
            
            self.adicionar_log("=" * 60, 'info')
            self.adicionar_log("📊 PROCESSAMENTO CONCLUÍDO", 'sucesso')
            self.adicionar_log(f"Total: {total} | Sucesso: {processados} | Falha: {falhados}",
                               'sucesso' if falhados == 0 else 'info')
            self.adicionar_log("=" * 60, 'info')
            
            self.remover_duplicatas(PASTA_PROCESSADAS)
            
            # NOVA: Verificação de padrão de nomenclatura
            self.verificar_padrao_nomenclatura(PASTA_PROCESSADAS, self.tipo_documento.get())
            
        except Exception as e:
            self.adicionar_log(f"❌ ERRO CRÍTICO: {str(e)}", 'erro')
            messagebox.showerror("Erro Crítico", f"Erro:\n{str(e)}")
        finally:
            self.finalizar_processamento()
    
    def processar_arquivo_unico(self, arquivo, idx, total, config_doc):
        if self.interromper: return None
        
        caminho_completo = os.path.join(self.pasta_origem.get(), arquivo)
        prompt = config_doc['prompt']
        
        resultado = {
            'arquivo': arquivo,
            'idx': idx,
            'sucesso': False,
            'mensagem': '',
            'caminho': caminho_completo
        }
        
        tentativas = 0
        max_tentativas = 3
        
        try:
            self.adicionar_log(f"[{idx}/{total}] Processando: {arquivo}", 'info')
            
            resposta_ia = self.api_client.generate_content(prompt, caminho_completo, GENERATION_CONFIG)
            self.adicionar_log(f"   → Resposta: '{resposta_ia}'", 'info')

            resposta_limpa = resposta_ia.strip().replace('\n', '').replace('\r', '')

            # Verificar se é tipo data
            tipo_dado = config_doc.get('tipo_dado', 'numero')

            if resposta_limpa.upper() != 'FALHA':
                prefixo = config_doc.get('prefix', '')
                formatar = config_doc.get('formatar', True)

                nome_final = ""

                if tipo_dado == 'data':
                    # Processar data: converter DD/MM/AAAA para AAAAMMDD
                    import re
                    match_data = re.match(r'(\d{2})/(\d{2})/(\d{4})', resposta_limpa)
                    if match_data:
                        dia, mes, ano = match_data.groups()
                        nome_final = f"{ano}{mes}{dia}"
                        self.adicionar_log(f"   → Data extraída: {resposta_limpa} → {nome_final}", 'info')
                    else:
                        resultado['mensagem'] = f"Formato de data inválido. Resposta: '{resposta_limpa}'"
                        self.adicionar_log(f"   ✗ FALHA: Formato de data inválido", 'erro')
                        return resultado
                elif resposta_limpa.isdigit():
                    # Processar número
                    if formatar:
                        nome_final = formatar_numero_com_zeros(resposta_limpa)
                        self.adicionar_log(f"   → Formatando: {resposta_limpa} → {nome_final}", 'info')
                    else:
                        nome_final = resposta_limpa
                        self.adicionar_log(f"   → Número extraído: {nome_final}", 'info')
                else:
                    resultado['mensagem'] = f"Padrão não reconhecido. Resposta: '{resposta_limpa}'"
                    self.adicionar_log(f"   ✗ FALHA: Padrão não reconhecido", 'erro')
                    return resultado

                novo_nome = f"{prefixo}{nome_final}.tif"
                destino = os.path.join(PASTA_PROCESSADAS, novo_nome)
                
                contador = 1
                novo_nome_temp = novo_nome
                while os.path.exists(destino):
                    nome_base, ext = os.path.splitext(novo_nome)
                    novo_nome_temp = f"{nome_base}_{contador}{ext}"
                    destino = os.path.join(PASTA_PROCESSADAS, novo_nome_temp)
                    contador += 1
                
                while tentativas < max_tentativas:
                    try:
                        time.sleep(0.2)
                        shutil.move(caminho_completo, destino)
                        self.adicionar_log(f"   ✓ Renomeado: {novo_nome_temp}", 'sucesso')
                        resultado['sucesso'] = True
                        resultado['mensagem'] = novo_nome_temp
                        break
                    except PermissionError:
                        tentativas += 1
                        if tentativas < max_tentativas:
                            time.sleep(0.5)
                            gc.collect()
                        else:
                            raise
            else:
                resultado['mensagem'] = f"Padrão não encontrado. Resposta: '{resposta_limpa}'"
                self.adicionar_log(f"   ✗ FALHA: Padrão não encontrado", 'erro')
        
        except Exception as e:
            erro_msg = str(e)
            
            if "RATE_LIMIT" in erro_msg:
                self.adicionar_log(f"   ⏸️ Rate limit - Aguardando 60s...", 'aviso')
                time.sleep(60)
                self.adicionar_log(f"   ▶️ Retomando...", 'info')
                
                try:
                    resposta_ia = self.api_client.generate_content(prompt, caminho_completo, GENERATION_CONFIG)
                    resposta_limpa = resposta_ia.strip().replace('\n', '').replace('\r', '')

                    if resposta_limpa.upper() != 'FALHA':
                        prefixo = config_doc.get('prefix', '')
                        formatar = config_doc.get('formatar', True)

                        nome_final = ""

                        if tipo_dado == 'data':
                            # Processar data: converter DD/MM/AAAA para AAAAMMDD
                            import re
                            match_data = re.match(r'(\d{2})/(\d{2})/(\d{4})', resposta_limpa)
                            if match_data:
                                dia, mes, ano = match_data.groups()
                                nome_final = f"{ano}{mes}{dia}"
                                self.adicionar_log(f"   → Data extraída (retry): {resposta_limpa} → {nome_final}", 'info')
                            else:
                                resultado['mensagem'] = f"Formato de data inválido após retry. Resposta: '{resposta_limpa}'"
                                self.adicionar_log(f"   ✗ FALHA após retry: Formato de data inválido", 'erro')
                        elif resposta_limpa.isdigit():
                            # Processar número
                            if formatar:
                                nome_final = formatar_numero_com_zeros(resposta_limpa)
                                self.adicionar_log(f"   → Formatando (retry): {resposta_limpa} → {nome_final}", 'info')
                            else:
                                nome_final = resposta_limpa
                                self.adicionar_log(f"   → Número extraído (retry): {nome_final}", 'info')
                        else:
                            resultado['mensagem'] = f"Padrão não reconhecido após retry. Resposta: '{resposta_limpa}'"
                            self.adicionar_log(f"   ✗ FALHA após retry: Padrão não reconhecido", 'erro')

                        if nome_final:
                            novo_nome = f"{prefixo}{nome_final}.tif"
                            destino = os.path.join(PASTA_PROCESSADAS, novo_nome)

                            contador = 1
                            novo_nome_temp = novo_nome
                            while os.path.exists(destino):
                                nome_base, ext = os.path.splitext(novo_nome)
                                novo_nome_temp = f"{nome_base}_{contador}{ext}"
                                destino = os.path.join(PASTA_PROCESSADAS, novo_nome_temp)
                                contador += 1

                            time.sleep(0.2)
                            shutil.move(caminho_completo, destino)
                            self.adicionar_log(f"   ✓ Renomeado após retry: {novo_nome_temp}", 'sucesso')
                            resultado['sucesso'] = True
                            resultado['mensagem'] = novo_nome_temp
                    else:
                        resultado['mensagem'] = f"Padrão não encontrado após retry. Resposta: '{resposta_limpa}'"
                        self.adicionar_log(f"   ✗ FALHA após retry", 'erro')
                except Exception as retry_error:
                    resultado['mensagem'] = f"Erro após retry: {str(retry_error)}"
                    self.adicionar_log(f"   ✗ ERRO após retry: {str(retry_error)}", 'erro')
            else:
                resultado['mensagem'] = f"Erro: {erro_msg}"
                self.adicionar_log(f"   ✗ ERRO: {erro_msg}", 'erro')
        
        finally:
            gc.collect()
        
        return resultado
    
    def remover_duplicatas(self, pasta):
        self.adicionar_log("=" * 60, 'info')
        self.adicionar_log("🔍 Verificando e movendo duplicatas...", 'info')
        
        regex_sufixo = re.compile(r'(.+?)_\d+(\.\w+)$') 
        movidos = 0
        
        for arquivo in os.listdir(pasta):
            caminho_completo = os.path.join(pasta, arquivo)
            if not os.path.isfile(caminho_completo):
                continue
            
            nome_original = None
            match_sufixo = regex_sufixo.match(arquivo)
            if match_sufixo:
                nome_base = match_sufixo.group(1)
                extensao = match_sufixo.group(2)
                nome_original = f"{nome_base}{extensao}"
                caminho_original = os.path.join(pasta, nome_original)
                
                if os.path.exists(caminho_original):
                    try:
                        destino_duplicado = os.path.join(PASTA_DUPLICADOS, arquivo)
                        
                        if os.path.exists(destino_duplicado):
                            nome_base_dup, ext_dup = os.path.splitext(arquivo)
                            temp_contador = 1
                            while os.path.exists(os.path.join(PASTA_DUPLICADOS, f"{nome_base_dup}_{temp_contador}{ext_dup}")):
                                temp_contador += 1
                            destino_duplicado = os.path.join(PASTA_DUPLICADOS, f"{nome_base_dup}_{temp_contador}{ext_dup}")

                        shutil.move(caminho_completo, destino_duplicado)
                        movidos += 1
                        self.adicionar_log(f"   📦 Duplicata movida: {arquivo}", 'sucesso')
                    except Exception as e:
                        self.adicionar_log(f"   ✗ Erro ao mover duplicata: {arquivo} - {str(e)}", 'erro')
        
        if movidos > 0:
            self.adicionar_log(f"✅ {movidos} duplicata(s) movida(s)", 'sucesso')
        else:
            self.adicionar_log("✓ Nenhuma duplicata encontrada", 'info')
    
    def verificar_padrao_nomenclatura(self, pasta, tipo_documento):
        """
        Verifica se os arquivos seguem o padrão esperado do tipo de documento.
        Move para pasta de duplicados os arquivos fora do padrão.
        """
        self.adicionar_log("=" * 60, 'info')
        self.adicionar_log("🔍 Verificando padrão de nomenclatura...", 'info')
        
        if not os.path.exists(pasta):
            return
        
        # Obter configuração do tipo de documento
        config_doc = TIPOS_DOCUMENTO.get(tipo_documento)
        if not config_doc:
            return
        
        prefixo = config_doc.get('prefix', '')
        formatar = config_doc.get('formatar', True)
        
        # Listar todos os arquivos .tif/.tiff
        arquivos = [f for f in os.listdir(pasta) if f.lower().endswith(('.tif', '.tiff'))]
        
        if not arquivos:
            self.adicionar_log("✓ Nenhum arquivo para verificar", 'info')
            return
        
        # Analisar padrões dos arquivos
        padroes = {
            'com_prefixo_8_digitos': [],      # Ex: Digitalizar00012345.tif
            'sem_prefixo_8_digitos': [],      # Ex: 00012345.tif
            'com_prefixo_sem_formato': [],    # Ex: Digitalizar12345.tif
            'sem_prefixo_sem_formato': [],    # Ex: 12345.tif
            'fora_padrao': []                 # Não segue nenhum padrão esperado
        }
        
        for arquivo in arquivos:
            nome_sem_ext = os.path.splitext(arquivo)[0]
            
            # Verificar se tem o prefixo esperado
            tem_prefixo = nome_sem_ext.startswith(prefixo) if prefixo else True
            
            if tem_prefixo:
                # Remove o prefixo para analisar o número
                numero_parte = nome_sem_ext[len(prefixo):] if prefixo else nome_sem_ext
                
                # Verifica se é numérico
                if numero_parte.isdigit():
                    # Verifica se tem 8 dígitos (formatado)
                    if len(numero_parte) == 8:
                        if prefixo:
                            padroes['com_prefixo_8_digitos'].append(arquivo)
                        else:
                            padroes['sem_prefixo_8_digitos'].append(arquivo)
                    else:
                        if prefixo:
                            padroes['com_prefixo_sem_formato'].append(arquivo)
                        else:
                            padroes['sem_prefixo_sem_formato'].append(arquivo)
                else:
                    padroes['fora_padrao'].append(arquivo)
            else:
                padroes['fora_padrao'].append(arquivo)
        
        # Determinar o padrão majoritário
        # Prioridade: prefixo + 8 dígitos > sem prefixo + 8 dígitos > outros
        contagens = {
            'com_prefixo_8_digitos': len(padroes['com_prefixo_8_digitos']),
            'sem_prefixo_8_digitos': len(padroes['sem_prefixo_8_digitos']),
            'com_prefixo_sem_formato': len(padroes['com_prefixo_sem_formato']),
            'sem_prefixo_sem_formato': len(padroes['sem_prefixo_sem_formato'])
        }
        
        # Encontra o padrão mais comum (excluindo fora_padrao)
        if any(contagens.values()):
            padrao_majoritario = max(contagens, key=contagens.get)
            
            self.adicionar_log(f"📊 Análise de padrões:", 'info')
            for padrao_nome, qtd in contagens.items():
                if qtd > 0:
                    marcador = "✓" if padrao_nome == padrao_majoritario else " "
                    self.adicionar_log(f"   {marcador} {padrao_nome.replace('_', ' ')}: {qtd} arquivo(s)", 'info')
            
            self.adicionar_log(f"✓ Padrão majoritário: {padrao_majoritario.replace('_', ' ')}", 'sucesso')
            
            # Mover arquivos fora do padrão majoritário
            movidos = 0
            arquivos_mover = []
            
            # Adiciona arquivos que não seguem o padrão majoritário
            for padrao_nome, lista_arquivos in padroes.items():
                if padrao_nome != padrao_majoritario and padrao_nome != 'fora_padrao':
                    arquivos_mover.extend(lista_arquivos)
            
            # Sempre move arquivos completamente fora do padrão
            arquivos_mover.extend(padroes['fora_padrao'])
            
            if arquivos_mover:
                self.adicionar_log(f"\n⚠️ Movendo {len(arquivos_mover)} arquivo(s) fora do padrão...", 'aviso')
                
                for arquivo in arquivos_mover:
                    try:
                        caminho_origem = os.path.join(pasta, arquivo)
                        destino = os.path.join(PASTA_DUPLICADOS, arquivo)
                        
                        # Evita sobrescrever arquivos existentes
                        if os.path.exists(destino):
                            nome_base, ext = os.path.splitext(arquivo)
                            contador = 1
                            while os.path.exists(os.path.join(PASTA_DUPLICADOS, f"{nome_base}_padrao_{contador}{ext}")):
                                contador += 1
                            destino = os.path.join(PASTA_DUPLICADOS, f"{nome_base}_padrao_{contador}{ext}")
                        
                        shutil.move(caminho_origem, destino)
                        movidos += 1
                        self.adicionar_log(f"   📦 Fora do padrão: {arquivo}", 'aviso')
                        
                    except Exception as e:
                        self.adicionar_log(f"   ✗ Erro ao mover {arquivo}: {str(e)}", 'erro')
                
                if movidos > 0:
                    self.adicionar_log(f"✅ {movidos} arquivo(s) movido(s) para duplicados (fora do padrão)", 'sucesso')
            else:
                self.adicionar_log("✓ Todos os arquivos seguem o padrão majoritário", 'sucesso')
        else:
            # Todos os arquivos estão fora do padrão
            self.adicionar_log("⚠️ Nenhum padrão válido encontrado nos arquivos", 'aviso')
            
            if padroes['fora_padrao']:
                self.adicionar_log(f"⚠️ {len(padroes['fora_padrao'])} arquivo(s) completamente fora do padrão", 'aviso')
                self.adicionar_log("💡 Verifique manualmente os arquivos na pasta de duplicados", 'info')
    
    def registrar_falha(self, nome_arquivo, motivo):
        try:
            with open(ARQUIVO_RELATORIO, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                f.write("=" * 80 + "\n")
                f.write(f"Data/Hora: {timestamp}\n")
                f.write(f"Arquivo: {nome_arquivo}\n")
                f.write(f"Motivo: {motivo}\n")
                f.write(f"Status: Arquivo mantido na pasta original\n")
                f.write("=" * 80 + "\n\n")
        except Exception as e:
            self.adicionar_log(f"❌ Erro ao gravar relatório: {str(e)}", 'erro')
    
    def finalizar_processamento(self):
        self.processando = False
        self.interromper = False
        self.api_client = None
        
        def restaurar():
            self.btn_iniciar.config(state='normal')
            self.btn_interromper.config(state='disabled')
            self.btn_selecionar.config(state='normal')
            self.entry_pasta.config(state='normal')
            self.combo_tipo.config(state='readonly')
            self.combo_modelo.config(state='readonly')
            self.combo_api.config(state='readonly')
            self.on_tipo_documento_selecionado()
        
        self.parent.after(0, restaurar)