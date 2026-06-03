# Importa ferramentas do Flask: Blueprint (agrupador de rotas), jsonify (converte para JSON), request (acessa dados da requisição)
from flask import Blueprint, jsonify, request

# Importa as funções de leitura e escrita de arquivos JSON que criamos em openwith.py
from openwith import ler_json, salvar_json

# Importa a função que calcula se o doador está apto, definida em doadores.py
from routes.doadores import calcular_apto

# Importa ferramentas para trabalhar com datas e calcular intervalos de tempo
from datetime import datetime, timedelta, date

# Importa uuid para gerar identificadores únicos para cada bolsa
import uuid

# Cria um "grupo de rotas" chamado 'bolsas' — organiza todas as rotas de /bolsas juntas
bolsas_bp = Blueprint('bolsas', __name__)

# Lista com todos os tipos sanguíneos válidos que o sistema aceita
tipos_sangue_validos = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

# Dicionário que mapeia cada solução conservante ao número de dias de validade do sangue
validade_por_solucao = {
    "ACD": 21,     # Ácido Cítrico Dextrose — 21 dias
    "CPD": 21,     # Citrato Fosfato Dextrose — 21 dias
    "CPDA-1": 35,  # CPD com Adenina — 35 dias
    "AS-1": 42,    # Solução Aditiva 1 — 42 dias
    "AS-3": 42,    # Solução Aditiva 3 — 42 dias
    "AS-5": 42,    # Solução Aditiva 5 — 42 dias
}

# Lista com os campos obrigatórios para cadastrar uma bolsa de sangue
campos_obrigatorios = [
    "tipo_sangue",
    "quantidade_ml",
    "data_coleta",
    "solucao_conservante",
    "id_doador"
]

# Lista com os campos que devem ser texto (string)
campos_string = [
    "tipo_sangue",
    "data_coleta",
    "solucao_conservante",
    "observacoes"
]

# Lista com os campos que devem ser numéricos
campos_numericos = ["quantidade_ml"]

# Lista com os campos opcionais (não obrigatórios)
campos_opcionais = ["observacoes"]

# Une obrigatórios + opcionais para formar os campos que podem ser editados
campos_editaveis = campos_obrigatorios + campos_opcionais


# Função que valida os dados de uma nova bolsa antes de cadastrá-la
def validar_bolsa(bolsa):
    erros_400 = []  # Erros de campos obrigatórios ausentes
    erros_422 = []  # Erros de tipo de dado ou valor inválido

    # Verifica se cada campo obrigatório está presente, não é vazio e não é None
    for campo in campos_obrigatorios:
        if campo not in bolsa or bolsa[campo] == "" or bolsa[campo] is None:
            erros_400.append(campo)

    # Verifica se o tipo sanguíneo enviado é um dos valores válidos
    if bolsa.get("tipo_sangue") not in tipos_sangue_validos:
        erros_422.append("tipo_sangue invalido. Valores aceitos: A+, A-, B+, B-, AB+, AB-, O+, O-")

    # Verifica se os campos que devem ser texto realmente são texto
    for campo in campos_string:
        valor = bolsa.get(campo)
        if valor is not None and not isinstance(valor, str):
            erros_422.append(f"{campo} deve ser uma string")

    # Verifica se os campos que devem ser numéricos realmente são números
    for campo in campos_numericos:
        valor = bolsa.get(campo)
        if valor is not None and not isinstance(valor, (int, float)):
            erros_422.append(f"{campo} deve ser um número")

    # A quantidade em ml deve ser positiva (não pode ser zero ou negativa)
    quantidade = bolsa.get("quantidade_ml")
    if isinstance(quantidade, (int, float)) and quantidade <= 0:
        erros_422.append("quantidade_ml deve ser um número positivo")

    # Para cada campo opcional não enviado, define o valor padrão como None
    for campo in campos_opcionais:
        bolsa.setdefault(campo, None)

    # As observações não podem ter mais de 500 caracteres
    observacoes = bolsa.get("observacoes")
    if observacoes is not None and len(observacoes) > 500:
        erros_422.append("observacoes deve conter no máximo 500 caracteres")

    # Retorna os dados da bolsa e as duas listas de erros
    return bolsa, erros_400, erros_422


