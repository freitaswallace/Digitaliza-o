"""
Sistema Unificado de Processamento de Documentos - Design Premium Inovador
Interface Moderna com Sistema de Abas | Tema Branco Premium (Versão Corporativa)
===================================================================================
Combina: Separador Inteligente + Renomeador Automático
Dependências: pip install Pillow requests pdf2image
"""

import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import os
import time
import requests
import json
import base64
from PIL import Image, ImageTk
import shutil
from datetime import datetime
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import gc
from io import BytesIO
import warnings
import uuid
import stat
import re

warnings.filterwarnings('ignore')

# ==================== CONFIGURAÇÕES GLOBAIS ====================
# APIs
GEMINI_API_KEY = 'AIzaSyB5AGnQpb079CMz2nEGGV_O91Gy66z-E_c'
MODELO_GEMINI = 'gemini-2.5-flash-lite'
API_KEYS = ['AIzaSyB5AGnQpb079CMz2nEGGV_O91Gy66z-E_c']
MODELOS_DISPONIVEIS = {'Gemini 2.5 Flash Lite': 'gemini-2.5-flash-lite'}

MAX_WORKERS = 20
GENERATION_CONFIG = {'temperature': 0.1, 'topP': 1.0, 'topK': 1, 'maxOutputTokens': 50}

# ==================== CONFIGURAÇÕES DO SEPARADOR ====================
TIPOS_DOCUMENTOS = {
    'Recibo definitivo de certidão': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Recibo_Certidao)',
    'Recibo Definitivo De Registro': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Registro)',
    'Pedido de Certidão': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Pedido_Certidao)',
    'Nota de Devolução': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Devolucao)',
    'Recibo de cancelamento de prenotação': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Cancelamento_Prenotacao)',
    'Recibo De Registro De Título': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Recibo_Registro_Titulo)',
    'Devolução Protesto': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Devolucao_Protesto)',
    'Pedido de Certidão Protesto': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Pedido de Certidão Protesto)'
}

PASTA_NAO_CLASSIFICADOS = r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Nao_Classificados)'
PASTAS_DESTINO_CLEANUP = list(TIPOS_DOCUMENTOS.values()) + [PASTA_NAO_CLASSIFICADOS]

PROMPT_CLASSIFICACAO = """Analise esta imagem de documento e identifique o tipo de documento.
Procure na parte superior central do documento (logo abaixo do topo) por títulos ou cabeçalhos que identifiquem o tipo.
Os tipos possíveis são:
1. "Recibo definitivo de certidão" - Recibo de certidão emitida
2. "Recibo Definitivo De Registro" - Recibo de registro de imóvel
3. "Pedido de Certidão" - Solicitação de certidão
4. "Nota de Devolução" - Documento de devolução
5. "Recibo de cancelamento de prenotação" - Cancelamento de prenotação
6. "Recibo De Registro De Título" - Recibo que certifica protocolo de registro de título

IMPORTANTE: 
- Retorne APENAS o nome exato do tipo como listado acima
- Se não conseguir identificar com certeza, retorne "NÃO IDENTIFICADO"
- Não adicione explicações, apenas o tipo do documento"""

# ==================== CONFIGURAÇÕES DO RENOMEADOR ====================
PASTA_PROCESSADAS = r'C:\Users\Usuario\Desktop\Pronto_Para_Separacao\Tratamento'
PASTA_RELATORIO = os.path.join(
    os.path.expanduser('~'), 'OneDrive', 'Documents', 'WF', 'Projetos', 
    'Projetos', 'script_rem_com_IA_local', 'relatorio'
)
PASTA_DUPLICADOS = r'C:\Users\Usuario\Desktop\Pronto_Para_Separacao\duplicados'

PASTAS_DESTINO_RENOMEADOR = {
    'processadas': PASTA_PROCESSADAS,
    'relatorio': PASTA_RELATORIO
}

