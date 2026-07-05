from fastapi import APIRouter

router = APIRouter(tags=["Chat","AskLLM"])

@router.get("/chat")
def ingest_codebase(request):
    return "Chat is running"
