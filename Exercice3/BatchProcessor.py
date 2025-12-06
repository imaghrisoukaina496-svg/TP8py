# batch_processor.py
from datetime import datetime
import csv
from pathlib import Path
from typing import Callable, Optional

class BatchProcessor:
    """
    BatchProcessor ouvre un CSV et un journal, parcourt chaque ligne et
    applique une fonction de traitement (callback). Il journalise
    automatiquement les débuts/fins et garantit la fermeture des fichiers.
    """

    def __init__(self, csv_path: str, journal_path: str = "journal.log", continue_on_error: bool = False):
        self.csv_path = Path(csv_path)
        self.journal_path = Path(journal_path)
        self.continue_on_error = continue_on_error

        self._csv_file = None
        self._csv_reader = None
        self._journal = None
        self._entered = False

    def __enter__(self):
        try:
            self._csv_file = self.csv_path.open("r", newline='', encoding="utf-8")
        except (OSError, IOError) as e:
            raise RuntimeError(f"Impossible d'ouvrir le fichier CSV '{self.csv_path}': {e}") from e

        try:
            self._journal = self.journal_path.open("a", encoding="utf-8")
        except (OSError, IOError) as e:
            try:
                self._csv_file.close()
            except Exception:
                pass
            raise RuntimeError(f"Impossible d'ouvrir le journal '{self.journal_path}': {e}") from e

        try:
            self._csv_reader = csv.reader(self._csv_file)
        except Exception as e:
            self._safe_close_files()
            raise RuntimeError(f"Erreur à l'initialisation du lecteur CSV: {e}") from e

        self._log(f"DEBUT BATCH - {self.csv_path}")
        self._entered = True
        return self 

    def _log(self, message: str):
        ts = datetime.now().isoformat(sep=' ', timespec='seconds')
        line = f"[{ts}] {message}\n"
        try:
            self._journal.write(line)
            self._journal.flush()
        except (OSError, IOError) as e:
            raise RuntimeError(f"Impossible d'écrire dans le journal '{self.journal_path}': {e}") from e

    def process_all(self, handler: Optional[Callable[[int, list], None]] = None):
        """
        Parcourt chaque ligne du CSV.
        handler : callable(index, row) -> None
            fonction de traitement appelée pour chaque ligne.
            Si None : on affiche la ligne comme traitement simulé.
        """
        if not self._entered:
            raise RuntimeError("BatchProcessor doit être utilisé via 'with' avant d'appeler process_all()")

        if handler is None:
            def handler(idx, row):
                print(f"Traitement ligne {idx}: {row}")

        for idx, row in enumerate(self._csv_reader, start=1):
            try:
                self._log(f"DEBUT LIGNE {idx} - données: {row}")
            except Exception as e:
                raise

            # traiter la ligne en capturant les erreurs
            try:
                handler(idx, row)
            except Exception as e:
                
                try:
                    self._log(f"ERREUR LIGNE {idx} - {type(e).__name__}: {e}")
                except Exception:
                    pass  

                if self.continue_on_error:
                    continue
                else:
                    raise

            # journaliser fin de ligne
            try:
                self._log(f"FIN LIGNE {idx}")
            except Exception:
                
                raise

    def __exit__(self, exc_type, exc_value, exc_tb):
        try:
            if exc_type:
                self._log(f"EXCEPTION DURANT BATCH - {exc_type.__name__}: {exc_value}")
            self._log(f"FIN BATCH - {self.csv_path}")
        except Exception:
            pass
        finally:
            self._safe_close_files()
            
        return False

    def _safe_close_files(self):
        try:
            if self._csv_file and not self._csv_file.closed:
                self._csv_file.close()
        except Exception:
            pass
        try:
            if self._journal and not self._journal.closed:
                self._journal.close()
        except Exception:
            pass
