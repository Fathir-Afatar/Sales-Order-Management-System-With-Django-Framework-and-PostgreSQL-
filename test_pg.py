import psycopg2
conn = psycopg2.connect(
    dbname="pos_pintar",
    user="postgres",
    password="pospintar123",
    host="localhost",
    port="5432"
)
print("Connected OK")
conn.close()