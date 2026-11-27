import unittest
from estruturas import ArvoreRubroNegra, FilaDePrioridadesMin, TabelaHash
from sistema import SIGAE, ErroSIGAE, AGUARDANDO, EM_ATENDIMENTO, CONCLUIDO, CANCELADO, DISPONIVEL, OCUPADO


def embaralhado(n, semente=7):
    v = list(range(n))
    x = semente
    for i in range(n - 1, 0, -1):
        x = (x * 1103515245 + 12345) % 2147483648
        j = x % (i + 1)
        v[i], v[j] = v[j], v[i]
    return v


class Item:
    def __init__(self, k):
        self.k = k
        self.pos = -1


class TestRubroNegra(unittest.TestCase):
    def test_insercao_crescente_balanceia(self):
        a = ArvoreRubroNegra()
        for k in range(1, 201):
            a.inserir((k, k), k)
            self.assertEqual(a.validar(), [])
        self.assertGreater(a.rotacoes, 0)
        self.assertLessEqual(a.altura(), 2 * 8)          # altura <= 2*log2(n+1)
        self.assertEqual([c[0][0] for c in a.em_ordem()], list(range(1, 201)))

    def test_insercao_e_remocao_validas(self):
        a = ArvoreRubroNegra()
        ordem = embaralhado(150)
        for k in ordem:
            a.inserir((k, 0), k)
        self.assertEqual(a.validar(), [])
        for k in embaralhado(150, 99)[:110]:
            self.assertTrue(a.remover((k, 0)))
            self.assertEqual(a.validar(), [])
        self.assertFalse(a.remover((9999, 0)))
        self.assertEqual(a.tamanho, 40)
        chaves = [c[0][0] for c in a.em_ordem()]
        self.assertEqual(chaves, sorted(chaves))

    def test_duplicada_nao_insere(self):
        a = ArvoreRubroNegra()
        self.assertTrue(a.inserir((1, 1)))
        self.assertFalse(a.inserir((1, 1)))
        self.assertEqual(a.tamanho, 1)

    def test_remover_tudo(self):
        a = ArvoreRubroNegra()
        for k in range(30):
            a.inserir((k, 0))
        for k in embaralhado(30, 3):
            a.remover((k, 0))
            self.assertEqual(a.validar(), [])
        self.assertEqual(a.tamanho, 0)


class TestHeap(unittest.TestCase):
    def test_ordem_de_saida_e_validade(self):
        h = FilaDePrioridadesMin(lambda i: (i.k,))
        for k in embaralhado(100):
            h.inserir(Item(k))
            self.assertEqual(h.validar(), [])
        saida = []
        while h.tamanho():
            saida.append(h.remover_topo().k)
            self.assertEqual(h.validar(), [])
        self.assertEqual(saida, list(range(100)))

    def test_atualizar_e_remover_no_meio(self):
        h = FilaDePrioridadesMin(lambda i: (i.k,))
        itens = [Item(k) for k in embaralhado(40)]
        for i in itens:
            h.inserir(i)
        itens[10].k = -5
        h.atualizar_item(itens[10])
        self.assertIs(h.topo(), itens[10])
        h.remover_item(itens[20])
        self.assertEqual(h.validar(), [])
        self.assertEqual(h.tamanho(), 39)


class TestHash(unittest.TestCase):
    def test_colisoes_redimensionamento_e_remocao(self):
        t = TabelaHash(5)
        for k in range(1, 101):
            t.setar_item(k, "v%d" % k)
        self.assertGreater(t.total_colisoes, 0)
        self.assertGreater(t.redimensionamentos, 0)
        self.assertEqual(t.n, 100)
        self.assertEqual(t.validar(), [])
        for k in range(1, 101):
            self.assertEqual(t.obter_item(k), "v%d" % k)
        for k in range(1, 101, 2):
            self.assertTrue(t.remover_item(k))
        self.assertIsNone(t.obter_item(1))
        self.assertEqual(t.obter_item(2), "v2")
        self.assertFalse(t.remover_item(1))
        self.assertEqual(t.n, 50)

    def test_atualiza_chave_existente(self):
        t = TabelaHash(5)
        t.setar_item(1, "a")
        self.assertFalse(t.setar_item(1, "b"))
        self.assertEqual(t.obter_item(1), "b")
        self.assertEqual(t.n, 1)


