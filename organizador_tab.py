"""
Aba do Organizador de Arquivos
Organiza arquivos .tif e .tiff em pastas por lotes de milhares
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import os
import shutil
from datetime import datetime
import threading
import math
from PIL import Image, TiffTags
import tempfile

# Desabilitar limite de pixels do Pillow
Image.MAX_IMAGE_PIXELS = None

# Constantes das Tags TIFF
TAG_PHOTOMETRIC = 262
TAG_RESOLUTION_UNIT = 296
TAG_COMPRESSION = 259
TAG_X_RESOLUTION = 282
TAG_Y_RESOLUTION = 283
TAG_IMAGE_WIDTH = 256
TAG_IMAGE_LENGTH = 257

# Caminho do arquivo TIFF de referência (aceito) para Matrículas
CAMINHO_ARQUIVO_REFERENCIA_MATRICULA = r"C:\Users\Usuario\Documents\Wallace\Scripts\Projetos\ScriptDigitalização\ArquivoMatriculaAceito"

# Configurações do Organizador
TIPOS_DOCUMENTO_ORG = {
    "Pedido De Certidão": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Pedido de Certidão)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Recibo Definitivo De Registro": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Registro)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Recibo Definitivo de Certidão": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Recibo Certidão)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Nota De Devolução": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Devolução)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Cancelamento Prenotação": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Cancelamento Prenotação)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Matricula": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\matriculas",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Pedido de Certidão Protesto": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Pedido de Certidão Protesto)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "lotes"
    },
    "Devolução Protesto": {
        "origem": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Pronto para a separação(Devolucao_Protesto)",
        "destino": r"C:\Users\Usuario\Desktop\Pronto_Para_Separacao\PASSAR PARA SERVIDOR",
        "tipo_separacao": "data"
    }
}

CAMINHO_RELATORIO_ORG = r"C:\Users\Usuario\Documents\Wallace\Scripts\Projetos\script_separar\relatorio"


class OrganizadorTab:
    def __init__(self, parent, cores):
        self.parent = parent
        self.cores = cores
        
        # Variáveis
        self.tipo_documento = tk.StringVar()
        self.processando = False
        self.interromper = False
        self.arquivos_movidos = {}
        self.thread_processamento = None
        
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
        
        # Função de scroll específica
        def on_wheel(e):
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)) if os.name == 'nt' else int(-1 * e.delta), "units")
        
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
        
        tk.Label(header_left, text="Bem-vindo ao Organizador", bg=self.cores['fundo'],
                 fg=self.cores['texto_secundario'], font=('Segoe UI', 11)).pack(anchor='w')
        tk.Label(header_left, text="Organize por lotes de milhares", bg=self.cores['fundo'],
                 fg=self.cores['texto_primario'], font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        
        # Card 1: Tipo de Documento
        card1_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card1_container.pack(fill='x', pady=(0, 20))
        
        card1 = self.criar_card_premium(card1_container, "📋 Tipo de Documento", 
                                        "Selecione o tipo para organizar")
        
        self.combo_tipo = ttk.Combobox(card1, textvariable=self.tipo_documento,
                                       values=list(TIPOS_DOCUMENTO_ORG.keys()),
                                       state='readonly', font=('Segoe UI', 10))
        self.combo_tipo.pack(fill='x', ipady=8, pady=(0, 12))
        if TIPOS_DOCUMENTO_ORG:
            self.combo_tipo.current(0)
        
        # Card 2: Informações
        card2_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card2_container.pack(fill='x', pady=(0, 20))
        
        card2 = self.criar_card_premium(card2_container, "ℹ️ Como Funciona", 
                                        "Sistema de organização automática")
        
        info_text = tk.Text(card2, height=6, wrap=tk.WORD, bg=self.cores['fundo_input'],
                           fg=self.cores['texto_primario'], relief='flat', bd=0,
                           font=('Segoe UI', 9), padx=10, pady=10)
        info_text.pack(fill='x')
        
        info_content = """• Organiza arquivos .tif e .tiff por lotes de milhares
