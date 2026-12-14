# Nomes do Brasil: como um nome vira moda e some

[English version](README.en.md)

Das <!--n:lider_pessoas-->458.284<!--/n--> pessoas chamadas <!--n:lider-->Jessica<!--/n--> no Censo 2010, <!--n:lider_pct-->75,6<!--/n-->% nasceram nos <!--n:lider_decada-->anos 1990<!--/n-->. Se o nome tivesse seguido o ritmo dos outros nomes da base, seriam <!--n:lider_esperado-->17,2<!--/n-->%. Na década seguinte nasceram <!--n:lider_queda-->80<!--/n-->% menos Jessicas. Entre os nomes comuns que já completaram o ciclo de subir e cair, nenhum concentrou tanto a sua história numa década só.

No [painel](https://carvalhoo3.github.io/nomes-brasil-ibge/painel.html) dá para buscar qualquer nome coletado e ver a curva por década, a lista dos 20 mais comuns de cada década por sexo e o mapa por UF.

![Nomes com o pico mais concentrado numa década, com Jessica no topo](graficos/pico_concentrado.png)

Comecei com duas perguntas: quanto da história de um nome da moda cabe numa década, e se o mesmo nome tem ano médio de nascimento mais cedo em São Paulo do que no resto do país (o Brasil sem SP).

## Em São Paulo os nomes são mais antigos: moda ou migração?

Para cada nome calculei o ano médio de nascimento de quem tem o nome, em SP e no resto do país, usando o ano do meio de cada década. O resto do país é o Brasil menos SP, nome a nome e década a década; na primeira versão comparei SP com o Brasil inteiro, que já inclui SP e por isso puxa a diferença para perto de zero. A população de SP é um pouco mais velha que a do resto do país, o que puxaria todos os nomes para trás em SP. Então comparei cada nome com a média de todos os nomes no mesmo lugar:

`(nome em SP − todos em SP) − (nome no resto − todos no resto)`

Valor negativo quer dizer que, em SP, o nome é mais antigo do que no resto do país.

Em <!--n:sp_antes-->177<!--/n--> de <!--n:sp_n-->245<!--/n--> nomes com 10 mil pessoas ou mais em SP (<!--n:sp_pct-->72,2<!--/n-->%), o ano médio de nascimento em SP é mais cedo que no resto do país, com diferença mediana de <!--n:sp_mediana-->1,6<!--/n--> ano. O intervalo de 95% dessa proporção (Wilson) vai de <!--n:sp_ic_baixo-->66,3<!--/n-->% a <!--n:sp_ic_alto-->77,5<!--/n-->%, longe dos 50% que se veriam por acaso. O teste do sinal, binomial exato e feito só com a biblioteca padrão do Python, dá p <!--n:sp_p-->menos de 0,001<!--/n-->.

O teste mostra que a diferença existe, sem dizer de onde ela vem, e há duas leituras possíveis. Uma é que o nome ficou comum antes em SP. A outra é migração: o Censo registra a UF onde a pessoa morava em 2010, e quem nasceu no Nordeste décadas atrás e foi morar em SP leva um nome que era comum lá, o que puxa o ano médio de SP para trás. Entre as dez maiores diferenças estão Antonia, Francisco, Antonio e Francisca, nomes muito comuns no Nordeste, mas a maior de todas é Alice, e Aparecida e Benedita também estão nessa lista (`resultados/09_sp_antes_do_brasil.csv`). Com o local de moradia de 2010 não dá para separar as duas.

## Ondas que subiram e sumiram

<!--n:sumiu-->Vera<!--/n--> teve o pico nos <!--n:sumiu_decada-->anos 1950<!--/n-->. Em 2000-2009, o peso do nome entre os nomes coletados era <!--n:sumiu_pct-->0,8<!--/n-->% do que foi no pico. De 1990-1999 para 2000-2009, <!--n:subiu-->Maria<!--/n--> foi o nome que mais ganhou espaço (de <!--n:subiu_de-->31,7<!--/n--> para <!--n:subiu_para-->64,7<!--/n--> por mil entre os nomes coletados) e <!--n:caiu-->Jessica<!--/n--> o que mais perdeu (de <!--n:caiu_de-->20,1<!--/n--> para <!--n:caiu_para-->3,9<!--/n-->).

Há também nomes que pesam muito numa região: <!--n:uf_nome-->Severino<!--/n--> é <!--n:uf_vezes-->10,3<!--/n--> vezes mais comum por habitante na <!--n:uf_sigla-->PB<!--/n--> do que no Brasil.

A lista completa, que o `analise.py` reescreve a cada execução:

<!-- CONCLUSOES:INICIO -->
1. Pico mais concentrado: das 458.284 pessoas chamadas Jessica no Censo 2010, 75,6% nasceram nos anos 1990. Se o nome seguisse o mesmo ritmo dos 274 nomes coletados, seriam 17,2% (4,4 vezes menos). Na década seguinte nasceram 80% menos Jessicas.
2. Entre os 253 nomes com 50.000 pessoas ou mais, 52 tiveram o pico em 2000-2009, a última década do Censo. O mais concentrado deles é Nicole (82,3%), mas a base termina em 2010 e ainda não mostra se esses nomes caíram. Com o ciclo completo, depois de Jessica vem Maiara (59,1% nos anos 1990).
3. Moda que sumiu: Vera teve o pico nos anos 1950; em 2000-2009 o peso do nome entre os nomes coletados era só 0,8% do que foi no pico. De 1990-1999 para 2000-2009, o que mais ganhou espaço foi Maria (de 31,7 para 64,7 por mil entre os nomes coletados) e o que mais perdeu foi Jessica (de 20,1 para 3,9).
4. São Paulo contra o resto do país: em SP, 75,9% das Jessicas também nasceram nos anos 1990. Descontando que a população de SP é mais velha, em 177 de 245 nomes (72,2%) o ano médio de nascimento em SP vem antes do resto do país (Brasil menos SP), com mediana de 1,6 ano. O intervalo de 95% dessa proporção vai de 66,3% a 77,5%, bem acima de metade, e o teste do sinal dá p menos de 0,001. Pode ser moda que chegou antes em SP ou migração: o Censo registra a UF onde a pessoa morava em 2010, e entre as maiores diferenças estão nomes muito comuns no Nordeste, como Antonia, Francisco e Francisca. Com esses dados não dá para separar as duas.
5. Onde o nome é regional: Severino é o nome (com 50.000 pessoas ou mais) mais concentrado numa UF: em PB é 10,3 vezes mais comum, por habitante, do que no Brasil.
6. Base: 274 nomes cobrem 99,7 milhões de pessoas, 52,3% da população recenseada em 2010. Os 600 rankings nacionais refeitos em SQL a partir da tabela fato batem com os publicados pela API em 600 posições.
<!-- CONCLUSOES:FIM -->

## Como a conta foi montada

A API de Nomes do IBGE só publica rankings de 20 nomes. O [`coletor.py`](coletor.py) pega todo nome que aparece em algum ranking (Brasil, cada década, cada sexo, cada UF e cada UF por década) e depois baixa a série de cada um por década, no Brasil e nas 27 UFs. Foram <!--n:consultas_api-->782<!--/n--> consultas, com até 40 nomes por chamada, pausa de 0,6 s entre elas, até 4 tentativas em erro de rede, 429 ou 5xx, e cache em `dados/cache/` para a segunda execução não tocar a API.

O resultado é <!--n:nomes-->274<!--/n--> nomes, que cobrem <!--n:pessoas_cobertas-->99,7 milhões<!--/n--> de pessoas, <!--n:pct_cobertura-->52,3<!--/n-->% da população recenseada.

O [`analise.py`](analise.py) transforma o JSON aninhado em linhas e para se achar linha repetida, frequência negativa ou período desconhecido. Depois monta um modelo estrela em SQLite ([`sql/00_esquema.sql`](sql/00_esquema.sql)): a tabela fato `fato_frequencia` com <!--n:linhas_fato-->54.955<!--/n--> linhas (nome, década, local, sexo, frequência) e as dimensões de nome, década, local (com a população de 2010) e sexo. Os rankings da própria API ficam à parte, em `fato_ranking_api`, só para conferir: os <!--n:rankings_br-->600<!--/n--> lugares dos rankings nacionais refeitos em SQL batem com a API em <!--n:rankings_br_iguais-->600<!--/n-->.

As oito consultas estão em [`sql/`](sql/). A que mede o pico, [`04_pico_e_concentracao.sql`](sql/04_pico_e_concentracao.sql), usa três janelas numa CTE:

```sql
WITH por_nome AS (
    SELECT f.nome_id, f.decada_id, f.frequencia,
           SUM(f.frequencia) OVER (PARTITION BY f.nome_id)                          AS total_nome,
           ROW_NUMBER()      OVER (PARTITION BY f.nome_id ORDER BY f.frequencia DESC) AS ordem
    FROM fato_frequencia f
    WHERE f.local_id = 'BR' AND f.sexo = 'T'
),
esperado AS (   -- parte de cada década entre todos os nomes coletados
    SELECT decada_id,
           1.0 * SUM(frequencia) / SUM(SUM(frequencia)) OVER () AS parte_esperada
    FROM fato_frequencia
    WHERE local_id = 'BR' AND sexo = 'T'
    GROUP BY decada_id
)
SELECT n.exibicao AS nome, p.total_nome AS pessoas, d.rotulo AS decada_pico,
       ROUND(100.0 * p.frequencia / p.total_nome, 1)                  AS pct_no_pico,
       ROUND(100.0 * e.parte_esperada, 1)                             AS pct_esperado,
       ROUND(1.0 * p.frequencia / p.total_nome / e.parte_esperada, 2) AS vezes_o_esperado
FROM por_nome p
JOIN esperado   e ON e.decada_id = p.decada_id
JOIN dim_nome   n ON n.nome_id = p.nome_id
JOIN dim_decada d ON d.decada_id = p.decada_id
WHERE p.ordem = 1
ORDER BY pct_no_pico DESC;
```

`SUM ... OVER (PARTITION BY nome)` põe o total do nome em cada linha sem agrupar, `ROW_NUMBER()` marca a década de pico e `SUM(SUM(...)) OVER ()` divide cada década pelo total geral, que vira o esperado. As outras consultas usam `RANK()` e `LAG()` para o ranking de cada década contra a anterior, taxas por 100 mil habitantes por UF e a comparação SP contra Brasil.

## O que esta base não enxerga

Quem morreu antes de 2010 não foi recenseado, então as décadas antigas têm menos gente para qualquer nome. É por isso que o pico de cada nome é comparado com o ritmo dos nomes coletados, e as conclusões só usam nomes com <!--n:min_pessoas-->50.000<!--/n--> pessoas ou mais.

A API de Nomes usa só o Censo 2010. A última década é 2000-2009, e nomes com pico nela, como <!--n:recente-->Nicole<!--/n--> (<!--n:recente_pct-->82,3<!--/n-->% nos anos 2000), podem ter caído depois sem que a base mostre.

Nomes raros ficam de fora, porque só entra quem aparece em algum ranking de 20. A busca do painel avisa quando o nome procurado não foi coletado. A API também devolve nomes sem acento ("Joao", "Jose"), e a busca aceita com ou sem.

No ranking da API, `decada=1950` traz quem nasceu de 1940 a 1949. O script converte isso e a consulta `03` confirma a conversão. "Antes de 1930" junta todos os mais velhos.

Em UFs pequenas a API às vezes não publica uma década com poucas pessoas, então a soma das UFs fica um pouco abaixo do total do Brasil em alguns nomes.

## Escolhas que fiz no caminho

Comparar o pico com zero faria todo nome recente parecer moda, só porque há mais gente viva nascida em 2000 do que em 1940. Por isso o esperado é a parte de cada década entre todos os nomes coletados.

Para a pergunta de SP usei o teste do sinal, que só olha para que lado cada nome caiu. Assim, um ou outro nome com diferença muito grande não arrasta o resultado, como arrastaria numa média.

O intervalo de confiança da proporção de SP entrou depois: a primeira versão só tinha o valor p, que diz se há diferença mas não o tamanho dela.

Ao retomar o projeto achei duas coisas quebradas. O README apontava para uma imagem do painel que nunca foi gerada, e troquei pelo gráfico do pico, que o script refaz. E o número grande do painel saía como "75 , 6%", porque os algarismos de largura fixa abriam espaço em volta da vírgula; tirei essa regra só dele.

## Para quem vende produto com nome

Quem vende caneca, enxoval ou decoração de festa infantil com nome deveria montar o estoque pela década de quem vai receber o presente. A lista geral mistura gerações: Maria e Jose lideram porque somam gente de todas as idades. Para produto infantil, a lista que importa é a de 2000-2009 por sexo, que está no painel.

<!--n:lider-->Jessica<!--/n--> concentrou <!--n:lider_vezes-->4,4<!--/n--> vezes o esperado nos <!--n:lider_decada-->anos 1990<!--/n--> e perdeu <!--n:lider_queda-->80<!--/n-->% na década seguinte. Um nome com essa cara eu faria sob encomenda, sem estoque grande. E quem vende por região pode olhar o mapa do painel antes de decidir o estoque de cada lugar. O próximo passo de dado seria cruzar com o Registro Civil, que tem os nascidos de cada ano depois de 2010.

## Rodar

Python 3.9 ou mais novo, com internet na primeira vez:

```
python -m pip install -r requirements.txt
python -I analise.py
```

A primeira execução baixa tudo da API e guarda em `dados/cache/`; as seguintes leem do disco. Saem `graficos/`, `resultados/`, `dados/nomes.sqlite` e `painel.html` (abra pelo `index.html`). Se o `-I` reclamar de pandas, rode dentro de um ambiente virtual.

Para levar ao BigQuery, as tabelas do SQLite podem ser exportadas em CSV e carregadas com `bq load`. As janelas usadas aqui (`RANK`, `LAG`, `ROW_NUMBER`, `FIRST_VALUE`, `MAX OVER`) existem iguais lá, e a consulta de pico fica mais curta com `QUALIFY ROW_NUMBER() ... = 1`. Nada foi criado na nuvem.

## Fonte e licença

[API de Nomes do IBGE](https://servicodados.ibge.gov.br/api/docs/nomes?versao=2), versão 2, com a [API de Localidades](https://servicodados.ibge.gov.br/api/docs/localidades) para o nome e a região das UFs. Fonte: IBGE, Censo Demográfico 2010. A API devolve só frequências agregadas por nome, década, sexo e local, nenhum dado de pessoa.

As páginas da API não nomeiam uma licença. O [Plano de Dados Abertos 2024-2025 do IBGE](https://www.ibge.gov.br/np_download/novoportal/documentos_institucionais/Plano_de_Dados_Abertos_IBGE_2024_2025.pdf) cita o Nomes entre os canais de acesso aos dados mais populares do instituto (p. 11 do PDF) e, no glossário, define licença aberta (p. 60 do PDF), mas não diz qual licença vale para o Nomes. O reuso se apoia no [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm) (art. 2º, III, e art. 3º, IV), que garante o reuso dos dados abertos do governo federal, e o IBGE é uma instituição federal.

Ferramentas: Python (requests, pandas, matplotlib), SQLite com CTE e janelas, e um painel em HTML, CSS e JavaScript sem biblioteca externa.

---

Feito por [Luan Carvalho](https://carvalhoo3.github.io/) · [GitHub](https://github.com/CarvalhoO3)
