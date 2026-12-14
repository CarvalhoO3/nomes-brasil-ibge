-- Visão geral da base montada: quantos nomes, quantas linhas e quanta gente
-- os nomes coletados cobrem dentro da população recenseada em 2010.
SELECT
    (SELECT COUNT(*) FROM dim_nome)                                       AS nomes,
    (SELECT COUNT(*) FROM fato_frequencia)                                AS linhas_fato,
    (SELECT COUNT(*) FROM fato_ranking_api)                               AS linhas_ranking_api,
    (SELECT SUM(frequencia) FROM fato_frequencia
      WHERE local_id = 'BR' AND sexo = 'T')                               AS pessoas_cobertas,
    (SELECT populacao_2010 FROM dim_local WHERE local_id = 'BR')          AS populacao_2010,
    ROUND(100.0 * (SELECT SUM(frequencia) FROM fato_frequencia
                    WHERE local_id = 'BR' AND sexo = 'T')
          / (SELECT populacao_2010 FROM dim_local WHERE local_id = 'BR'), 1) AS pct_populacao_coberta;
