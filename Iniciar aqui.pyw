"""
SCRIPT DE CORREÇÃO - Execute este arquivo primeiro!
====================================================
Este script vai verificar e corrigir a estrutura dos arquivos
"""

import os
import sys

print("=" * 60)
print("🔧 VERIFICADOR DE INSTALAÇÃO")
print("=" * 60)
print()

# Verificar diretório atual
dir_atual = os.path.dirname(os.path.abspath(__file__))
print(f"📁 Diretório atual: {dir_atual}")
print()

# Arquivos necessários
arquivos_necessarios = [
    'sistema_documentos_unificado.py',
    'separador_tab.py',
    'renomeador_tab.py',
    'organizador_tab.py'
]

print("🔍 Verificando arquivos necessários...")
print()

arquivos_faltando = []
for arquivo in arquivos_necessarios:
    caminho = os.path.join(dir_atual, arquivo)
    if os.path.exists(caminho):
        print(f"  ✅ {arquivo}")
    else:
        print(f"  ❌ {arquivo} - FALTANDO!")
        arquivos_faltando.append(arquivo)

print()

if arquivos_faltando:
    print("❌ ERRO: Arquivos faltando!")
    print()
    print("SOLUÇÃO:")
    print("1. Baixe TODOS os 3 arquivos principais")
    print("2. Coloque na MESMA pasta onde está este script")
    print("3. Execute este script novamente")
    print()
    print("Arquivos necessários:")
    for arq in arquivos_necessarios:
        print(f"   • {arq}")
    print()
    input("Pressione ENTER para sair...")
    sys.exit(1)

print("=" * 60)
print("✅ TODOS OS ARQUIVOS ENCONTRADOS!")
print("=" * 60)
print()

# Verificar dependências
print("🔍 Verificando dependências do Python...")
print()

dependencias = {
    'PIL': 'Pillow',
    'requests': 'requests',
    'pdf2image': 'pdf2image'
}

deps_faltando = []
for modulo, pacote in dependencias.items():
    try:
        __import__(modulo)
        print(f"  ✅ {pacote}")
    except ImportError:
        print(f"  ❌ {pacote} - FALTANDO!")
        deps_faltando.append(pacote)

print()

if deps_faltando:
    print("❌ ERRO: Dependências faltando!")
    print()
    print("SOLUÇÃO:")
    print("Execute no terminal:")
    print(f"  pip install {' '.join(deps_faltando)}")
    print()
    input("Pressione ENTER para sair...")
    sys.exit(1)

print("=" * 60)
print("✅ TODAS AS DEPENDÊNCIAS INSTALADAS!")
print("=" * 60)
print()

# Tudo OK - executar o sistema
print("🚀 INICIANDO SISTEMA UNIFICADO...")
print()

try:
    import sistema_documentos_unificado
    print("✅ Sistema carregado com sucesso!")
    print()
    print("🎉 Abrindo interface gráfica...")
    print()
    
    # Executar o sistema
    import tkinter as tk
    root = tk.Tk()
    app = sistema_documentos_unificado.SistemaUnificado(root)
    root.mainloop()
    
except Exception as e:
    print(f"❌ ERRO ao iniciar:")
    print(f"   {str(e)}")
    print()
    import traceback
    traceback.print_exc()
    print()
    input("Pressione ENTER para sair...")
    sys.exit(1)