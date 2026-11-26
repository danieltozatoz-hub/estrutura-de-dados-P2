RED, BLACK = 0, 1


# ============================================================ TABELA HASH
def funcao_hash(chave, tamanho):
    # Converte a chave em um número inteiro baseado na soma dos códigos de caractere
    return sum(ord(char) for char in str(chave)) % tamanho


def funcao_colisao(tabela, indice, chave, valor):
    if len(tabela[indice]) > 0:
        for par in tabela[indice]:
            if par[0] == chave:
                par[1] = valor
                return True
        tabela[indice].append([chave, valor])
        return True
    else:
        tabela[indice].append([chave, valor])
        return False


class TabelaHash:
    def __init__(self, tamanho=7, fator_max=0.75):
        self.size = tamanho
        self.table = [[] for _ in range(tamanho)]
        self.n = 0
        self.fator_max = fator_max
        self.total_colisoes = 0
        self.redimensionamentos = 0

    def _redimensionar(self, novo_tamanho):
        tabela_antiga = self.table
        self.size = novo_tamanho
        self.table = [[] for _ in range(novo_tamanho)]
        self.n = 0
        for balde in tabela_antiga:
            for par in balde:
                self.setar_item(par[0], par[1])
        self.redimensionamentos += 1

    def setar_item(self, chave, valor):
        if (self.n + 1) / self.size > self.fator_max:
            self._redimensionar(self.size * 2)
        indice = funcao_hash(chave, self.size)
        ja_existia = any(par[0] == chave for par in self.table[indice])
        houve_colisao = funcao_colisao(self.table, indice, chave, valor)
        if houve_colisao and not ja_existia:
            self.total_colisoes += 1
        if not ja_existia:
            self.n += 1
            return True
        return False

    def obter_item(self, chave):
        indice = funcao_hash(chave, self.size)
        for par in self.table[indice]:
            if par[0] == chave:
                return par[1]
        return None

    def remover_item(self, chave):
        indice = funcao_hash(chave, self.size)
        for par in self.table[indice]:
            if par[0] == chave:
                self.table[indice].remove(par)
                self.n -= 1
                return True
        return False

    def itens(self):
        resultado = []
        for balde in self.table:
            for par in balde:
                resultado.append((par[0], par[1]))
        return resultado

    def verificar_colisoes(self):
        colisoes = []
        for i, balde in enumerate(self.table):
            if len(balde) > 1:
                colisoes.append((i, [par[0] for par in balde]))
        return {
            "indices_com_colisao": colisoes,
            "total_colisoes": self.total_colisoes,
            "redimensionamentos": self.redimensionamentos,
        }

    def validar(self):
        erros = []
        total = 0
        for i in range(self.size):
            for par in self.table[i]:
                total += 1
                if funcao_hash(par[0], self.size) != i:
                    erros.append("chave %s fora do seu índice" % (par[0],))
        if total != self.n:
            erros.append("contagem da hash inconsistente")
        return erros


# ============================================================ FILA DE PRIORIDADES (MIN)
class FilaDePrioridadesMin:
    def __init__(self, chave_fn=lambda x: x):
        self.v = []
        self.chave = chave_fn

    def _pai(self, i):
        return (i - 1) // 2

    def _esq(self, i):
        return 2 * i + 1

    def _dir(self, i):
        return 2 * i + 2

    def tamanho(self):
        return len(self.v)

    def topo(self):
        return self.v[0] if self.v else None

    def _atualizar_pos(self, i):
        if hasattr(self.v[i], "pos"):
            self.v[i].pos = i

    def _trocar(self, i, j):
        self.v[i], self.v[j] = self.v[j], self.v[i]
        self._atualizar_pos(i)
        self._atualizar_pos(j)

    def inserir(self, valor):
        self.v.append(valor)
        ultimo = len(self.v) - 1
        self._atualizar_pos(ultimo)
        self._subir(ultimo)

    def _subir(self, i):
        while i > 0 and self.chave(self.v[i]) < self.chave(self.v[self._pai(i)]):
            pai = self._pai(i)
            self._trocar(i, pai)
            i = pai

    def remover_topo(self):
        if not self.v:
            return None
        topo = self.v[0]
        ultimo = self.v.pop()
        if hasattr(topo, "pos"):
            topo.pos = -1
        if self.v:
            self.v[0] = ultimo
            self._atualizar_pos(0)
            self._descer(0)
        return topo

    def _descer(self, i):
        n = len(self.v)
        while True:
            menor, e, d = i, self._esq(i), self._dir(i)
            if e < n and self.chave(self.v[e]) < self.chave(self.v[menor]):
                menor = e
            if d < n and self.chave(self.v[d]) < self.chave(self.v[menor]):
                menor = d
            if menor == i:
                break
            self._trocar(i, menor)
            i = menor

    def atualizar_item(self, item):
        if not hasattr(item, "pos") or item.pos < 0 or item.pos >= len(self.v):
            return False
        if self.v[item.pos] is not item:
            return False
        self._subir(item.pos)
        self._descer(item.pos)
        return True

    def remover_item(self, item):
        if not hasattr(item, "pos") or item.pos < 0 or item.pos >= len(self.v):
            return False
        if self.v[item.pos] is not item:
            return False
        i = item.pos
        ultimo = self.v.pop()
        item.pos = -1
        if i < len(self.v):
            self.v[i] = ultimo
            self._atualizar_pos(i)
            self._subir(i)
            self._descer(i)
        return True

    def listar_ordem_prioridade(self):
        copia = FilaDePrioridadesMin(self.chave)
        copia.v = list(self.v)
        saida = []
        while copia.v:
            saida.append(copia.remover_topo())
        return saida

    def validar(self):
        erros = []
        for i in range(len(self.v)):
            if hasattr(self.v[i], "pos") and self.v[i].pos != i:
                erros.append("posição inconsistente no índice %d" % i)
            if i > 0 and self.chave(self.v[i]) < self.chave(self.v[self._pai(i)]):
                erros.append("pai maior que filho no índice %d" % i)
        return erros


