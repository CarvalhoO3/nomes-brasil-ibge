-- Os 20 nomes mais comuns de cada década de nascimento, no Brasil, por sexo
-- (T = todos). RANK() numera dentro de cada década e sexo; LAG() traz a
-- posição do mesmo nome na década anterior.
WITH posicoes AS (
    SELECT
        f.nome_id,
        f.decada_id,
        f.sexo,
        f.frequencia,
        RANK() OVER (PARTITION BY f.decada_id, f.sexo ORDER BY f.frequencia DESC) AS posicao
    FROM fato_frequencia f
    WHERE f.local_id = 'BR'
),
com_anterior AS (
    SELECT
        p.*,
        LAG(p.posicao)   OVER (PARTITION BY p.nome_id, p.sexo ORDER BY p.decada_id) AS posicao_anterior,
        LAG(p.decada_id) OVER (PARTITION BY p.nome_id, p.sexo ORDER BY p.decada_id) AS decada_anterior
    FROM posicoes p
)
SELECT
    d.rotulo      AS decada,
    c.decada_id,
    c.sexo,
    c.posicao,
    n.exibicao    AS nome,
    c.frequencia,
    -- só mostra a posição anterior se o nome estava no top 20 da década de antes
    CASE WHEN c.decada_anterior = c.decada_id - 1 AND c.posicao_anterior <= 20
         THEN c.posicao_anterior END AS posicao_decada_anterior
FROM com_anterior c
JOIN dim_nome   n ON n.nome_id = c.nome_id
JOIN dim_decada d ON d.decada_id = c.decada_id
WHERE c.posicao <= 20
ORDER BY c.decada_id, c.sexo, c.posicao;
