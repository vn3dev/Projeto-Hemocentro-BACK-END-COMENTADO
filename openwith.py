# Importa a biblioteca json, que serve para ler e escrever arquivos no formato JSON
import json

# Função que abre um arquivo JSON da pasta "data" e retorna seu conteúdo
def ler_json(arquivo):
    # Abre o arquivo correspondente para leitura ('r'), garantindo que acentos funcionem (utf-8)
    with open(f'data/{arquivo}.json', 'r', encoding='utf-8') as arquivo_aberto:
        # Lê o conteúdo do arquivo e transforma de texto JSON em objeto Python (lista ou dicionário)
        return json.load(arquivo_aberto)

# Função que salva dados em um arquivo JSON da pasta "data"
def salvar_json(arquivo, dados):
    # Abre o arquivo para escrita ('w') — se já existir, sobrescreve o conteúdo
    with open(f'data/{arquivo}.json', 'w', encoding='utf-8') as arquivo_aberto:
        # Converte os dados Python para texto JSON e salva no arquivo
        # indent=4 deixa o arquivo arrumado e indentado para ser legível
        # ensure_ascii=False garante que acentos e caracteres especiais sejam salvos corretamente
        json.dump(dados, arquivo_aberto, indent=4, ensure_ascii=False)