# Função que valida os dados ao ATUALIZAR uma bolsa existente
def validar_atualizacao_bolsa(bolsa):
    erros_400 = []
    erros_422 = []

    # Remove campos que não podem ser alterados diretamente pelo usuário
    for campo in ["id", "data_validade"]:
        bolsa.pop(campo, None)

    # Verifica se o usuário tentou enviar campos que não são permitidos para edição
    campos_invalidos = [campo for campo in bolsa if campo not in campos_editaveis]
    if campos_invalidos:
        erros_400.extend(campos_invalidos)

    # Verifica se os campos texto realmente são texto
    for campo in campos_string:
        valor = bolsa.get(campo)
        if valor is not None and not isinstance(valor, str):
            erros_422.append(f"{campo} deve ser uma string")

    # Verifica se os campos numéricos realmente são números
    for campo in campos_numericos:
        valor = bolsa.get(campo)
        if valor is not None and not isinstance(valor, (int, float)):
            erros_422.append(f"{campo} deve ser um número")

    # Valida o tipo sanguíneo apenas se ele foi enviado na atualização
    tipo_sangue = bolsa.get("tipo_sangue")
    if tipo_sangue is not None and tipo_sangue not in tipos_sangue_validos:
        erros_422.append("tipo_sangue invalido. Valores aceitos: A+, A-, B+, B-, AB+, AB-, O+, O-")

    # A quantidade em ml deve ser positiva
    quantidade = bolsa.get("quantidade_ml")
    if isinstance(quantidade, (int, float)) and quantidade <= 0:
        erros_422.append("quantidade_ml deve ser um número positivo")

    return bolsa, erros_400, erros_422


# Função que calcula e define a data de validade da bolsa com base na solução conservante
def calcular_validade(bolsa):
    # Pega o nome da solução conservante usada
    solucao_conservante = bolsa["solucao_conservante"]

    # Se a solução não for reconhecida, retorna a bolsa sem validade e com uma mensagem de erro
    if solucao_conservante not in validade_por_solucao:
        erro = "Solução conservante '" + solucao_conservante + "' não reconhecida. Valores aceitos: ACD, CPD, CPDA-1, AS-1, AS-3, AS-5"
        return bolsa, erro

    # Pega quantos dias essa solução conserva o sangue
    dias_validade = validade_por_solucao[solucao_conservante]

    # Tenta converter a data de coleta do formato texto "YYYY-MM-DD" para um objeto de data
    try:
        data_coleta = datetime.strptime(bolsa["data_coleta"], "%Y-%m-%d")
    # Se a data estiver num formato errado, retorna erro
    except ValueError:
        return bolsa, "data_coleta inválida. Use o formato YYYY-MM-DD"

    # Pega a data e hora atual
    hoje = datetime.now()
    # A data de coleta não pode ser no futuro
    if data_coleta > hoje:
        return bolsa, "data_coleta não pode ser uma data futura"

    # Calcula a data de validade somando os dias de conservação à data de coleta
    data_validade = data_coleta + timedelta(days=dias_validade)
    # Salva a data de validade na bolsa no formato "YYYY-MM-DD"
    bolsa["data_validade"] = data_validade.strftime("%Y-%m-%d")

    # Retorna a bolsa atualizada e None (sem erro)
    return bolsa, None


# Rota GET /bolsas/<id> — busca uma única bolsa pelo ID
@bolsas_bp.get("/bolsas/<id>")
def get_bolsa(id):
    # Lê todas as bolsas do arquivo JSON
    bolsas = ler_json('bolsas')

    # Percorre as bolsas para encontrar a que tem o ID solicitado
    for bolsa in bolsas:
        if bolsa.get('id') == id:
            # Retorna os dados da bolsa encontrada
            return jsonify(bolsa)

    # Se não encontrou, retorna erro 404
    return jsonify({"erro": "Bolsa não encontrada"}), 404


# Rota GET /bolsas — lista todas as bolsas, com filtros opcionais
@bolsas_bp.get("/bolsas")
def get_bolsas():
    # Lê todas as bolsas do arquivo JSON
    bolsas = ler_json('bolsas')

    # Pega o filtro de tipo sanguíneo da URL; substitui espaço por "+" (ex: "A+" vira "A+" de volta)
    tipo_sangue = request.args.get('tipo_sangue', '').replace(' ', '+') or None
    # Pega o filtro de validade da URL (ex: /bolsas?valida=true)
    valida = request.args.get('valida')

    # Lista que vai guardar as bolsas que passaram pelos filtros
    resultado = []

    # Percorre cada bolsa e verifica se ela passa pelos filtros
    for bolsa in bolsas:
        # Se filtro de tipo sanguíneo foi passado e a bolsa não bate, pula
        if tipo_sangue and bolsa.get('tipo_sangue') != tipo_sangue:
            continue
        # Se filtro de validade foi passado...
        if valida is not None:
            # Converte a data de validade da bolsa de texto para objeto de data
            data_validade = date.fromisoformat(bolsa.get('data_validade'))
            # Compara com hoje: se a data de validade for hoje ou no futuro, a bolsa é válida
            eh_valida = data_validade >= date.today()
            # Se o filtro pedido não bate com a validade real da bolsa, pula
            if (valida.lower() == 'true') != eh_valida:
                continue
        # Se passou por todos os filtros, adiciona no resultado
        resultado.append(bolsa)

    # Retorna a lista filtrada
    return jsonify(resultado)


