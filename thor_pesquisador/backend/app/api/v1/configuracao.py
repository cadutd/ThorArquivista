from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.api.deps import db_dep, current_user
from app.schemas.portal import ConfiguracaoPortalIn, ArquivoPortal, ArquivoSistema
from app.services import portal_service
from app.services.permissao_service import require

router = APIRouter(prefix="/configuracao")


@router.get("/publica")
def publica(db: Session = Depends(db_dep)):
    return portal_service.configuracao(db)


@router.get("", dependencies=[Depends(current_user)])
def consultar(db: Session = Depends(db_dep)):
    require(db, "portal_configuracao_consultar")
    return portal_service.configuracao(db)


@router.put("", dependencies=[Depends(current_user)])
def salvar(payload: ConfiguracaoPortalIn, db: Session = Depends(db_dep)):
    return portal_service.salvar(db, payload)


@router.get("/exportar", dependencies=[Depends(current_user)])
def exportar(db: Session = Depends(db_dep)):
    require(db, "portal_configuracao_consultar")
    return JSONResponse({"formato": "thor-sistema", "versao_arquivo": 2,
                         "configuracao": portal_service.configuracao(db)},
                        headers={"Content-Disposition": 'attachment; filename="configuracao-sistema.json"'})


@router.post("/validar", dependencies=[Depends(current_user)])
def validar(payload: ArquivoSistema | ArquivoPortal, db: Session = Depends(db_dep)):
    require(db, "portal_configuracao_editar")
    return portal_service.preparar(db, payload.configuracao)
