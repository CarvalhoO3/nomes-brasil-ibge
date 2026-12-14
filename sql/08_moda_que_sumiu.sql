-- Nomes que viraram moda e sumiram: pico entre 1940 e 1989 e, na década
-- 2000-2009, peso ("por mil", como na consulta 05) bem abaixo do pico.
WITH por_decada AS (
    SELECT nome_id, decada_id,
           1000.0 * frequencia / SUM(frequencia) OVER (PARTITION BY decada_id) AS por_mil
    FROM fato_frequencia
    WHERE local_id = 'BR' AND sexo = 'T'
),
resumo AS (
    SELECT
        nome_id,
        decada_id,
        por_mil,
        MAX(por_mil)          OVER (PARTITION BY nome_id)                      AS pico_por_mil,
        FIRST_VALUE(decada_id) OVER (PARTITION BY nome_id ORDER BY por_mil DESC) AS decada_pico
    FROM por_decada
)
SELECT
    n.exibicao                                   AS nome,
    d.rotulo                                     AS decada_pico,
    ROUND(r.pico_por_mil, 2)                     AS pico_por_mil,
    ROUND(r.por_mil, 2)                          AS por_mil_2000,
    ROUND(100.0 * r.por_mil / r.pico_por_mil, 1) AS pct_do_pico_em_2000
FROM resumo r
JOIN dim_nome   n ON n.nome_id = r.nome_id
JOIN dim_decada d ON d.decada_id = r.decada_pico
WHERE r.decada_id = 8 AND r.decada_pico BETWEEN 2 AND 6
ORDER BY pct_do_pico_em_2000;
