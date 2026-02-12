# Análise Exploratória de Dados de Logística – Loggi (Distrito Federal)

Este repositório contém uma análise exploratória de dados logísticos da Loggi para a região do Distrito Federal, baseada em um recorte do dataset público [`loggibud`](https://github.com/loggi/loggibud) e em material disponibilizado em curso.

O objetivo é:

- Entender a **distribuição espacial das entregas** (por cidade/bairro) atendidas por 3 hubs da Loggi no DF;
- Explorar a **distribuição do tamanho das entregas por hub**;
- Visualizar em mapa a relação entre **hubs** e **pontos de entrega**;
- Praticar técnicas de **engenharia de dados, geocodificação e visualização geoespacial**.

---

## 📁 Estrutura do Projeto

Uma organização típica de pastas para este projeto é:

projeto-loggi/ 
├── notebooks/ 
│ └── analise_loggi.py # Script principal de análise 
├── data/ 
│ └── raw/ 
│ ├── deliveries.json # Dados brutos de entregas (input principal) 
│ ├── deliveries-geodata.csv# Geocodificação prévia das entregas 
│ └── distrito-federal/ 
│ └── distrito-federal.shp # Shapefile do DF para visualização em mapa 
├── README.md 
└── requirements.txt # Lista de dependências

> Se você estiver usando outro layout, ajuste os caminhos no script `analise_loggi.py` ou mova os arquivos para os caminhos esperados.

---

## 📊 Dados Utilizados

### 1. `deliveries.json` (obrigatório)

Arquivo em JSON contendo, para cada instância de entrega:

| Campo              | Descrição                                            | Tipo   |
|--------------------|------------------------------------------------------|--------|
| `name`             | Nome da instância de simulação                       | string |
| `origin`           | Objeto com informações do hub (coordenadas, região)  | dict   |
| `region`           | Identificador da região/hub (`df-0`, `df-1`, `df-2`) | string |
| `vehicle_capacity` | Capacidade padrão do veículo                         | int    |
| `deliveries`       | Lista de entregas                                    | list   |

Cada entrega contém:
- `size` – Tamanho do pacote
- `point.lng` / `point.lat` – Coordenadas da entrega

### 2. `deliveries-geodata.csv` (opcional, mas recomendado)

CSV com as colunas:

- `delivery_city` – Cidade da entrega
- `delivery_suburb` – Bairro/região da entrega

**Caso este arquivo não exista:**
- O script cria colunas vazias para `delivery_city` e `delivery_suburb`
- Pula algumas análises e gráficos que dependem dessa informação

### 3. Shapefile do DF (opcional, para mapa)

Esperado em:
data/raw/distrito-federal/distrito-federal.shp

Usado para plotar o contorno do Distrito Federal e sobrepor:
- Pontos dos hubs
- Pontos das entregas (`df-0`, `df-1`, `df-2`)

Se o shapefile não existir, o script pula a parte do mapa e segue com as demais análises.

---

## 🛠️ Ambiente e Dependências

### Python

O projeto foi desenvolvido para rodar com:
- **Python 3.10+** (compatível com 3.8+)

### Bibliotecas principais

- `pandas` – Manipulação de dados
- `numpy` – Operações numéricas
- `matplotlib` – Visualizações básicas
- `seaborn` – Visualizações estatísticas
- `geopy` – Geocodificação
- `geopandas` – Dados geoespaciais
- `shapely` – Geometrias (dependência do geopandas)

### Instalação

Crie um arquivo `requirements.txt` 

Instale as dependências:

Opção 1: Instalação direta

pip install -r requirements.txt

Opção 2: Usando ambiente virtual (recomendado)

# Criar ambiente virtual
python -m venv venv

# Ativar ambiente virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt


---

## 🚀 Execução

### Passo 1: Preparar os dados

Certifique-se de que os arquivos estão nos caminhos corretos:
data/raw/deliveries.json # Obrigatório data/raw/deliveries-geodata.csv # Opcional data/raw/distrito-federal/distrito-federal.shp # Opcional

### Passo 2: Executar o script

A partir da raiz do projeto (`projeto-loggi/`), execute.


### Passo 3: Pipeline de execução

O script executa automaticamente 7 etapas:

1. **📥 Carregamento dos dados**  
   Lê o arquivo `data/raw/deliveries.json`

2. **🔧 Preparação dos dados**  
   - Normaliza a coluna `origin` (dados do hub)
   - Explode a coluna `deliveries` em linhas individuais
   - Cria colunas: `hub_lng`, `hub_lat`, `delivery_lng`, `delivery_lat`, `delivery_size`

3. **🌍 Geocodificação dos hubs**  
   - Usa `geopy` + Nominatim (OpenStreetMap)
   - Extrai cidade e bairro de forma robusta

4. **📝 Enriquecimento com dados do hub**  
   Adiciona `hub_city` e `hub_suburb` ao dataframe principal

5. **📍 Geocodificação das entregas**  
   Lê `deliveries-geodata.csv` (se existir) e adiciona `delivery_city` e `delivery_suburb`

6. **📈 Análise exploratória**  
   - Imprime estatísticas descritivas
   - Calcula percentual de nulos
   - Mostra top cidades e bairros

7. **📊 Visualizações**  
   Gera e salva gráficos na raiz do projeto

---

## 📊 Visualizações Geradas

O script gera automaticamente os seguintes arquivos PNG:

### 1. `mapa_entregas_df.png`
Mapa do Distrito Federal mostrando:
- 🔴 Entregas da região `df-0`
- 🔵 Entregas da região `df-1`
- 🟢 Entregas da região `df-2`
- ⬛ Localização dos hubs

### 2. `entregas_por_regiao.png`
Gráfico de barras com a proporção de entregas por região/hub

### 3. `pedidos_por_bairro.png`
Bairros com mais de 1000 pedidos (excluindo "Brasília")

### 4. `tamanho_entrega_por_hub.png`
Boxplot mostrando a distribuição do tamanho das entregas por hub

---

## 🔍 Principais Funções

### Carregamento e Preparação
- `load_data()` – Lê `deliveries.json` com validação de caminho
- `prepare_deliveries_data()` – Normaliza e prepara o dataframe

### Geocodificação
- `geocode_hubs()` – Geocodificação reversa dos hubs
- `load_delivery_geodata()` – Carrega dados de geocodificação das entregas
- `enrich_with_hub_data()` – Merge dos dados geocodificados

### Análise
- `print_data_info()` – Estatísticas descritivas
- `analyze_null_percentages()` – Análise de valores ausentes
- `analyze_distributions()` – Distribuição de entregas

### Visualização
- `create_map_visualization()` – Mapa com hubs e entregas
- `plot_deliveries_by_region()` – Gráfico por região
- `plot_deliveries_by_suburb()` – Gráfico por bairro
- `plot_delivery_size_by_hub()` – Boxplot de tamanhos

### Pipeline
- `main()` – Orquestra todas as etapas

---

## ⚠️ Observações sobre Geocodificação

- O script usa **Nominatim (OpenStreetMap)** via `geopy`
- Há um `RateLimiter` com `min_delay_seconds=1` para evitar bloqueios
- Para volumes maiores de dados, considere:
  - Cache local dos resultados
  - Serviço de geocodificação dedicado com API key
  - Batch processing com delays maiores

---

## 📌 Conclusões do Estudo

### 1. Padrão de concentração das entregas

**Pergunta:** Há algum padrão de concentração na localização das entregas?

**Resposta:** Sim, as entregas estão mais concentradas nas áreas cobertas pelos hubs 1 e 2, que entregam mais para o bairro **Asa Norte**.

### 2. Distribuição do tamanho das entregas

**Pergunta:** Qual é a distribuição do tamanho das entregas realizadas por cada hub?

**Resposta:** Nota-se uma similaridade no tamanho dos pacotes entregues para as três regiões, com destaque para o hub **df-0**, que tende a entregar pacotes menores em metade das suas entregas.

---

## 🚀 Possíveis Extensões

Ideias para trabalhos futuros:

- **Clustering de entregas**  
  Usar K-Means ou DBSCAN para identificar zonas de alta demanda

- **Otimização de rotas**  
  Implementar algoritmos de VRP (Vehicle Routing Problem)

- **Dashboards interativos**  
  Criar visualizações com `plotly` ou `streamlit`

- **Análise temporal**  
  Comparar diferentes dias/cenários com múltiplos arquivos

- **Machine Learning**  
  Prever demanda por região ou otimizar alocação de recursos

---

## 📄 Licença

Este projeto é de uso **educacional e pessoal**, baseado em dados públicos/abertos.

Verifique sempre as licenças de:
- Dataset original [`loggibud`](https://github.com/loggi/loggibud)
- Serviços de terceiros (OpenStreetMap, Nominatim)

