## Fluxo de Desenvolvimento

1. Alterar o código e testá-lo em `src/__development__.py`
2. Quando não houverem erros, executar o comando `stickytape src/main.py --add-python-path . --output-file dist/cvd_postprocess_PCA.py` no terminal (isso irá criar um arquivo `cvd_postprocess_PCA.py` na pasta `dist`)
3. Copiar o conteúdo de `cvd_postprocess_PCA.py` e salvá-lo em uma variável, como string, em `__init__.py`
