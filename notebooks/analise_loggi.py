"""
Análise Exploratória de Dados de Logística - Loggi
Análise de entregas no Distrito Federal


A Loggi é uma empresa de transporte brasileira, fundada em 2013. Surgiu com o intuito de fazer a entregas rápidas e locais e, com o passar do tempo, se transformou em uma das maiores transportadoras privadas do país.

![](https://d1eipm3vz40hy0.cloudfront.net/images/Customer+stories+BR/Loggi/loggi-logo.png)

O presente estudo contempla uma análise exploratória de um recorte do dataset [loggibud](https://github.com/loggi/loggibud) que contém apenas a região do distrito federal, disponibilizado pela EBAC. Este recorte contém dados logísticos sobre 3 hubs de entrega da loggi no DF, como por exemplo: entregas realizadas pelo hub, capacidade dos veículos e localização dos hubs.

O objetivo principal aqui é explorar esses dados de forma completa, preparando e tratando o conjunto,  entendendo suas características, tipos de dados, assim como o relacionamento entre diferentes variáveis. Por fim vamos fazer uma geocodificação reversa nos dados, para podermos plotar um gráfico com as entregas e tentar extrair algum insight sobre.

- **Há algum padrão de concentração na localização das entregas?**
- **Qual é a distribuição do tamanho das entregas realizadas por cada hub?**



Abaixo estão descritos os dados, derivados do seu processamento:

| Campo             | Descrição                                             | Tipo      |
|-------------------|-------------------------------------------------------|-----------|
| name              | Nome da instância que contém um conjunto de entregas  | string    |
| region            | Identificador do hub (total de 3)                     | string      |
| hub_lng           | Longitude do hub                                       | float     |
| hub_lat           | Latitude do hub                                        | float     |
| vehicle_capacity  | Capacidade do veículo (padrão 180)                     | int       |
| deliveries        | Dicionário contendo dados de entregas                  | dict      |
| delivery_size     | Tamanho do pacote de entrega                           | int       |
| delivery_lng      | Longitude da entrega                                   | float     |
| delivery_lat      | Latitude da entrega                                    | float     |
"""

"""
Análise Exploratória de Dados de Logística - Loggi
Análise de entregas no Distrito Federal
"""

# ============================================================================
# 1. IMPORTAÇÕES
# ============================================================================

import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import geopandas
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from pathlib import Path

plt.style.use('ggplot')

# ============================================================================
# 2. CONFIGURAÇÃO DE CAMINHOS
# ============================================================================

# Define o diretório base do projeto
BASE_DIR = Path(__file__).parent.parent if '__file__' in globals() else Path.cwd()
DATA_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "output" / "maps"

# Criar diretório de output se não existir
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================================
# 3. CARREGAMENTO DOS DADOS
# ============================================================================

def load_data(filepath=None):
    """Carrega dados de entregas do arquivo JSON"""
    if filepath is None:
        filepath = DATA_DIR / "deliveries.json"

    if not Path(filepath).exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {filepath}\n"
            f"Diretório atual: {Path.cwd()}\n"
            f"Certifique-se de que o arquivo existe no caminho correto."
        )

    with open(filepath, "r", encoding="utf-8") as file:
        data = json.load(file)
    return pd.DataFrame(data)

# ============================================================================
# 4. PREPARAÇÃO DOS DADOS
# ============================================================================

def prepare_deliveries_data(deliveries_df):
    """Normaliza e prepara os dados de entregas"""

    print("  - Normalizando coluna 'origin'...")
    # Normalizar coluna 'origin'
    hub_origin_df = pd.json_normalize(deliveries_df["origin"])

    # Merge com dados principais
    deliveries_df = pd.merge(
        left=deliveries_df,
        right=hub_origin_df,
        how='inner',
        left_index=True,
        right_index=True
    )

    # Remover coluna origin e reorganizar
    deliveries_df = deliveries_df.drop("origin", axis=1)
    deliveries_df = deliveries_df[["name", "region", "lng", "lat", "vehicle_capacity", "deliveries"]]
    deliveries_df.rename(columns={"lng": "hub_lng", "lat": "hub_lat"}, inplace=True)

    print("  - Explodindo lista de deliveries...")
    # Explodir lista de deliveries
    deliveries_exploded_df = deliveries_df[["deliveries"]].explode("deliveries")

    # Normalizar dados de deliveries
    deliveries_normalized_df = pd.concat([
        pd.DataFrame(deliveries_exploded_df["deliveries"].apply(lambda r: r["size"]))
            .rename(columns={"deliveries": "delivery_size"}),
        pd.DataFrame(deliveries_exploded_df["deliveries"].apply(lambda r: r["point"]["lng"]))
            .rename(columns={"deliveries": "delivery_lng"}),
        pd.DataFrame(deliveries_exploded_df["deliveries"].apply(lambda r: r["point"]["lat"]))
            .rename(columns={"deliveries": "delivery_lat"}),
    ], axis=1)

    # Merge final
    deliveries_df = pd.merge(
        left=deliveries_df,
        right=deliveries_normalized_df,
        how='right',
        left_index=True,
        right_index=True
    )
    deliveries_df.reset_index(inplace=True, drop=True)

    print(f"  - Dataset preparado: {deliveries_df.shape[0]} registros")
    return deliveries_df