ARQUIVO_RELATORIO = os.path.join(PASTA_RELATORIO, 'Relatorio_de_Falhas.txt')

CAMINHOS_FIXOS = {
    'Recibo definitivo de certidão': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Recibo_Certidao)',
    'Recibo Definitivo De Registro': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Registro)',
    'Pedido de Certidão': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Pedido_Certidao)',
    'Nota de Devolução': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Devolucao)',
    'Recibo de cancelamento de prenotação': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Cancelamento_Prenotacao)',
    'Matrícula': r'C:\Users\Usuario\Desktop\Trabalhando\matricula',
    'Recibo De Registro De Título': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Recibo_Registro_Titulo)',
    'Devolução Protesto': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Devolucao_Protesto)',
    'Pedido de Certidão Protesto': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Pedido de Certidão Protesto)'
}

PASTAS_MONITORADAS = {
    'Devolução': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Devolucao)',
    'Pedido Certidão': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Pedido_Certidao)',
    'Recibo Certidão': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Recibo_Certidao)',
    'Recibo Registro': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Registro)',
    'Cancelamento': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Cancelamento_Prenotacao)',
    'Registro Título': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Recibo_Registro_Titulo)',
    'Devolução Protesto': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Devolucao_Protesto)',
    'Pedido Cert. Protesto': r'C:\Users\Usuario\Desktop\Trabalhando\Trabalhando_(Pedido de Certidão Protesto)'
}

