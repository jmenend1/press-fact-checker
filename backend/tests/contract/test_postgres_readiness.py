from fact_checker.adapters.postgres import PostgresReportRepository


def test_is_not_ready_when_the_database_refuses_the_connection():
    # El puerto 1 rechaza la conexión al momento, sin salir del equipo
    repository = PostgresReportRepository({"host": "127.0.0.1", "port": 1, "dbname": "none"})
    assert not repository.is_ready()
