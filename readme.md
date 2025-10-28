# PDF Browser

Um visualizador de PDFs simples e rápido baseado em web, desenvolvido para contornar problemas no Windows Explorer que, após as atualizações **22H2** e **25H2**, passaram a impedir a visualização ágil de arquivos PDF diretamente pelo Explorer.

## Funcionalidades

- Visualização de arquivos PDF em um navegador interno (interface web).
- Navegação em pastas de forma natural, com pastas e arquivos ordenados.
- Indicação de carregamento enquanto os arquivos são listados.
- Evita múltiplas instâncias do servidor: se já houver uma execução, abre apenas o navegador.
- Compatível com qualquer pasta local ou de rede à qual o usuário tenha acesso.
- Após selecionar um pdf, navegue pelos arquivos utilizando as setas (baixo ou cima) do declado. Desta forma, o pdf será exibido automaticamente.

## Pré-requisitos

- Python 3.13
- Biblioteca Flask (`pip install Flask`)

## Como usar

1. Renomeie "build_config.example.py" para "build_config.py" e defina a pasta base onde estão os PDFs em `build_config.py`:

```python
# build_config.py
BASE_FOLDER = r"\\rede\pasta\com\pdfs"
```

2. Execute o script diretamente com Python:

```terminal
py pdf_browser.py
```

3. Ou compile para executável:
```terminal
py -3.13 -m PyInstaller --onefile --noconsole pdf_browser.py
```

O executável abrirá automaticamente o navegador no endereço http://localhost:8000/.

Se já houver um servidor "PDF Browser" rodando nessa porta, o script simplesmente abrirá o navegador na instância existente, sem reiniciar o servidor.