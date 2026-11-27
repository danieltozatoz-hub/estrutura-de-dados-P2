# SIGAE WEB — Sistema Inteligente de Gerenciamento de Atendimentos de Emergência
Trabalho Final de Estrutura de Dados Avançados (Univ. de Vassouras). Simulador acadêmico: todos os dados são fictícios.

## Como executar
Requisito: Python 3.8+ (somente biblioteca padrão, nada para instalar).

    python servidor.py          # abre em http://localhost:8000
    python servidor.py 9000     # ou em outra porta

Abra `http://localhost:8000` no navegador. Na tela **Painel**, o botão *Carregar demonstração* cria 3 médicos e 6 pacientes.
Os dados ficam em memória durante a sessão do servidor.

## Testes
    python test_sigae.py -v     # 21 testes; saída de referência em evidencias_testes.txt
O botão *Verificar consistência* (Painel) e `GET /api/verificar` conferem RN, heaps, hash, estados e ausência de registros órfãos.

## Arquivos
| Arquivo | Conteúdo |
|---|---|
| `estruturas.py` | Árvore Rubro-Negra (com registro de passos), `FilaDePrioridadesMin` e Tabela Hash (implementadas pela equipe) |
| `sistema.py` | Regras de negócio: cadastro, triagem, chamada, conclusão, cancelamento, consistência |
| `servidor.py` | Servidor HTTP (`http.server`) + API JSON (`/api/estado`, `/api/estruturas`, `/api/passos`, `/api/verificar`) |
| `static/index.html` | Interface: Painel, Pacientes, Triagem/Fila, Médicos, Atendimentos, Histórico, Estruturas |
| `test_sigae.py` | Testes dos cenários da seção 7 |
| `RELATORIO.md` | Relatório técnico curto |

## Onde cada estrutura é usada
- **Rubro-Negra** (chave `(chegada, ID)`): `espera` guarda os pacientes Aguardando; `chegadas` guarda todos (lista cronológica do Histórico). Na aba **Estruturas**, exibe a construção e as rotações/recolorações passo a passo.
- **Heap de pacientes** (min, chave `(prioridade, chegada, ID)`): decide quem é chamado.
- **Heap de médicos** (min, chave `(concluídos, última chamada, ID)`): contém só médicos Disponíveis; decide quem atende.
- **Tabela hash** (encadeamento, redimensionamento): índice de pacientes por ID e de médicos por ID.