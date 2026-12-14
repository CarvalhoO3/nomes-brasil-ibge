-- Conferência: refaz os rankings a partir da tabela fato e compara com os
-- rankings que a própria API publica. Se o ETL estiver certo, nome,
-- frequência e posição batem. (Rankings de UF por sexo ficam de fora:
-- as séries por UF foram baixadas só com o total dos dois sexos.)
WITH por_decada AS (
    SELECT local_id, decada_id, sexo, nome_id, frequencia,
           RANK() OVER (PARTITION BY local_id, decada_id, sexo ORDER BY frequencia DESC) AS posicao
    FROM fato_frequencia
),
todas_decadas AS (
    SELECT local_id, NULL AS decada_id, sexo, nome_id, SUM(frequencia) AS frequencia
    FROM fato_frequencia
    GROUP BY local_id, sexo, nome_id
),
todas_ordenadas AS (
    SELECT t.*, RANK() OVER (PARTITION BY local_id, sexo ORDER BY frequencia DESC) AS posicao
    FROM todas_decadas t
),
recalculado AS (
    SELECT local_id, decada_id, sexo, nome_id, frequencia, posicao FROM por_decada
    UNION ALL
    SELECT local_id, decada_id, sexo, nome_id, frequencia, posicao FROM todas_ordenadas
)
SELECT
    CASE WHEN a.local_id = 'BR' THEN 'Brasil' ELSE 'UF' END                  AS local,
    CASE WHEN a.decada_id IS NULL THEN 'todas as décadas' ELSE 'por década' END AS recorte,
    COUNT(*)                                          AS linhas_api,
    SUM(r.frequencia = a.frequencia)                  AS frequencia_igual,
    SUM(r.posicao = a.posicao)                        AS posicao_igual,
    SUM(r.nome_id IS NULL)                            AS sem_serie
FROM fato_ranking_api a
LEFT JOIN recalculado r
       ON r.local_id = a.local_id AND r.sexo = a.sexo AND r.nome_id = a.nome_id
      AND (r.decada_id = a.decada_id OR (r.decada_id IS NULL AND a.decada_id IS NULL))
WHERE a.sexo = 'T' OR a.local_id = 'BR'
GROUP BY 1, 2
ORDER BY 1, 2;
