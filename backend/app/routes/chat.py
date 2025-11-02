from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from datetime import datetime
import logging
import uuid

from app.models.chat import ChatRequest, ChatResponse, Message
from app.services.rag_engine import RAGEngine

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/", response_model=ChatResponse)
async def chat(chat_request: ChatRequest, request: Request):
    """Handle chat requests"""
    try:
        # Get services from app state
        qdrant_service = request.app.state.qdrant_service
        db = request.app.state.mongo_db

        # Initialize RAG engine
        rag_engine = RAGEngine(qdrant_service)

        # Get or create conversation ID
        conversation_id = chat_request.conversation_id or str(uuid.uuid4())

        # Get conversations collection
        conversations_collection = db["conversations"]

        # Retrieve conversation history
        conversation_history = []
        if chat_request.conversation_id:
            conversation = await conversations_collection.find_one(
                {"id": chat_request.conversation_id}
            )
            if conversation:
                conversation_history = [
                    {"role": msg["role"], "content": msg["content"]}
                    for msg in conversation.get("messages", [])
                ]

        # Generate response
        response_text, sources = await rag_engine.generate_response(
            query=chat_request.message,
            conversation_history=conversation_history
        )

        # Create messages
        user_message = Message(
            role="user",
            content=chat_request.message,
            timestamp=datetime.utcnow()
        )

        assistant_message = Message(
            role="assistant",
            content=response_text,
            timestamp=datetime.utcnow()
        )

        # Save to MongoDB
        if chat_request.conversation_id:
            # Update existing conversation
            await conversations_collection.update_one(
                {"id": conversation_id},
                {
                    "$push": {
                        "messages": {
                            "$each": [
                                user_message.model_dump(),
                                assistant_message.model_dump()
                            ]
                        }
                    },
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
        else:
            # Create new conversation
            title = chat_request.message[:50] + ("..." if len(chat_request.message) > 50 else "")
            await conversations_collection.insert_one({
                "id": conversation_id,
                "title": title,
                "messages": [
                    user_message.model_dump(),
                    assistant_message.model_dump()
                ],
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            })

        logger.info(f"Chat completed for conversation: {conversation_id}")

        return ChatResponse(
            response=response_text,
            conversation_id=conversation_id,
            sources=sources
        )

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/info")
async def get_info(request: Request):
    """Get information about the vector database"""
    try:
        qdrant_service = request.app.state.qdrant_service
        info = await qdrant_service.get_collection_info()
        return info
    except Exception as e:
        logger.error(f"Error getting info: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream(chat_request: ChatRequest, request: Request):
    """Stream chat responses using Server-Sent Events (SSE)"""
    try:
        # Get services from app state
        qdrant_service = request.app.state.qdrant_service
        db = request.app.state.mongo_db

        # Initialize RAG engine
        rag_engine = RAGEngine(qdrant_service)

        # Get or create conversation ID
        conversation_id = chat_request.conversation_id or str(uuid.uuid4())

        # Get conversations collection
        conversations_collection = db["conversations"]

        # Retrieve conversation history
        conversation_history = []
        if chat_request.conversation_id:
            conversation = await conversations_collection.find_one(
                {"id": chat_request.conversation_id}
            )
            if conversation:
                conversation_history = [
                    {"role": msg["role"], "content": msg["content"]}
                    for msg in conversation.get("messages", [])
                ]

        async def event_generator():
            """Async generator that yields SSE-formatted chunks and saves final messages."""
            full_response_parts: list[str] = []
            try:
                async for chunk in rag_engine.generate_streaming_response(
                    query=chat_request.message,
                    conversation_history=conversation_history
                ):
                    if chunk is None:
                        continue
                    # Collect and yield as SSE data events
                    full_response_parts.append(chunk)
                    # Escape newlines in data? SSE allows newlines if each line is prefixed with 'data:'
                    for line in str(chunk).splitlines():
                        yield f"data: {line}\n"
                    yield "\n"

            except Exception as e:
                logger.error(f"Streaming error: {e}")
                yield f"data: [ERROR] {str(e)}\n\n"

            # Once streaming is complete, persist conversation to DB
            response_text = "".join(full_response_parts)

            user_message = Message(
                role="user",
                content=chat_request.message,
                timestamp=datetime.utcnow()
            )

            assistant_message = Message(
                role="assistant",
                content=response_text,
                timestamp=datetime.utcnow()
            )

            if chat_request.conversation_id:
                # Update existing conversation
                await conversations_collection.update_one(
                    {"id": conversation_id},
                    {
                        "$push": {
                            "messages": {
                                "$each": [
                                    user_message.model_dump(),
                                    assistant_message.model_dump()
                                ]
                            }
                        },
                        "$set": {"updated_at": datetime.utcnow()}
                    }
                )
            else:
                # Create new conversation
                title = chat_request.message[:50] + ("..." if len(chat_request.message) > 50 else "")
                await conversations_collection.insert_one({
                    "id": conversation_id,
                    "title": title,
                    "messages": [
                        user_message.model_dump(),
                        assistant_message.model_dump()
                    ],
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                })

            # Signal completion to the client and include conversation id
            # The client can use this to persist or update UI state
            yield f"event: done\ndata: {{\"conversation_id\": \"{conversation_id}\"}}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    except Exception as e:
        logger.error(f"Chat stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