# ============================================================ ÁRVORE RUBRO-NEGRA
class No:
    def __init__(self, chave, valor=None):
        self.chave = chave
        self.valor = valor
        self.cor = RED            # cada novo nó nasce RUBRO
        self.esq = self.dir = None
        self.pai = None           # atributo PAI


class ArvoreRubroNegra:
    def __init__(self):
        self.NIL = No(None)
        self.NIL.cor = BLACK      # folha NIL é NEGRA
        self.raiz = self.NIL
        self.tamanho = 0
        self.rotacoes = 0
        self.recoloracoes = 0

    def _rot_esq(self, x):
        y = x.dir
        x.dir = y.esq
        if y.esq is not self.NIL:
            y.esq.pai = x
        y.pai = x.pai
        if x.pai is None:
            self.raiz = y
        elif x is x.pai.esq:
            x.pai.esq = y
        else:
            x.pai.dir = y
        y.esq = x
        x.pai = y
        self.rotacoes += 1

    def _rot_dir(self, y):
        x = y.esq
        y.esq = x.dir
        if x.dir is not self.NIL:
            x.dir.pai = y
        x.pai = y.pai
        if y.pai is None:
            self.raiz = x
        elif y is y.pai.dir:
            y.pai.dir = x
        else:
            y.pai.esq = x
        x.dir = y
        y.pai = x
        self.rotacoes += 1

    def _buscar_no(self, no, chave):
        if no is self.NIL or no.chave == chave:
            return no
        if chave < no.chave:
            return self._buscar_no(no.esq, chave)
        return self._buscar_no(no.dir, chave)

    def buscar(self, chave):
        no = self._buscar_no(self.raiz, chave)
        return None if no is self.NIL else no.valor

    def inserir(self, chave, valor=None):
        novo = No(chave, valor)
        novo.esq = novo.dir = self.NIL
        pai, atual = None, self.raiz
        while atual is not self.NIL:
            if chave == atual.chave:
                return False
            pai = atual
            atual = atual.esq if chave < atual.chave else atual.dir
        novo.pai = pai
        if pai is None:
            self.raiz = novo
        elif chave < pai.chave:
            pai.esq = novo
        else:
            pai.dir = novo
        self.tamanho += 1
        self._corrigir_insercao(novo)
        return True

    def _corrigir_insercao(self, z):
        while z.pai and z.pai.cor == RED:
            avo = z.pai.pai
            if z.pai is avo.esq:
                tio = avo.dir
                if tio.cor == RED:                      # CASO 1: pai e tio rubros -> recoloração
                    z.pai.cor = BLACK
                    tio.cor = BLACK
                    avo.cor = RED
                    self.recoloracoes += 1
                    z = avo
                else:                                   # CASOS 2 e 3: tio negro -> rotação
                    if z is z.pai.dir:
                        z = z.pai
                        self._rot_esq(z)
                    z.pai.cor = BLACK
                    avo.cor = RED
                    self._rot_dir(avo)
            else:                                       # espelhado (pai à direita do avô)
                tio = avo.esq
                if tio.cor == RED:
                    z.pai.cor = BLACK
                    tio.cor = BLACK
                    avo.cor = RED
                    self.recoloracoes += 1
                    z = avo
                else:
                    if z is z.pai.esq:
                        z = z.pai
                        self._rot_dir(z)
                    z.pai.cor = BLACK
                    avo.cor = RED
                    self._rot_esq(avo)
        self.raiz.cor = BLACK                           # regra 2: raiz sempre negra

    def _transplantar(self, u, v):
        if u.pai is None:
            self.raiz = v
        elif u is u.pai.esq:
            u.pai.esq = v
        else:
            u.pai.dir = v
        v.pai = u.pai

    def _minimo(self, no):
        while no.esq is not self.NIL:
            no = no.esq
        return no

    def remover(self, chave):
        z = self._buscar_no(self.raiz, chave)
        if z is self.NIL:
            return False
        y = z
        cor_original = y.cor
        if z.esq is self.NIL:
            x = z.dir
            self._transplantar(z, z.dir)
        elif z.dir is self.NIL:
            x = z.esq
            self._transplantar(z, z.esq)
        else:
            y = self._minimo(z.dir)
            cor_original = y.cor
            x = y.dir
            if y.pai is z:
                x.pai = y
            else:
                self._transplantar(y, y.dir)
                y.dir = z.dir
                y.dir.pai = y
            self._transplantar(z, y)
            y.esq = z.esq
            y.esq.pai = y
            y.cor = z.cor
        if cor_original == BLACK:
            self._corrigir_remocao(x)
        self.tamanho -= 1
        self.NIL.pai = None
        return True

    def _corrigir_remocao(self, x):
        while x is not self.raiz and x.cor == BLACK:
            if x is x.pai.esq:
                w = x.pai.dir
                if w.cor == RED:
                    w.cor = BLACK
                    x.pai.cor = RED
                    self._rot_esq(x.pai)
                    w = x.pai.dir
                if w.esq.cor == BLACK and w.dir.cor == BLACK:
                    w.cor = RED
                    self.recoloracoes += 1
                    x = x.pai
                else:
                    if w.dir.cor == BLACK:
                        w.esq.cor = BLACK
                        w.cor = RED
                        self._rot_dir(w)
                        w = x.pai.dir
                    w.cor = x.pai.cor
                    x.pai.cor = BLACK
                    w.dir.cor = BLACK
                    self._rot_esq(x.pai)
                    x = self.raiz
            else:
                w = x.pai.esq
                if w.cor == RED:
                    w.cor = BLACK
                    x.pai.cor = RED
                    self._rot_dir(x.pai)
                    w = x.pai.esq
                if w.dir.cor == BLACK and w.esq.cor == BLACK:
                    w.cor = RED
                    self.recoloracoes += 1
                    x = x.pai
                else:
                    if w.esq.cor == BLACK:
                        w.dir.cor = BLACK
                        w.cor = RED
                        self._rot_esq(w)
                        w = x.pai.esq
                    w.cor = x.pai.cor
                    x.pai.cor = BLACK
                    w.esq.cor = BLACK
                    self._rot_dir(x.pai)
                    x = self.raiz
        x.cor = BLACK

    def altura(self, no=None):
        if no is None:
            no = self.raiz
        if no is self.NIL:
            return 0
        return 1 + max(self.altura(no.esq), self.altura(no.dir))

    def em_ordem(self):
        resultado = []
        self._em_ordem(self.raiz, resultado)
        return resultado

    def _em_ordem(self, no, resultado):
        if no is not self.NIL:
            self._em_ordem(no.esq, resultado)
            resultado.append((no.chave, no.valor))
            self._em_ordem(no.dir, resultado)

    def validar(self):
        erros = []
        if self.NIL.cor != BLACK:
            erros.append("NIL não é negro")
        if self.raiz is not self.NIL:
            if self.raiz.cor != BLACK:
                erros.append("raiz rubra (regra 2)")
            if self.raiz.pai is not None:
                erros.append("raiz com pai")
        contados = [0]

        def rec(n, minimo, maximo):
            if n is self.NIL:
                return 1
            contados[0] += 1
            if minimo is not None and not (minimo < n.chave):
                erros.append("ordenação violada em %s" % (n.chave,))
            if maximo is not None and not (n.chave < maximo):
                erros.append("ordenação violada em %s" % (n.chave,))
            if n.cor == RED and (n.esq.cor == RED or n.dir.cor == RED):
                erros.append("rubro com filho rubro em %s (regra 4)" % (n.chave,))
            if n.esq is not self.NIL and n.esq.pai is not n:
                erros.append("pai inconsistente em %s" % (n.esq.chave,))
            if n.dir is not self.NIL and n.dir.pai is not n:
                erros.append("pai inconsistente em %s" % (n.dir.chave,))
            he = rec(n.esq, minimo, n.chave)
            hd = rec(n.dir, n.chave, maximo)
            if he != hd:
                erros.append("altura-negra diferente em %s (regra 5)" % (n.chave,))
            return he + (1 if n.cor == BLACK else 0)

        rec(self.raiz, None, None)
        if contados[0] != self.tamanho:
            erros.append("tamanho registrado difere do real")
        return erros