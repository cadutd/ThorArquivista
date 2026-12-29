import logging
import time
from app.core.config import settings
from app.db.session import SessionLocal
from app.services import auditoria_service
from app.services.importacao_async_worker import limpar_expirado, processar_pendente
from app.services import exclusao_lote_service


def main():
    while True:
        try:
            with SessionLocal() as db:
                worked = limpar_expirado(db)
                if not worked:
                    worked = processar_pendente(db)
                if exclusao_lote_service.limpar_expirados(db):
                    worked = True
                if exclusao_lote_service.processar_pendente(db):
                    worked = True
                if worked:
                    continue
        except Exception:
            logging.getLogger("thor.jobs").warning('{"evento":"import_worker_indisponivel"}')
        time.sleep(settings.jobs_poll_segundos)


if __name__ == "__main__":
    main()