# Rota PUT /bolsas/<id> — atualiza os dados de uma bolsa existente
@bolsas_bp.put("/bolsas/<id>")
def atualizar(id):
    # Lê todas as bolsas do arquivo JSON
    bolsas = ler_json('bolsas')

    # Pega os dados enviados no corpo da requisição
    dados = request.get_json(force=True, silent=True)
    # Se não veio nada, retorna erro 400
    if not dados:
        return jsonify({"erro": "Body da requisição inválido ou ausente"}), 400

    # Valida os dados antes de atualizar
    dados, erros_400, erros_422 = validar_atualizacao_bolsa(dados)
    # Se tem campos inválidos, retorna erro 400
    if erros_400:
        return jsonify({
            "erro": "Campos não permitidos",
            "campos": erros_400
        }), 400
    # Se tem erros de tipo/valor, retorna erro 422
    if erros_422:
        return jsonify({
            "erro": "Erros de validação",
            "campos": erros_422
        }), 422

    # Procura a bolsa pelo ID
    for bolsa in bolsas:
        if bolsa.get('id') == id:
            # Atualiza apenas os campos enviados
            bolsa.update(dados)
            # Se a data de coleta ou a solução conservante mudou, recalcula a validade
            if "data_coleta" in dados or "solucao_conservante" in dados:
                bolsa, erro = calcular_validade(bolsa)
                # Se houve erro no cálculo, retorna 422
                if erro:
                    return jsonify({"erro": erro}), 422
            # Salva as bolsas atualizadas
            salvar_json('bolsas', bolsas)
            # Retorna a bolsa atualizada com status 200
            return jsonify(bolsa), 200

    # Se não encontrou a bolsa, retorna 404
    return jsonify({"erro": "Bolsa não encontrada"}), 404


# Rota DELETE /bolsas/<id> — remove uma bolsa pelo ID
@bolsas_bp.delete("/bolsas/<id>")
def deletar(id):
    # Lê todas as bolsas do arquivo JSON
    bolsas = ler_json('bolsas')

    # Percorre com índice para poder remover pelo índice
    for i, bolsa in enumerate(bolsas):
        if bolsa.get('id') == id:
            # Remove a bolsa da lista
            del bolsas[i]
            # Salva a lista sem a bolsa deletada
            salvar_json('bolsas', bolsas)
            # Retorna mensagem de sucesso
            return jsonify({"mensagem": "Bolsa deletada com sucesso"}), 200

    # Se não encontrou a bolsa, retorna 404
    return jsonify({"erro": "Bolsa não encontrada"}), 404


# Rota POST /bolsas — cadastra uma nova bolsa de sangue
@bolsas_bp.post("/bolsas")
def add_bolsa():
    # Pega os dados da nova bolsa enviados no corpo da requisição
    nova_bolsa = request.get_json(force=True, silent=True)
    # Se não veio nada, retorna erro 400
    if not nova_bolsa:
        return jsonify({"erro": "Body da requisição inválido ou ausente"}), 400

    # Gera um ID único para a nova bolsa
    nova_bolsa['id'] = str(uuid.uuid4())

    # Valida todos os dados da nova bolsa
    nova_bolsa, erros_400, erros_422 = validar_bolsa(nova_bolsa)
    # Se faltam campos obrigatórios, retorna erro 400
    if erros_400:
        return jsonify({
            "erro": "Campos obrigatórios faltando",
            "campos": erros_400
        }), 400
    # Se tem erros de tipo/valor, retorna erro 422
    if erros_422:
        return jsonify({
            "erro": "Erros de validação",
            "campos": erros_422
        }), 422

    # Calcula e define a data de validade da bolsa
    nova_bolsa, erro = calcular_validade(nova_bolsa)
    # Se houve erro no cálculo da validade, retorna 422
    if erro:
        return jsonify({"erro": erro}), 422

    # Lê a lista atual de bolsas e adiciona a nova
    bolsas = ler_json('bolsas')
    bolsas.append(nova_bolsa)
    # Salva a lista com a nova bolsa
    salvar_json('bolsas', bolsas)

    # Atualiza automaticamente o doador: registra a data da doação e recalcula a aptidão
    atualizar_doador_apos_doacao(nova_bolsa['id_doador'], nova_bolsa['data_coleta'])

    # Retorna os dados da bolsa criada com status 201 (Criado)
    return jsonify(nova_bolsa), 201


# Função auxiliar que atualiza o doador após uma doação ser registrada
def atualizar_doador_apos_doacao(id_doador, data_coleta):
    # Lê todos os doadores
    doadores = ler_json('doadores')
    # Percorre os doadores para encontrar o que fez a doação
    for doador in doadores:
        # Pula os que não são o doador buscado
        if doador.get('id') != id_doador:
            continue
        # Pega a última doação registrada no doador
        ultima = doador.get('dataUltimaDoacao')
        # Só atualiza se: nunca doou antes OU se esta doação é mais recente que a última registrada
        if not ultima or data_coleta >= ultima:
            # Registra a data desta coleta como a última doação do doador
            doador['dataUltimaDoacao'] = data_coleta
            # Recalcula se o doador está apto para nova doação
            doador['aptoParaDoacao'] = calcular_apto(doador)
            # Salva os doadores atualizados
            salvar_json('doadores', doadores)
        # Para de percorrer após encontrar o doador
        break