# ============================================================================
# 5. GEOCODIFICAÇÃO
# ============================================================================

def geocode_hubs(deliveries_df):
    """Aplica geocodificação reversa nos hubs"""

    # Criar DataFrame de hubs únicos
    hub_df = deliveries_df[["region", "hub_lng", "hub_lat"]].drop_duplicates()
    hub_df = hub_df.sort_values(by="region").reset_index(drop=True)

    print(f"  - Geocodificando {len(hub_df)} hubs...")

    # Configurar geocodificador
    geolocator = Nominatim(user_agent="loggi-project", timeout=10)
    geocoder = RateLimiter(geolocator.reverse, min_delay_seconds=1)

    # Aplicar geocodificação
    hub_df["coordinates"] = hub_df["hub_lat"].astype(str) + ", " + hub_df["hub_lng"].astype(str)
    hub_df["geodata"] = hub_df["coordinates"].apply(geocoder)

    # Normalizar geodata
    hub_geodata_df = pd.json_normalize(
        hub_df["geodata"].apply(lambda d: d.raw if d is not None else {})
    )

    # Extrair cidade e bairro de forma robusta
    def extract_city(row):
        for field in ["address.city", "address.town", "address.municipality", 
                      "address.county", "address.state"]:
            if field in row.index and pd.notna(row[field]):
                return row[field]
        return None

    def extract_suburb(row):
        for field in ["address.suburb", "address.neighbourhood", 
                      "address.quarter", "address.city_district"]:
            if field in row.index and pd.notna(row[field]):
                return row[field]
        return None

    hub_geodata_df["hub_city"] = hub_geodata_df.apply(extract_city, axis=1)
    hub_geodata_df["hub_suburb"] = hub_geodata_df.apply(extract_suburb, axis=1)
    hub_geodata_df["hub_suburb"] = hub_geodata_df["hub_suburb"].fillna(hub_geodata_df["hub_city"])

    # Manter apenas colunas necessárias
    hub_geodata_df = hub_geodata_df[["hub_city", "hub_suburb"]]

    # Merge com hub_df
    hub_df = pd.merge(
        left=hub_df,
        right=hub_geodata_df,
        left_index=True,
        right_index=True
    )
    hub_df = hub_df[["region", "hub_suburb", "hub_city"]]

    print("  - Geocodificação concluída!")
    return hub_df

def enrich_with_hub_data(deliveries_df, hub_df):
    """Enriquece deliveries_df com dados de hub"""
    deliveries_df = pd.merge(
        left=deliveries_df,
        right=hub_df,
        how="inner",
        on="region"
    )
    deliveries_df = deliveries_df[[
        "name", "region", "hub_lng", "hub_lat", "hub_city", "hub_suburb",
        "vehicle_capacity", "delivery_size", "delivery_lng", "delivery_lat"
    ]]
    return deliveries_df

def load_delivery_geodata(deliveries_df, filepath=None):
    """Carrega dados de geocodificação das entregas"""
    if filepath is None:
        filepath = DATA_DIR / "deliveries-geodata.csv"

    if not Path(filepath).exists():
        print(f"  ⚠️  Arquivo de geodata não encontrado: {filepath}")
        print("  - Criando colunas vazias para delivery_city e delivery_suburb")
        deliveries_df["delivery_city"] = None
        deliveries_df["delivery_suburb"] = None
        return deliveries_df

    deliveries_geodata_df = pd.read_csv(filepath)

    deliveries_df = pd.merge(
        left=deliveries_df,
        right=deliveries_geodata_df[["delivery_city", "delivery_suburb"]],
        how="inner",
        left_index=True,
        right_index=True
    )
    return deliveries_df

# ============================================================================
# 6. ANÁLISE EXPLORATÓRIA
# ============================================================================

def print_data_info(deliveries_df):
    """Imprime informações sobre o dataset"""
    print("\n" + "=" * 80)
    print("INFORMAÇÕES DO DATASET")
    print("=" * 80)
    print(f"\nShape: {deliveries_df.shape}")
    print(f"\nColunas: {list(deliveries_df.columns)}")
    print("\nTipos de dados:")
    print(deliveries_df.dtypes)
    print("\nValores nulos:")
    print(deliveries_df.isna().sum())
    print("\nEstatísticas descritivas (numéricos):")
    print(deliveries_df.select_dtypes(include=[np.number]).describe())

