from fastapi import APIRouter, HTTPException
from app.core.config import get_settings
from app.schemas.request import ReplyMergeRequest
from app.services.reply_service import merge_reply
router=APIRouter(prefix="/api/reply",tags=["reply merge"])
@router.post("/merge")
async def reply_merge(request: ReplyMergeRequest):
    limit=get_settings().max_input_chars
    if len(request.original_text)+len(request.reply_text)>limit*2:
        raise HTTPException(status_code=413,detail="Combined original request and reply exceed the allowed size.")
    return merge_reply(request.original_text,request.reply_text,request.unresolved_items)
