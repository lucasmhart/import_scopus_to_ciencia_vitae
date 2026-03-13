# Bot de Importacao Scopus para Ciencia Vitae

Este bot preenche automaticamente as publicacoes no [Ciencia Vitae](https://www.cienciavitae.pt/) a partir de um ficheiro CSV exportado do [Scopus](https://www.scopus.com/). Ele abre um navegador, faz login na sua conta, e para cada publicacao preenche o formulario com titulo, revista, ano, volume, DOI, autores, etc.

---

## O que e preciso ter instalado

Antes de comecar, precisa ter **Python 3** instalado no seu computador.

### Verificar se ja tem Python instalado

Abra o **Terminal** (no Mac: procure por "Terminal" no Spotlight, ou va a Aplicacoes > Utilitarios > Terminal) e escreva:

```bash
python3 --version
```

Se aparecer algo como `Python 3.12.0` ou superior, esta tudo bem. Se der erro, precisa instalar o Python:

- **Mac**: Abra o Terminal e execute `brew install python3`. Se nao tiver o Homebrew, va a https://brew.sh e siga as instrucoes para instalar primeiro.
- **Windows**: Va a https://www.python.org/downloads/ e faca download do instalador. Durante a instalacao, marque a opcao "Add Python to PATH".

---

## Como exportar as publicacoes do Scopus

Precisa gerar um ficheiro CSV com as publicacoes que quer importar. Siga estes passos:

1. Acesse o [Scopus](https://www.scopus.com/) e faca login
2. Faca uma pesquisa para encontrar as publicacoes do autor (por exemplo, pesquise pelo Author ID do Scopus)
3. Na pagina de resultados, selecione as publicacoes que deseja exportar (ou clique "Select all")
4. Clique no botao **"Export"** no topo da lista
5. Escolha o formato **CSV**
6. Nos campos a exportar, selecione **todas as opcoes disponiveis** (autor, titulo, ano, revista, DOI, etc.)
7. Clique em **"Export"** e aguarde o download do ficheiro
8. Renomeie o ficheiro para `scopus.csv` e coloque-o na pasta do bot

**Nota:** O Scopus permite exportar no maximo 20.000 publicacoes de cada vez.

---

## Instalacao (passo a passo)

Todos os comandos abaixo devem ser executados no **Terminal**. Copie e cole cada comando, um de cada vez.

### 1. Navegar ate a pasta do bot

```bash
cd /caminho/para/a/pasta/importe_cv
```

Substitua `/caminho/para/a/pasta/importe_cv` pelo caminho real onde esta a pasta do projeto no seu computador. Por exemplo:

```bash
cd ~/Documents/importe_cv
```

### 2. Criar um ambiente virtual do Python

Isto cria uma pasta isolada com as dependencias do projeto, sem afetar o resto do sistema:

```bash
python3 -m venv venv
```

### 3. Instalar as dependencias

```bash
./venv/bin/pip install -r requirements.txt
```

### 4. Instalar o navegador para o bot

O bot usa um navegador Chromium controlado automaticamente. Execute este comando para fazer o download:

```bash
./venv/bin/playwright install chromium
```

Este passo pode demorar alguns minutos pois faz download do navegador (~160 MB).

---

## Configuracao

### Criar o ficheiro de credenciais

O bot precisa das suas credenciais do **Ciencia ID** para fazer login. Crie um ficheiro chamado `.env` na pasta do projeto.

No Terminal, execute:

```bash
cat > .env << 'EOF'
CIENCIA_ID=XXXX-XXXX-XXXX
CIENCIA_PASSWORD=sua_senha_aqui
EOF
```

Substitua `XXXX-XXXX-XXXX` pelo seu Ciencia ID e `sua_senha_aqui` pela sua senha.

**Importante:** Este ficheiro contem a sua senha. Nao o partilhe com ninguem e nao o envie por email.

### Colocar o ficheiro CSV

Certifique-se de que o ficheiro exportado do Scopus esta na pasta do projeto com o nome `scopus.csv`.

---

## Como usar

### Modo interativo (recomendado para a primeira vez)

Neste modo, o bot preenche cada publicacao e espera a sua confirmacao antes de gravar. Voce pode ver no navegador se os dados estao corretos.

```bash
./venv/bin/python bot.py
```

Para cada publicacao, o terminal vai mostrar um resumo e perguntar o que fazer:

- **Enter** -- Confirma e grava a publicacao no Ciencia Vitae
- **s** -- Salta esta publicacao (nao grava, passa para a proxima)
- **q** -- Sai do bot (pode retomar depois, ele lembra de onde parou)

### Modo automatico (sem confirmacao)

Depois de validar que tudo funciona bem, pode executar o bot sem precisar de confirmar cada publicacao:

```bash
./venv/bin/python bot.py --auto
```

### Limitar o numero de publicacoes

Se quiser processar apenas algumas publicacoes de cada vez (por exemplo, 10):

```bash
./venv/bin/python bot.py --auto --limit=10
```

### Ver o progresso

Para ver quantas publicacoes ja foram inseridas, sem abrir o navegador:

```bash
./venv/bin/python bot.py --status
```

O resultado sera algo como:

```
Progresso: 50 inseridas | 3 saltadas | 172 pendentes | 225 total
```

### Resetar o progresso

Se precisar recomecar do zero (por exemplo, se houve algum erro e quer refazer tudo):

```bash
./venv/bin/python bot.py --reset
```

**Atencao:** Isto nao apaga as publicacoes que ja foram inseridas no Ciencia Vitae, apenas marca todas como pendentes no controlo local do bot.

---

## O que o bot preenche

Para cada publicacao, o bot preenche os seguintes campos no formulario do Ciencia Vitae:

| Campo no Ciencia Vitae         | Coluna no CSV    |
|-------------------------------|------------------|
| Category                      | Publications     |
| Type                          | Magazine article |
| Article title                 | Title            |
| Magazine                      | Source title      |
| Volume                        | Volume           |
| Issue                         | Issue            |
| Start page                    | Page start       |
| End page                      | Page end         |
| Publication date (Year)       | Year             |
| URL                           | Link             |
| DOI (identifier)              | DOI              |
| Authors                       | Authors          |

---

## Resolucao de problemas

### "Executable doesn't exist" ou "playwright install"

Se aparecer um erro sobre o navegador nao existir, execute:

```bash
./venv/bin/playwright install chromium
```

### "ModuleNotFoundError: No module named 'dotenv'"

As dependencias nao foram instaladas. Execute:

```bash
./venv/bin/pip install -r requirements.txt
```

### O bot parou no meio e quero continuar

Basta executar o bot novamente. Ele sabe quais publicacoes ja foram inseridas e continua de onde parou:

```bash
./venv/bin/python bot.py
```

### O bot inseriu dados errados e quero recomecar

1. Apague manualmente as publicacoes incorretas no Ciencia Vitae
2. Execute o reset: `./venv/bin/python bot.py --reset`
3. Execute o bot novamente: `./venv/bin/python bot.py`

### O login falha

Verifique se as credenciais no ficheiro `.env` estao corretas. Abra o ficheiro num editor de texto e confirme que o Ciencia ID e a senha estao certos.

### "Timeout" durante a execucao

O site do Ciencia Vitae pode estar lento. Tente executar novamente. O bot retoma automaticamente de onde parou.

### Quero alterar o ficheiro CSV

Se alterar o ficheiro `scopus.csv` (por exemplo, remover linhas), apague o ficheiro `publications.db` antes de executar novamente para que o bot reimporte o CSV:

```bash
rm publications.db
./venv/bin/python bot.py
```

---

## Ficheiros do projeto

| Ficheiro           | Descricao                                              |
|-------------------|--------------------------------------------------------|
| `bot.py`          | O script principal do bot                              |
| `scopus.csv`      | O ficheiro CSV exportado do Scopus (voce fornece)      |
| `.env`            | As suas credenciais do Ciencia ID (voce cria)          |
| `requirements.txt`| Lista de dependencias do Python                        |
| `publications.db` | Base de dados que regista o progresso (criado pelo bot) |
| `venv/`           | Pasta do ambiente virtual do Python (criada na instalacao) |
