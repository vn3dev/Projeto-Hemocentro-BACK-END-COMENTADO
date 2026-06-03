# Importa o Flask, que é o "motor" que faz nossa API funcionar
from flask import Flask

# Importa o "módulo de rotas" dos doadores — onde ficam as regras de /doadores
from routes.doadores import doadores_bp

# Importa o "módulo de rotas" das bolsas — onde ficam as regras de /bolsas
from routes.bolsas import bolsas_bp

# Importa o CORS, que permite que outros sites/aplicativos chamem nossa API sem ser bloqueados
from flask_cors import CORS

# Cria a aplicação Flask — pensa como "ligar o servidor"
app = Flask(__name__)

# Ativa o CORS na aplicação para aceitar requisições de qualquer origem
CORS = CORS(app)

# Faz com que as respostas JSON mantenham a ordem que você definiu (sem reordenar as chaves alfabeticamente)
app.json.sort_keys = False

# Registra as rotas de doadores na aplicação — agora o servidor conhece /doadores
app.register_blueprint(doadores_bp)

# Registra as rotas de bolsas na aplicação — agora o servidor conhece /bolsas
app.register_blueprint(bolsas_bp)

# Inicia o servidor no modo debug (mostra erros detalhados e reinicia automaticamente ao salvar)
app.run(debug = True)
