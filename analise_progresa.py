"""Preparação do painel PROGRESA e estimadores compartilhados por matrícula e série."""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf


DESFECHOS = ("sc", "grc")
CARACTERISTICAS = ("dist_sec", "hohedu", "fam_n", "age", "indig")


def ler_painel(arquivo: Path) -> pd.DataFrame:
    """Lê apenas as colunas utilizadas e valida a unidade criança-ano e o sorteio."""
    colunas = ["folnum", "year", "village", "progresa", "poor", *DESFECHOS, *CARACTERISTICAS]
    dados = pd.read_csv(arquivo, usecols=colunas, dtype={"progresa": "string"})
    chaves = ["folnum", "year", "village", "progresa", "poor"]
    if dados[chaves].isna().any().any() or dados.duplicated(["folnum", "year"]).any():
        raise ValueError("Chave ou designação ausente, ou mais de uma linha por criança-ano.")
    if set(dados["year"]) != {97, 98}:
        raise ValueError("Esperadas as duas ondas: 1997 e 1998.")
    if not dados["progresa"].isin(["basal", "0"]).all():
        raise ValueError("Designação desconhecida: esperado 'basal' ou '0'.")
    if not dados["poor"].isin(["pobre", "no pobre"]).all():
        raise ValueError("Elegibilidade desconhecida.")
    if (dados.groupby("village")["progresa"].nunique() > 1).any():
        raise ValueError("A designação deve ser constante dentro do vilarejo.")
    if not dados["sc"].dropna().isin([0, 1]).all() or dados["grc"].dropna().lt(0).any():
        raise ValueError("Matrícula deve ser binária e série escolar não pode ser negativa.")
    return dados.assign(T=dados["progresa"].eq("basal").astype(int))


def construir_coorte(painel: pd.DataFrame) -> pd.DataFrame:
    """Fixa elegibilidade e vilarejo em 1997; não exclui quem falta em 1998."""
    pre = painel.loc[painel["year"].eq(97) & painel["poor"].eq("pobre")]
    covariaveis = [*DESFECHOS, *CARACTERISTICAS]
    base = pre[["folnum", "village", "T", *covariaveis]].rename(
        columns={v: f"{v}_97" for v in covariaveis}
    )
    pos = painel.loc[painel["year"].eq(98), ["folnum", *DESFECHOS]]
    return base.merge(pos, on="folnum", how="left", validate="one_to_one")


def regressao_vilarejo(dados, resposta, controles=()):
    """MQO com casos completos desta fórmula e EP agrupado na unidade sorteada."""
    amostra = dados.dropna(subset=[resposta, "T", "village", *controles])
    formula = f"{resposta} ~ " + " + ".join(["T", *controles])
    return smf.ols(formula, data=amostra, missing="raise").fit(
        cov_type="cluster", cov_kwds={"groups": amostra["village"]}, use_t=True
    )


def balanceamento(dados, variaveis):
    """Descreve características prévias, com denominadores próprios por variável."""
    linhas = []
    for v in variaveis:
        amostra = dados.dropna(subset=[v])
        grupos = amostra.groupby("T")[v].agg(["count", "mean", "var"])
        dif = grupos.loc[1, "mean"] - grupos.loc[0, "mean"]
        dp = np.sqrt(grupos["var"].mean())  # média das variâncias dos dois braços
        linhas.append({
            "variável (1997)": v, "N controle": grupos.loc[0, "count"],
            "N oferta": grupos.loc[1, "count"], "controle": grupos.loc[0, "mean"],
            "oferta": grupos.loc[1, "mean"], "diferença": dif,
            "dif. padronizada": dif / dp if dp > 0 else np.nan,
            "p (vilarejo)": regressao_vilarejo(amostra, v).pvalues["T"],
        })
    return pd.DataFrame(linhas).set_index("variável (1997)")


def estimar_efeitos(coorte, desfecho):
    """Compara ITT bruto e ajustado; repete o bruto nos mesmos casos do ajuste."""
    controles = [f"{v}_97" for v in (desfecho, *CARACTERISTICAS)]
    completas = coorte.dropna(subset=[desfecho, *controles])
    linhas = []
    for nome, dados, covs in [
        ("Bruto", coorte, ()),
        ("Bruto nos casos completos", completas, ()),
        ("Ajustado pela linha de base", completas, controles),
    ]:
        modelo = regressao_vilarejo(dados, desfecho, covs)
        inferior, superior = modelo.conf_int().loc["T"]
        linhas.append({
            "desfecho": desfecho, "modelo": nome, "crianças": int(modelo.nobs),
            "efeito": modelo.params["T"], "EP": modelo.bse["T"],
            "IC 95% inf.": inferior, "IC 95% sup.": superior, "p": modelo.pvalues["T"],
        })
    return pd.DataFrame(linhas)


def teste_permutacao(dados, desfecho, repeticoes, semente):
    """Reatribui rótulos a vilarejos, mantendo o número observado por braço."""
    vilas = dados.dropna(subset=[desfecho]).groupby("village").agg(
        soma=(desfecho, "sum"), n=(desfecho, "size"), T=("T", "first")
    )
    soma, n = vilas["soma"].to_numpy(), vilas["n"].to_numpy()
    oferta = vilas["T"].eq(1).to_numpy()

    def contraste(mascara):
        return soma[mascara].sum() / n[mascara].sum() - soma[~mascara].sum() / n[~mascara].sum()

    rng = np.random.default_rng(semente)
    observado = contraste(oferta)
    nulos = np.array([contraste(rng.permutation(oferta)) for _ in range(repeticoes)])
    p = (1 + np.count_nonzero(np.abs(nulos) >= abs(observado))) / (repeticoes + 1)
    return observado, nulos, p


def icc_e_tamanho(dados, variavel):
    """ICC de uma via via ANOVA; n efetivo da ANOVA acomoda tamanhos desiguais."""
    grupos = dados.dropna(subset=[variavel]).groupby("village")[variavel]
    resumo = grupos.agg(["size", "mean", "var"])
    n = resumo["size"]
    k, total = len(n), n.sum()
    media = np.average(resumo["mean"], weights=n)
    qm_entre = (n * (resumo["mean"] - media) ** 2).sum() / (k - 1)
    qm_dentro = ((n - 1) * resumo["var"].fillna(0)).sum() / (total - k)
    n_efetivo = (total - (n**2).sum() / total) / (k - 1)
    rho = (qm_entre - qm_dentro) / (qm_entre + (n_efetivo - 1) * qm_dentro)
    return rho, n.mean(), n.std(ddof=0) / n.mean()
