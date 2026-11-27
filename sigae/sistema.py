import time
from datetime import datetime
from estruturas import ArvoreRubroNegra, FilaDePrioridadesMin, TabelaHash

AGUARDANDO, EM_ATENDIMENTO, CONCLUIDO, CANCELADO = "Aguardando", "Em atendimento", "Concluído", "Cancelado"
DISPONIVEL, OCUPADO = "Disponível", "Em atendimento"
RISCOS = ["", "Emergência", "Muito urgente", "Urgente", "Pouco urgente", "Não urgente"]


class ErroSIGAE(Exception):
    pass


def hora(ts):
    return None if ts is None else datetime.fromtimestamp(ts).strftime("%d/%m %H:%M:%S")


class Paciente:
    def __init__(self, id, nome, chegada, prioridade):
        self.id = id
        self.nome = nome
        self.chegada = chegada            # timestamp
        self.prioridade = prioridade      # 1..5
        self.situacao = AGUARDANDO
        self.medico_id = None
        self.inicio = None
        self.fim = None
        self.pos = -1                     # posição na FilaDePrioridadesMin de pacientes (-1 = fora)

    def chave_heap(self):                 # (prioridade, chegada, id)
        return (self.prioridade, self.chegada, self.id)

    def chave_arvore(self):               # (chegada, id)
        return (self.chegada, self.id)


class Medico:
    def __init__(self, id, nome, registro):
        self.id = id
        self.nome = nome
        self.registro = registro
        self.situacao = DISPONIVEL
        self.concluidos = 0
        self.ultima_chamada = 0           # 0 = nunca recebeu paciente; menor = mais tempo sem receber
        self.paciente_id = None
        self.pos = -1                     # posição na FilaDePrioridadesMin de médicos (-1 = ocupado)

    def chave_heap(self):                 # (menos concluídos, há mais tempo sem paciente, menor ID)
        return (self.concluidos, self.ultima_chamada, self.id)


