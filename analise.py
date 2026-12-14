"""
Nomes do Brasil (Censo 2010, API de Nomes do IBGE): como um nome vira moda e some.

O que faz:
1. Coleta (coletor.py): rankings e séries por década da API, com cache em
   dados/cache/, pausa entre chamadas e novas tentativas.
2. Transforma o JSON aninhado em tabelas e confere os dados.
3. Carrega um modelo estrela em SQLite (dados/nomes.sqlite, recriado a cada vez).
4. Roda as consultas da pasta sql/ e salva cada resultado em resultados/.
5. Gera os gráficos, resultados/numeros.json, resultados/conclusoes.md,
   o painel.html, a imagem do LinkedIn e atualiza as conclusões do README.

Como rodar:  python -I analise.py
"""
import html
import json
import re
import sqlite3
import sys
from math import comb
from pathlib import Path
from string import Template

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

PASTA = Path(__file__).resolve().parent
sys.path.insert(0, str(PASTA))  # com "python -I" a pasta do script não entra sozinha
from coletor import coletar  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
DADOS = PASTA / "dados"
SQL = PASTA / "sql"
RESULTADOS = PASTA / "resultados"
GRAFICOS = PASTA / "graficos"
BANCO = DADOS / "nomes.sqlite"
MIN_PESSOAS = 50_000  # nomes raros variam muito; as conclusões usam nomes com 50 mil pessoas ou mais

# períodos como a API escreve -> id da década
PERIODOS = {"1930[": (0, None, "antes de 1930")}
for i, inicio in enumerate(range(1930, 2001, 10), start=1):
    PERIODOS[f"[{inicio},{inicio + 10}["] = (i, inicio, str(inicio))


def decada_do_ranking(param):
    """No ranking, o parâmetro decada=D devolve quem nasceu de D-10 a D-1
    (decada=1950 traz o mesmo número que o período [1940,1950[ da série).
    A conferência em sql/03 mostra que essa leitura bate com as séries."""
    if param is None:
        return None
    return 0 if param == 1930 else (param - 1930) // 10


# ---------- 1 e 2. coleta, transformação e conferência ----------

def transformar(bruto):
    """JSON aninhado da API -> tabelas (DataFrames) no formato do modelo estrela."""
    nomes = pd.DataFrame({"nome": bruto["nomes"]})
    nomes["nome_id"] = range(1, len(nomes) + 1)
    nomes["exibicao"] = nomes["nome"].str.title()
    id_do_nome = dict(zip(nomes["nome"], nomes["nome_id"]))

    decadas = pd.DataFrame(
        [(i, periodo, inicio, rotulo) for periodo, (i, inicio, rotulo) in PERIODOS.items()],
        columns=["decada_id", "periodo_api", "inicio", "rotulo"])

    pop = {str(p["localidade"]): p["res"][0]["populacao"] for p in bruto["populacao"]}
    locais = pd.DataFrame([{
        "local_id": str(e["id"]), "sigla": e["sigla"], "nome": e["nome"],
        "regiao": e["regiao"]["nome"], "populacao_2010": pop.get(str(e["id"]))} for e in bruto["estados"]])
    locais = pd.concat([pd.DataFrame([{"local_id": "BR", "sigla": "BR", "nome": "Brasil",
                                       "regiao": None, "populacao_2010": locais["populacao_2010"].sum()}]),
                        locais], ignore_index=True)

    sexos = pd.DataFrame({"sexo": ["T", "M", "F"], "descricao": ["Todos", "Masculino", "Feminino"]})

    # séries: uma linha por nome x década x local x sexo ("desaninha" o campo res)
    linhas, periodos_estranhos = [], set()
    for s in bruto["series"]:
        for item in s["res"]:
            if item["periodo"] not in PERIODOS:
                periodos_estranhos.add(item["periodo"])
                continue
            linhas.append((id_do_nome[s["nome"]], PERIODOS[item["periodo"]][0],
                           s["local"], s["sexo"], item["frequencia"]))
    fato = pd.DataFrame(linhas, columns=["nome_id", "decada_id", "local_id", "sexo", "frequencia"])

    ranking = pd.DataFrame(bruto["rankings"])
    ranking["decada_id"] = ranking["decada_param"].map(decada_do_ranking).astype("Int64")
    ranking["nome_id"] = ranking["nome"].map(id_do_nome)
    ranking = ranking.rename(columns={"local": "local_id"})[
        ["local_id", "decada_id", "sexo", "posicao", "nome_id", "frequencia"]]

    conferir(fato, ranking, periodos_estranhos, nomes)
    return {"dim_nome": nomes[["nome_id", "nome", "exibicao"]], "dim_decada": decadas,
            "dim_local": locais, "dim_sexo": sexos, "fato_frequencia": fato,
            "fato_ranking_api": ranking}


