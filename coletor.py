"""
Coletor da API de Nomes do IBGE (Censo Demográfico 2010).

Documentação: https://servicodados.ibge.gov.br/api/docs/nomes?versao=2

O que faz, sem martelar a API:
- cada resposta fica guardada em dados/cache/ (um arquivo JSON por endereço);
  rodar de novo lê do disco e não chama a API;
- pausa de PAUSA segundos entre chamadas de verdade;
- até TENTATIVAS tentativas por chamada, com espera crescente (erro de rede,
  429 ou 5xx);
- várias séries de nomes vêm numa chamada só (nomes separados por "|").

Rodar sozinho (só baixa, sem análise):  python -I coletor.py
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import requests

BASE = "https://servicodados.ibge.gov.br/api"
PASTA = Path(__file__).resolve().parent
CACHE = PASTA / "dados" / "cache"
PAUSA = 0.6          # segundos entre chamadas à API
TENTATIVAS = 4
NOMES_POR_CHAMADA = 40
# no ranking, o parâmetro "decada" vai de 1930 a 2010 (veja DECADA_RANKING abaixo)
DECADAS_RANKING = list(range(1930, 2011, 10))
SEXOS = ["M", "F"]


class Coletor:
    def __init__(self, pausa=PAUSA):
        self.pausa = pausa
        self.sessao = requests.Session()
        self.sessao.headers["User-Agent"] = "estudo-dados-nomes/1.0 (python-requests)"
        self.chamadas_api = 0
        self.lidas_cache = 0
        self._ultima = 0.0
        CACHE.mkdir(parents=True, exist_ok=True)

    def get(self, caminho, params=None):
        """GET com cache em disco, pausa e novas tentativas."""
        params = dict(sorted((params or {}).items()))
        chave = caminho + "?" + "&".join(f"{k}={v}" for k, v in params.items())
        arquivo = CACHE / (hashlib.sha1(chave.encode()).hexdigest()[:16] + ".json")
        if arquivo.exists():
            self.lidas_cache += 1
            return json.loads(arquivo.read_text(encoding="utf-8"))["resposta"]

        for tentativa in range(1, TENTATIVAS + 1):
            espera = self.pausa - (time.monotonic() - self._ultima)
            if espera > 0:
                time.sleep(espera)
            self._ultima = time.monotonic()
            try:
                r = self.sessao.get(BASE + caminho, params=params, timeout=30)
                self.chamadas_api += 1
                if r.status_code == 429 or r.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {r.status_code}")
                r.raise_for_status()
                resposta = r.json()
                break
            except (requests.RequestException, ValueError) as erro:
                if tentativa == TENTATIVAS:
                    raise SystemExit(f"Falhou {TENTATIVAS} vezes: {chave} ({erro})")
                print(f"  tentativa {tentativa} falhou ({erro}); esperando {2 ** tentativa}s")
                time.sleep(2 ** tentativa)

        arquivo.write_text(json.dumps({"endereco": chave, "resposta": resposta}, ensure_ascii=False),
                           encoding="utf-8")
        return resposta

    # ---------- chamadas da API de nomes ----------

    def ranking(self, decada=None, sexo=None, localidade=None):
        params = {}
        if decada:
            params["decada"] = decada
        if sexo:
            params["sexo"] = sexo
        if localidade:
            params["localidade"] = localidade
        resposta = self.get("/v2/censos/nomes/ranking", params)
        return resposta[0]["res"] if resposta else []

    def series(self, nomes, sexo=None, localidade=None):
        """Frequência por década de nascimento de vários nomes, em lotes."""
        params = {}
        if sexo:
            params["sexo"] = sexo
        if localidade:
            params["localidade"] = localidade
        saida = []
        nomes = sorted(nomes)
        for i in range(0, len(nomes), NOMES_POR_CHAMADA):
            lote = "|".join(nomes[i:i + NOMES_POR_CHAMADA])
            saida.extend(self.get("/v2/censos/nomes/" + lote, params))
        return saida

    def estados(self):
        return self.get("/v1/localidades/estados")

    def populacao_uf(self):
        """A consulta agrupada por UF traz a população de cada UF no Censo 2010."""
        return self.get("/v2/censos/nomes/maria", {"groupBy": "UF"})


def coletar(c=None):
    """Baixa tudo o que a análise usa e devolve um dicionário com as respostas cruas."""
    c = c or Coletor()
    estados = c.estados()
    ufs = [str(e["id"]) for e in estados]

    # 1) rankings (20 nomes cada): eles definem quais nomes vão ter a série completa
    rankings = []
    def guardar(res, decada=None, sexo=None, local="BR"):
        for item in res:
            rankings.append({"local": local, "decada_param": decada, "sexo": sexo or "T",
                             "posicao": item["ranking"], "nome": item["nome"],
                             "frequencia": item["frequencia"]})

    print("Rankings")
    guardar(c.ranking())
    for s in SEXOS:
        guardar(c.ranking(sexo=s), sexo=s)
    for d in DECADAS_RANKING:
        guardar(c.ranking(decada=d), decada=d)
        for s in SEXOS:
            guardar(c.ranking(decada=d, sexo=s), decada=d, sexo=s)
    for uf in ufs:
        guardar(c.ranking(localidade=uf), local=uf)
        for s in SEXOS:
            guardar(c.ranking(localidade=uf, sexo=s), sexo=s, local=uf)
    for uf in ufs:  # cada UF por década: traz nomes regionais e de época
        for d in DECADAS_RANKING:
            guardar(c.ranking(decada=d, localidade=uf), decada=d, local=uf)
        for d in DECADAS_RANKING[-4:]:  # nascidos de 1970 a 2009, por sexo
            for s in SEXOS:
                guardar(c.ranking(decada=d, sexo=s, localidade=uf), decada=d, sexo=s, local=uf)
    nomes = sorted({r["nome"] for r in rankings})
    print(f"  {len(rankings)} linhas de ranking, {len(nomes)} nomes diferentes")

    # 2) séries por década: Brasil (total, masculino, feminino) e cada UF (total)
    print("Séries por década")
    series = []
    for sexo in (None, "M", "F"):
        for s in c.series(nomes, sexo=sexo):
            series.append({**s, "local": "BR", "sexo": sexo or "T"})
    for uf in ufs:
        for s in c.series(nomes, localidade=uf):
            series.append({**s, "local": uf, "sexo": "T"})
    print(f"  {len(series)} séries")

    print(f"Chamadas à API: {c.chamadas_api}; lidas do cache: {c.lidas_cache}")
    return {"estados": estados, "populacao": c.populacao_uf(), "rankings": rankings,
            "series": series, "nomes": nomes,
            "chamadas_api": c.chamadas_api, "lidas_cache": c.lidas_cache}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    coletar()
