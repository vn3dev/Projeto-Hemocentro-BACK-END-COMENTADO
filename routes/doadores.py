# Importa ferramentas do Flask: Blueprint (agrupador de rotas), jsonify (converte para JSON), request (acessa dados da requisição)
from flask import Blueprint, jsonify, request

# Importa as funções de leitura e escrita de arquivos JSON que criamos em openwith.py
from openwith import ler_json, salvar_json

# Importa date (data sem hora) e datetime (data com hora) para cálculos de datas
from datetime import date, datetime

# Importa uuid para gerar identificadores únicos para cada doador
import uuid

# Cria um "grupo de rotas" chamado 'doadores' — organiza todas as rotas de /doadores juntas
doadores_bp = Blueprint('doadores', __name__)

# Lista com os campos que DEVEM ser enviados obrigatoriamente ao cadastrar um doador
campos_obrigatorios = [
    "nomeDoador",
    "cpfDoador",
    "telefoneDoador",
    "sexoDoador",
    "cidadeDoador",
    "EstadoDoador",
    "pesoDoador",
    "alturaDoador",
    "dataNascimentoDoador",
    "tipoSangue",
    "fatorRh",
]

# Lista com os campos que devem ser do tipo texto (string)
campos_string = [
    "nomeDoador",
    "cpfDoador",
    "telefoneDoador",
    "sexoDoador",
    "cidadeDoador",
    "EstadoDoador",
    "dataNascimentoDoador",
    "tipoSangue",
    "fatorRh",
    "dataUltimaDoacao",
    "observacoes",
    "alergiasDoador",
    "medicamentosDoador",
]

# Lista com os campos que devem ser do tipo número
campos_numericos = [
    "pesoDoador",
    "alturaDoador",
]

# Lista com os campos que são opcionais (não precisam ser enviados obrigatoriamente)
campos_opcionais = [
    "alergiasDoador",
    "medicamentosDoador",
    "observacoes",
    "dataUltimaDoacao",
]

# Une obrigatórios + opcionais para formar a lista de campos que podem ser editados
campos_editaveis = campos_obrigatorios + campos_opcionais

# Função que verifica se os valores enviados respeitam os limites de tamanho permitidos
def validar_tamanho(data, erros_422):
    # Pega o valor do campo nomeDoador enviado na requisição
    nome_doador = data.get("nomeDoador")
    # Se for texto e tiver mais de 100 caracteres, adiciona um erro
    if isinstance(nome_doador, str) and len(nome_doador) > 100:
        erros_422.append("nomeDoador deve conter no máximo 100 caracteres")

    # Pega o valor do campo cidadeDoador
    cidade = data.get("cidadeDoador")
    # Se for texto e tiver mais de 50 caracteres, adiciona um erro
    if isinstance(cidade, str) and len(cidade) > 50:
        erros_422.append("cidadeDoador deve conter no máximo 50 caracteres")

    # Pega o valor do estado (UF)
    uf = data.get("EstadoDoador")
    # Estado deve ter exatamente 2 caracteres (ex: "SP", "RJ")
    if isinstance(uf, str) and len(uf) != 2:
        erros_422.append("EstadoDoador deve conter exatamente 2 caracteres")

    # Pega o telefone
    telefone = data.get("telefoneDoador")
    # Telefone não pode ter mais de 25 caracteres
    if isinstance(telefone, str) and len(telefone) > 25:
        erros_422.append("telefoneDoador deve conter no máximo 25 caracteres")

    # Pega o peso
    peso_doador = data.get("pesoDoador")
    # Se o peso foi enviado, verifica se está num intervalo realista (1 a 300 kg)
    if peso_doador is not None:
        if peso_doador <= 0 or peso_doador > 300:
            erros_422.append("pesoDoador deve estar entre 1 e 300 kg")

    # Pega a altura
    altura_doador = data.get("alturaDoador")
    # Se a altura foi enviada, verifica se está num intervalo realista (0.1 a 2.5 metros)
    if altura_doador is not None:
        if altura_doador <= 0 or altura_doador > 2.5:
            erros_422.append("alturaDoador deve estar entre 0.1 e 2.5 metros")

    # Pega as observações
    observacoes = data.get("observacoes")
    # Observações não podem ter mais de 500 caracteres
    if observacoes is not None and len(observacoes) > 500:
        erros_422.append("observacoes deve conter no máximo 500 caracteres")

    # Pega as alergias
    alergias = data.get("alergiasDoador")
    # Alergias também têm limite de 500 caracteres
    if alergias is not None and len(alergias) > 500:
        erros_422.append("alergiasDoador deve conter no máximo 500 caracteres")

    # Pega os medicamentos
    medicamentos = data.get("medicamentosDoador")
    # Medicamentos também têm limite de 500 caracteres
    if medicamentos is not None and len(medicamentos) > 500:
        erros_422.append("medicamentosDoador deve conter no máximo 500 caracteres")


