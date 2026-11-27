# Relatório Técnico — SIGAE WEB
Disciplina: Estrutura de Dados Avançados · Grupo: Daniel Tozato e Erick Prata

## 1. Arquitetura
Python (como nas aulas) com servidor `http.server` e interface HTML/JS. O processamento ocorre no servidor; a interface apenas chama a API.
`dict`, `heapq`, `Map` e bibliotecas de árvore **não** são usados nas estruturas. O módulo `json` e os objetos recebidos da requisição (que são `dict`) aparecem só na comunicação HTTP — mecanismo auxiliar, sem papel de índice. `sorted()` é usado apenas para ordenar listagens na tela.
Execução local reproduzível: `python servidor.py` na pasta `sigae` (acesso em `http://localhost:8000`).

## 2. Estruturas
**Rubro-Negra** — nó com cor e pai, NIL sentinela negro, inserção com casos 1/2/3 e espelhos (Aula RN 1). A remoção usa o tratamento de nó duplo-negro com 4 casos e espelhos, pois não consta nos slides enviados. Conta rotações e recolorações, possui `validar()` (5 propriedades, ordenação, ponteiros pai) e registra snapshots (`passos`) para exibir a construção e o balanceamento passo a passo na aba **Estruturas** (`GET /api/passos`).
**Heap binário (min)** — `FilaDePrioridadesMin` sobre vetor com `pai=(i-1)//2`, `_subir` e `_descer` (Aula Fila de Prioridades) com comparação invertida (`<`). Cada item guarda sua posição (`pos`), permitindo reclassificar (`atualizar_item`) e remover do meio (`remover_item`) em O(log n), sem duplicar.
**Tabela hash** — lista de listas com encadeamento (`funcao_hash` com `sum(ord(char) for char in str(chave)) % tamanho` e `funcao_colisao`, como na aula) e redimensionamento (`tamanho*2`) quando o fator de carga ultrapassa 0,75, recalculando os índices.

## 3. Regras de integração
- Chave do paciente no heap: `(prioridade, chegada, ID)` → prioridade clínica prevalece; empate por chegada e depois menor ID.
- Chave do médico: `(concluídos, última_chamada, ID)`; `última_chamada` é um contador lógico (0 = nunca atendeu), logo desempata por "há mais tempo sem paciente" e depois menor ID.
- O heap de médicos só contém Disponíveis: ao chamar, o médico sai (fica Em atendimento); ao concluir, volta com o contador +1; ao cancelar, volta sem somar.
- Chamada: confere antes se há paciente **e** médico; faltando um, nada é removido (sem perda nem duplicação).
- Estados do paciente: Aguardando (na RN `espera` + heap) → Em atendimento → Concluído/Cancelado (fora de RN e heap; continua na hash e em `chegadas`).
- Cancelar atendimento: paciente vira Cancelado, ou volta à fila (opção "Devolver à fila"), preservando chegada e prioridade.

## 4. Complexidade
| Operação | Custo |
|---|---|
| RN inserir/remover/buscar | O(log n) |
| Heap inserir/remover topo/atualizar_item/remover_item | O(log n); topo O(1) |
| Hash inserir/buscar/remover | O(1) médio; redimensionamento O(n) amortizado |
| Chamada completa | O(log n) |

## 5. Testes (ver `evidencias_testes.txt`)
21 testes unitários cobrindo: distribuição A/B/C; médico de menor carga; desempate por tempo sem paciente (A cancela e B é escolhido); médico ocupado; ausência de médico; ordem por prioridade e empates; reclassificação sem duplicar; colisões e redimensionamento; inserções/remoções válidas na RN (com `validar()` a cada passo); sequência longa de operações misturadas verificando ausência de órfãos (`verificar_consistencia()`).

## 6. Limitações
Dados só em memória (perdem-se ao reiniciar o servidor); sem autenticação (simulador acadêmico).