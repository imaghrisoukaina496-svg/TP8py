from datetime import datetime

class ConnectionManager:
    def __init__(self, service_name):
        self.service_name = service_name

    def __enter__(self):
        print(f"[{datetime.now()}] Connexion a {self.service_name} etablie.")
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        print(f"[{datetime.now()}] Deconnexion de {self.service_name}.")
        if exc_type:
            print(f"Erreur detectee : {exc_type.__name__} — {exc_value}")

from contextlib import ExitStack

with ExitStack() as stack:
    log = stack.enter_context(open("log.txt", "a"))
    conn = stack.enter_context(ConnectionManager("Serveur X"))
    log.write(f"[{datetime.now()}] Tache effectuee sur {conn.service_name}\n")

with ExitStack() as stack:
    log = stack.enter_context(open("log.txt", "a"))
    conn = stack.enter_context(ConnectionManager("Base Y"))
    raise RuntimeError("Erreur de traitement")