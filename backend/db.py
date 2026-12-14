import psycopg
from config import DATABASE


def database():
    return psycopg.connect(DATABASE)