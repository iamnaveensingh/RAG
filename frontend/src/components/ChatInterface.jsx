import { useState, useRef, useEffect } from 'react';
import {
  Box,
  TextField,
  IconButton,
  CircularProgress,
  Paper,
  Typography,
  Container,
} from '@mui/material';
import { Send } from '@mui/icons-material';
import MessageBubble from './MessageBubble';
import { chatAPI, historyAPI } from '../services/api';

const ChatInterface = ({ conversationId, onConversationStart }) => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sources, setSources] = useState({});
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (conversationId) {
      loadConversation(conversationId);
    } else {
      setMessages([]);
      setSources({});
    }
  }, [conversationId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadConversation = async (id) => {
    try {
      const conversation = await historyAPI.getConversation(id);
      setMessages(conversation.messages || []);
    } catch (error) {
      console.error('Failed to load conversation:', error);
    }
  };

  const assistantIndexRef = useRef(null);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMessage = {
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    };

    // Append user + assistant placeholder and remember assistant index
    setMessages((prev) => {
      const next = [
        ...prev,
        userMessage,
        { role: 'assistant', content: '', timestamp: new Date().toISOString() },
      ];
      assistantIndexRef.current = next.length - 1;
      return next;
    });

    setInput('');
    setLoading(true);

    try {
      await chatAPI.streamChat({
        message: input,
        conversationId,
        onMessage: (chunk) => {
          // Append chunk to the assistant message being displayed
          setMessages((prev) => {
            const copy = [...prev];
            const idx = assistantIndexRef.current;
            if (idx == null || idx >= copy.length) return prev;
            const prevText = copy[idx].content || '';
            copy[idx] = {
              ...copy[idx],
              content: prevText + chunk,
            };
            return copy;
          });
        },
        onDone: (payload) => {
          setLoading(false);
          // If new conversation id returned, notify parent
          if (!conversationId && payload && payload.conversation_id) {
            onConversationStart(payload.conversation_id);
          }
        },
        onError: (err) => {
          console.error('Streaming error:', err);
          setLoading(false);
          setMessages((prev) => [
            ...prev,
            {
              role: 'assistant',
              content: 'Sorry, I encountered an error during streaming. Please try again.',
              timestamp: new Date().toISOString(),
            },
          ]);
        },
      });
    } catch (error) {
      // Already handled in onError, but guard anyway
      console.error('Failed to stream message:', error);
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <Box
      sx={{
        height: 'calc(100vh - 64px)',
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'background.default',
      }}
    >
      {/* Messages Area */}
      <Box
        sx={{
          flexGrow: 1,
          overflow: 'auto',
          p: 2,
        }}
      >
        <Container maxWidth="md">
          {messages.length === 0 ? (
            <Box
              sx={{
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                justifyContent: 'center',
                height: '100%',
                minHeight: '400px',
              }}
            >
              <Typography variant="h4" gutterBottom color="text.secondary">
                RAG Chatbot
              </Typography>
              <Typography variant="body1" color="text.secondary">
                Ask me anything about your documents
              </Typography>
            </Box>
          ) : (
            <>
              {messages.map((message, index) => (
                <MessageBubble
                  key={index}
                  message={message}
                  sources={message.role === 'assistant' ? sources[index] : null}
                />
              ))}
              {loading && (
                <Box sx={{ display: 'flex', justifyContent: 'center', my: 2 }}>
                  <CircularProgress size={24} />
                </Box>
              )}
              <div ref={messagesEndRef} />
            </>
          )}
        </Container>
      </Box>

      {/* Input Area */}
      <Paper
        elevation={3}
        sx={{
          p: 2,
          borderRadius: 0,
        }}
      >
        <Container maxWidth="md">
          <Box sx={{ display: 'flex', gap: 1 }}>
            <TextField
              fullWidth
              multiline
              maxRows={4}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Type your message..."
              variant="outlined"
              disabled={loading}
            />
            <IconButton
              color="primary"
              onClick={handleSend}
              disabled={!input.trim() || loading}
              sx={{
                bgcolor: 'primary.main',
                color: 'white',
                '&:hover': {
                  bgcolor: 'primary.dark',
                },
                '&:disabled': {
                  bgcolor: 'action.disabledBackground',
                },
              }}
            >
              <Send />
            </IconButton>
          </Box>
        </Container>
      </Paper>
    </Box>
  );
};

export default ChatInterface;