TIPOS_DOCUMENTO = {
    'Recibo definitivo de certidão': {
        'prompt': 'Analise a imagem deste documento e localize o texto "PEDIDO N°:" ou "PEDIDO Nº:" no canto superior direito. Extraia APENAS o número que segue esse texto, sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar o padrão "PEDIDO N°:" no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    },
    'Recibo Definitivo De Registro': {
        'prompt': 'Analise a imagem deste documento e localize o texto "PRENOTAÇÃO N°:" ou "PRENOTAÇÃO Nº:" no canto superior direito. Extraia APENAS o número que segue esse texto, sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar o padrão "PRENOTAÇÃO N°:" no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    },
    'Pedido de Certidão': {
        'prompt': 'Analise a imagem deste documento e localize o texto "Protocolo n°:" ou "Protocolo nº:" no canto superior direito. Extraia APENAS o número que segue esse texto, sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar o padrão "Protocolo n°:" no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    },
    'Nota de Devolução': {
        'prompt': 'Analise a imagem deste documento e localize o texto "Nota Dev. n°:" ou "Nota Dev. nº:" no canto superior direito. ExtraIA APENAS o número que segue esse texto, sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar o padrão "Nota Dev. n°:" no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    },
    'Recibo de cancelamento de prenotação': {
        'prompt': 'Analise a imagem deste documento e localize o texto "PRENOTAÇÃO N°:" ou "PRENOTAÇÃO Nº:" no canto superior direito. Extraia APENAS o número que segue esse texto, sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar o padrão "PRENOTAÇÃO N°:" no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    },
    'Matrícula': {
        'prompt': 'Analise a imagem deste documento e localize o texto "MATRICULA". Extraia APENAS o número que está imediatamente abaixo desse texto, ignorando qualquer outro texto. Retorne somente os dígitos numéricos. Se não encontrar o padrão ou o número, retorne exatamente a palavra "FALHA".',
        'prefix': 'Digitalizar',
        'formatar': False
    },
    'Recibo De Registro De Título': {
        'prompt': 'Analise a imagem deste documento e localize a frase que contém "protocolado sob n°" ou "protocolado sob nº". Por exemplo: "Certifico que o presente título foi protocolado sob n° 197578". Extraia APENAS o número que vem após "protocolado sob n°", sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar essa frase no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    },
    'Devolução Protesto': {
        'prompt': 'Analise a imagem deste documento e localize o texto "Recepção: " seguido de uma data. Extraia APENAS a data no formato DD/MM/AAAA que segue esse texto. Retorne somente a data exatamente como aparece (DD/MM/AAAA). Se não encontrar o padrão "Recepção: " seguido de uma data no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': False,
        'tipo_dado': 'data'
    },
    'Pedido de Certidão Protesto': {
        'prompt': 'Analise a imagem deste documento e localize o texto "PEDIDO DE CERTIDÃO N°" ou "PEDIDO DE CERTIDÃO Nº". Extraia APENAS o número que segue esse texto, sem espaços, pontos ou outros caracteres. Retorne somente os dígitos numéricos. Se não encontrar o padrão "PEDIDO DE CERTIDÃO N°" no documento, retorne exatamente a palavra "FALHA".',
        'prefix': '',
        'formatar': True
    }
}

TAMANHO_PADRAO = 8


# ==================== CLASSES DE SUPORTE ====================
class RenomeadorUUID:
    def __init__(self, log_func):
        self.adicionar_log = log_func
        
    def is_hidden(self, filepath):
        try:
            if os.path.basename(filepath).startswith('.'): return True
            if os.name == 'nt':
                attrs = os.stat(filepath).st_file_attributes
                if attrs & stat.FILE_ATTRIBUTE_HIDDEN: return True
        except: pass
        return False

    def renomear_arquivos(self, pastas_para_renomear):
        total_renomeado = 0
        for destino_folder in pastas_para_renomear:
            if not os.path.isdir(destino_folder): continue
            try:
                for dirpath, dirnames, filenames in os.walk(destino_folder):
                    dirnames[:] = [d for d in dirnames if not self.is_hidden(os.path.join(dirpath, d)) and d not in ["_ZIPS_ARQUIVADOS"]]
                    for filename in filenames:
                        if not filename.lower().endswith(('.tiff', '.tif', '.pdf')): continue
                        old_path = os.path.join(dirpath, filename)
                        _, ext = os.path.splitext(filename)
                        new_path = os.path.join(dirpath, f"{uuid.uuid4()}{ext}")
                        os.rename(old_path, new_path)
                        total_renomeado += 1
            except: pass
        return total_renomeado


class GeminiAPIClient:
    def __init__(self, api_key, model_name):
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        self.rate_limit_wait = 0

    def preparar_imagem(self, caminho_arquivo):
        extensao = os.path.splitext(caminho_arquivo)[1].lower()
        if extensao == '.pdf':
            from pdf2image import convert_from_path
            imagens = convert_from_path(caminho_arquivo, first_page=1, last_page=1, dpi=150)
            img = imagens[0] if imagens else None
        else:
            img = Image.open(caminho_arquivo)
        if img:
            if img.mode != 'RGB': img = img.convert('RGB')
            if max(img.size) > 1024: img.thumbnail((1024, 1024), Image.LANCZOS)
            buffer = BytesIO()
            img.save(buffer, format='JPEG', quality=70)
            buffer.seek(0)
            return base64.b64encode(buffer.read()).decode('utf-8')
        raise Exception("Falha ao processar imagem.")

    def classificar_documento(self, caminho_arquivo):
        if self.rate_limit_wait > 0: time.sleep(self.rate_limit_wait)
        image_base64 = self.preparar_imagem(caminho_arquivo)
        payload = {
            "contents": [{"parts": [{"text": PROMPT_CLASSIFICACAO}, {"inline_data": {"mime_type": "image/jpeg", "data": image_base64}}]}],
            "generationConfig": GENERATION_CONFIG
        }
        url = f"{self.base_url}?key={self.api_key}"
        response = requests.post(url, headers={"Content-Type": "application/json"}, json=payload, timeout=30)
        if response.status_code == 429:
            self.rate_limit_wait = 60
            raise Exception("RATE_LIMIT")
        if response.status_code != 200:
            raise Exception(f"Erro na API: {response.status_code}")
        self.rate_limit_wait = 0
        return response.json()['candidates'][0]['content']['parts'][0]['text'].strip()

    def generate_content(self, prompt, image_path, generation_config):
        if self.rate_limit_wait > 0: time.sleep(self.rate_limit_wait)
        image_base64 = self.preparar_imagem(image_path)
        payload = {
            "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": image_base64}}]}],
            "generationConfig": generation_config
        }
        url = f"{self.base_url}?key={self.api_key}"
        response = requests.post(url, headers={"Content-Type": "application/json"}, json=payload, timeout=30)
        if response.status_code == 429:
            self.rate_limit_wait = 60
            raise Exception("RATE_LIMIT")
        if response.status_code != 200:
            raise Exception(f"Erro na API: {response.status_code}")
        self.rate_limit_wait = 0
        return response.json()['candidates'][0]['content']['parts'][0]['text'].strip()


def formatar_numero_com_zeros(numero_str, tamanho=TAMANHO_PADRAO):
    return numero_str.zfill(tamanho)


# ==================== APLICAÇÃO PRINCIPAL ====================
class SistemaUnificado:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema Unificado de Processamento de Documentos")
        self.root.geometry("1200x800")
        self.root.minsize(1100, 700)
        
        # Cores do tema
        self.cores = {
            'fundo': '#f8f9fa',
            'sidebar': '#343a40',
            'sidebar_logo_sub': '#adb5bd',
            'sidebar_menu_icon': '#adb5bd',
            'sidebar_menu_text': '#dee2e6',
            'sidebar_sep': '#495057',
            'sidebar_footer': '#6c757d',
            'card_monitor': '#2d3238',
            'card_monitor_texto': '#e0e0e0',
            'card_monitor_borda': '#495057',
            'texto_primario': '#1f2937',
            'texto_secundario': '#6b7280',
            'borda_card': '#e5e7eb',
            'sombra_card': '#d1d5db',
            'fundo_input': '#f9fafb',
            'azul_corp': '#004a99',
            'azul_hover': '#003d80',
            'cinza_corp': '#6c757d',
            'cinza_hover': '#5a6268',
            'verde_corp': '#007f6c',
            'verde_hover': '#006a5a',
            'vermelho_corp': '#c82333',
            'vermelho_hover': '#b01e2c',
            'amarelo_corp': '#e9ab0c',
            'amarelo_hover': '#d09a0b',
            'amarelo_texto': '#343a40'
        }
        
        self.criar_interface()
        self.criar_pastas_necessarias()
        
    def criar_interface(self):
        # Fundo principal
        fundo_main = tk.Frame(self.root, bg=self.cores['fundo'])
        fundo_main.place(x=0, y=0, relwidth=1, relheight=1)
        
        # Sidebar
        self.criar_sidebar()
        
        # Área de abas
        self.criar_area_abas()
        
    def criar_sidebar(self):
        sidebar = tk.Frame(self.root, bg=self.cores['sidebar'], width=280)
        sidebar.place(x=0, y=0, width=280, relheight=1)
        
        # Canvas com scroll para sidebar
        sidebar_canvas = tk.Canvas(sidebar, bg=self.cores['sidebar'], highlightthickness=0)
        sidebar_scrollbar = ttk.Scrollbar(sidebar, orient="vertical", command=sidebar_canvas.yview)
        sidebar_content = tk.Frame(sidebar_canvas, bg=self.cores['sidebar'])
        
        sidebar_canvas_window = sidebar_canvas.create_window((0, 0), window=sidebar_content, anchor="nw")
        
        def on_sidebar_configure(e):
            sidebar_canvas.configure(scrollregion=sidebar_canvas.bbox("all"))
        def on_sidebar_resize(e):
            sidebar_canvas.itemconfig(sidebar_canvas_window, width=e.width)
        
        sidebar_content.bind('<Configure>', on_sidebar_configure)
        sidebar_canvas.bind('<Configure>', on_sidebar_resize)
        
        sidebar_canvas.pack(side='left', fill='both', expand=True)
        sidebar_scrollbar.pack(side='right', fill='y')
        sidebar_canvas.configure(yscrollcommand=sidebar_scrollbar.set)
        
        # Logo
        logo_frame = tk.Frame(sidebar_content, bg=self.cores['sidebar'])
        logo_frame.pack(pady=30, padx=20)
        
        tk.Label(logo_frame, text="🤖📝", bg=self.cores['sidebar'], fg='#ffffff', 
                 font=('Segoe UI', 38)).pack()
        tk.Label(logo_frame, text="SISTEMA", bg=self.cores['sidebar'], fg='#ffffff',
                 font=('Segoe UI', 16, 'bold')).pack()
        tk.Label(logo_frame, text="Unificado", bg=self.cores['sidebar'], fg=self.cores['sidebar_logo_sub'],
                 font=('Segoe UI', 12)).pack()
        
        tk.Frame(sidebar_content, bg=self.cores['sidebar_sep'], height=1).pack(fill='x', padx=20, pady=20)
        
        # Menu de navegação
        menu_items = [
            ("🔀", "Separador Inteligente", self.mostrar_separador),
            ("📝", "Renomeador Automático", self.mostrar_renomeador),
            ("📂", "Organizador de Arquivos", self.mostrar_organizador),
            ("⚙️", "Configurações", None)
        ]
        
        for icon, text, command in menu_items:
            item_frame = tk.Frame(sidebar_content, bg=self.cores['sidebar'])
            item_frame.pack(fill='x', padx=15, pady=5)
            
            if command:
                item_frame.config(cursor='hand2')
                item_frame.bind('<Button-1>', lambda e, cmd=command: cmd())
                
                for widget in [item_frame]:
                    widget.bind('<Enter>', lambda e, f=item_frame: f.config(bg=self.cores['sidebar_sep']))
                    widget.bind('<Leave>', lambda e, f=item_frame: f.config(bg=self.cores['sidebar']))
            
            icon_label = tk.Label(item_frame, text=icon, bg=self.cores['sidebar'], 
                                fg=self.cores['sidebar_menu_icon'], font=('Segoe UI', 16))
            icon_label.pack(side='left', padx=10)
            
            text_label = tk.Label(item_frame, text=text, bg=self.cores['sidebar'], 
                                fg=self.cores['sidebar_menu_text'], font=('Segoe UI', 10), anchor='w')
            text_label.pack(side='left', fill='x')
            
            if command:
                icon_label.bind('<Button-1>', lambda e, cmd=command: cmd())
                text_label.bind('<Button-1>', lambda e, cmd=command: cmd())
                icon_label.config(cursor='hand2')
                text_label.config(cursor='hand2')
        
        # Card de monitoramento
        tk.Frame(sidebar_content, bg=self.cores['sidebar'], height=20).pack(fill='x')
        
        monitor_container = tk.Frame(sidebar_content, bg=self.cores['sidebar'])
        monitor_container.pack(fill='x', padx=15, pady=(10, 20))
        
        tk.Frame(monitor_container, bg=self.cores['card_monitor_borda'], height=1).pack(fill='x')
        
        monitor_card = tk.Frame(monitor_container, bg=self.cores['card_monitor'], relief='flat', bd=0)
        monitor_card.pack(fill='x', pady=(1, 0))
        
        tk.Label(monitor_card, text="📂 Arquivos nas Pastas", bg=self.cores['card_monitor'],
                 fg='#ffffff', font=('Segoe UI', 10, 'bold')).pack(anchor='w', padx=12, pady=(12, 8))
        
        tk.Frame(monitor_card, bg=self.cores['card_monitor_borda'], height=1).pack(fill='x', padx=12)
        
        self.labels_contador = {}
        for nome in PASTAS_MONITORADAS.keys():
            label = tk.Label(monitor_card, text=f"{nome}: 0", bg=self.cores['card_monitor'],
                           fg=self.cores['card_monitor_texto'], font=('Segoe UI', 9), anchor='w')
            label.pack(anchor='w', padx=12, pady=3)
            self.labels_contador[nome] = label
        
        tk.Frame(monitor_card, bg=self.cores['card_monitor'], height=8).pack()
        
        # Footer
        footer_sidebar = tk.Frame(sidebar_content, bg=self.cores['sidebar'])
        footer_sidebar.pack(side='bottom', fill='x', pady=20)
        tk.Label(footer_sidebar, text="Powered by Gemini AI", bg=self.cores['sidebar'], 
                 fg=self.cores['sidebar_footer'], font=('Segoe UI', 8)).pack()
        
        # Iniciar monitoramento
        self.atualizar_contador_pastas()
        
    def criar_area_abas(self):
        # Container para as abas
        self.tabs_container = tk.Frame(self.root, bg=self.cores['fundo'])
        self.tabs_container.place(x=280, y=0, relwidth=1, width=-280, relheight=1)
        
        # Criar frames para cada aba
        self.frame_separador = tk.Frame(self.tabs_container, bg=self.cores['fundo'])
        self.frame_renomeador = tk.Frame(self.tabs_container, bg=self.cores['fundo'])
        self.frame_organizador = tk.Frame(self.tabs_container, bg=self.cores['fundo'])
        
        # Inicializar as abas (importação dinâmica para evitar problemas circulares)
        try:
            import separador_tab
            import renomeador_tab
            import organizador_tab
            
            self.separador = separador_tab.SeparadorTab(self.frame_separador, self.cores)
            self.renomeador = renomeador_tab.RenomeadorTab(self.frame_renomeador, self.cores)
            self.organizador = organizador_tab.OrganizadorTab(self.frame_organizador, self.cores)
        except Exception as e:
            print(f"Erro ao carregar abas: {str(e)}")
            import traceback
            traceback.print_exc()
        
        # Mostrar separador por padrão
        self.mostrar_separador()
        
    def mostrar_separador(self):
        self.frame_renomeador.pack_forget()
        self.frame_organizador.pack_forget()
        self.frame_separador.pack(fill='both', expand=True)
        
    def mostrar_renomeador(self):
        self.frame_separador.pack_forget()
        self.frame_organizador.pack_forget()
        self.frame_renomeador.pack(fill='both', expand=True)
        
    def mostrar_organizador(self):
        self.frame_separador.pack_forget()
        self.frame_renomeador.pack_forget()
        self.frame_organizador.pack(fill='both', expand=True)
        
    def contar_arquivos_pasta(self, caminho):
        try:
            if not os.path.exists(caminho):
                return 0
            return len([f for f in os.listdir(caminho) if os.path.isfile(os.path.join(caminho, f))])
        except:
            return 0
    
    def atualizar_contador_pastas(self):
        for nome, label in self.labels_contador.items():
            caminho = PASTAS_MONITORADAS.get(nome, '')
            if caminho:
                count = self.contar_arquivos_pasta(caminho)
                label.config(text=f"{nome}: {count}")
        
        self.root.after(30000, self.atualizar_contador_pastas)
        
    def criar_pastas_necessarias(self):
        try:
            # Pastas do separador
            for pasta in TIPOS_DOCUMENTOS.values():
                os.makedirs(pasta, exist_ok=True)
            os.makedirs(PASTA_NAO_CLASSIFICADOS, exist_ok=True)
            
            # Pastas do renomeador
            for pasta in PASTAS_DESTINO_RENOMEADOR.values():
                os.makedirs(pasta, exist_ok=True)
            os.makedirs(PASTA_DUPLICADOS, exist_ok=True)
        except Exception as e:
            print(f"Erro ao criar pastas: {str(e)}")


# ==================== EXECUÇÃO ====================
if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = SistemaUnificado(root)
        root.mainloop()
    except Exception as e:
        print(f"Erro: {str(e)}")
        import traceback
        traceback.print_exc()