import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from .history import save_stats
from .steam_client import ProfileNotFoundError, SteamAPIClient, SteamAPIError

load_dotenv()
app = FastAPI(title="SteamID_Viewer")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def get_client():
    return SteamAPIClient(os.getenv("STEAM_API_KEY", ""))

@app.get("/api/profile/{query}")
def api_profile(query: str):
    try:
        profile = get_client().fetch_profile(query)
        return {**profile.to_dict(), "changes": save_stats(profile)}
    except ValueError as exc:
        raise HTTPException(500, str(exc))
    except ProfileNotFoundError as exc:
        raise HTTPException(404, str(exc))
    except SteamAPIError as exc:
        raise HTTPException(502, str(exc))

@app.get("/")
def index(request: Request, q: str | None = None):
    context = {"query": q or ""}
    if q is not None:
        try:
            context["profile"] = get_client().fetch_profile(q)
            context["changes"] = save_stats(context["profile"])
        except (ValueError, SteamAPIError) as exc:
            context["error"] = str(exc)
    return templates.TemplateResponse(request=request, name="index.html", context=context)