def conferir(fato, ranking, periodos_estranhos, nomes):
    """Checagens antes de carregar. Mostra tudo na tela; para se algo grave aparecer."""
    print("\nConferência dos dados")
    duplicadas = int(fato.duplicated(["nome_id", "decada_id", "local_id", "sexo"]).sum())
    negativas = int((fato["frequencia"] < 0).sum())
    print(f"  {len(fato):,} linhas na tabela fato; {duplicadas} repetidas; {negativas} negativas; "
          f"períodos fora do esperado: {sorted(periodos_estranhos) or 'nenhum'}")
    if duplicadas or negativas or periodos_estranhos:
        raise SystemExit("Dados com problema: veja as linhas acima.")

    br = fato[fato["local_id"] == "BR"].pivot_table(
        index=["nome_id", "decada_id"], columns="sexo", values="frequencia", aggfunc="sum")
    sem_t = br["T"].isna().sum()
    soma_mf = br[["M", "F"]].sum(axis=1, min_count=1)
    dif = (soma_mf - br["T"]).abs()
    print(f"  Brasil: {len(br)} pares nome x década; {sem_t} sem total; "
          f"M + F diferente do total em {int((dif > 0).sum())} pares "
          f"(maior diferença: {int(dif.max())} pessoas)")

    por_local = fato[fato["sexo"] == "T"].groupby(["nome_id", "local_id"])["frequencia"].sum().unstack()
    soma_ufs = por_local.drop(columns="BR").sum(axis=1)
    dif_uf = (soma_ufs / por_local["BR"] - 1) * 100
    print(f"  Soma das 27 UFs contra o Brasil, por nome: diferença entre "
          f"{dif_uf.min():.2f}% e {dif_uf.max():.2f}% (mediana {dif_uf.median():.2f}%)")

    decadas_por_nome = fato[(fato["local_id"] == "BR") & (fato["sexo"] == "T")].groupby("nome_id").size()
    incompletos = nomes.set_index("nome_id").loc[decadas_por_nome[decadas_por_nome < 9].index, "nome"]
    print(f"  Nomes sem alguma década publicada no Brasil: {len(incompletos)} "
          f"({', '.join(incompletos.head(8)) or 'nenhum'})")
    print(f"  Rankings da API sem nome correspondente: {int(ranking['nome_id'].isna().sum())}")


def carregar_banco(tabelas):
    DADOS.mkdir(exist_ok=True)
    BANCO.unlink(missing_ok=True)
    con = sqlite3.connect(BANCO)
    con.executescript((SQL / "00_esquema.sql").read_text(encoding="utf-8"))
    for nome, df in tabelas.items():
        df.to_sql(nome, con, index=False, if_exists="append")
    con.commit()
    return con


def rodar_consultas(con):
    RESULTADOS.mkdir(exist_ok=True)
    r = {}
    for arquivo in sorted(SQL.glob("*.sql")):
        if arquivo.stem == "00_esquema":
            continue
        df = pd.read_sql_query(arquivo.read_text(encoding="utf-8"), con)
        df.to_csv(RESULTADOS / f"{arquivo.stem}.csv", index=False, encoding="utf-8-sig")
        r[arquivo.stem] = df
    return r


# ---------- 3. estatística em Python: o ano médio é mais cedo em São Paulo? ----------