class SIGAE:
    def __init__(self):
        self.fila = FilaDePrioridadesMin(lambda p: p.chave_heap())          # Heap 1: pacientes aguardando
        self.heap_medicos = FilaDePrioridadesMin(lambda m: m.chave_heap())  # Heap 2: médicos DISPONÍVEIS
        self.espera = ArvoreRubroNegra(self._rotulo_no)                     # RN: pacientes aguardando por (chegada, id)
        self.chegadas = ArvoreRubroNegra(self._rotulo_no)                   # RN: todos os pacientes (histórico cronológico)
        self.hash_pac = TabelaHash()                                        # índice de pacientes por ID
        self.hash_med = TabelaHash()                                        # índice de médicos por ID
        self.prox_pac = 1
        self.prox_med = 1
        self.seq_chamada = 0

    @staticmethod
    def _rotulo_no(no):
        p = no.valor
        return ["#%d" % p.id, "R%d · %s" % (p.prioridade, hora(p.chegada).split(" ")[1])]

    def passos_arvores(self):
        return {"espera": self.espera.passos, "chegadas": self.chegadas.passos}

    # ------------------------------------------------ cadastros
    def cadastrar_paciente(self, nome, prioridade, chegada=None):
        nome = (nome or "").strip()
        if not nome:
            raise ErroSIGAE("Informe o nome do paciente.")
        prioridade = self._prioridade(prioridade)
        p = Paciente(self.prox_pac, nome, time.time() if chegada is None else chegada, prioridade)
        self.prox_pac += 1
        self.hash_pac.setar_item(p.id, p)
        self.chegadas.inserir(p.chave_arvore(), p)
        self.espera.inserir(p.chave_arvore(), p)
        self.fila.inserir(p)
        return p

    def cadastrar_medico(self, nome, registro):
        nome = (nome or "").strip()
        registro = (registro or "").strip()
        if not nome or not registro:
            raise ErroSIGAE("Informe nome e registro profissional (fictício).")
        m = Medico(self.prox_med, nome, registro)
        self.prox_med += 1
        self.hash_med.setar_item(m.id, m)
        self.heap_medicos.inserir(m)
        return m

    def _prioridade(self, v):
        try:
            v = int(v)
        except (TypeError, ValueError):
            raise ErroSIGAE("Classificação de risco deve ser um número de 1 a 5.")
        if v < 1 or v > 5:
            raise ErroSIGAE("Classificação de risco deve estar entre 1 e 5.")
        return v

    def paciente(self, id):
        p = self.hash_pac.obter_item(id)
        if p is None:
            raise ErroSIGAE("Paciente %s não encontrado." % id)
        return p

    def medico(self, id):
        m = self.hash_med.obter_item(id)
        if m is None:
            raise ErroSIGAE("Médico %s não encontrado." % id)
        return m

    # ------------------------------------------------ triagem
    def reclassificar(self, id, nova):
        p = self.paciente(id)
        if p.situacao != AGUARDANDO:
            raise ErroSIGAE("Só é possível reclassificar paciente Aguardando.")
        p.prioridade = self._prioridade(nova)
        self.fila.atualizar_item(p)         # reposiciona na fila sem duplicação
        return p

    # ------------------------------------------------ chamada
    def chamar_proximo(self):
        if self.fila.topo() is None:
            raise ErroSIGAE("Não há pacientes aguardando.")
        if self.heap_medicos.topo() is None:
            # nada é removido: o paciente permanece na fila
            raise ErroSIGAE("Nenhum médico disponível. O paciente permanece na fila.")
        p = self.fila.remover_topo()
        self.espera.remover(p.chave_arvore())
        m = self.heap_medicos.remover_topo()
        self.seq_chamada += 1
        m.ultima_chamada = self.seq_chamada
        m.situacao = OCUPADO
        m.paciente_id = p.id
        p.situacao = EM_ATENDIMENTO
        p.medico_id = m.id
        p.inicio = time.time()
        return p, m

    # ------------------------------------------------ conclusão / cancelamento
    def concluir(self, id):
        p = self.paciente(id)
        if p.situacao != EM_ATENDIMENTO:
            raise ErroSIGAE("Só é possível concluir paciente Em atendimento.")
        m = self.medico(p.medico_id)
        p.situacao = CONCLUIDO
        p.fim = time.time()
        m.concluidos += 1
        m.situacao = DISPONIVEL
        m.paciente_id = None
        self.heap_medicos.inserir(m)        # retorna ao heap já com o total atualizado
        return p, m

    def cancelar(self, id, devolver_fila=False):
        p = self.paciente(id)
        if p.situacao == AGUARDANDO:
            self.fila.remover_item(p)
            self.espera.remover(p.chave_arvore())
            p.situacao = CANCELADO
            p.fim = time.time()
        elif p.situacao == EM_ATENDIMENTO:
            m = self.medico(p.medico_id)    # cancelamento NÃO soma ao contador do médico
            m.situacao = DISPONIVEL
            m.paciente_id = None
            self.heap_medicos.inserir(m)
            if devolver_fila:               # cancela só a atribuição: paciente volta à fila
                p.situacao = AGUARDANDO
                p.medico_id = None
                p.inicio = None
                self.espera.inserir(p.chave_arvore(), p)
                self.fila.inserir(p)
            else:
                p.situacao = CANCELADO
                p.fim = time.time()
        else:
            raise ErroSIGAE("Paciente já está %s." % p.situacao)
        return p

    # ------------------------------------------------ consultas
    def pacientes_ordenados(self):
        return sorted([v for _, v in self.hash_pac.itens()], key=lambda p: p.id)

    def medicos_ordenados(self):
        return sorted([v for _, v in self.hash_med.itens()], key=lambda m: m.id)

    def indicadores(self):
        contagem = [0, 0, 0, 0]
        nomes = [AGUARDANDO, EM_ATENDIMENTO, CONCLUIDO, CANCELADO]
        for p in self.pacientes_ordenados():
            contagem[nomes.index(p.situacao)] += 1
        return {
            "por_estado": [{"estado": nomes[i], "total": contagem[i]} for i in range(4)],
            "por_medico": [{"id": m.id, "nome": m.nome, "concluidos": m.concluidos}
                           for m in self.medicos_ordenados()],
        }

    # ------------------------------------------------ integridade
    def verificar_consistencia(self):
        erros = []
        erros += ["RN espera: " + x for x in self.espera.validar()]
        erros += ["RN chegadas: " + x for x in self.chegadas.validar()]
        erros += ["Heap pacientes: " + x for x in self.fila.validar()]
        erros += ["Heap médicos: " + x for x in self.heap_medicos.validar()]
        erros += ["Hash pacientes: " + x for x in self.hash_pac.validar()]
        erros += ["Hash médicos: " + x for x in self.hash_med.validar()]
        aguardando = 0
        concl_por_medico = [0] * (self.prox_med + 1)
        for id, p in self.hash_pac.itens():
            if p.id != id:
                erros.append("paciente %s indexado com ID errado" % id)
            if self.chegadas.buscar(p.chave_arvore()) is not p:
                erros.append("paciente %s ausente do índice de chegadas" % id)
            na_espera = self.espera.buscar(p.chave_arvore()) is p
            no_heap = 0 <= p.pos < len(self.fila.v) and self.fila.v[p.pos] is p
            if p.situacao == AGUARDANDO:
                aguardando += 1
                if not na_espera or not no_heap:
                    erros.append("paciente %s aguardando fora da RN/heap (órfão)" % id)
            else:
                if na_espera or p.pos != -1:
                    erros.append("paciente %s %s ainda na fila" % (id, p.situacao))
            if p.situacao == EM_ATENDIMENTO:
                m = self.hash_med.obter_item(p.medico_id)
                if m is None or m.situacao != OCUPADO or m.paciente_id != p.id:
                    erros.append("paciente %s sem vínculo válido com médico" % id)
            if p.situacao == CONCLUIDO and p.medico_id is not None:
                concl_por_medico[p.medico_id] += 1
        if aguardando != self.espera.tamanho or aguardando != self.fila.tamanho():
            erros.append("quantidade de aguardando difere entre hash, RN e heap")
        if self.chegadas.tamanho != self.hash_pac.n:
            erros.append("índice de chegadas difere da hash")
        for id, m in self.hash_med.itens():
            livre = m.situacao == DISPONIVEL
            no_heap = 0 <= m.pos < len(self.heap_medicos.v) and self.heap_medicos.v[m.pos] is m
            if livre != no_heap:
                erros.append("médico %s: situação inconsistente com o heap" % id)
            if not livre:
                p = self.hash_pac.obter_item(m.paciente_id)
                if p is None or p.situacao != EM_ATENDIMENTO or p.medico_id != m.id:
                    erros.append("médico %s ocupado sem paciente válido" % id)
            if m.concluidos != concl_por_medico[m.id]:
                erros.append("médico %s: contador difere do histórico" % id)
        return erros

    # ------------------------------------------------ serialização para a interface
    def d_pac(self, p):
        m = self.hash_med.obter_item(p.medico_id) if p.medico_id is not None else None
        return {
            "id": p.id,
            "nome": p.nome,
            "chegada": hora(p.chegada),
            "prioridade": p.prioridade,
            "risco": RISCOS[p.prioridade],
            "situacao": p.situacao,
            "medico_id": p.medico_id,
            "medico": m.nome if m else None,
            "inicio": hora(p.inicio),
            "fim": hora(p.fim),
        }

    def d_med(self, m):
        p = self.hash_pac.obter_item(m.paciente_id) if m.paciente_id is not None else None
        return {
            "id": m.id,
            "nome": m.nome,
            "registro": m.registro,
            "situacao": m.situacao,
            "concluidos": m.concluidos,
            "paciente": p.nome if p else None,
            "paciente_id": m.paciente_id,
        }

    def estado(self):
        topo_p, topo_m = self.fila.topo(), self.heap_medicos.topo()
        return {
            "pacientes": [self.d_pac(p) for p in self.pacientes_ordenados()],
            "fila": [self.d_pac(p) for p in self.fila.listar_ordem_prioridade()],
            "medicos": [self.d_med(m) for m in self.medicos_ordenados()],
            "chegadas": [self.d_pac(p) for _, p in self.chegadas.em_ordem()],
            "indicadores": self.indicadores(),
            "proximo_paciente": self.d_pac(topo_p) if topo_p else None,
            "proximo_medico": self.d_med(topo_m) if topo_m else None,
            "medicos_disponiveis": self.heap_medicos.tamanho(),
        }

    def demo(self):
        for nome, reg in (("Dr. A", "CRM-FICT-001"), ("Dra. B", "CRM-FICT-002"), ("Dr. C", "CRM-FICT-003")):
            self.cadastrar_medico(nome, reg)
        base = time.time() - 600
        for i, (nome, r) in enumerate((("Ana Souza", 4), ("Bruno Lima", 2), ("Carla Dias", 5),
                                       ("Diego Reis", 1), ("Elisa Nunes", 3), ("Fábio Melo", 2))):
            self.cadastrar_paciente(nome, r, base + i * 60)