"""
SeatSmart AI - servidor web (apenas biblioteca padrao do Python).

Sobe um servidor HTTP simples que:
  - serve o front-end (pasta static/)
  - expoe a API POST /api/organizar  -> recebe lista de alunos e devolve o mapa
  - expoe a API GET  /api/exemplo    -> devolve alunos de exemplo

Como rodar:
    python3 script.py
e abrir http://localhost:8000 no navegador.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from seatsmart.agents import SeatSmart
from seatsmart.exemplos import ALUNOS_EXEMPLO

RAIZ = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(RAIZ, "static")
PORTA = int(os.environ.get("PORT", "8000"))

TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}


class Handler(BaseHTTPRequestHandler):
    def _json(self, dados, status=200):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _arquivo(self, caminho_rel):
        caminho = os.path.join(STATIC, caminho_rel)
        # Protecao basica contra path traversal.
        if not os.path.abspath(caminho).startswith(STATIC) or not os.path.isfile(caminho):
            self.send_error(404, "Arquivo nao encontrado")
            return
        ext = os.path.splitext(caminho)[1]
        with open(caminho, "rb") as f:
            corpo = f.read()
        self.send_response(200)
        self.send_header("Content-Type", TIPOS.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._arquivo("index.html")
        elif self.path == "/api/exemplo":
            self._json({"alunos": ALUNOS_EXEMPLO})
        else:
            self._arquivo(self.path.lstrip("/"))

    def do_POST(self):
        if self.path != "/api/organizar":
            self.send_error(404, "Rota nao encontrada")
            return
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
            dados = json.loads(self.rfile.read(tamanho) or b"{}")
            alunos = dados.get("alunos", [])
            if not isinstance(alunos, list) or not alunos:
                self._json({"erro": "Envie pelo menos um aluno."}, status=400)
                return
            linhas = dados.get("linhas") or None
            colunas = dados.get("colunas") or None
            try:
                resultado = SeatSmart().organizar(alunos, linhas=linhas, colunas=colunas)
            except ValueError as ve:
                self._json({"erro": str(ve)}, status=400)
                return
            self._json({
                "linhas": resultado.sala.linhas,
                "colunas": resultado.sala.colunas,
                "grade": resultado.grade,
                "pontuacao": resultado.pontuacao,
                "explicacoes": resultado.explicacoes,
                "log": resultado.log,
            })
        except Exception as e:  # noqa: BLE001 - retorna erro legivel ao front
            self._json({"erro": f"Falha ao organizar: {e}"}, status=500)

    def log_message(self, *args):  # silencia o log padrao no terminal
        pass


def main():
    servidor = ThreadingHTTPServer(("0.0.0.0", PORTA), Handler)
    print(f"SeatSmart AI rodando em http://localhost:{PORTA}  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
        servidor.shutdown()


if __name__ == "__main__":
    main()
