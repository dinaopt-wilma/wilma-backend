import logging
import os
from datetime import datetime

import requests
from dotenv import load_dotenv, find_dotenv
from fastapi import FastAPI, Request
from jose import jwt, JWTError, ExpiredSignatureError
from starlette.responses import Response

from app.database import set_db_url, set_user
from app.iros.routes import iro_routes
from app.mail.routes import mail_routes
from app.matrix.routes import matrix_routes
from app.preparation.routes import stakeholder_routes, company_profile_routes, workgroup_routes, \
    communication_plan_routes, internal_strength_routes, internal_weakness_routes, \
    external_chance_routes, external_risk_routes, swot_analysis_routes, \
    strategy_routes
from app.elearning.routes import elearning_routes
from app.progress.routes import progress_routes
from app.ratings.routes import rating_routes
from app.report.routes import report_routes
from app.sustainability.routes import essential_topic_routes
from app.sustainability.routes import risk_management_routes
from app.sustainability.routes import smart_goals_routes
from app.sustainability.routes import pdca_routes
from app.sustainability.routes import pyramid_routes
from app.sustainability.routes import balanced_scorecard_routes
from app.sustainability.routes import pre_check_routes
from app.topics.routes import topic_routes
from app.util.DockerHandler import DockerHandler

load_dotenv(find_dotenv())

app = FastAPI()

for route_module in [
    topic_routes, rating_routes, iro_routes, mail_routes,
    progress_routes, matrix_routes, report_routes,
    workgroup_routes, company_profile_routes, stakeholder_routes,
    communication_plan_routes, internal_strength_routes, internal_weakness_routes,
    external_chance_routes, external_risk_routes, swot_analysis_routes, strategy_routes, essential_topic_routes,
    risk_management_routes, elearning_routes, smart_goals_routes, pdca_routes, pyramid_routes,
    balanced_scorecard_routes, pre_check_routes
]:
    app.include_router(route_module.router)

handler: DockerHandler | None = DockerHandler() if os.environ.get("MULTIUSER") == "true" else None

# Keycloak configuration
KEYCLOAK_BASE_URL = os.environ.get("KEYCLOAK_BASE_URL")
KEYCLOAK_REALM = os.environ.get("KEYCLOAK_REALM")
KEYCLOAK_CLIENT_ID = os.environ.get("KEYCLOAK_CLIENT_ID")

# Cache for JWKS
jwks_cache = {"keys": None, "fetched_at": None}
JWKS_CACHE_DURATION = 3600  # 1 hour


def get_jwks():
    """Fetch and cache Keycloak's JWKS"""
    now = datetime.now().timestamp()

    if jwks_cache["keys"] and jwks_cache["fetched_at"]:
        if now - jwks_cache["fetched_at"] < JWKS_CACHE_DURATION:
            return jwks_cache["keys"]

    jwks_url = f"{KEYCLOAK_BASE_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"
    try:
        response = requests.get(jwks_url, timeout=10, verify=False)
        response.raise_for_status()
        jwks = response.json()

        jwks_cache["keys"] = jwks
        jwks_cache["fetched_at"] = now

        return jwks
    except Exception as e:
        logging.error(f"Failed to fetch JWKS: {e}")
        return jwks_cache["keys"]


@app.middleware("http")
async def check_auth(request: Request, call_next):
    if not os.environ.get("AUTH_CHECK") == "true":
        set_db_url(db_url=os.environ.get('DB_URL'))
        set_user(user_id="0")
        return await call_next(request)

    auth_header = request.headers.get('authorization')

    if not auth_header:
        return Response(status_code=401, content="Missing authorization header")

    if not auth_header.startswith('Bearer '):
        return Response(status_code=401, content="Invalid authentication scheme")

    token = auth_header.replace('Bearer ', '')

    try:
        jwks = get_jwks()
        if not jwks:
            return Response(status_code=503, content="Unable to verify token - JWKS unavailable")

        unverified_header = jwt.get_unverified_header(token)

        rsa_key = None
        for key in jwks["keys"]:
            if key["kid"] == unverified_header["kid"]:
                rsa_key = key
                break

        if not rsa_key:
            return Response(status_code=401, content="Unable to find matching key")

        issuer = f"{KEYCLOAK_BASE_URL if 'wilma-keycloak:8080' not in KEYCLOAK_BASE_URL else 'http://keycloak.localhost'}/realms/{KEYCLOAK_REALM}"

        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            audience="account",
            issuer=issuer,
            options={
                "verify_signature": True,
                "verify_aud": bool(KEYCLOAK_CLIENT_ID),
                "verify_iss": True,
                "verify_exp": True
            }
        )

        if 'sub' not in payload:
            return Response(status_code=401, content="Invalid token payload")

        user_id = payload['sub']

        if handler:
            handler.create_instance(user_id)
            set_db_url(user_id=user_id)
        else:
            set_db_url(db_url=os.environ.get('DB_URL'))
            set_user(user_id=user_id)

        return await call_next(request)

    except ExpiredSignatureError:
        return Response(status_code=401, content="Token expired")
    except JWTError:
        return Response(status_code=401, content="Invalid token")
    except Exception as e:
        logging.error(f"Auth error: {e}")
        return Response(status_code=401, content="Authentication failed")


@app.get("/")
def read_root():
    return {"Hello World!"}
