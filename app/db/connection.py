import psycopg2

def get_connection(config: dict):
    """
    Create and return a new database connection.
    """
    return psycopg2.connect(
        host=config["database"]["host"],
        port=config["database"]["port"],
        dbname=config["database"]["dbname"],
        user=config["database"]["user"],
        password=config["database"]["password"]
    )