# CORE | IRIS — Diamante Geração de Energia

**Inteligência Regulatória e Informação Setorial**

Painel executivo de Comercialização e Regulação (CORE), com edição semanal e arquivo histórico.

**Site:** https://corediamante.github.io/radar-core-diamante/

## Estrutura
- `index.html`: edição principal vigente, atualizada exclusivamente nas terças-feiras. Confirmar a data exibida no próprio painel antes de divulgar.
- `edicoes/`: histórico oficial das edições anteriores. Os arquivos históricos não devem ser alterados em seu conteúdo analítico; ajustes de navegação são permitidos.
- `dados/fontes-radar.json`: cadastro canônico de fontes, métodos e evidências. Preservar histórico.
- `scripts/`: rotinas auxiliares de coleta e auditoria. Não publicam valores automaticamente.
- `.github/workflows/pages.yml`: publicação do site por GitHub Pages.
- `.github/workflows/coleta-core.yml` e `auditoria-fontes.yml`: conferências auxiliares.

## Regra do menu Edições
Exibir somente edições oficiais existentes no repositório. A edição atual é sempre `index.html`; as anteriores ficam em `edicoes/`, com datas históricas preservadas. Não criar edições TESTE, datas fictícias ou links inexistentes. Nas páginas históricas, o link de retorno à edição atual não deve exibir uma data antiga; cada edição arquivada deve apontar para o seu arquivo específico e identificar apenas a página visualizada. O botão de atos abre `atos.html`. O visual das edições usa `assets/core-theme.css`, sem substituir os fatos publicados em cada data.

## Verificação e publicação
A cada push na `main`, `.github/workflows/pages.yml` executa `scripts/validar_site.py` antes de publicar. A validação confere HTML básico, IDs, links internos (inclusive URLs absolutas do próprio Pages), menu de edições, CSS compartilhado, JSON local e consistência do histórico de atos. O pacote do GitHub Pages inclui apenas `index.html`, `atos.html`, `contribuicoes.html`, `assets/`, `edicoes/` e `dados/`; scripts, documentação e workflows ficam fora do site público. A publicação também executa análise de sintaxe Python/JavaScript e testes locais de regressão dos indicadores e da triagem. A validação não substitui checagem de fontes, acessibilidade, links externos nem conferência visual após o deploy.

## Atualizações futuras
A identidade institucional de todas as páginas e edições é **CORE | IRIS — Inteligência Regulatória e Informação Setorial**. Preserve a assinatura no cabeçalho e a navegação canônica nas novas edições.
Consultar primeiro o cadastro canônico, validar fontes e indicadores, preservar as evidências e registrar pendências. Arquivar a edição anterior antes de substituir o `index.html`. Verificar o deploy e o HTML público antes de declarar publicação concluída. Para novas edições, respeitar a política editorial vigente e atualizar conscientemente a lista de edições visíveis.

## Atos do Dia (monitoramento nominal e temático)

- `atos.html`: página editorial de atos, organizada pelas datas efetivas de publicação; inclui ANEEL, MME, IBAMA e outros órgãos apenas quando há vínculo direto ou materialidade demonstrada para processos acompanhados pelo CORE.
- `dados/atos-aneel.json`: base pública dos documentos editorialmente conferidos. Não cadastrar notícias, candidatos, links genéricos, publicações homônimas, nem deslocar atos antigos para datas recentes.
- `scripts/monitorar_aneel.py`: triagem complementar do GitHub Actions, em dias úteis e sob demanda. Inspeciona títulos de páginas institucionais, notícias indexadas e, quando autorizado, o conteúdo integral de XMLs do DOU pelo INLABS. O resultado é preservado no artefato `triagem-aneel-core`; NÃO é publicação automática.
- Para ativar a varredura documental do DOU: criar conta gratuita em https://inlabs.in.gov.br; adicionar no repositório GitHub em **Settings → Secrets and variables → Actions → New repository secret** os secrets `INLABS_EMAIL` e `INLABS_PASSWORD`. Não escrever senhas no código nem em arquivos versionados. A compatibilidade do acesso INLABS a partir do GitHub Actions precisa ser verificada após essa configuração; redes de datacenter podem sofrer bloqueios.
- A rotina envia uma lista de candidatos à avaliação. A automação editorial do ChatGPT, às 10h (Brasília), está encarregada de pesquisar, conferir documentos oficiais e atualizar `dados/atos-aneel.json` somente após comprovar fonte específica, texto, data e pertinência material, mesmo sem menção nominal aos ativos. A edição principal do Radar permanece separada e semanal.
- A pesquisa editorial diária e semanal deve consultar as portarias anuais do MME, o DOU (ordinárias, extras múltiplas e suplementos), INLABS quando autorizado e os espelhos complementares do cadastro canônico. Revisar os sete dias anteriores mais o dia corrente e ampliar se houver lacunas. A triagem busca nomes e temas regulatórios; candidatos ainda exigem conferência da íntegra, relevância e data efetiva. A janela de recuperação não altera a janela editorial semanal.
- Resultado com zero candidatos, falha HTTP ou ausência de credenciais NÃO comprova ausência de atos. O campo `xml_oficial_disponivel` indica leitura de ao menos um ZIP oficial; `cobertura_dou_xml` não deve afirmar cobertura integral sem comprovação de todas as edições.
- Os testes locais são executados por `python -m unittest discover -s scripts -p 'test_*.py' -v`. Os coletores auxiliares usam o ano corrente em Brasília; o coletor de indicadores preserva as URLs verificadas de 2026 e descobre recursos posteriores via CKAN, incluindo o ano anterior nos primeiros oito dias de janeiro. Sem recurso oficial, sinaliza falha. Os esquemas de 2027 ainda exigem conferência. O GitHub Actions valida sintaxe e classificação antes da triagem.

## Revisão de manutenção
O manifesto `assets/radar-revision.json` é gerado na publicação e validado contra o HTML. A edição vigente consulta esse arquivo pequeno em vez de baixar novamente a página inteira. A navegação inclui a revisão editorial. O cadastro de fontes é validado contra IDs duplicados e referências órfãs.

## Conferência antes de publicar

Execute em uma cópia de trabalho descartável, como no Pages. A primeira etapa gera os menus e a capa em arquivos locais. Confira o resultado da segunda etapa antes de publicar.

```sh
python3 scripts/sincronizar_edicoes.py
python3 scripts/validar_site.py
```

- Use `?view=radar#capa`, `?view=radar#monitor`, `contribuicoes.html#aneel-030-2026` ou `assets/horizonte.html?data=AAAA-MM-DD`. Em `atos.html?data=AAAA-MM-DD`, uma data sem registros não deve abrir outro dia. A pesquisa de atos percorre o histórico inteiro.
- Para registrar resultado, confira o agente e a linha na tabela oficial. Preencha `fonteAnalise` com RAC, `agente` conforme a tabela e, por item, `numeroRac`, `classificacao`, `status`, `proposta`, `resposta` (inclui a fundamentação) e `referencia` com página ou linha. Sem confirmação use `pending` e omita a classificação. A conferência automática detecta inconsistências internas. A leitura da tabela oficial continua indispensável.
- No Horizonte de Atividades, use `situacao` opcional com `cancelado`, `suspenso`, `prorrogado` ou `a_confirmar` e explique a alteração em `nota`. Para prorrogações, informe `data_aviso` original e a nova `data`. Reserve `prorrogado` para confirmação institucional.
- O repositório e os dados no Pages são públicos. Não inclua cartas internas, credenciais, dados pessoais ou documentos restritos. Os fluxos diário e semanal permanecem separados.