class TestSIGAE(unittest.TestCase):
    def setUp(self):
        self.s = SIGAE()
        self.A = self.s.cadastrar_medico("A", "CRM-1")
        self.B = self.s.cadastrar_medico("B", "CRM-2")
        self.C = self.s.cadastrar_medico("C", "CRM-3")

    def pac(self, risco=3, t=1000):
        return self.s.cadastrar_paciente("P", risco, t)

    def ok(self):
        self.assertEqual(self.s.verificar_consistencia(), [])

    def test_distribuicao_equilibrada_inicial(self):
        ps = [self.pac(3, 1000 + i) for i in range(3)]
        usados = [self.s.chamar_proximo()[1].nome for _ in ps]
        self.assertEqual(usados, ["A", "B", "C"])
        self.ok()

    def test_sem_medico_disponivel_nao_perde_paciente(self):
        for i in range(4):
            self.pac(3, 1000 + i)
        for _ in range(3):
            self.s.chamar_proximo()
        with self.assertRaises(ErroSIGAE):
            self.s.chamar_proximo()
        self.assertEqual(self.s.fila.tamanho(), 1)
        self.assertEqual(self.s.espera.tamanho, 1)
        self.ok()

    def test_proximo_medico_e_o_de_menos_concluidos(self):
        for i in range(6):
            self.pac(3, 1000 + i)
        pa, ma = self.s.chamar_proximo()       # A
        self.s.concluir(pa.id)                 # A=1
        pb, mb = self.s.chamar_proximo()       # B (0)
        pc, mc = self.s.chamar_proximo()       # C (0)
        self.assertEqual((mb.nome, mc.nome), ("B", "C"))
        self.s.concluir(pb.id)                 # B=1
        self.s.concluir(pc.id)                 # C=1
        # A, B, C com 1 concluído cada; A tem o ultima_chamada mais antigo
        p4, m4 = self.s.chamar_proximo()
        self.assertEqual(m4.nome, "A")
        self.s.concluir(p4.id)                 # A=2
        p5, m5 = self.s.chamar_proximo()
        self.assertEqual(m5.nome, "B")         # B e C com 1: B está há mais tempo sem paciente
        self.ok()

    def test_desempate_por_tempo_sem_paciente_e_nao_por_id(self):
        for i in range(2):
            self.pac(3, 1000 + i)
        p, m = self.s.chamar_proximo()         # A
        self.s.cancelar(p.id, devolver_fila=True)   # A livre de novo, contador 0, mas recebeu paciente há pouco
        self.assertEqual(self.A.concluidos, 0)
        p2, m2 = self.s.chamar_proximo()
        self.assertEqual(m2.nome, "B")         # B e C esperam há mais tempo que A; B tem menor ID entre eles
        self.ok()

    def test_medico_ocupado_nao_e_escolhido(self):
        self.pac(3, 1000); self.pac(3, 1001)
        _, m1 = self.s.chamar_proximo()
        _, m2 = self.s.chamar_proximo()
        self.assertNotEqual(m1.id, m2.id)
        self.assertEqual(m1.situacao, OCUPADO)

    def test_prioridade_clinica_prevalece(self):
        self.pac(5, 1000); self.pac(2, 1001); self.pac(1, 1002); self.pac(2, 999)
        ordem = []
        for _ in range(3):
            p, m = self.s.chamar_proximo()
            ordem.append((p.prioridade, p.chegada))
        self.assertEqual(ordem, [(1, 1002), (2, 999), (2, 1001)])   # empate: chegou antes
        self.ok()

    def test_empate_total_usa_menor_id(self):
        a = self.pac(2, 1000); b = self.pac(2, 1000)
        self.assertEqual(self.s.chamar_proximo()[0].id, a.id)

    def test_reclassificar_sem_duplicar(self):
        a = self.pac(5, 1000); b = self.pac(4, 1001); c = self.pac(3, 1002)
        self.s.reclassificar(a.id, 1)
        self.assertEqual(self.s.fila.tamanho(), 3)
        self.assertEqual(self.s.espera.tamanho, 3)
        self.assertEqual(self.s.chamar_proximo()[0].id, a.id)
        self.ok()

    def test_cancelamento_nao_conta_atendimento(self):
        p = self.pac()
        _, m = self.s.chamar_proximo()
        self.s.cancelar(p.id)
        self.assertEqual(m.concluidos, 0)
        self.assertEqual(p.situacao, CANCELADO)
        self.assertEqual(m.situacao, DISPONIVEL)
        self.ok()

    def test_conclusao_atualiza_contador_e_libera(self):
        p = self.pac()
        _, m = self.s.chamar_proximo()
        self.s.concluir(p.id)
        self.assertEqual((m.concluidos, m.situacao, p.situacao), (1, DISPONIVEL, CONCLUIDO))
        with self.assertRaises(ErroSIGAE):
            self.s.concluir(p.id)             # não conclui duas vezes
        self.ok()

    def test_cancelar_aguardando_remove_dos_indices(self):
        p = self.pac()
        self.s.cancelar(p.id)
        self.assertEqual((self.s.fila.tamanho(), self.s.espera.tamanho), (0, 0))
        self.assertEqual(self.s.chegadas.tamanho, 1)   # continua no histórico
        with self.assertRaises(ErroSIGAE):
            self.s.cancelar(p.id)
        self.ok()

    def test_sem_registros_orfaos_em_sequencia_longa(self):
        ids = [self.pac(1 + i % 5, 1000 + i).id for i in range(60)]
        passo = embaralhado(60, 11)
        for n, k in enumerate(passo):
            op = n % 5
            try:
                if op == 0:
                    self.s.chamar_proximo()
                elif op == 1:
                    self.s.reclassificar(ids[k], 1 + k % 5)
                elif op == 2:
                    self.s.cancelar(ids[k], devolver_fila=(k % 2 == 0))
                elif op == 3:
                    self.s.concluir(ids[k])
                else:
                    self.s.chamar_proximo()
            except ErroSIGAE:
                pass
            self.ok()
        self.assertEqual(self.s.hash_pac.n, 60)
        self.assertGreater(self.s.hash_pac.redimensionamentos, 0)

class TestEstadoNaoQuebraHeap(unittest.TestCase):
    def test_reclassificar_e_cancelar_depois_de_consultar_estado(self):
        s = SIGAE()
        s.cadastrar_medico("A", "1")
        a = s.cadastrar_paciente("Ana", 5, 1000)
        b = s.cadastrar_paciente("Bia", 4, 1001)
        s.estado()                      # a tela chama isso a cada atualização
        s.reclassificar(a.id, 1)
        self.assertIs(s.fila.topo(), a)
        s.estado()
        s.cancelar(b.id)
        self.assertEqual(s.fila.tamanho(), 1)
        self.assertEqual(s.verificar_consistencia(), [])

if __name__ == "__main__":
    unittest.main()