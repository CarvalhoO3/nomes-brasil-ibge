-- Modelo estrela simples (SQLite). Recriado a cada execução do analise.py.
-- Fato: quantas pessoas recenseadas em 2010 têm o nome, por década de
-- nascimento, local (Brasil ou UF) e sexo.

CREATE TABLE dim_nome (
    nome_id   INTEGER PRIMARY KEY,
    nome      TEXT NOT NULL UNIQUE,      -- como a API devolve: maiúsculas, sem acento
    exibicao  TEXT NOT NULL              -- "MARIA" -> "Maria"
);

CREATE TABLE dim_decada (
    decada_id    INTEGER PRIMARY KEY,    -- 0 = antes de 1930 ... 8 = 2000 a 2009
    periodo_api  TEXT NOT NULL UNIQUE,   -- texto original: "1930[" ou "[1950,1960["
    inicio       INTEGER,                -- NULL para "antes de 1930"
    rotulo       TEXT NOT NULL           -- "antes de 1930", "1950", ...
);

CREATE TABLE dim_local (
    local_id        TEXT PRIMARY KEY,    -- "BR" ou código IBGE da UF ("35")
    sigla           TEXT NOT NULL,
    nome            TEXT NOT NULL,
    regiao          TEXT,
    populacao_2010  INTEGER              -- população recenseada (vem da própria API)
);

CREATE TABLE dim_sexo (
    sexo       TEXT PRIMARY KEY,         -- T (todos), M, F
    descricao  TEXT NOT NULL
);

CREATE TABLE fato_frequencia (
    nome_id     INTEGER NOT NULL REFERENCES dim_nome,
    decada_id   INTEGER NOT NULL REFERENCES dim_decada,
    local_id    TEXT    NOT NULL REFERENCES dim_local,
    sexo        TEXT    NOT NULL REFERENCES dim_sexo,
    frequencia  INTEGER NOT NULL CHECK (frequencia >= 0),
    PRIMARY KEY (nome_id, decada_id, local_id, sexo)
);

-- Rankings como a API publica (20 nomes por consulta), guardados para conferência.
CREATE TABLE fato_ranking_api (
    local_id    TEXT    NOT NULL REFERENCES dim_local,
    decada_id   INTEGER REFERENCES dim_decada,   -- NULL = todas as décadas
    sexo        TEXT    NOT NULL REFERENCES dim_sexo,
    posicao     INTEGER NOT NULL,
    nome_id     INTEGER NOT NULL REFERENCES dim_nome,
    frequencia  INTEGER NOT NULL
);

CREATE INDEX ix_fato_local_sexo ON fato_frequencia (local_id, sexo, decada_id);
