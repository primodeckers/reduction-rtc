# PROGRESA · Efeito sobre a série escolar

Este projeto usa os dados do PROGRESA no México para responder a três perguntas: qual foi o efeito da **oferta do programa** sobre a série escolar (`grc`) em 1998, se os grupos eram comparáveis em 1997 e quantas crianças seriam necessárias para detectar um efeito de 0,10 desvio-padrão com 90% de poder.

## Integrantes

- Alexandre Ferreira Ponte
- Elisangela Andrade Rocha Osorio
- Rene Estevam Deckers

**Por onde começar:** para reproduzir os cálculos, abra o [notebook do exercício](reduction-rtc.ipynb). Para apenas ler a análise, abra `efeito-progresa-grc.md` na prévia do Markdown, se o relatório estiver disponível na sua cópia. A leitura não exige instalar Python.

## 1. Preparar o ambiente

Abra **a pasta do projeto** no Cursor ou no VS Code. No terminal integrado, confira se está na pasta que contém [requirements.txt](requirements.txt) e o arquivo `progresa_completo.csv`. O notebook procura o CSV nessa pasta, **não** em `data/`.

O ambiente de referência é **Python 3.14.3 no macOS**. Para notebooks no editor, use as extensões **Python** e **Jupyter**. Não é necessário iniciar um servidor Jupyter separado.

**macOS ou Linux** — estes comandos funcionam inclusive no **fish**, sem ativar o ambiente:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
```

Se `.venv` já existe, pule a primeira linha. O último comando deve retornar `No broken requirements found.`

**Windows (PowerShell)** — com Python 3.14 instalado:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

**Ativação opcional:** se preferir digitar `python` em vez do caminho completo, escolha **um** comando, de acordo com o seu terminal:

- **fish:** `source .venv/bin/activate.fish`
- **bash ou zsh:** `source .venv/bin/activate`
- **PowerShell:** `.\.venv\Scripts\Activate.ps1`

Para sair do ambiente ativado, use `deactivate`. A ativação vale apenas para aquele terminal; o kernel do notebook é selecionado separadamente.

## 2. Executar o notebook

1. Abra [reduction-rtc.ipynb](reduction-rtc.ipynb).
2. No canto superior direito, clique em **Selecionar Kernel** → **Ambientes Python** e escolha o Python da pasta `.venv`. No macOS/Linux, o caminho termina em `.venv/bin/python`; no Windows, em `.venv\Scripts\python.exe`.
3. Use **Reiniciar Kernel** e depois **Executar Tudo** (*Run All*). Para explorar uma célula por vez, use `Shift+Enter`, começando pela primeira célula de código.
4. Leia as tabelas abaixo das células. Salve o notebook (`⌘S` no Mac ou `Ctrl+S` no Windows/Linux) se quiser conservar as saídas recalculadas. O CSV de entrada não é modificado.

### Como ler as três saídas

1. **Efeito em 1998:** compare a média de `grc` no grupo de oferta com a do controle. Para a incerteza da diferença bruta, leia a linha **“Bruto · EP por vilarejo”**: o programa foi sorteado por vilarejo, não por criança. O resultado é medido em séries, não em pontos percentuais.
2. **Balanceamento em 1997:** compare as características anteriores à oferta. Essa tabela usa as elegíveis com série conhecida em 1997, mesmo que não haja medida em 1998. `sc97` é a matrícula anterior, não um segundo desfecho.
3. **Poder estatístico:** na linha de **90%**, distinga o número **por braço**, o **total sob sorteio individual** e o **total aproximado sob sorteio por vilarejo**. O tamanho de efeito (0,10 desvio-padrão) não é a correlação intraclasse (ρ).

**Conferência rápida com o CSV fornecido:** o balanceamento parte de **32.696** crianças. A comparação bruta em 1998 usa **27.432** com `grc` observado. Os totais são diferentes porque correspondem a anos e recortes distintos.

## 3. Visualizar o relatório ilustrado

- Abra `efeito-progresa-grc.md` e use **Markdown: Open Preview** na paleta de comandos, ou `⌘⇧V` no Mac / `Ctrl+Shift+V` no Windows e Linux.
- Mantenha `assets/progresa-grc/` ao lado do Markdown: a capa, o fluxograma e os ícones usam caminhos relativos. A configuração local em `.vscode/settings.json` carrega `assets/progresa-grc/relatorio.css` para estilizar a prévia.
- O relatório é **local e estático**: executar o notebook não reescreve o Markdown. O [`.gitignore`](.gitignore) exclui o relatório, seus recursos visuais, a configuração local da prévia e o `.venv`. É esperado que esses itens não venham em uma cópia obtida pelo Git; o notebook não depende do relatório para funcionar.

## 4. Rodar os testes

Na raiz do projeto, execute:

```sh
.venv/bin/python -m unittest discover -s tests -v
```

No Windows, substitua `.venv/bin/python` por `.\.venv\Scripts\python.exe`. A suíte usa dados pequenos de teste para verificar a construção da coorte, os denominadores dos modelos e o cálculo da correlação intraclasse. O resultado esperado é `OK`. Para conferir as tabelas **do CSV real**, execute o notebook.

## Arquivos principais

- [reduction-rtc.ipynb](reduction-rtc.ipynb) — ponto de entrada; contém o exercício, o código e a interpretação.
- [progresa_completo.csv](progresa_completo.csv) — base de entrada. Cada linha identifica uma criança (`folnum`) em um ano (`year`); `village` identifica a unidade de sorteio.
- [analise_progresa.py](analise_progresa.py) — módulo importado pelo notebook para validar o painel e construir a coorte. Executá-lo sozinho não produz o relatório.
- [requirements.txt](requirements.txt) — versões das dependências; [tests/](tests/) — testes automatizados.

## Se algo não funcionar

- **`'case' builtin not inside of switch block`:** você está no fish e carregou o script do bash. Use `source .venv/bin/activate.fish` ou os comandos sem ativação da seção 1.
- **`FileNotFoundError` para o CSV ou `No module named 'analise_progresa'`:** abra a pasta inteira do projeto. O CSV, o módulo `.py` e o notebook devem estar no mesmo diretório. Para conferir de onde o kernel está lendo, execute `from pathlib import Path; print(Path.cwd())` em uma célula.
- **`ModuleNotFoundError` para `pandas` ou `statsmodels`, ou kernel ausente:** instale o `requirements.txt` usando o Python do `.venv` e selecione esse mesmo ambiente no notebook. `import sys; print(sys.executable)` em uma célula mostra qual Python está em uso.
- **Markdown com marcações ou sem imagens:** abra a **prévia**, não apenas o editor de texto. Se a prévia abrir sem a capa ou os ícones, confira se a pasta local `assets/progresa-grc/` está presente.
