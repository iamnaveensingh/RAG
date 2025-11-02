# RAG-Based Chatbot

A modern Retrieval-Augmented Generation (RAG) chatbot built with React, Material-UI, FastAPI, Qdrant, and OpenAI.

## Features

- **Interactive Chat Interface**: Modern, responsive UI with dark mode support
- **Document Processing**: Automatically processes PDF documents from a mounted folder
- **Vector Search**: Uses Qdrant for efficient similarity search
- **Chat History**: Persistent conversation history stored in MongoDB
- **Containerized**: Fully Dockerized application with docker-compose

## Architecture

- **Frontend**: React + Material-UI (Port 3000)
- **Backend**: FastAPI (Port 8000)
- **Vector DB**: Qdrant (Port 6333)
- **Database**: MongoDB (Port 27017)

## Prerequisites

- Docker and Docker Compose installed
- OpenAI API key

## Setup Instructions

### 1. Clone or navigate to the project directory

```bash
cd D:\RAG
```

### 2. Create environment file

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

### 3. Add your PDF documents

Place your PDF files in the `./documents` folder. The backend will automatically process them when it starts.

### 4. Start the application

```bash
docker-compose up --build
```

Wait for all services to start (first build may take a few minutes).

### 5. Access the application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Qdrant Dashboard**: http://localhost:6333/dashboard

## Usage

1. Start the Docker containers
2. Drop PDF files into the `./documents` folder
3. Wait for the backend to process them (check logs)
4. Open http://localhost:3000 in your browser
5. Start chatting with your documents!

### Features Available

- **Dark Mode**: Toggle between light and dark themes using the button in the top-right
- **Chat History**: View all past conversations in the left sidebar
- **New Conversation**: Start a new chat session anytime
- **Responsive Design**: Works on desktop, tablet, and mobile

## Configuration

All configuration options are available in the `.env` file:

- `CHUNK_SIZE`: Size of text chunks for document processing (default: 1000)
- `CHUNK_OVERLAP`: Overlap between chunks (default: 200)
- `EMBEDDING_MODEL`: OpenAI embedding model (default: text-embedding-3-small)
- `CHAT_MODEL`: OpenAI chat model (default: gpt-4o-mini)
- `TOP_K_RESULTS`: Number of similar chunks to retrieve (default: 5)

## Development

### Backend Development

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd frontend
npm install
npm start
```

## Stopping the Application

```bash
docker-compose down
```

To remove all data (including vector database and chat history):

```bash
docker-compose down -v
```

## Troubleshooting

### Backend fails to start
- Check if OpenAI API key is correctly set in `.env`
- Ensure Qdrant and MongoDB containers are healthy: `docker-compose ps`

### Documents not processing
- Check backend logs: `docker-compose logs backend`
- Ensure PDFs are in the `./documents` folder
- Verify file permissions

### Frontend can't connect to backend
- Ensure backend is running on port 8000
- Check CORS settings if accessing from a different origin

## Project Structure

```
RAG/
├── docker-compose.yml
├── .env
├── documents/              # Place your PDFs here
├── frontend/               # React application
└── backend/                # FastAPI application
```

## License

MIT
