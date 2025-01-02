Nessa pasta desenvolve-se o código de Post Calculation Actions (PCAs) utilizadas em modelos de Conexão Vertical Direta (CVD).
É recomendável ter conhecimento prévio sobre PCAs antes de analisar esse código.
Você pode aprender mais sobre na documentação do Orcaflex:
https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata,Postcalculationactions.htm

## Organização Geral de Pastas

- `__init__.py` contém o código que insere as PCAs desenvolvidas em um modelo
- as demais pastas contém o código de PCAs específicas

O código em `__init__.py` importa uma STRING que contém o código desenvolvido (em, por exemplo `post_process_PCA/__init__`) e insere essa string como PCA no modelo (em `__init__.py`).
Inicialmente, tentei utilizar um processo de, em `__init__.py`, automaticamente importar e obter o conteúdo de um arquivo (por exemplo `post_process_PCA/dist/cvd_postprocess_PCA.py`) como string (sem ter que salvar o código manualmente como string).
Mas, pra fazer isso, tava tendo que utilizar caminhos absolutos (porque não consegui, utilizando o Pyinstaller (que gera um executável a partir do Python), utilizar caminhos relativos). Mais sobre isso em: https://pyinstaller.org/en/stable/runtime-information.html#using-file
O problema de caminhos absolutos é que sempre que alguém fosse mudar a pasta em que esse código tava, o caminho absoluto estaria errado - e as PCAs não seriam adequadamente transformadas.
Utilizando strings diretamente, embora chato, garantimos que não vão haver erros nesse sentido.

## Fluxo de Desenvolvimento

Para desenvolver, testar e distribuir o código, você vai seguir mais ou menos o seguinte fluxo de desenvolvimento:

1. Alterar arquivos Python para uma PCA específca, por exemplo em `post_process_PCA/src/`
2. Testar/Debuggar rapidamente as alterações editando-se e executando-se o código em um arquivo de desenvolvimento, como `post_process_PCA/src/__development.py__`
3. Se não houverem erros, compilar o código em um arquivo só (explicação do porquê deve-se fazer isso abaixo) executando-se um comando como `stickytape src/main.py --add-python-path . --output-file dist/cvd_postprocess_PCA_test.py` no terminal (é necessário ter a biblioteca stickytape instalada. Para instalar, execute `pip install stickytape` no seu terminal)
4. Testar manulamente a Post Calculation Action no Orcaflex:
   - Copiar o conteúdo (CTRL+A e CTRL+C mesmo) do arquivo compilado `post_process_PCA/dist/cvd_postprocess_PCA_test.py` e colar esse conteúdo como uma Embedded PCA em um modelo no Orcaflex
   - Testar manualmente a Post Calculation Action nesse modelo
5. Se não houverem erros, renomear o arquivo `dist/cvd_postprocess_PCA_test.py` para `dist/cvd_postprocess_PCA.py`
6. Copiar o conteúdo do arquivo compilado `post_process_PCA/dist/cvd_postprocess_PCA_test.py` como string (lembrando de utilizar uma r-string, do tipo r"""...""") em uma variável em `post_process_PCA/__init__` (que é então é utilizada em `__init__.py`)
7. Testar um modelo gerado com essa nova PCA

Estando tudo certo, finalmente acaba aí.
E o arquivo `post_process_PCA/dist/cvd_postprocess_PCA.py` está pronto para ser copiado e utilizado como Post Calculation Action no Orcaflex.

### NOTA IMPORTANTE 1

Quando for testar uma nova Post Calculation Action compilada com stickytape, é necessário fechar e abrir o arquivo Orcaflex que estava sendo utilizado para teste (por causa de um erro da biblioteca stickytape relacionado a arquivos temporários).

### NOTA IMPORTANTE 2

Pro desenvolvimento em `src/__development.py__` e testes funcionarem, é necessário os arquivos Excel não estejam no modo de sincronização com o OneDrive/Cloud.

Segundo a documentação:
"Tanto o arquivo Excel quanto o arquivo Python precisam mostrar a marca de seleção verde no File Explorer/Finder como status - o ícone de nuvem não funcionará."
Ver mais em: https://docs.xlwings.org/en/stable/onedrive_sharepoint.html#onedrive-sharepoint

A solução é exposta na documentação:

- Desabilitar a opção "ADD_WORKBOOK_TO_PYTHONPATH" no Ribbon/Menu do Excel (na aba Xlwings)
- Adicionar o caminho do arquivo Python na opção "PYTHONPATH"

### Por que devemos utilizar stickytape para compilar o código?

Como o código em `src/` tá organizado em "packages" (várias pastas, cada uma com seus próprios arquivos Python), pra rodar como uma
Post Calculation Action no Orcaflex é preciso "compilar" (transformar) o código em um arquivo
só. Caso contrário, erros de importação como:

- "shared_types doesn't exist"
- "Attempted relative import with no known parent package"

vão ocorrer.

Pra solucionar o problema, inicialmente pensei em compilar os arquivos em um executável (com
http://www.pyinstaller.org/); ou em um zip (com https://docs.python.org/3/library/zipapp.html).
O problema é que o Orcaflex obriga a Post Calculation Action a ser um arquivo em Python (.py) - se
não, o erro "AttributeError: 'NoneType' object has no attribute 'loader'" é gerado.

A melhor solução que encontrei foi utilizar a biblioteca https://github.com/mwilliamson/stickytape, que compila o código de vários arquivos Python em um só.