# Função que verifica se os campos numéricos são realmente números (ou tenta convertê-los)
def validar_numericos(data, erros_422):
    # Percorre cada campo que deveria ser numérico
    for campo in campos_numericos:
        # Pega o valor atual desse campo
        valor = data.get(campo)
        # Se não foi enviado, pula para o próximo
        if valor is None:
            continue
        # Se o valor é texto...
        if isinstance(valor, str):
            # ...e está vazio, define como None (sem valor)
            if valor.strip() == '':
                data[campo] = None
            else:
                # Tenta converter o texto para número decimal
                try:
                    data[campo] = float(valor)
                # Se não conseguir converter, adiciona um erro
                except ValueError:
                    erros_422.append(f"{campo} deve ser um número")
        # Se não é nem texto nem número, também adiciona erro
        elif not isinstance(valor, (int, float)):
            erros_422.append(f"{campo} deve ser um número")


# Função auxiliar que extrai apenas os dígitos de um CPF (remove pontos, traços, etc.)
def somente_digitos(cpf):
    # Para cada caractere no CPF, mantém só os que são dígitos (0-9)
    return ''.join(caractere for caractere in (cpf or '') if caractere.isdigit())


# Função principal de validação ao CADASTRAR um novo doador
def validar_doador(data, doadores=None):
    # Se não foi passada lista de doadores, começa com lista vazia
    if doadores is None:
        doadores = []
    # Listas para guardar erros de campos obrigatórios (400) e de tipo/valor (422)
    erros_400 = []
    erros_422 = []

    # Valida se os campos numéricos têm valores numéricos válidos
    validar_numericos(data, erros_422)

    # Verifica se cada campo obrigatório foi enviado e tem um valor
    for campo in campos_obrigatorios:
        valor = data.get(campo)
        # Se o campo está ausente ou vazio, adiciona na lista de erros 400
        if not valor:
            erros_400.append(campo)

    # Verifica se os campos que deveriam ser texto realmente são texto
    for campo in campos_string:
        valor = data.get(campo)
        # Se o valor existe mas não é string, adiciona erro
        if valor is not None and not isinstance(valor, str):
            erros_422.append(f"{campo} deve ser uma string")

    # Chama a função que verifica os limites de tamanho dos campos
    validar_tamanho(data, erros_422)

    # Extrai apenas os dígitos do CPF enviado
    cpf_novo = somente_digitos(data.get('cpfDoador', ''))
    # CPF não pode ter mais de 11 dígitos
    if len(cpf_novo) > 11:
        erros_422.append("cpfDoador deve conter no máximo 11 dígitos")
    # Verifica se já existe outro doador cadastrado com o mesmo CPF
    if cpf_novo and any(somente_digitos(doador.get('cpfDoador', '')) == cpf_novo for doador in doadores):
        erros_422.append("cpfDoador já cadastrado")

    # Pega o sexo enviado
    sexo = data.get("sexoDoador")
    # Se sexo foi enviado e é texto...
    if isinstance(sexo, str) and sexo:
        # ...verifica se é "M" ou "F" (ignora maiúsculas/minúsculas)
        if sexo.upper() not in ["M", "F"]:
            erros_422.append("sexoDoador deve ser 'M' para masculino ou 'F' para feminino")
        else:
            # Padroniza o sexo em maiúscula antes de salvar
            data["sexoDoador"] = sexo.upper()

    # Para cada campo opcional, define o valor como None se não foi enviado
    for campo in campos_opcionais:
        data.setdefault(campo, None)

    # Retorna os dados (possivelmente ajustados) e as duas listas de erros
    return data, erros_400, erros_422


