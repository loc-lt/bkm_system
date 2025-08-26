from dotenv import load_dotenv
import os
import pyodbc

# Tải các biến môi trường từ file .env
load_dotenv()

def get_db_connection():
    driver = os.getenv('SQL_SERVER_DRIVER')
    server = os.getenv('SQL_SERVER')
    uid = os.getenv('SQL_SERVER_UID')
    pwd = os.getenv('SQL_SERVER_PWD')
    database = os.getenv('SQL_SERVER_DATABASE')
    trusted_connection = os.getenv('SQL_SERVER_TRUSTED_CONNECTION')
    timeout = os.getenv('SQL_SERVER_TIMEOUT')

    connection_string = (
        f'Driver={driver};'
        f'Server={server};'
        f'uid={uid};'
        f'pwd={pwd};'
        f'Database={database};'
        f'Trusted_Connection={trusted_connection};'
        f'timeout={timeout}'
    )

    return pyodbc.connect(connection_string)

def get_db_connection_1():
    driver = os.getenv('SQL_SERVER_DRIVER')
    server = os.getenv('SQL_SERVER_BONUS')
    uid = os.getenv('SQL_SERVER_UID')
    pwd = os.getenv('SQL_SERVER_PWD')
    database = os.getenv('SQL_SERVER_DATABASE_BONUS')
    trusted_connection = os.getenv('SQL_SERVER_TRUSTED_CONNECTION')
    timeout = os.getenv('SQL_SERVER_TIMEOUT')

    connection_string = (
        f'Driver={driver};'
        f'Server={server};'
        f'uid={uid};'
        f'pwd={pwd};'
        f'Database={database};'
        f'Trusted_Connection={trusted_connection};'
        f'timeout={timeout}'
    )

    return pyodbc.connect(connection_string)

def is_query_result_empty(query_result):
    return query_result is None or len(query_result) == 0