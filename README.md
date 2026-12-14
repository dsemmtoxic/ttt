# Diagnóstico Twifork — TikSave

Teste pontual de metadados públicos com Twifork 2.5.0, sem login, chave paga ou servidor próprio. Não baixa vídeos, não registra conteúdo dos posts nem URLs de mídias. Use apenas onde autorizado e respeite as regras do X. O teste interrompe consultas se detectar restrições HTTP 401/403/429.

## GitHub Actions
1. Extraia o ZIP e envie os arquivos à raiz de um repositório seu, incluindo a pasta oculta `.github`.
2. Abra Actions > Testar Twifork > Run workflow. O arquivo deve estar na branch padrão para aparecer.
3. Abra a execução e baixe `relatorio-twifork` em Artifacts. Envie o `relatorio.json` para análise.

## Localmente
Use Python 3.11, em um ambiente virtual, e execute:

```sh
python -m pip install -r requirements.txt
python diagnostico.py
```

O JSON inclui tempo de ativação, cinco consultas diretas por ID, contagens de mídias e variantes MP4, erros por classe/HTTP e uma consulta ao feed geral de Neymar. O primeiro post é consultado em uma sessão nova; os seguintes usam a mesma sessão. Não há cache persistente do aplicativo. O GuestClient oferece apenas feed geral de tweets nesta interface, não uma paginação dedicada de mídias; por isso o teste não confirma a cobertura completa da aba Mídia. A existência de variantes MP4 também não comprova que o arquivo pode ser baixado ou reproduzido.

Fonte: https://github.com/PawiX25/twifork ; https://pypi.org/project/twifork/2.5.0/
