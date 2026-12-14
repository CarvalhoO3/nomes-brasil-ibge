-- Para cada nome: em que década nasceu mais gente com ele e que parte de
-- todas as pessoas com o nome nasceu nessa década ("pct_no_pico").
-- Como o Censo 2010 conta quem estava vivo em 2010, as décadas recentes têm
-- mais gente para todos os nomes. Por isso a comparação com o "esperado":
-- a parte daquela década entre todas as pessoas dos nomes coletados.
WITH por_nome AS (
    SELECT
        f.nome_id,
        f.decada_id,
        f.frequencia,
        SUM(f.frequencia) OVER (PARTITION BY f.nome_id)                          AS total_nome,
        ROW_NUMBER()      OVER (PARTITION BY f.nome_id ORDER BY f.frequencia DESC) AS ordem
    FROM fato_frequencia f
    WHERE f.local_id = 'BR' AND f.sexo = 'T'
),
esperado AS (
    SELECT
        decada_id,
        1.0 * SUM(frequencia) / SUM(SUM(frequencia)) OVER () AS parte_esperada
    FROM fato_frequencia
    WHERE local_id = 'BR' AND sexo = 'T'
    GROUP BY decada_id
)
SELECT
    n.exibicao                                                   AS nome,
    p.total_nome                                                 AS pessoas,
    d.rotulo                                                     AS decada_pico,
    p.decada_id                                                  AS decada_pico_id,
    p.frequencia                                                 AS pessoas_no_pico,
    ROUND(100.0 * p.frequencia / p.total_nome, 1)                AS pct_no_pico,
    ROUND(100.0 * e.parte_esperada, 1)                           AS pct_esperado,
    ROUND(1.0 * p.frequencia / p.total_nome / e.parte_esperada, 2) AS vezes_o_esperado
FROM por_nome p
JOIN esperado   e ON e.decada_id = p.decada_id
JOIN dim_nome   n ON n.nome_id = p.nome_id
JOIN dim_decada d ON d.decada_id = p.decada_id
WHERE p.ordem = 1
ORDER BY pct_no_pico DESC;