def analyze_null_percentages(deliveries_df):
    """Analisa porcentagem de valores nulos"""
    print("\n" + "=" * 80)
    print("ANÁLISE DE VALORES NULOS")
    print("=" * 80)

    if "delivery_city" in deliveries_df.columns:
        city_null_pct = 100 * (deliveries_df["delivery_city"].isna().sum() / len(deliveries_df))
        suburb_null_pct = 100 * (deliveries_df["delivery_suburb"].isna().sum() / len(deliveries_df))

        print(f"\nPercentual de nulos em delivery_city: {city_null_pct:.2f}%")
        print(f"Percentual de nulos em delivery_suburb: {suburb_null_pct:.2f}%")

def analyze_distributions(deliveries_df):
    """Analisa distribuições de entregas"""
    print("\n" + "=" * 80)
    print("DISTRIBUIÇÃO DE ENTREGAS")
    print("=" * 80)

    if "delivery_city" in deliveries_df.columns and deliveries_df["delivery_city"].notna().any():
        print("\nTop 10 cidades com mais entregas:")
        prop_city = deliveries_df[["delivery_city"]].value_counts() / len(deliveries_df)
        print(prop_city.sort_values(ascending=False).head(10))

        print("\nTop 10 bairros com mais entregas:")
        prop_suburb = deliveries_df[["delivery_suburb"]].value_counts() / len(deliveries_df)
        print(prop_suburb.sort_values(ascending=False).head(10))

# ============================================================================
# 7. VISUALIZAÇÕES
# ============================================================================

def create_map_visualization(deliveries_df, shapefile_path=None):
    """Cria visualização do mapa com entregas e hubs"""

    if shapefile_path is None:
        shapefile_path = DATA_DIR / "distrito-federal" / "distrito-federal.shp"

    if not Path(shapefile_path).exists():
        print(f"  ⚠️  Shapefile não encontrado: {shapefile_path}")
        print("  - Pulando visualização do mapa")
        return

    # Carregar mapa do DF
    mapa = geopandas.read_file(shapefile_path)
    mapa = mapa.loc[[0]]

    # Criar GeoDataFrame dos hubs
    hub_geo_df = deliveries_df[["region", "hub_lng", "hub_lat"]].drop_duplicates().reset_index(drop=True)
    geo_hub_df = geopandas.GeoDataFrame(
        hub_geo_df,
        geometry=geopandas.points_from_xy(hub_geo_df["hub_lng"], hub_geo_df["hub_lat"])
    )

    # Criar GeoDataFrame das entregas
    geo_deliveries_df = geopandas.GeoDataFrame(
        deliveries_df,
        geometry=geopandas.points_from_xy(deliveries_df["delivery_lng"], deliveries_df["delivery_lat"])
    )

    # Plotar
    fig, ax = plt.subplots(figsize=(50/2.54, 50/2.54))

    mapa.plot(ax=ax, alpha=0.4, color="grey")

    geo_deliveries_df.query("region == 'df-0'").plot(ax=ax, markersize=1, color="red", label="df-0")
    geo_deliveries_df.query("region == 'df-1'").plot(ax=ax, markersize=1, color="blue", label="df-1")
    geo_deliveries_df.query("region == 'df-2'").plot(ax=ax, markersize=1, color="seagreen", label="df-2")

    geo_hub_df.plot(ax=ax, markersize=60, marker="H", color="black", label="hub")

    plt.title("Entregas no Distrito Federal por Região", fontdict={"fontsize": 16})
    lgnd = plt.legend(prop={"size": 25})
    for handle in lgnd.legend_handles:
        handle.set_sizes([50])

    plt.tight_layout()
    output_path = OUTPUT_DIR / "mapa_entregas_df.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  ✓ Mapa salvo: {output_path}")
    plt.close()

def plot_deliveries_by_region(deliveries_df):
    """Plota gráfico de entregas por região"""
    data = pd.DataFrame(
        deliveries_df[['region', 'vehicle_capacity']].value_counts(normalize=True)
    ).reset_index()
    data.columns = ['region', 'vehicle_capacity', 'proportion']

    plt.figure(figsize=(10, 6))
    with sns.axes_style('whitegrid'):
        grafico = sns.barplot(data=data, x="region", y="proportion", errorbar=None, palette="viridis")
        grafico.set(title='Proporção de entregas por região', xlabel='Região', ylabel='Proporção')

    plt.tight_layout()
    output_path = OUTPUT_DIR / "entregas_por_regiao.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  ✓ Gráfico salvo: {output_path}")
    plt.close()

