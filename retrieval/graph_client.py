import os
from neo4j import GraphDatabase


BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)


def load_config():
    config = {}

    path = os.path.join(
        BASE_DIR,
        "config.txt"
    )

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if not line or "=" not in line:
                continue

            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()

    return config


config = load_config()

URI = config["URI"]
USERNAME = config["USERNAME"]
PASSWORD = config["PASSWORD"]

DATABASE = config.get("DATABASE")


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)


def get_session():

    if DATABASE:
        return driver.session(
            database=DATABASE
        )

    return driver.session()


def run_query(query, parameters=None):

    if parameters is None:
        parameters = {}

    with get_session() as session:

        result = session.run(
            query,
            parameters
        )

        return [
            record.data()
            for record in result
        ]


def close_driver():
    driver.close()


if __name__ == "__main__":

    driver.verify_connectivity()

    result = run_query(
        """
        MATCH (n)
        RETURN count(n) AS Total_Nodes
        """
    )

    print("Connected successfully.")
    print(result)

    close_driver()