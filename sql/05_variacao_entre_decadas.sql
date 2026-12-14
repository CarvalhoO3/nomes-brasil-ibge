-- Peso de cada nome em cada década ("por mil": a cada mil pessoas com um dos
-- nomes coletados nascidas na década, quantas têm este nome) e a variação
-- contra a década anterior, com LAG().
WITH por_decada AS (
    SELECT
        nome_id,
        decada_id,
        frequencia,
        1000.0 * frequencia / SUM(frequencia) OVER (PARTITION BY decada_id) AS por_mil
    FROM fato_frequencia
    WHERE local_id = 'BR' AND sexo = 'T'
),
com_anterior AS (
    SELECT
        p.*,
        LAG(p.por_mil)   OVER (PARTITION BY p.nome_id ORDER BY p.decada_id) AS por_mil_anterior,
        LAG(p.decada_id) OVER (PARTITION BY p.nome_id ORDER BY p.decada_id) AS decada_anterior
    FROM por_decada p
)
SELECT
    n.exibicao                                   AS nome,
    d.rotulo                                     AS decada,
    c.decada_id,
    c.frequencia,
    ROUND(c.por_mil, 2)                          AS por_mil,
    ROUND(c.por_mil_anterior, 2)                 AS por_mil_anterior,
    ROUND(c.por_mil - c.por_mil_anterior, 2)     AS variacao_por_mil
FROM com_anterior c
JOIN dim_nome   n ON n.nome_id = c.nome_id
JOIN dim_decada d ON d.decada_id = c.decada_id
WHERE c.decada_anterior = c.decada_id - 1
ORDER BY c.decada_id, variacao_por_mil DESC;