def plot_deliveries_by_suburb(deliveries_df):
    """Plota contagem de pedidos por região de entrega"""
    if "delivery_suburb" not in deliveries_df.columns or deliveries_df["delivery_suburb"].isna().all():
        print("  ⚠️  Sem dados de bairro para plotar")
        return

    city_count = deliveries_df[deliveries_df["delivery_suburb"].notna()]
    city_count = city_count[city_count["delivery_suburb"] != "Brasília"]
    city_count = city_count['delivery_suburb'].value_counts().reset_index()
    city_count.columns = ['delivery_suburb', 'count']
    city_count = city_count[city_count['count'] > 1000]

    if len(city_count) == 0:
        print("  ⚠️  Sem dados suficientes para plotar bairros")
        return

    city_count['truncated_suburb'] = city_count['delivery_suburb'].apply(
        lambda x: x[:20] + '...' if len(x) > 20 else x
    )

    plt.figure(figsize=(12, 8))
    sns.barplot(x='truncated_suburb', y='count', data=city_count, palette='viridis')
    plt.title('Contagem de Pedidos por Região de Entrega')
    plt.xlabel('Região de Entrega')
    plt.ylabel('Número de Pedidos')
    plt.xticks(rotation=90)
    plt.tight_layout()
    output_path = OUTPUT_DIR / "pedidos_por_bairro.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  ✓ Gráfico salvo: {output_path}")
    plt.close()

def plot_delivery_size_by_hub(deliveries_df):
    """Plota boxplot do tamanho de entrega por hub"""
    plt.figure(figsize=(10, 6))
    sns.boxplot(data=deliveries_df, x='delivery_size', y='region', palette='viridis')
    plt.title('Tamanho da Entrega por Hub')
    plt.xlabel('Tamanho da Entrega')
    plt.ylabel('Hub')
    plt.tight_layout()
    output_path = OUTPUT_DIR / "tamanho_entrega_por_hub.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"  ✓ Gráfico salvo: {output_path}")
    plt.close()

# ============================================================================
# 8. PIPELINE PRINCIPAL
# ============================================================================

def main():
    """Pipeline principal de análise"""

    print("=" * 80)
    print("ANÁLISE DE DADOS LOGGI - DISTRITO FEDERAL")
    print("=" * 80)
    print(f"\nDiretório base: {BASE_DIR}")
    print(f"Diretório de dados: {DATA_DIR}")
    print(f"Diretório de output: {OUTPUT_DIR}\n")

    # 1. Carregar dados
    print("[1/7] Carregando dados...")
    deliveries_df = load_data()

    # 2. Preparar dados
    print("[2/7] Preparando dados...")
    deliveries_df = prepare_deliveries_data(deliveries_df)

    # 3. Geocodificar hubs
    print("[3/7] Geocodificando hubs (pode demorar)...")
    hub_df = geocode_hubs(deliveries_df)

    # 4. Enriquecer com dados de hub
    print("[4/7] Enriquecendo dados com informações de hub...")
    deliveries_df = enrich_with_hub_data(deliveries_df, hub_df)

    # 5. Carregar geodata de entregas
    print("[5/7] Carregando dados de geocodificação das entregas...")
    deliveries_df = load_delivery_geodata(deliveries_df)

    # 6. Análise exploratória
    print("[6/7] Realizando análise exploratória...")
    print_data_info(deliveries_df)
    analyze_null_percentages(deliveries_df)
    analyze_distributions(deliveries_df)

    # 7. Visualizações
    print("\n[7/7] Gerando visualizações...")
    create_map_visualization(deliveries_df)
    plot_deliveries_by_region(deliveries_df)
    plot_deliveries_by_suburb(deliveries_df)
    plot_delivery_size_by_hub(deliveries_df)

    # Conclusões
    print("\n" + "=" * 80)
    print("CONCLUSÕES")
    print("=" * 80)
    print("""
1. Há algum padrão de concentração na localização das entregas?
   - Sim, as entregas estão mais concentradas nas áreas cobertas pelos hubs 1 e 2,
     que entregam mais para o bairro Asa Norte.

2. Qual é a distribuição do tamanho das entregas realizadas por cada hub?
   - Nota-se uma similaridade no tamanho dos pacotes entregues para as três regiões,
     com destaque para o hub df-0 que, em metade das entregas, tende a entregar
     pacotes menores do que metade das entregas dos hubs 1 e 2.
    """)

    print(f"\n✓ Análise concluída!")
    print(f"✓ Gráficos salvos em: {OUTPUT_DIR}")

    return deliveries_df

# ============================================================================
# 9. EXECUÇÃO
# ============================================================================

if __name__ == "__main__":
    deliveries_df = main()