• Padrão 1: Arquivos com 8 dígitos (ex: 00123456.tif)
• Padrão 2: Arquivos "Digitalizar" (ex: Digitalizar23255.tif)
• Cria pastas automaticamente (ex: 46000, 47000, etc.)
• Arquivos são arredondados para o próximo milhar superior
• Exemplo: arquivo 45788 vai para pasta 46000"""
        
        info_text.insert('1.0', info_content)
        info_text.config(state='disabled')
        
        # Grid de Controles e Progresso
        grid_row = tk.Frame(main_content, bg=self.cores['fundo'])
        grid_row.pack(fill='x', pady=(0, 20))
        
        left_frame = tk.Frame(grid_row, bg=self.cores['fundo'])
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        card_controles = self.criar_card_premium(left_frame, "⚡ Controles", "Inicie ou pare")
        
        self.btn_iniciar = self.criar_botao_moderno(card_controles, "▶️ INICIAR",
                                                   self.iniciar_processamento,
                                                   self.cores['verde_corp'], '#ffffff', 
                                                   self.cores['verde_hover'], height=50)
        self.btn_iniciar.pack(fill='x', pady=(0, 10))
        
        self.btn_interromper = self.criar_botao_moderno(card_controles, "⏹️ PARAR",
                                                       self.interromper_processamento,
                                                       self.cores['vermelho_corp'], '#ffffff', 
                                                       self.cores['vermelho_hover'], height=50)
        self.btn_interromper.pack(fill='x')
        self.btn_interromper.config(state='disabled')
        
        right_frame = tk.Frame(grid_row, bg=self.cores['fundo'])
        right_frame.pack(side='left', fill='both', expand=True, padx=(10, 0))
        
        card_progress = self.criar_card_premium(right_frame, "📊 Progresso", "Acompanhe")
        
        progress_display = tk.Frame(card_progress, bg='#ffffff')
        progress_display.pack(fill='both', expand=True, pady=10)
        
        self.label_progresso = tk.Label(progress_display, text="0%", bg='#ffffff',
                                        fg=self.cores['azul_corp'], font=('Segoe UI', 32, 'bold'))
        self.label_progresso.pack(pady=10)
        
        self.label_progresso_texto = tk.Label(progress_display, text="Aguardando início", 
                                              bg='#ffffff', fg=self.cores['texto_secundario'], 
                                              font=('Segoe UI', 10))
        self.label_progresso_texto.pack()
        
        self.progressbar = ttk.Progressbar(card_progress, orient='horizontal', mode='determinate')
        self.progressbar.pack(fill='x', pady=(10, 0))
        
        # Card Log
        card_log_container = tk.Frame(main_content, bg=self.cores['fundo'])
        card_log_container.pack(fill='both', expand=True)
        
        card_log = self.criar_card_premium(card_log_container, "📝 Log de Operações", 
                                           "Histórico em tempo real")
        
        self.log_area = scrolledtext.ScrolledText(card_log, height=12, wrap=tk.WORD,
                                                  font=('Consolas', 9), bg=self.cores['fundo_input'],
                                                  fg=self.cores['texto_primario'], relief='flat', bd=0,
                                                  padx=12, pady=12, state='disabled')
        self.log_area.pack(fill='both', expand=True)
        
        self.log_area.tag_config('sucesso', foreground=self.cores['verde_corp'], 
                                font=('Consolas', 9, 'bold'))
        self.log_area.tag_config('erro', foreground=self.cores['vermelho_corp'], 
                                font=('Consolas', 9, 'bold'))
        self.log_area.tag_config('info', foreground=self.cores['azul_corp'])
        self.log_area.tag_config('aviso', foreground='#b8860b')
        self.log_area.tag_config('timestamp', foreground='#9ca3af', font=('Consolas', 8))
        
        # Log inicial
        self.adicionar_log("=" * 60, 'info')
        self.adicionar_log("🚀 Organizador de Arquivos Pronto", 'sucesso')
        self.adicionar_log("📋 Selecione o tipo de documento para começar", 'info')
        self.adicionar_log("=" * 60, 'info')
    
    def criar_card_premium(self, parent, titulo, subtitulo):
        shadow = tk.Frame(parent, bg=self.cores['sombra_card'])
        shadow.pack(fill='x', expand=True, padx=(0, 2), pady=(0, 2))
        
        card = tk.Frame(shadow, bg='#ffffff', relief='solid', bd=1, highlightthickness=0)
        card.config(highlightbackground=self.cores['borda_card'], 
                   highlightcolor=self.cores['borda_card'])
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
            self.progressbar['value'] = (atual / total * 100) if total > 0 else 0
            self.progressbar['maximum'] = 100
            perc = int((atual / total * 100)) if total > 0 else 0
            self.label_progresso.config(text=f"{perc}%")
            self.label_progresso_texto.config(text=f"{atual}/{total} arquivos")
        self.parent.after(0, atualizar)
    
    def calcular_pasta_destino(self, numero_arquivo):
        """Arredonda para o próximo milhar superior"""
        return math.ceil(numero_arquivo / 1000) * 1000
    
    def extrair_numero_arquivo(self, nome_arquivo):
        """Extrai número de padrão 1 (8 dígitos) ou padrão 2 (Digitalizar)"""
        try:
            nome_sem_extensao = os.path.splitext(nome_arquivo)[0]

            # Padrão Digitalizar
            if nome_sem_extensao.lower().startswith('digitalizar'):
                numero_str = nome_sem_extensao[len('digitalizar'):]
                if numero_str.isdigit():
                    return int(numero_str)

            # Padrão 8 dígitos
            if len(nome_sem_extensao) == 8 and nome_sem_extensao.isdigit():
                return int(nome_sem_extensao)

            return None
        except:
            return None

    def extrair_data_arquivo(self, nome_arquivo):
        """Extrai data do nome do arquivo no formato AAAAMMDD"""
        try:
            nome_sem_extensao = os.path.splitext(nome_arquivo)[0]

            # Padrão AAAAMMDD (8 dígitos representando data)
            if len(nome_sem_extensao) == 8 and nome_sem_extensao.isdigit():
                # Valida se é uma data válida
                ano = nome_sem_extensao[:4]
                mes = nome_sem_extensao[4:6]
                dia = nome_sem_extensao[6:8]

                # Validação básica
                if 1900 <= int(ano) <= 2100 and 1 <= int(mes) <= 12 and 1 <= int(dia) <= 31:
                    return nome_sem_extensao  # Retorna como string AAAAMMDD

            return None
        except:
            return None
    
    def corrigir_tiff_matricula(self, caminho_arquivo):
        """
        Corrige arquivo TIFF de Matrícula usando arquivo de referência.
        Replica exatamente a estrutura do arquivo aceito.
        Retorna True se sucesso, False se erro.
        """
        temp_file = None
        try:
            # 1. Verificar se arquivo de referência existe
            if not os.path.exists(CAMINHO_ARQUIVO_REFERENCIA_MATRICULA):
                self.adicionar_log(f"⚠️ Pasta de referência não encontrada: {CAMINHO_ARQUIVO_REFERENCIA_MATRICULA}", 'aviso')
                return False
            
            # 2. Procurar arquivo de referência na pasta
            arquivo_referencia = None
            for arquivo in os.listdir(CAMINHO_ARQUIVO_REFERENCIA_MATRICULA):
                if arquivo.lower().endswith(('.tif', '.tiff')):
                    arquivo_referencia = os.path.join(CAMINHO_ARQUIVO_REFERENCIA_MATRICULA, arquivo)
                    break
            
            if not arquivo_referencia:
                self.adicionar_log(f"⚠️ Nenhum arquivo .tif/.tiff encontrado na pasta de referência", 'aviso')
                return False
            
            # 3. Obter todas as tags do arquivo de referência
            tiffinfo = {}
            with Image.open(arquivo_referencia) as good_img:
                for tag, value in good_img.tag_v2.items():
                    # Ignorar apenas tags que o Pillow define automaticamente
                    if tag not in [TAG_IMAGE_WIDTH, TAG_IMAGE_LENGTH, TAG_COMPRESSION, TAG_PHOTOMETRIC]:
                        tiffinfo[tag] = value
                
                # FORÇAR as tags críticas
                tiffinfo[TAG_PHOTOMETRIC] = 0  # WhiteIsZero (como aceito.tif)
                
                # Garantir resolução 200 DPI
                if TAG_X_RESOLUTION not in tiffinfo:
                    tiffinfo[TAG_X_RESOLUTION] = 200.0
                if TAG_Y_RESOLUTION not in tiffinfo:
                    tiffinfo[TAG_Y_RESOLUTION] = 200.0
                if TAG_RESOLUTION_UNIT not in tiffinfo:
                    tiffinfo[TAG_RESOLUTION_UNIT] = 2  # inches
            
            # 4. Processar o arquivo problemático
            img_final = None
            with Image.open(caminho_arquivo) as bad_img:
                # Converter para 1-bit P&B
                img_1bit = bad_img.convert('1', dither=Image.NONE)
                
                # NÃO INVERTER! Apenas copiar como está
                img_final = img_1bit.copy()
            
            # 5. Criar arquivo temporário
            temp_fd, temp_file = tempfile.mkstemp(suffix='.tif')
            os.close(temp_fd)
            
            # 6. Salvar no temporário
            img_final.save(
                temp_file,
                format="TIFF",
                compression="group4",
                tiffinfo=tiffinfo
            )
            
            img_final = None
            
            # 7. Substituir arquivo original pelo corrigido
            if os.path.exists(caminho_arquivo):
                os.remove(caminho_arquivo)
            shutil.copy2(temp_file, caminho_arquivo)
            os.remove(temp_file)
            temp_file = None
            
            return True
            
        except Exception as e:
            self.adicionar_log(f"✗ Erro ao corrigir TIFF: {str(e)}", 'erro')
            return False
        finally:
            if temp_file and os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except:
                    pass
    
    def listar_arquivos_validos(self, pasta_origem, tipo_separacao="lotes"):
        """Lista arquivos .tif e .tiff válidos"""
        arquivos_validos = []

        if not os.path.exists(pasta_origem):
            raise FileNotFoundError(f"Pasta não encontrada: {pasta_origem}")

        for arquivo in os.listdir(pasta_origem):
            if arquivo.lower().endswith(('.tif', '.tiff')):
                caminho_completo = os.path.join(pasta_origem, arquivo)

                if tipo_separacao == "data":
                    # Separação por data
                    data = self.extrair_data_arquivo(arquivo)
                    if data is not None:
                        arquivos_validos.append((caminho_completo, data, arquivo))
                else:
                    # Separação por lotes (padrão)
                    numero = self.extrair_numero_arquivo(arquivo)
                    if numero is not None:
                        arquivos_validos.append((caminho_completo, numero, arquivo))

        return arquivos_validos
    
    def iniciar_processamento(self):
        if self.processando: return
        
        tipo_documento = self.tipo_documento.get()
        if not tipo_documento:
            messagebox.showwarning("Aviso", "Selecione um tipo de documento.")
            return
        
        self.processando = True
        self.interromper = False
        self.btn_iniciar.config(state='disabled')
        self.btn_interromper.config(state='normal')
        self.combo_tipo.config(state='disabled')
        self.progressbar['value'] = 0
        
        self.thread_processamento = threading.Thread(
            target=self.processar_arquivos,
            args=(tipo_documento,),
            daemon=True
        )
        self.thread_processamento.start()
    
    def interromper_processamento(self):
        self.interromper = True
        self.adicionar_log("⏸️ Interrompendo...", 'aviso')
        self.btn_interromper.config(state='disabled')
    
    def processar_arquivos(self, tipo_documento):
        self.arquivos_movidos = {}

        try:
            config = TIPOS_DOCUMENTO_ORG[tipo_documento]
            pasta_origem = config["origem"]
            pasta_base_destino = config["destino"]
            tipo_separacao = config.get("tipo_separacao", "lotes")

            self.adicionar_log("=" * 60, 'info')
            self.adicionar_log(f"⚡ Iniciando: {tipo_documento}", 'sucesso')
            self.adicionar_log(f"📁 Origem: {os.path.basename(pasta_origem)}", 'info')
            self.adicionar_log(f"📁 Destino: {os.path.basename(pasta_base_destino)}", 'info')
            self.adicionar_log(f"🔖 Tipo de separação: {tipo_separacao}", 'info')
            self.adicionar_log("=" * 60, 'info')

            arquivos = self.listar_arquivos_validos(pasta_origem, tipo_separacao)
            total = len(arquivos)

            if total == 0:
                self.adicionar_log("⚠️ Nenhum arquivo válido encontrado", 'aviso')
                self.finalizar_processamento()
                return

            self.adicionar_log(f"📄 Total de arquivos: {total}", 'info')

            for indice, (caminho_origem, valor, nome_arquivo) in enumerate(arquivos, 1):
                if self.interromper:
                    self.adicionar_log("\n⚠️ Interrompido pelo usuário!", 'aviso')
                    break

                try:
                    # ✨ CORREÇÃO AUTOMÁTICA PARA MATRÍCULAS ✨
                    if tipo_documento == "Matricula":
                        self.adicionar_log(f"🔧 Corrigindo TIFF: {nome_arquivo}...", 'info')
                        sucesso = self.corrigir_tiff_matricula(caminho_origem)
                        if sucesso:
                            self.adicionar_log(f"✓ TIFF corrigido com sucesso!", 'sucesso')
                        else:
                            self.adicionar_log(f"⚠️ Não foi possível corrigir TIFF, continuando...", 'aviso')

                    # Determina pasta destino baseado no tipo de separação
                    if tipo_separacao == "data":
                        # Separação por data: pasta com nome do arquivo (sem extensão)
                        nome_pasta_destino = valor  # valor já é a data AAAAMMDD
                    else:
                        # Separação por lotes: calcula pasta de 1000 em 1000
                        numero_pasta = self.calcular_pasta_destino(valor)
                        nome_pasta_destino = f"{numero_pasta:08d}"

                    caminho_pasta_destino = os.path.join(pasta_base_destino, nome_pasta_destino)

                    # Cria pasta se necessário
                    if not os.path.exists(caminho_pasta_destino):
                        os.makedirs(caminho_pasta_destino)
                        self.adicionar_log(f"✓ Pasta criada: {nome_pasta_destino}", 'sucesso')

                    # Move arquivo
                    caminho_destino = os.path.join(caminho_pasta_destino, nome_arquivo)
                    shutil.move(caminho_origem, caminho_destino)

                    # Contador
                    if nome_pasta_destino not in self.arquivos_movidos:
                        self.arquivos_movidos[nome_pasta_destino] = 0
                    self.arquivos_movidos[nome_pasta_destino] += 1

                    self.adicionar_log(f"✓ [{indice}/{total}] {nome_arquivo} → {nome_pasta_destino}",
                                     'sucesso')
                    self.atualizar_progresso(indice, total)

                except Exception as e:
                    self.adicionar_log(f"✗ Erro em {nome_arquivo}: {str(e)}", 'erro')

            if not self.interromper:
                self.adicionar_log("=" * 60, 'info')
                self.adicionar_log("✓ Processamento concluído!", 'sucesso')
                self.adicionar_log("=" * 60, 'info')

                # Gera relatório
                self.gerar_relatorio(tipo_documento, pasta_base_destino)
                self.adicionar_log(f"✓ Relatório gerado!", 'sucesso')

        except FileNotFoundError as e:
            self.adicionar_log(f"✗ {str(e)}", 'erro')
        except Exception as e:
            self.adicionar_log(f"✗ Erro: {str(e)}", 'erro')
        finally:
            self.finalizar_processamento()
    
    def gerar_relatorio(self, tipo_documento, pasta_base_destino):
        """Gera relatório da operação"""
        try:
            if not os.path.exists(CAMINHO_RELATORIO_ORG):
                os.makedirs(CAMINHO_RELATORIO_ORG)
            
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            nome_relatorio = f"Relatorio_{timestamp}.txt"
            caminho_relatorio = os.path.join(CAMINHO_RELATORIO_ORG, nome_relatorio)
            
            total_movidos = sum(self.arquivos_movidos.values())
            
            with open(caminho_relatorio, 'w', encoding='utf-8') as f:
                f.write("-" * 60 + "\n")
                f.write("RELATÓRIO DE ORGANIZAÇÃO DE ARQUIVOS\n")
                f.write("-" * 60 + "\n")
                f.write(f"Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
                f.write(f"Documento: {tipo_documento}\n\n")
                f.write("Resumo:\n")
                
                for pasta in sorted(self.arquivos_movidos.keys()):
                    quantidade = self.arquivos_movidos[pasta]
                    f.write(f"- {quantidade} arquivo(s) → pasta {pasta}\n")
                
                f.write(f"\nTotal: {total_movidos} arquivos\n")
                f.write("-" * 60 + "\n")
                
        except Exception as e:
            self.adicionar_log(f"✗ Erro ao gerar relatório: {str(e)}", 'erro')
    
    def finalizar_processamento(self):
        self.processando = False
        self.interromper = False
        
        def restaurar():
            self.btn_iniciar.config(state='normal')
            self.btn_interromper.config(state='disabled')
            self.combo_tipo.config(state='readonly')
        
        self.parent.after(0, restaurar)