# Documents Folder

Place your PDF files in this folder. The backend will automatically process them when the application starts or when new files are added.

## Supported Formats
- PDF (.pdf)

## How It Works
1. Drop PDF files into this folder
2. The backend automatically detects new files
3. PDFs are parsed and split into chunks
4. Chunks are embedded and stored in Qdrant vector database
5. You can now ask questions about the content

## Note
- Make sure PDFs contain extractable text (not just images)
- Large PDFs may take a few moments to process
- Check the backend logs to see processing status