def sp_antes_do_brasil(con):
    """Ano médio de nascimento de cada nome em SP e no resto do país.

    O resto do país é o Brasil menos SP, nome a nome e década a década: comparar
    SP com o Brasil inteiro seria comparar SP com uma conta que já inclui SP.
    O Censo conta quem estava vivo em 2010, e a população de SP é um pouco mais
    velha que a do resto do país. Para não confundir isso com moda, cada ano médio é
    comparado com o ano médio de todos os nomes coletados no mesmo lugar:
        diferença = (nome em SP - todos em SP) - (nome no resto - todos no resto)
    Negativo = o nome é, em SP, mais "antigo" do que no resto do país (moda que chegou
    antes ou migração; o Censo 2010 não separa as duas).
    Teste do sinal (binomial exato): se não houvesse diferença, cada nome teria
    50% de chance de cair de cada lado.
    """
    f = pd.read_sql_query("""
        SELECT f.nome_id, n.exibicao AS nome, f.local_id, f.decada_id, d.inicio, f.frequencia
        FROM fato_frequencia f
        JOIN dim_decada d ON d.decada_id = f.decada_id
        JOIN dim_nome n   ON n.nome_id = f.nome_id
        WHERE f.sexo = 'T' AND f.local_id IN ('BR', '35')""", con)
    resto = f[f["local_id"] == "BR"].merge(
        f.loc[f["local_id"] == "35", ["nome_id", "decada_id", "frequencia"]],
        on=["nome_id", "decada_id"], how="left", suffixes=("", "_sp"))
    resto["frequencia"] = resto["frequencia"] - resto["frequencia_sp"].fillna(0)
    resto["local_id"] = "RESTO"
    f = pd.concat([f, resto[f.columns]], ignore_index=True)
    # meio de cada década; "antes de 1930" vira 1925 nos dois lugares (mesma regra dos dois lados)
    f["ano"] = f["inicio"].fillna(1920) + 5
    f["peso"] = f["ano"] * f["frequencia"]
    geral = f.groupby("local_id")[["peso", "frequencia"]].sum()
    geral = geral["peso"] / geral["frequencia"]
    por_nome = f.groupby(["nome", "local_id"])[["peso", "frequencia"]].sum()
    por_nome["ano_medio"] = por_nome["peso"] / por_nome["frequencia"]
    tab = por_nome.unstack("local_id")
    df = pd.DataFrame({
        "nome": tab.index,
        "pessoas_br": tab[("frequencia", "BR")].values,
        "pessoas_sp": tab[("frequencia", "35")].values,
        "ano_medio_resto": tab[("ano_medio", "RESTO")].round(1).values,
        "ano_medio_sp": tab[("ano_medio", "35")].round(1).values,
    })
    df["diferenca_anos"] = ((tab[("ano_medio", "35")] - geral["35"])
                            - (tab[("ano_medio", "RESTO")] - geral["RESTO"])).round(2).values
    df = df[df["pessoas_sp"] >= 10_000].sort_values("diferenca_anos").reset_index(drop=True)
    df.to_csv(RESULTADOS / "09_sp_antes_do_brasil.csv", index=False, encoding="utf-8-sig")

    n = len(df)
    antes = int((df["diferenca_anos"] < 0).sum())
    depois = int((df["diferenca_anos"] > 0).sum())
    m = antes + depois  # empates exatos ficam fora do teste
    k = max(antes, depois)
    p = min(1.0, 2 * sum(comb(m, i) for i in range(k, m + 1)) / 2 ** m)
    # intervalo de 95% (Wilson) para a proporção de nomes com ano médio mais cedo em SP
    z, prop = 1.96, antes / n
    centro = (prop + z * z / (2 * n)) / (1 + z * z / n)
    margem = z * ((prop * (1 - prop) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return df, {"n": n, "antes": antes, "depois": depois, "p": p,
            "ic_baixo": centro - margem, "ic_alto": centro + margem,
                "mediana": float(df["diferenca_anos"].median()),
                "media_geral_resto": float(geral["RESTO"]), "media_geral_sp": float(geral["35"])}


# ---------- 4. números e conclusões ----------

def br(valor, casas=1):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def inteiro(valor):
    return br(int(valor), 0)


def mil(valor):
    return br(valor / 1e6, 1) + " milhões" if valor >= 1e6 else br(valor / 1e3, 0) + " mil"


def rotulo_decada(r):
    return r if r.startswith("antes") else f"anos {r}"


def calcular_numeros(r, est, bruto):
    g = r["01_visao_geral"].iloc[0]
    conf = r["03_conferencia_ranking"]
    conf_br = conf[conf["local"] == "Brasil"]
    conc = r["04_pico_e_concentracao"]
    var = r["05_variacao_entre_decadas"]
    sp = r["06_sp_vs_brasil"].set_index("nome")
    uf = r["07_concentracao_uf"]
    sumiu = r["08_moda_que_sumiu"]

    grandes = conc[conc["pessoas"] >= MIN_PESSOAS]
    completos = grandes[grandes["decada_pico_id"] <= 7]   # pico até 1999: dá para ver a queda
    lider = completos.iloc[0]
    lider_geral = grandes.iloc[0]
    segundo = completos.iloc[1]
    serie_lider = var[var["nome"] == lider["nome"]].set_index("decada_id")
    queda = 100 * (1 - serie_lider.loc[8, "frequencia"] / serie_lider.loc[7, "frequencia"])

    sumiu_g = sumiu.merge(grandes[["nome", "pessoas"]], on="nome")
    sumiu_top = sumiu_g.iloc[0]
    ult = var[var["decada_id"] == 8]
    subiu = ult.sort_values("variacao_por_mil", ascending=False).iloc[0]
    caiu = ult.sort_values("variacao_por_mil").iloc[0]

    uf1 = uf[(uf["ordem_uf"] == 1)].merge(grandes[["nome"]], on="nome")
    uf_top = uf1.sort_values("quociente", ascending=False).iloc[0]

    t = {
        "nomes": inteiro(g["nomes"]),
        "linhas_fato": inteiro(g["linhas_fato"]),
        "linhas_ranking": inteiro(g["linhas_ranking_api"]),
        "consultas_api": inteiro(bruto["chamadas_api"] + bruto["lidas_cache"]),
        "pessoas_cobertas": mil(g["pessoas_cobertas"]),
        "populacao": mil(g["populacao_2010"]),
        "pct_cobertura": br(g["pct_populacao_coberta"]),
        "rankings_br": inteiro(conf_br["linhas_api"].sum()),
        "rankings_br_iguais": inteiro(conf_br["posicao_igual"].sum()),
        "min_pessoas": inteiro(MIN_PESSOAS),
        "lider": lider["nome"],
        "lider_pessoas": inteiro(lider["pessoas"]),
        "lider_decada": rotulo_decada(lider["decada_pico"]),
        "lider_pct": br(lider["pct_no_pico"]),
        "lider_esperado": br(lider["pct_esperado"]),
        "lider_vezes": br(lider["vezes_o_esperado"]),
        "lider_queda": br(queda, 0),
        "lider_sp_pct": br(sp.loc[lider["nome"], "pct_no_pico_sp"]),
        "segundo": segundo["nome"],
        "segundo_pct": br(segundo["pct_no_pico"]),
        "segundo_decada": rotulo_decada(segundo["decada_pico"]),
        "recente": lider_geral["nome"],
        "recente_pct": br(lider_geral["pct_no_pico"]),
        "recente_decada": rotulo_decada(lider_geral["decada_pico"]),
        "n_pico_2000": inteiro((grandes["decada_pico_id"] == 8).sum()),
        "n_grandes": inteiro(len(grandes)),
        "sumiu": sumiu_top["nome"],
        "sumiu_decada": rotulo_decada(sumiu_top["decada_pico"]),
        "sumiu_pct": br(sumiu_top["pct_do_pico_em_2000"]),
        "subiu": subiu["nome"], "subiu_de": br(subiu["por_mil_anterior"], 1), "subiu_para": br(subiu["por_mil"], 1),
        "caiu": caiu["nome"], "caiu_de": br(caiu["por_mil_anterior"], 1), "caiu_para": br(caiu["por_mil"], 1),
        "sp_n": inteiro(est["n"]),
        "sp_antes": inteiro(est["antes"]),
        "sp_pct": br(100 * est["antes"] / est["n"]),
        "sp_mediana": br(abs(est["mediana"])),
        "sp_ic_baixo": br(100 * est["ic_baixo"]),
        "sp_ic_alto": br(100 * est["ic_alto"]),
        "sp_p": "menos de 0,001" if est["p"] < 0.001 else br(est["p"], 3),
        "uf_nome": uf_top["nome"], "uf_sigla": uf_top["uf"], "uf_vezes": br(uf_top["quociente"]),
    }
    conclusoes = [
        f"Pico mais concentrado: das {t['lider_pessoas']} pessoas chamadas {t['lider']} no Censo 2010, "
        f"{t['lider_pct']}% nasceram nos {t['lider_decada']}. Se o nome seguisse o mesmo ritmo dos "
        f"{t['nomes']} nomes coletados, seriam {t['lider_esperado']}% ({t['lider_vezes']} vezes menos). "
        f"Na década seguinte nasceram {t['lider_queda']}% menos {t['lider']}s.",
        f"Entre os {t['n_grandes']} nomes com {t['min_pessoas']} pessoas ou mais, {t['n_pico_2000']} tiveram "
        f"o pico em 2000-2009, a última década do Censo. O mais concentrado deles é {t['recente']} "
        f"({t['recente_pct']}%), mas a base termina em 2010 e ainda não mostra se esses nomes caíram. "
        f"Com o ciclo completo, depois de {t['lider']} vem {t['segundo']} ({t['segundo_pct']}% nos "
        f"{t['segundo_decada']}).",
        f"Moda que sumiu: {t['sumiu']} teve o pico nos {t['sumiu_decada']}; em 2000-2009 o peso do nome "
        f"entre os nomes coletados era só {t['sumiu_pct']}% do que foi no pico. De 1990-1999 para 2000-2009, o "
        f"que mais ganhou espaço foi {t['subiu']} (de {t['subiu_de']} para {t['subiu_para']} por mil entre os nomes coletados) e o "
        f"que mais perdeu foi {t['caiu']} (de {t['caiu_de']} para {t['caiu_para']}).",
        f"São Paulo contra o resto do país: em SP, {t['lider_sp_pct']}% das {t['lider']}s "
        f"também nasceram nos {t['lider_decada']}. Descontando que a população de SP é mais velha, em "
        f"{t['sp_antes']} de {t['sp_n']} nomes ({t['sp_pct']}%) o ano médio de nascimento em SP vem antes "
        f"do resto do país (Brasil menos SP), com mediana de {t['sp_mediana']} ano. O intervalo de 95% dessa proporção vai de "
        f"{t['sp_ic_baixo']}% a {t['sp_ic_alto']}%, bem acima de metade, e o teste do sinal dá p {t['sp_p']}. "
        f"Pode ser moda que chegou antes em SP ou migração: o Censo registra a UF onde a pessoa morava em 2010, "
        f"e entre as maiores diferenças estão nomes muito comuns no Nordeste, como Antonia, Francisco e Francisca. "
        f"Com esses dados não dá para separar as duas.",
        f"Onde o nome é regional: {t['uf_nome']} é o nome (com {t['min_pessoas']} pessoas ou mais) mais "
        f"concentrado numa UF: em {t['uf_sigla']} é {t['uf_vezes']} vezes mais comum, por habitante, do que "
        f"no Brasil.",
        f"Base: {t['nomes']} nomes cobrem {t['pessoas_cobertas']} de pessoas, {t['pct_cobertura']}% da "
        f"população recenseada em 2010. Os {t['rankings_br']} rankings nacionais refeitos em SQL a partir "
        f"da tabela fato batem com os publicados pela API em {t['rankings_br_iguais']} posições.",
    ]
    return t, conclusoes


# ---------- 5. gráficos ----------

COBALTO = "#2B45D8"
TERRACOTA = "#C2410C"
TINTA = "#18202D"
GRAFITE = "#475163"
MARCA = "#F2C230"
CINZA = "#9AA3B2"
PAPEL = "#F7F8F5"


def estilo():
    plt.rcParams.update({
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#b9bec7", "axes.titlesize": 13, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.titlepad": 12,
        "text.color": TINTA, "axes.labelcolor": GRAFITE,
        "xtick.color": GRAFITE, "ytick.color": GRAFITE,
    })


def salvar(fig, nome):
    fig.tight_layout()
    fig.savefig(GRAFICOS / nome, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def eixo_decadas(ax, rotulos, fonte=9):
    ax.set_xticks(range(len(rotulos)))
    ax.set_xticklabels([r.replace("antes de ", "antes\nde ") for r in rotulos], fontsize=fonte)


def colunas_nome(ax, pct, esperado, rotulos, titulo, fonte=9, teto=None):
    pico = int(pd.Series(pct).idxmax())
    cores = [MARCA if i == pico else COBALTO for i in range(len(pct))]
    ax.bar(range(len(pct)), pct, color=cores, width=0.72, edgecolor=[TINTA if i == pico else "none" for i in range(len(pct))])
    ax.plot(range(len(esperado)), esperado, color=TINTA, linestyle=(0, (3, 3)), linewidth=1.2,
            marker="o", markersize=3, label="ritmo dos nomes coletados")
    ax.text(pico, pct[pico] + 1.5, f"{br(pct[pico])}%", ha="center", fontsize=fonte + 1, fontweight="bold")
    eixo_decadas(ax, rotulos, fonte)
    ax.set_ylim(0, (teto or max(max(pct), max(esperado))) * 1.18)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title(titulo, fontsize=12)


def graficos(r, painel, est_df, t):
    estilo()
    rot = painel["decadas"]
    esperado = painel["esperado"]
    nomes = {n["n"]: n for n in painel["nomes"]}

    def pct(nome):
        s = nomes[nome]["t"]
        tot = sum(s)
        return [100 * v / tot for v in s]

    # 1. pequenos múltiplos: líder, moda que sumiu, nome recente e Maria
    escolhidos = [t["lider"], t["sumiu"], t["recente"], "Maria"]
    fig, eixos = plt.subplots(2, 2, figsize=(11, 8))
    teto = max(max(pct(nome)) for nome in escolhidos)  # mesma escala nos 4, para comparar
    for ax, nome in zip(eixos.flat, escolhidos):
        colunas_nome(ax, pct(nome), esperado, rot, nome, teto=teto)
    eixos[0, 0].legend(loc="upper left", frameon=False, fontsize=9)
    fig.suptitle("Em que década nasceram as pessoas com cada nome (% do total do nome)\n"
                 "Em amarelo, a década de pico. Fonte: IBGE, Censo 2010.",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout(h_pad=2.5)
    salvar(fig, "modas_por_decada.png")

    # 2. nomes com o pico mais concentrado (ciclo completo)
    conc = r["04_pico_e_concentracao"]
    df = conc[(conc["pessoas"] >= MIN_PESSOAS) & (conc["decada_pico_id"] <= 7)].head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(range(len(df)), df["pct_no_pico"], color=COBALTO, height=0.66)
    ax.set_yticks(range(len(df)))
    ax.set_yticklabels(df["nome"])
    for y, (v, d) in enumerate(zip(df["pct_no_pico"], df["decada_pico"])):
        ax.text(v, y, f"  {br(v)}% nos {rotulo_decada(d).replace('anos ', '')}", va="center", fontsize=9.5)
    ax.set_xlim(0, 100)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title(f"Nomes com o pico mais concentrado numa década\n"
                 f"(pico até 1999 e {t['min_pessoas']} pessoas ou mais)")
    salvar(fig, "pico_concentrado.png")

    # 3. SP contra o Brasil: diferença de ano médio, já descontada a idade
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    dif = est_df["diferenca_anos"].clip(-6, 6)
    caixas = list(range(-6, 7))
    cont = pd.cut(dif, bins=[b - 0.5 for b in caixas] + [6.5], labels=caixas).value_counts().sort_index()
    ax.bar(cont.index.astype(int), cont.values, color=[COBALTO if c < 0 else CINZA for c in cont.index.astype(int)], width=0.8)
    ax.axvline(0, color=TINTA, linestyle=(0, (3, 3)), linewidth=1)
    ax.set_xticks(caixas)
    ax.set_xticklabels([f"{c}" if abs(c) < 6 else ("-6 ou menos" if c < 0 else "6 ou mais") for c in caixas], fontsize=8.5)
    ax.set_xlabel("Anos de diferença no ano médio de nascimento (SP menos resto do país, já descontada a idade)")
    ax.set_ylabel("Nomes")
    ax.grid(axis="y", color="#e6e9ed")
    ax.set_axisbelow(True)
    ax.set_title(f"Em {t['sp_antes']} de {t['sp_n']} nomes, SP tem o ano médio antes do resto do país (barras azuis)")
    salvar(fig, "sp_antes_do_brasil.png")

    # 4. modas que sumiram
    sumiu = r["08_moda_que_sumiu"].merge(conc[conc["pessoas"] >= MIN_PESSOAS][["nome"]], on="nome").head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(range(len(sumiu)), sumiu["pct_do_pico_em_2000"], color=CINZA, height=0.66)
    ax.set_yticks(range(len(sumiu)))
    ax.set_yticklabels(sumiu["nome"])
    for y, (v, d) in enumerate(zip(sumiu["pct_do_pico_em_2000"], sumiu["decada_pico"])):
        ax.text(v, y, f"  {br(v)}% (pico nos {d})", va="center", fontsize=9.5)
    ax.set_xlim(0, sumiu["pct_do_pico_em_2000"].max() * 2.2)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Modas que sumiram: peso do nome em 2000-2009, em % do peso no pico")
    salvar(fig, "modas_que_sumiram.png")


def imagem_linkedin(painel, t):
    """Imagem 1080 x 1350 para o post (fica fora do repositório, como o linkedin.txt)."""
    estilo()
    nome = t["lider"]
    s = next(n for n in painel["nomes"] if n["n"] == nome)["t"]
    pct = [100 * v / sum(s) for v in s]
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100, facecolor="#ECEEE9")
    fig.text(0.07, 0.945, "Nomes do Brasil · Censo 2010 (IBGE)", fontsize=22, color=GRAFITE, weight="bold")
    fig.text(0.07, 0.80, f"{t['lider_pct']}%", fontsize=120, color=TINTA, weight="bold")
    fig.text(0.07, 0.775, f"das {t['lider_pessoas']} pessoas chamadas {nome}\nnasceram nos {t['lider_decada']}.",
             fontsize=31, color=TINTA, linespacing=1.3, va="top")
    fig.text(0.07, 0.66, f"{t['lider_vezes']} vezes o esperado pelo ritmo dos {t['nomes']} nomes analisados.",
             fontsize=19, color=GRAFITE)
    ax = fig.add_axes([0.08, 0.16, 0.86, 0.41], facecolor="#ECEEE9")
    colunas_nome(ax, pct, painel["esperado"], painel["decadas"], "", fonte=15)
    ax.tick_params(axis="y", labelsize=14)
    ax.legend(loc="upper left", frameon=False, fontsize=15)
    ax.set_title(f"Em que década nasceram as {nome}s (% do total)", fontsize=19, loc="left", pad=16)
    fig.text(0.07, 0.065, "Luan Carvalho · github.com/CarvalhoO3/nomes-brasil-ibge",
             fontsize=21, color=TINTA, weight="bold")
    fig.text(0.07, 0.035, "Fonte: API de Nomes do IBGE (Censo Demográfico 2010)", fontsize=15, color=GRAFITE)
    fig.savefig(PASTA / "linkedin-imagem.png", dpi=100, facecolor="#ECEEE9")
    plt.close(fig)


# ---------- 6. dados do painel, painel e README ----------

def dados_painel(con, r, est_df, est):
    dec = pd.read_sql_query("SELECT decada_id, rotulo FROM dim_decada ORDER BY decada_id", con)
    ufs = pd.read_sql_query(
        "SELECT local_id, sigla, nome, regiao, populacao_2010 FROM dim_local WHERE local_id <> 'BR' ORDER BY sigla", con)
    f = pd.read_sql_query("""
        SELECT n.exibicao AS nome, f.decada_id, f.local_id, f.sexo, f.frequencia
        FROM fato_frequencia f JOIN dim_nome n ON n.nome_id = f.nome_id""", con)
    pop_br = int(pd.read_sql_query("SELECT populacao_2010 FROM dim_local WHERE local_id='BR'", con).iloc[0, 0])

    def serie(df):
        s = df.set_index("decada_id")["frequencia"].reindex(range(9), fill_value=0)
        return [int(v) for v in s]

    nomes = []
    for nome, d in f.groupby("nome"):
        br_ = d[d["local_id"] == "BR"]
        uf_tot = d[(d["local_id"] != "BR")].groupby("local_id")["frequencia"].sum()
        nomes.append({
            "n": nome,
            "t": serie(br_[br_["sexo"] == "T"]), "m": serie(br_[br_["sexo"] == "M"]),
            "f": serie(br_[br_["sexo"] == "F"]), "sp": serie(d[(d["local_id"] == "35") & (d["sexo"] == "T")]),
            "uf": [int(uf_tot.get(u, 0)) for u in ufs["local_id"]],
        })
    tot = [sum(n["t"][i] for n in nomes) for i in range(9)]
    esperado = [100 * v / sum(tot) for v in tot]

    conc = r["04_pico_e_concentracao"]
    var = r["05_variacao_entre_decadas"]
    ult = var[var["decada_id"] == 8]
    grandes = set(conc.loc[conc["pessoas"] >= MIN_PESSOAS, "nome"])
    sumiu = r["08_moda_que_sumiu"]
    return {
        "decadas": dec["rotulo"].tolist(),
        "esperado": [round(e, 2) for e in esperado],
        "pop_br": pop_br,
        "ufs": [{"s": u.sigla, "n": u.nome, "r": u.regiao, "p": int(u.populacao_2010)} for u in ufs.itertuples()],
        "nomes": nomes,
        "min_pessoas": MIN_PESSOAS,
        "conc": [{"n": c.nome, "p": int(c.pessoas), "d": int(c.decada_pico_id), "pct": float(c.pct_no_pico),
                  "esp": float(c.pct_esperado), "x": float(c.vezes_o_esperado)}
                 for c in conc[conc["pessoas"] >= MIN_PESSOAS].itertuples()],
        "sumiu": [{"n": s.nome, "d": s.decada_pico, "pct": float(s.pct_do_pico_em_2000),
                   "pico": float(s.pico_por_mil), "agora": float(s.por_mil_2000)}
                  for s in sumiu[sumiu["nome"].isin(grandes)].head(15).itertuples()],
        "subiu": [{"n": v.nome, "de": float(v.por_mil_anterior), "para": float(v.por_mil), "dif": float(v.variacao_por_mil)}
                  for v in ult.sort_values("variacao_por_mil", ascending=False).head(15).itertuples()],
        "caiu": [{"n": v.nome, "de": float(v.por_mil_anterior), "para": float(v.por_mil), "dif": float(v.variacao_por_mil)}
                 for v in ult.sort_values("variacao_por_mil").head(15).itertuples()],
        "sp": [{"n": s.nome, "dif": float(s.diferenca_anos), "resto": float(s.ano_medio_resto), "sp": float(s.ano_medio_sp)}
               for s in est_df.itertuples()],
    }


def gerar_painel(t, conclusoes, painel):
    valores = {chave: html.escape(str(valor)) for chave, valor in t.items()}
    for n, c in enumerate(conclusoes, start=1):
        valores[f"achado{n}"] = html.escape(c)
    # JSON compacto; "</" escapado para não fechar a tag <script> por engano
    valores["dados_json"] = json.dumps(painel, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    modelo = Template((PASTA / "painel_modelo.html").read_text(encoding="utf-8"))
    (PASTA / "painel.html").write_text(modelo.substitute(valores), encoding="utf-8")


def atualizar_readme(t, conclusoes):
    """Reescreve no README o trecho entre os marcadores com os números desta execução."""
    readme = PASTA / "README.md"
    if not readme.exists():
        return
    texto = readme.read_text(encoding="utf-8")
    bloco = "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1))
    texto = re.sub(r"(<!-- CONCLUSOES:INICIO -->\n).*?(\n<!-- CONCLUSOES:FIM -->)",
                   lambda m: m.group(1) + bloco + m.group(2), texto, flags=re.S)
    # números soltos no texto do README: <!--n:chave-->valor<!--/n-->
    texto = re.sub(r"<!--n:(\w+)-->.*?<!--/n-->",
                   lambda m: f"<!--n:{m.group(1)}-->{t[m.group(1)]}<!--/n-->", texto)
    readme.write_text(texto, encoding="utf-8")


def destaques(t):
    """Os 3 números do cartão do portfólio (texto curto que se entende sozinho)."""
    return [
        {"numero": f"{t['lider_pct']}%", "texto": f"das pessoas chamadas {t['lider']} nasceram nos {t['lider_decada']}"},
        {"numero": f"{t['sp_pct']}%", "texto": "dos nomes comuns têm ano médio de nascimento mais cedo em SP"},
        {"numero": f"{t['uf_vezes']}x", "texto": f"mais comum é {t['uf_nome']} na {t['uf_sigla']} do que no Brasil, por habitante"},
    ]


def main():
    bruto = coletar()
    tabelas = transformar(bruto)
    con = carregar_banco(tabelas)
    r = rodar_consultas(con)
    est_df, est = sp_antes_do_brasil(con)
    painel = dados_painel(con, r, est_df, est)
    con.close()

    for nome, df in r.items():
        print(f"\n{nome}: {len(df)} linhas\n{df.head(8).to_string(index=False)}")
    print(f"\nSP antes do resto do país: {est['antes']} de {est['n']} nomes; depois: {est['depois']}; "
          f"mediana {est['mediana']:.2f} anos; teste do sinal p = {est['p']:.2e}")

    t, conclusoes = calcular_numeros(r, est, bruto)
    GRAFICOS.mkdir(exist_ok=True)
    graficos(r, painel, est_df, t)
    imagem_linkedin(painel, t)
    (RESULTADOS / "numeros.json").write_text(
        json.dumps({"texto": t, "conclusoes": conclusoes, "destaques": destaques(t)},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTADOS / "conclusoes.md").write_text(
        "\n".join(f"{i}. {c}" for i, c in enumerate(conclusoes, start=1)) + "\n", encoding="utf-8")
    if (PASTA / "painel_modelo.html").exists():
        gerar_painel(t, conclusoes, painel)
    atualizar_readme(t, conclusoes)

    print("\nConclusões")
    for i, c in enumerate(conclusoes, start=1):
        print(f"  {i}. {c}")
    print("\nPronto: resultados/, graficos/, painel.html e linkedin-imagem.png atualizados.")


if __name__ == "__main__":
    main()