# Função de validação ao ATUALIZAR um doador já existente
def validar_atualizacao_doador(data, doadores=None, id_atual=''):
    # Se não foi passada lista de doadores, começa com lista vazia
    if doadores is None:
        doadores = []
    erros_400 = []
    erros_422 = []

    # Remove os campos que o usuário não pode alterar diretamente (id e aptoParaDoacao são calculados)
    for campo in ["id", "aptoParaDoacao"]:
        data.pop(campo, None)

    # Verifica se o usuário tentou enviar campos que não são permitidos para edição
    campos_invalidos = [campo for campo in data if campo not in campos_editaveis]
    # Se encontrou campos inválidos, adiciona todos na lista de erros 400
    if campos_invalidos:
        erros_400.extend(campos_invalidos)

    # Se o CPF está sendo atualizado, verifica se já pertence a outro doador
    if 'cpfDoador' in data:
        cpf_novo = somente_digitos(data.get('cpfDoador', ''))
        # Percorre todos os doadores e verifica se o CPF já existe em um doador diferente
        if cpf_novo and any(
            somente_digitos(doador.get('cpfDoador', '')) == cpf_novo and doador.get('id') != id_atual
            for doador in doadores
        ):
            erros_422.append("cpfDoador já cadastrado por outro doador")

    # Valida os campos numéricos
    validar_numericos(data, erros_422)

    # Verifica se os campos texto realmente são texto
    for campo in campos_string:
        valor = data.get(campo)
        if valor is not None and not isinstance(valor, str):
            erros_422.append(f"{campo} deve ser uma string")

    # Verifica os limites de tamanho
    validar_tamanho(data, erros_422)

    # Valida o sexo caso tenha sido enviado para atualização
    sexo = data.get("sexoDoador")
    if isinstance(sexo, str) and sexo:
        if sexo.upper() not in ["M", "F"]:
            erros_422.append("sexoDoador deve ser 'M' para masculino ou 'F' para feminino")
        else:
            # Padroniza em maiúscula
            data["sexoDoador"] = sexo.upper()

    return data, erros_400, erros_422


# Função que calcula se o doador está apto para doar sangue hoje
def calcular_apto(data):
    # Pega a data da última doação do doador
    ultima_doacao = data.get("dataUltimaDoacao")
    # Se nunca doou, está apto
    if not ultima_doacao:
        return True

    # Define o intervalo mínimo entre doações: 60 dias para homens, 90 dias para mulheres
    sexo = data.get("sexoDoador", "").upper()
    intervalo = 60 if sexo == "M" else 90

    # Calcula quantos dias se passaram desde a última doação
    dias_desde_ultima = (date.today() - datetime.strptime(ultima_doacao, "%Y-%m-%d").date()).days

    # Retorna True (apto) se já passou o intervalo mínimo
    return dias_desde_ultima >= intervalo


# Rota GET /doadores/<id> — busca um único doador pelo seu ID
@doadores_bp.get("/doadores/<id>")
def get_doador(id):
    # Lê todos os doadores do arquivo JSON
    doadores = ler_json('doadores')

    # Percorre cada doador para encontrar o que tem o ID igual ao solicitado
    for doador in doadores:
        if doador.get('id') == id:
            # Se encontrou, retorna os dados do doador em formato JSON
            return jsonify(doador)

    # Se nenhum doador foi encontrado com esse ID, retorna erro 404
    return jsonify({"erro": "Doador não encontrado"}), 404


# Rota GET /doadores — lista todos os doadores, com filtros opcionais
@doadores_bp.get("/doadores")
def get_doadores():
    # Lê todos os doadores do arquivo JSON
    doadores = ler_json('doadores')

    # Pega os filtros opcionais enviados na URL (ex: /doadores?sexoDoador=M)
    sexo        = request.args.get('sexoDoador')
    tipo_sangue = request.args.get('tipoSangue')
    fator_rh    = request.args.get('fatorRh')
    apto        = request.args.get('aptoParaDoacao')

    # Lista que vai guardar os doadores que passaram pelos filtros
    resultado = []

    # Percorre cada doador e verifica se ele passa em todos os filtros
    for doador in doadores:
        # Se filtro de sexo foi passado e o doador não bate, pula para o próximo
        if sexo        and doador.get('sexoDoador') != sexo:
            continue
        # Se filtro de tipo sanguíneo foi passado e o doador não bate, pula
        if tipo_sangue and doador.get('tipoSangue') != tipo_sangue:
            continue
        # Se filtro de fator Rh foi passado e o doador não bate, pula
        if fator_rh    and doador.get('fatorRh') != fator_rh:
            continue
        # Se filtro de aptidão foi passado...
        if apto is not None:
            # Converte o texto "true"/"false" para booleano Python True/False
            apto_bool = apto.lower() == 'true'
            # Se a aptidão do doador não bate com o filtro, pula
            if doador.get('aptoParaDoacao') != apto_bool:
                continue
        # Se passou por todos os filtros, adiciona na lista de resultado
        resultado.append(doador)

    # Retorna a lista filtrada em formato JSON
    return jsonify(resultado)


