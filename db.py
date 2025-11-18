import psycopg2
from psycopg2 import sql


DB_NAME = "postgres"
DB_USER = "localhost"
DB_PASS = "postgres"
DB_HOST = "1234"
DB_PORT = "5432"

def create_tables():
    
    try:
        conn = psycopg2.connect(
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
            host=DB_HOST,
            port=DB_PORT
        )
        cursor = conn.cursor()

        print("Conectado ao PostgreSQL. Criando tabelas...")

        # 1. Tabela para RECEITAS
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS receitas (
                id SERIAL PRIMARY KEY,
                descricao VARCHAR(100) NOT NULL,
                valor NUMERIC(10, 2) NOT NULL,
                data DATE NOT NULL
            );
        """)

        # 2. Tabela para DESPESAS
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS despesas (
                id SERIAL PRIMARY KEY,
                descricao VARCHAR(100) NOT NULL,
                valor NUMERIC(10, 2) NOT NULL,
                data DATE NOT NULL,
                categoria VARCHAR(50) NOT NULL
            );
        """)
        
        conn.commit()
        print("Tabelas 'receitas' e 'despesas' criadas com sucesso ou já existentes.")
        
    except psycopg2.Error as e:
        print(f"ERRO: Não foi possível conectar ou criar as tabelas. Verifique o PostgreSQL. Detalhe: {e}")
        
    finally:
        if conn:
            cursor.close()
            conn.close()

if __name__ == '__main__':
    create_tables()

# Como executar: python db_setup.py