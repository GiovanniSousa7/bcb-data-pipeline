"""
Pipeline de ingestão - API do Banco Central (SGS)
Etapa 1: busca as séries e salva localmente em JSON (camada raw)
Etapa 2 (próximo passo): subir esses arquivos para o S3
"""

import requests
import json
import os
import boto3
from datetime import datetime

# Nome do bucket S3 onde os dados brutos serão armazenados
BUCKET_NAME = "giovanni-pipe-data-proj"

# Séries do SGS que vamos ingerir
SERIES = {
    "1": "dolar_comercial_venda",
    "11": "taxa_selic_diaria",
    "433": "ipca_mensal",
}

BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial={data_inicial}&dataFinal={data_final}"

# Intervalo de datas a buscar (formato dd/MM/aaaa exigido pela API)
# Últimos ~2 anos é um bom volume para portfólio, sem pesar na API
DATA_INICIAL = "01/01/2024"
DATA_FINAL = datetime.now().strftime("%d/%m/%Y")

# Pasta local que vai espelhar a estrutura do S3 (raw/)
OUTPUT_DIR = "raw"

# Alguns servidores de API governamental bloqueiam requisições sem User-Agent
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; DataPipelineBot/1.0)"
}


def buscar_serie(codigo: str) -> list:
    """Busca uma série do Banco Central no intervalo de datas definido."""
    url = BASE_URL.format(codigo=codigo, data_inicial=DATA_INICIAL, data_final=DATA_FINAL)
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()  # levanta erro se a API falhar
    return response.json()


def salvar_local(dados: list, nome_serie: str) -> str:
    """Salva os dados em formato NDJSON local (um objeto JSON por linha),
    dentro de raw/<nome_serie>/. Esse formato é o exigido pelo Athena/Glue
    para leitura correta de arquivos JSON (não aceita array formatado com indent)."""
    pasta = os.path.join(OUTPUT_DIR, nome_serie)
    os.makedirs(pasta, exist_ok=True)

    # nome do arquivo com data de execução (facilita rastrear quando foi ingerido)
    data_execucao = datetime.now().strftime("%Y-%m-%d")
    caminho = os.path.join(pasta, f"{data_execucao}.json")

    with open(caminho, "w", encoding="utf-8") as f:
        for registro in dados:
            f.write(json.dumps(registro, ensure_ascii=False))
            f.write("\n")

    return caminho


def subir_para_s3(caminho_local: str) -> None:
    """Sobe o arquivo local para o S3, mantendo a mesma estrutura de pastas (raw/<nome_serie>/arquivo.json)."""
    s3 = boto3.client("s3")

    # Chave no S3 = mesmo caminho relativo do arquivo local (troca \ por / no Windows)
    chave_s3 = caminho_local.replace("\\", "/")

    s3.upload_file(caminho_local, BUCKET_NAME, chave_s3)


def main():
    print("Iniciando ingestão das séries do Banco Central...\n")

    for codigo, nome_serie in SERIES.items():
        try:
            print(f"Buscando série {codigo} ({nome_serie}) - de {DATA_INICIAL} até {DATA_FINAL}...")
            dados = buscar_serie(codigo)
            caminho = salvar_local(dados, nome_serie)
            print(f"  -> {len(dados)} registros salvos em: {caminho}")

            print(f"  Subindo para o S3 (bucket: {BUCKET_NAME})...")
            subir_para_s3(caminho)
            print(f"  -> Upload concluído.\n")
        except requests.exceptions.RequestException as e:
            print(f"  ERRO ao buscar série {codigo}: {e}\n")
        except Exception as e:
            print(f"  ERRO ao subir série {codigo} para o S3: {e}\n")

    print("Ingestão concluída.")


if __name__ == "__main__":
    main()
