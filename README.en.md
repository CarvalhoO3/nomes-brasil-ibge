# Brazilian first names: how a name becomes a fad and fades

[Versão em português](README.md)

Of the 458,284 people named Jessica in Brazil's 2010 Census, 75.6% were born in the 1990s. Had the name followed the pace of the other names in the data, it would be 17.2%. The next decade saw 80% fewer Jessicas born.

The [dashboard](https://carvalhoo3.github.io/nomes-brasil-ibge/painel.html) (in Portuguese) lets you search any collected name, see its curve by decade, the top 20 of each decade by sex and a map by state.

![Names whose peak is most concentrated in one decade, Jessica on top](graficos/pico_concentrado.png)

## Does São Paulo pick up trends first?

For each name I compared the mean birth year in São Paulo state and in Brazil, after removing the gap between all names in each place (SP's population is older). In 176 of 245 names with at least 10,000 people in SP, the name is older there, with a median gap of 1.2 year. The 95% Wilson interval for that share runs from 65.9% to 77.1%, and an exact sign test gives p < 0.001. The Census records where people lived in 2010, so migration may explain part of it.

## How it was built

`coletor.py` calls the IBGE Names API (v2) for every name that appears in any top-20 ranking, with caching, pauses and retries: 274 names covering 52.3% of the 2010 population. `analise.py` validates the JSON, loads a star schema in SQLite (54,955 fact rows), runs the SQL in `sql/` (CTEs with `SUM OVER`, `ROW_NUMBER`, `RANK`, `LAG`) and checks that the 600 national ranking positions rebuilt in SQL match the API. Limits: people who died before 2010 are missing, rare names are not collected, and the last decade is 2000-2009.

## Data and license

IBGE, Censo Demográfico 2010, through the [Names API](https://servicodados.ibge.gov.br/api/docs/nomes?versao=2). Aggregated counts only. IBGE's [Open Data Plan 2024-2025](https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Plano_de_Dados_Abertos_IBGE_2024_2025.pdf) lists the Names service among its open data channels, and [Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) grants free reuse of federal open data with attribution.

## How to run

```
python -m pip install -r requirements.txt
python -I analise.py
```

The first run downloads from the API into `dados/cache/`; later runs read from disk. Open `index.html` to see the dashboard.

---

By [Luan Carvalho](https://carvalhoo3.github.io/) · [GitHub](https://github.com/CarvalhoO3)