# Rota PUT /doadores/<id> — atualiza os dados de um doador existente
@doadores_bp.put("/doadores/<id>")
def atualizar(id):
    # Lê todos os doadores do arquivo JSON
    doadores = ler_json('doadores')

    # Pega os dados enviados no corpo da requisição (o JSON que veio do cliente)
    # force=True aceita mesmo sem o cabeçalho correto; silent=True retorna None em caso de erro
    dados = request.get_json(force=True, silent=True)
    # Se não veio nada no corpo, retorna erro 400
    if not dados:
        return jsonify({"erro": "Body da requisição inválido ou ausente"}), 400

    # Valida os dados antes de atualizar
    dados, erros_400, erros_422 = validar_atualizacao_doador(dados, doadores, id)
    # Se tem campos inválidos, retorna erro 400 listando quais são
    if erros_400:
        return jsonify({
            "erro": "Campos não permitidos",
            "campos": erros_400
        }), 400
    # Se tem erros de tipo/valor, retorna erro 422 listando quais são
    if erros_422:
        return jsonify({
            "erro": "Tipo de dado inválido",
            "campos": erros_422
        }), 422

    # Procura o doador pelo ID
    for doador in doadores:
        if doador.get('id') == id:
            # Atualiza apenas os campos enviados, mantendo os outros intactos
            doador.update(dados)
            # Recalcula se o doador está apto para doação após a atualização
            doador['aptoParaDoacao'] = calcular_apto(doador)
            # Salva a lista atualizada no arquivo JSON
            salvar_json('doadores', doadores)
            # Retorna o doador atualizado com status 200 (OK)
            return jsonify(doador), 200

    # Se não encontrou o doador, retorna erro 404
    return jsonify({"erro": "Doador não encontrado"}), 404


# Rota DELETE /doadores/<id> — remove um doador pelo ID
@doadores_bp.delete("/doadores/<id>")
def deletar(id):
    # Lê todos os doadores do arquivo JSON
    doadores = ler_json('doadores')

    # Percorre a lista com índice (enumerate) para poder remover pelo índice
    for i, doador in enumerate(doadores):
        if doador.get('id') == id:
            # Remove o doador da lista pelo seu índice
            del doadores[i]
            # Salva a lista atualizada (sem o doador deletado) no arquivo JSON
            salvar_json('doadores', doadores)
            # Retorna mensagem de sucesso com status 200
            return jsonify({"mensagem": "Doador deletado com sucesso"}), 200

    # Se não encontrou o doador, retorna erro 404
    return jsonify({"erro": "Doador não encontrado"}), 404


# Rota POST /doadores — cadastra um novo doador
@doadores_bp.post("/doadores")
def add_doador():
    # Pega os dados do novo doador enviados no corpo da requisição
    novo_doador = request.get_json(force=True, silent=True)
    # Se não veio nada, retorna erro 400
    if not novo_doador:
        return jsonify({"erro": "Body da requisição inválido ou ausente"}), 400

    # Gera um ID único para o novo doador (ex: "a3f5c9d1-...")
    novo_doador['id'] = str(uuid.uuid4())
    # Marca o doador como cadastrado
    novo_doador['cadastrado'] = True

    # Lê os doadores existentes para checar duplicidade de CPF
    doadores = ler_json('doadores')

    # Valida todos os dados do novo doador
    novo_doador, erros_400, erros_422 = validar_doador(novo_doador, doadores)
    # Se faltam campos obrigatórios, retorna erro 400
    if erros_400:
        return jsonify({
            "erro": "Campos obrigatórios faltando",
            "campos": erros_400
        }), 400
    # Se tem erros de tipo/valor, retorna erro 422
    if erros_422:
        return jsonify({
            "erro": "Tipo de dado inválido",
            "campos": erros_422
        }), 422

    # Calcula e define se o novo doador já está apto para doação
    novo_doador['aptoParaDoacao'] = calcular_apto(novo_doador)
    # Adiciona o novo doador à lista
    doadores.append(novo_doador)
    # Salva a lista com o novo doador no arquivo JSON
    salvar_json('doadores', doadores)

    # Retorna os dados do doador criado com status 201 (Criado)
    return jsonify(novo_doador), 201
