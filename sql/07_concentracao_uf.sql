-- Onde cada nome é mais comum: pessoas com o nome a cada 100 mil habitantes
-- da UF, e quantas vezes isso é a taxa do Brasil ("quociente"; 2 = o dobro).
WITH total_uf AS (
    SELECT nome_id, local_id, SUM(frequencia) AS pessoas
    FROM fato_frequencia
    WHERE sexo = 'T'
    GROUP BY nome_id, local_id
),
taxa AS (
    SELECT t.nome_id, t.local_id, t.pessoas,
           100000.0 * t.pessoas / l.populacao_2010 AS por_100_mil
    FROM total_uf t
    JOIN dim_local l ON l.local_id = t.local_id
),
comparado AS (
    SELECT
        u.nome_id,
        u.local_id,
        u.pessoas,
        u.por_100_mil,
        u.por_100_mil / br.por_100_mil AS quociente,
        ROW_NUMBER() OVER (PARTITION BY u.nome_id ORDER BY u.por_100_mil DESC) AS ordem_uf
    FROM taxa u
    JOIN taxa br ON br.nome_id = u.nome_id AND br.local_id = 'BR'
    WHERE u.local_id <> 'BR'
)
SELECT
    n.exibicao               AS nome,
    l.sigla                  AS uf,
    l.regiao,
    c.pessoas,
    ROUND(c.por_100_mil, 1)  AS por_100_mil,
    ROUND(c.quociente, 2)    AS quociente,
    c.ordem_uf
FROM comparado c
JOIN dim_nome  n ON n.nome_id = c.nome_id
JOIN dim_local l ON l.local_id = c.local_id
ORDER BY n.exibicao, c.ordem_uf;
