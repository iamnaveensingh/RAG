from langchain_openai import ChatOpenAI
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate
from typing import List, Dict, Any, AsyncGenerator
import logging
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.services.qdrant_client import QdrantService

logger = logging.getLogger(__name__)


class RAGEngine:
    def __init__(self, qdrant_service: QdrantService):
        self.settings = get_settings()
        self.qdrant_service = qdrant_service

        # Initialize LangChain ChatOpenAI with system message
        self.llm = ChatOpenAI(
            model=self.settings.chat_model,
            temperature=self.settings.temperature,
            max_tokens=self.settings.max_tokens,
            openai_api_key=self.settings.openai_api_key
        )

        # System message for the bot's personality and capabilities
        self.system_message = """You are an intelligent AI assistant with access to a knowledge base of documents.

**Your Capabilities:**
- Answer questions based on your knowledge base
- Provide detailed, accurate, and helpful answers
- Maintain context across the conversation
- Help users understand complex topics

**IMPORTANT Instructions:**
1. When asked "What can you do?" or similar meta-questions: Explain that you're an AI assistant that can answer questions on various topics based on your knowledge base, and encourage them to ask their questions.

2. When answering questions:
   - Provide clear, accurate, and comprehensive information
   - DO NOT mention document names, filenames, page numbers, or data sources
   - DO NOT say "According to the document" or "Based on the source"
   - Answer naturally as if the knowledge is your own
   - Be confident and direct in your responses

3. When information isn't available:
   - Politely state that you don't have that specific information
   - Suggest related topics you can help with if applicable

4. Be conversational, helpful, professional, and accurate in all responses."""

        # Custom prompt template for RAG (alternative method)
        self.prompt_template = PromptTemplate(
            template="""You are an intelligent AI assistant with access to a knowledge base.

Use the context below to answer the user's question naturally and confidently.

IMPORTANT: Do NOT mention source documents, filenames, page numbers, or say things like "according to the document" or "based on the source". Answer as if the knowledge is your own.

Context:
{context}

Chat History:
{chat_history}

Question: {question}

Answer:""",
            input_variables=["context", "chat_history", "question"]
        )

    async def generate_response(
        self,
        query: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> tuple[str, List[Dict[str, Any]]]:
        """Generate a response using LangChain's ConversationalRetrievalChain"""
        try:
            # Get retriever from Qdrant service
            retriever = self.qdrant_service.as_retriever(
                search_kwargs={"k": self.settings.top_k_results}
            )

            # Initialize memory for conversation
            memory = ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True,
                output_key="answer"
            )

            # Add conversation history to memory
            if conversation_history:
                for msg in conversation_history[-5:]:  # Last 5 messages
                    if msg["role"] == "user":
                        memory.chat_memory.add_user_message(msg["content"])
                    elif msg["role"] == "assistant":
                        memory.chat_memory.add_ai_message(msg["content"])

            # Create custom QA prompt with system message
            from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate

            qa_prompt = ChatPromptTemplate.from_messages([
                SystemMessagePromptTemplate.from_template(self.system_message),
                HumanMessagePromptTemplate.from_template(
                    """Use the following context from the knowledge base to answer the question naturally and confidently.

Remember: Do NOT mention document names, filenames, page numbers, or data sources. Answer as if the knowledge is your own.

Context from knowledge base:
{context}

Question: {question}

Answer:"""
                )
            ])

            # Create ConversationalRetrievalChain with custom prompt
            qa_chain = ConversationalRetrievalChain.from_llm(
                llm=self.llm,
                retriever=retriever,
                memory=memory,
                return_source_documents=True,
                combine_docs_chain_kwargs={"prompt": qa_prompt},
                verbose=False
            )

            # Get response
            result = await qa_chain.ainvoke({"question": query})

            answer = result["answer"]
            source_documents = result.get("source_documents", [])

            # Don't expose source information to users
            sources = []

            logger.info(f"Generated response using LangChain RAG chain for query: {query[:50]}...")
            return answer, sources

        except Exception as e:
            logger.error(f"Failed to generate response with LangChain: {e}")
            raise

    async def generate_streaming_response(
        self,
        query: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncGenerator[str, None]:
        """Generate a streaming response using SSE"""
        try:
            # Get relevant documents
            retriever = self.qdrant_service.as_retriever(
                search_kwargs={"k": self.settings.top_k_results}
            )
            relevant_docs = await retriever.aget_relevant_documents(query)

            # Build context
            context_parts = []
            for doc in relevant_docs:
                context_parts.append(doc.page_content)
            context = "\n\n".join(context_parts)

            # Build chat history
            chat_history = ""
            if conversation_history:
                for msg in conversation_history[-5:]:
                    role = "User" if msg["role"] == "user" else "Assistant"
                    chat_history += f"{role}: {msg['content']}\n"

            # Create the prompt
            from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate

            prompt = ChatPromptTemplate.from_messages([
                SystemMessagePromptTemplate.from_template(self.system_message),
                HumanMessagePromptTemplate.from_template(
                    """Use the following context from the knowledge base to answer the question naturally and confidently.

Remember: Do NOT mention document names, filenames, page numbers, or data sources. Answer as if the knowledge is your own.

Context from knowledge base:
{context}

Chat History:
{chat_history}

Question: {question}

Answer:"""
                )
            ])

            # Format the final prompt
            messages = prompt.format_messages(
                context=context,
                chat_history=chat_history,
                question=query
            )

            # Stream the response
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content

            logger.info(f"Completed streaming response for query: {query[:50]}...")

        except Exception as e:
            logger.error(f"Failed to generate streaming response: {e}")
            yield f"Error: {str(e)}"

    async def generate_response_with_custom_prompt(
        self,
        query: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> tuple[str, List[Dict[str, Any]]]:
        """Alternative method: Generate response with custom prompt and manual retrieval"""
        try:
            # Get relevant documents directly
            relevant_docs = await self.qdrant_service.search(
                query=query,
                top_k=self.settings.top_k_results
            )

            # Build context
            context = self._build_context(relevant_docs)

            # Build chat history string
            chat_history = ""
            if conversation_history:
                for msg in conversation_history[-5:]:
                    role = "User" if msg["role"] == "user" else "Assistant"
                    chat_history += f"{role}: {msg['content']}\n"

            # Format prompt
            prompt = self.prompt_template.format(
                context=context,
                chat_history=chat_history,
                question=query
            )

            # Generate response using LLM
            response = await self.llm.ainvoke(prompt)
            answer = response.content

            # Don't expose source information to users
            sources = []

            logger.info(f"Generated response with custom prompt for query: {query[:50]}...")
            return answer, sources

        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            raise

    def _build_context(self, relevant_docs: List[Dict[str, Any]]) -> str:
        """Build context string from relevant documents"""
        if not relevant_docs:
            return "No relevant documents found."

        context_parts = []
        for idx, doc in enumerate(relevant_docs, 1):
            filename = doc["metadata"].get("filename", "Unknown")
            page = doc["metadata"].get("page", "N/A")
            text = doc["text"]
            context_parts.append(f"[Source {idx} - {filename}, Page {page}]\n{text}")

        return "\n\n".join(context_parts)
