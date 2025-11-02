from fastapi import APIRouter, HTTPException, Request
from typing import List
import logging

from app.models.chat import Conversation, ConversationList

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/", response_model=ConversationList)
async def get_conversations(request: Request):
    """Get all conversations"""
    try:
        db = request.app.state.mongo_db
        conversations_collection = db["conversations"]

        cursor = conversations_collection.find().sort("updated_at", -1)
        conversations = await cursor.to_list(length=100)

        # Convert MongoDB documents to Conversation models
        conversation_list = []
        for conv in conversations:
            conv.pop("_id", None)  # Remove MongoDB _id
            conversation_list.append(Conversation(**conv))

        return ConversationList(conversations=conversation_list)

    except Exception as e:
        logger.error(f"Error fetching conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{conversation_id}", response_model=Conversation)
async def get_conversation(conversation_id: str, request: Request):
    """Get a specific conversation by ID"""
    try:
        db = request.app.state.mongo_db
        conversations_collection = db["conversations"]

        conversation = await conversations_collection.find_one({"id": conversation_id})

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")

        conversation.pop("_id", None)  # Remove MongoDB _id
        return Conversation(**conversation)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str, request: Request):
    """Delete a conversation"""
    try:
        db = request.app.state.mongo_db
        conversations_collection = db["conversations"]

        result = await conversations_collection.delete_one({"id": conversation_id})

        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Conversation not found")

        return {"message": "Conversation deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail=str(e))
