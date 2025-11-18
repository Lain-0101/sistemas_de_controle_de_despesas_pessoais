import psycopg2
from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
from decimal import Decimal
import calendar


app = Flask(__name__)
app.secret_key = 'uma_chave_secreta_e_forte_para_flash_messages'


def db_conn():
    """Tenta estabelecer a conexão com o PostgreSQL."""
    try:
        conn = psycopg2.connect(
            database="postgres",
            host="localhost",
            user="postgres",
            password="1234",
            port="5432"
        )
        return conn
    except psycopg2.Error as e:
        print(f"Erro de conexão com o BD: {e}")
        # flash('Erro de conexão com o banco de dados. Verifique a configuração.', 'danger')
        return None

def fetch_all(query, params=None):
    """Executa SELECT e retorna resultados como lista de dicionários."""
    conn = db_conn()
    if conn is None: return []
    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        columns = [desc[0] for desc in cursor.description]
        data = [dict(zip(columns, row)) for row in cursor.fetchall()]
        cursor.close()
        conn.close()
        return data
    except psycopg2.Error as e:
        print(f"Erro ao consultar o BD: {e}")
        if conn: conn.close()
        return []

def execute_commit(query, params):
    """Executa INSERT/UPDATE/DELETE e faz o commit."""
    conn = db_conn()
    if conn is None: return False
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except psycopg2.Error as e:
        print(f"Erro ao executar comando SQL: {e}")
        if conn: conn.rollback()
        if conn: conn.close()
        return False

# --- Rotas Principais ---

@app.route('/')
def index():
    """Página inicial: exibe últimas transações e o resumo financeiro do mês atual."""
    
    # 1. Definir o filtro do mês atual
    mes_ano_ref = datetime.now().strftime('%Y-%m')
    sql_filter = "TO_CHAR(data, 'YYYY-MM') = %s"

    # 2. CALCULAR TOTAIS 
    total_receitas_res = fetch_all(f"SELECT COALESCE(SUM(valor), 0) AS total FROM receitas WHERE {sql_filter}", (mes_ano_ref,))
    total_receitas = total_receitas_res[0]['total'] if total_receitas_res else Decimal(0)

    total_despesas_res = fetch_all(f"SELECT COALESCE(SUM(valor), 0) AS total FROM despesas WHERE {sql_filter}", (mes_ano_ref,))
    total_despesas = total_despesas_res[0]['total'] if total_despesas_res else Decimal(0)
    
    # 3. CALCULAR SALDO
    saldo_atual = total_receitas - total_despesas
    
    # 4. BUSCAR ÚLTIMAS TRANSAÇÕES
    receitas = fetch_all("SELECT id, descricao, valor, data FROM receitas ORDER BY data DESC LIMIT 5")
    despesas = fetch_all("SELECT id, descricao, valor, data, categoria FROM despesas ORDER BY data DESC LIMIT 5")
    
    # 5. RENDERIZAR E PASSAR TODOS OS DADOS
    return render_template(
        'index.html', 
        receitas=receitas, 
        despesas=despesas,
       
        saldo_atual=saldo_atual,
        total_despesas=total_despesas,
        total_receitas=total_receitas 
    )

# --- Rotas CRUD (Criar) ---

@app.route('/add/<tipo>', methods=['GET', 'POST'])
def add_transacao(tipo):
    """Adiciona uma nova Receita ou Despesa."""
    if tipo not in ['receita', 'despesa']:
        
        return redirect(url_for('index'))

    if request.method == 'POST':
        try:
            descricao = request.form['descricao']
            
            
            valor_str = request.form['valor']

            valor_str = valor_str.replace(',', '.') 
            valor = Decimal(valor_str) 
           
            
            data_str = request.form['data']
            
            if tipo == 'receita':
                query = "INSERT INTO receitas (descricao, valor, data) VALUES (%s, %s, %s)"
                params = (descricao, valor, data_str)
            else: 
                categoria = request.form['categoria']
                query = "INSERT INTO despesas (descricao, valor, data, categoria) VALUES (%s, %s, %s, %s)"
                params = (descricao, valor, data_str, categoria)
            
            if execute_commit(query, params):
                flash(f'{tipo.capitalize()} cadastrada com sucesso!', 'success')
            else:
                
                flash(f'Falha ao cadastrar {tipo}.', 'danger')
                
        except Exception as e:
           
            flash(f'Erro de processamento no formulário: {e}', 'danger')
            print(f"Erro detalhado no formulário/conversão: {e}") 
            
        return redirect(url_for('view_transacoes', tipo=tipo + 's')) 
        
    return render_template('add_transacao.html', tipo=tipo, now=datetime.now)


# --- Rotas CRUD (Ler e Gerenciar) ---

@app.route('/view/<tipo>')
def view_transacoes(tipo):
    """Lista todas as Receitas ou Despesas."""
    if tipo == 'receitas':
        data = fetch_all("SELECT id, descricao, valor, data FROM receitas ORDER BY data DESC")
        titulo = "Gerenciar Receitas"
    elif tipo == 'despesas':
        data = fetch_all("SELECT id, descricao, valor, data, categoria FROM despesas ORDER BY data DESC")
        titulo = "Gerenciar Despesas"
    else:
        return redirect(url_for('index'))
        
    return render_template('view_transacoes.html', tipo=tipo, data=data, titulo=titulo)

