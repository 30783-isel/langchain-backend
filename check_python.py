import sys
import subprocess
import importlib.util

print("=== DIAGNÓSTICO PYTHON / PIP ===\n")

# 1. Qual intérprete está a ser usado?
print("➡️ Python actual:")
print(sys.executable, "\n")

# 2. Versão
print("➡️ Versão do Python:")
print(sys.version, "\n")

# 3. Onde o pip instala pacotes deste Python?
try:
    # Executa "python -m site"
    output = subprocess.check_output(
        [sys.executable, "-m", "site"],
        text=True
    )
    print("➡️ Locais onde este Python procura pacotes:")
    print(output)
except Exception as e:
    print("⚠️ Erro ao verificar locais de instalação:", e)

print("\n➡️ Verificar se 'langchain_community' está disponível...\n")

# 4. Verificar se o módulo está acessível
module_name = "langchain_community"
spec = importlib.util.find_spec(module_name)

if spec is None:
    print("❌ O módulo 'langchain_community' **NÃO** está disponível para este Python.")
    print("   Significa que o pip instalou o pacote noutro Python.")
else:
    print("✅ O módulo 'langchain_community' foi encontrado!")
    print(f"   Local: {spec.origin}")

print("\n=== FIM DO DIAGNÓSTICO ===")
