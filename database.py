import os
from dotenv import load_dotenv
import psycopg

load_dotenv("./.env")

db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")

def get_connection():        
    connection = psycopg.connect(
        dbname=db_name,
        host=db_host,
        port=int(db_port),
        user=db_user,
        password=db_password
    )

    return connection
