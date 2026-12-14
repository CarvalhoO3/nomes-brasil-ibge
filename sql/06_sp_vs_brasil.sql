-- O mesmo pico, em São Paulo (UF 35) e no Brasil: década de pico e parte das
-- pessoas com o nome nascidas nela. Só nomes com 10 mil pessoas ou mais em SP.
WITH serie AS (
    SELECT
        nome_id,
        local_id,
        decada_id,
        frequencia,
        SUM(frequencia) OVER (PARTITION BY nome_id, local_id)                          AS total,
        ROW_NUMBER()    OVER (PARTITION BY nome_id, local_id ORDER BY frequencia DESC) AS ordem
    FROM fato_frequencia
    WHERE sexo = 'T' AND local_id IN ('BR', '35')
)
SELECT
    n.exibicao                                        AS nome,
    br.total                                          AS pessoas_br,
    dbr.rotulo                                        AS pico_br,
    ROUND(100.0 * br.frequencia / br.total, 1)        AS pct_no_pico_br,
    sp.total                                          AS pessoas_sp,
    dsp.rotulo                                        AS pico_sp,
    ROUND(100.0 * sp.frequencia / sp.total, 1)        AS pct_no_pico_sp,
    ROUND(100.0 * sp.frequencia / sp.total - 100.0 * br.frequencia / br.total, 1) AS diferenca_pontos
FROM serie br
JOIN serie sp       ON sp.nome_id = br.nome_id AND sp.local_id = '35' AND sp.ordem = 1
JOIN dim_nome n     ON n.nome_id = br.nome_id
JOIN dim_decada dbr ON dbr.decada_id = br.decada_id
JOIN dim_decada dsp ON dsp.decada_id = sp.decada_id
WHERE br.local_id = 'BR' AND br.ordem = 1 AND sp.total >= 10000
ORDER BY pct_no_pico_br DESC;