# --- Rotas CRUD (Atualizar) ---

@app.route('/edit/<tipo>/<int:id>', methods=['GET', 'POST'])
def edit_transacao(tipo, id):
    """Edita uma Receita ou Despesa existente."""
    if tipo not in ['receita', 'despesa']:
        return redirect(url_for('index'))
    
    table = tipo + 's'
    
    if request.method == 'POST':
        try:
            descricao = request.form['descricao']
            valor = Decimal(request.form['valor'])
            data_str = request.form['data']

            if tipo == 'receita':
                query = f"UPDATE {table} SET descricao=%s, valor=%s, data=%s WHERE id=%s"
                params = (descricao, valor, data_str, id)
            else: 
                categoria = request.form['categoria']
                query = f"UPDATE {table} SET descricao=%s, valor=%s, data=%s, categoria=%s WHERE id=%s"
                params = (descricao, valor, data_str, categoria, id)
            
            if execute_commit(query, params):
                flash(f'{tipo.capitalize()} ID {id} atualizada com sucesso!', 'success')
            else:
                flash(f'Falha ao atualizar {tipo} ID {id}.', 'danger')

        except Exception as e:
            flash(f'Erro de processamento na atualização: {e}', 'danger')
            
        return redirect(url_for('view_transacoes', tipo=table))
    
    
    transacao = fetch_all(f"SELECT * FROM {table} WHERE id = %s", (id,))
    if not transacao:
        flash(f'{tipo.capitalize()} não encontrada.', 'danger')
        return redirect(url_for('view_transacoes', tipo=table))

    transacao = transacao[0]
    transacao['data_formatada'] = transacao['data'].strftime('%Y-%m-%d')
    
    return render_template('edit_transacao.html', tipo=tipo, transacao=transacao)

# --- Rotas CRUD (Excluir) ---

@app.route('/delete/<tipo>/<int:id>', methods=['POST'])
def delete_transacao(tipo, id):
    """Exclui uma Receita ou Despesa."""
    if tipo not in ['receita', 'despesa']:
        return redirect(url_for('index'))

    table = tipo + 's'
    query = f"DELETE FROM {table} WHERE id=%s"
    
    if execute_commit(query, (id,)):
        flash(f'{tipo.capitalize()} ID {id} excluída com sucesso!', 'success')
    else:
        flash(f'Falha ao excluir {tipo} ID {id}.', 'danger')
        
    return redirect(url_for('view_transacoes', tipo=table))

# --- Rota de Relatório Mensal ---

@app.route('/relatorio', defaults={'mes_ano': None})
@app.route('/relatorio/<mes_ano>') 
def relatorio(mes_ano):
    """Gera o relatório de receitas, despesas e saldo para um mês."""
   
    if mes_ano is None:
        mes_ano_ref = datetime.now().strftime('%Y-%m')
    else:
        try:
            datetime.strptime(mes_ano, '%Y-%m')
            mes_ano_ref = mes_ano
        except ValueError:
            flash('Formato de mês/ano inválido. Usando mês atual.', 'warning')
            mes_ano_ref = datetime.now().strftime('%Y-%m')

    ano, mes_num = map(int, mes_ano_ref.split('-'))
    mes_nome = calendar.month_name[mes_num].capitalize()
    
    sql_filter = "TO_CHAR(data, 'YYYY-MM') = %s"

    total_receitas_res = fetch_all(f"SELECT COALESCE(SUM(valor), 0) AS total FROM receitas WHERE {sql_filter}", (mes_ano_ref,))
    total_receitas = total_receitas_res[0]['total'] if total_receitas_res else Decimal(0)

    total_despesas_res = fetch_all(f"SELECT COALESCE(SUM(valor), 0) AS total FROM despesas WHERE {sql_filter}", (mes_ano_ref,))
    total_despesas = total_despesas_res[0]['total'] if total_despesas_res else Decimal(0)
    
    saldo = total_receitas - total_despesas
    
    categorias_resumo = fetch_all(
        f"SELECT categoria, SUM(valor) AS total FROM despesas WHERE {sql_filter} GROUP BY categoria ORDER BY total DESC",
        (mes_ano_ref,)
    )

    receitas_detalhe = fetch_all(f"SELECT id, descricao, valor, data FROM receitas WHERE {sql_filter} ORDER BY data ASC", (mes_ano_ref,))
    despesas_detalhe = fetch_all(f"SELECT id, descricao, valor, data, categoria FROM despesas WHERE {sql_filter} ORDER BY data ASC", (mes_ano_ref,))
    
    return render_template(
        'relatorio.html',
        mes_ano_ref=mes_ano_ref,
        mes_nome=mes_nome,
        ano=ano,
        receitas=receitas_detalhe,
        despesas=despesas_detalhe,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        saldo=saldo,
        categorias_resumo=categorias_resumo
    )


if __name__ == '__main__':
    app.run(debug=True)