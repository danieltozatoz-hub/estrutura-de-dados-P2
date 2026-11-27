import json
import os
import sys
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from sistema import SIGAE, ErroSIGAE

PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
sistema = SIGAE()


class Handler(BaseHTTPRequestHandler):
    def _enviar(self, codigo, dados, tipo="application/json; charset=utf-8"):
        corpo = dados if isinstance(dados, bytes) else json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(PASTA, "index.html"), "rb") as f:
                return self._enviar(200, f.read(), "text/html; charset=utf-8")
        if self.path == "/api/estado":
            return self._enviar(200, sistema.estado())
        if self.path == "/api/estruturas":
            return self._enviar(200, {
                "fila": [sistema.d_pac(p) for p in sistema.fila.listar_ordem_prioridade()],
                "medicos": [sistema.d_med(m) for m in sistema.heap_medicos.listar_ordem_prioridade()],
                "chegadas": [sistema.d_pac(p) for _, p in sistema.chegadas.em_ordem()],
                "hash_pacientes": [[k, sistema.d_pac(v)] for k, v in sistema.hash_pac.itens()],
                "hash_medicos": [[k, sistema.d_med(v)] for k, v in sistema.hash_med.itens()],
                "colisoes_pacientes": sistema.hash_pac.verificar_colisoes(),
                "colisoes_medicos": sistema.hash_med.verificar_colisoes(),
            })
        if self.path == "/api/passos":
            return self._enviar(200, sistema.passos_arvores())
        if self.path == "/api/verificar":
            erros = sistema.verificar_consistencia()
            return self._enviar(200, {"ok": len(erros) == 0, "erros": erros})
        self._enviar(404, {"erro": "não encontrado"})

    def do_POST(self):
        global sistema
        tam = int(self.headers.get("Content-Length") or 0)
        try:
            dados = json.loads(self.rfile.read(tam) or b"{}")
        except ValueError:
            return self._enviar(400, {"erro": "JSON inválido"})
        partes = [x for x in self.path.split("/") if x]
        try:
            msg = self._rotear(partes, dados)
        except ErroSIGAE as e:
            return self._enviar(400, {"erro": str(e)})
        except (ValueError, TypeError):
            return self._enviar(400, {"erro": "Dados inválidos."})
        if msg is None:
            return self._enviar(404, {"erro": "não encontrado"})
        self._enviar(200, {"mensagem": msg})

    def _rotear(self, p, d):
        global sistema
        if p == ["api", "pacientes"]:
            chegada = None
            if d.get("chegada"):
                chegada = datetime.fromisoformat(d["chegada"]).timestamp()
            pac = sistema.cadastrar_paciente(d.get("nome"), d.get("prioridade"), chegada)
            return "Paciente #%d cadastrado (%s)." % (pac.id, pac.nome)
        if p == ["api", "medicos"]:
            m = sistema.cadastrar_medico(d.get("nome"), d.get("registro"))
            return "Médico #%d cadastrado (%s)." % (m.id, m.nome)
        if p == ["api", "chamar"]:
            pac, m = sistema.chamar_proximo()
            return "Paciente #%d (%s) chamado para %s." % (pac.id, pac.nome, m.nome)
        if p == ["api", "reiniciar"]:
            sistema = SIGAE()
            return "Sistema reiniciado."
        if p == ["api", "demo"]:
            if sistema.prox_pac > 1 or sistema.prox_med > 1:
                sistema = SIGAE()
            sistema.demo()
            return "Cenário de demonstração carregado (3 médicos, 6 pacientes)."
        if len(p) == 4 and p[0] == "api" and p[1] == "pacientes":
            id = int(p[2])
            if p[3] == "prioridade":
                pac = sistema.reclassificar(id, d.get("prioridade"))
                return "Paciente #%d reclassificado para risco %d." % (pac.id, pac.prioridade)
            if p[3] == "concluir":
                pac, m = sistema.concluir(id)
                return "Atendimento de #%d concluído; %s agora tem %d concluídos." % (pac.id, m.nome, m.concluidos)
            if p[3] == "cancelar":
                pac = sistema.cancelar(id, bool(d.get("devolver_fila")))
                return "Paciente #%d: %s." % (pac.id, pac.situacao)
        return None


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print("SIGAE WEB em http://localhost:%d  (Ctrl+C para encerrar)" % porta)
    HTTPServer(("0.0.0.0", porta), Handler).serve_forever()