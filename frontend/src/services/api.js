import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const chatAPI = {
  sendMessage: async (message, conversationId = null) => {
    const response = await api.post('/api/chat/', {
      message,
      conversation_id: conversationId,
    });
    return response.data;
  },

  streamChat: async ({ message, conversationId = null, onMessage, onDone, onError }) => {
    try {
      const res = await fetch(`${API_URL}/api/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message, conversation_id: conversationId }),
      });

      if (!res.ok) {
        const txt = await res.text();
        throw new Error(`Stream request failed: ${res.status} ${txt}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      const parseSSEChunk = (chunkText) => {
        // SSE events are separated by double-newline
        const parts = chunkText.split('\n\n');
        for (const part of parts) {
          if (!part.trim()) continue;
          const lines = part.split('\n');
          let event = 'message';
          let data = '';
          for (const line of lines) {
            if (line.startsWith('event:')) {
              event = line.replace('event:', '').trim();
            } else if (line.startsWith('data:')) {
              // keep newlines inside data if multiple data: lines
              data += line.replace('data:', '').trim() + '\n';
            }
          }
          if (data.endsWith('\n')) data = data.slice(0, -1);

          if (event === 'done') {
            let payload = null;
            try {
              payload = JSON.parse(data || '{}');
            } catch (e) {
              payload = { raw: data };
            }
            onDone && onDone(payload);
          } else {
            onMessage && onMessage(data);
          }
        }
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        // Process complete SSE events
        const idx = buffer.indexOf('\n\n');
        if (idx !== -1) {
          const toParse = buffer.slice(0, idx + 2);
          parseSSEChunk(toParse);
          buffer = buffer.slice(idx + 2);
        }
      }

      // flush any remaining buffer
      if (buffer) {
        parseSSEChunk(buffer);
      }

    } catch (err) {
      onError && onError(err);
      throw err;
    }
  },

  getInfo: async () => {
    const response = await api.get('/api/chat/info');
    return response.data;
  },
};

export const historyAPI = {
  getConversations: async () => {
    const response = await api.get('/api/history/');
    return response.data;
  },

  getConversation: async (conversationId) => {
    const response = await api.get(`/api/history/${conversationId}`);
    return response.data;
  },

  deleteConversation: async (conversationId) => {
    const response = await api.delete(`/api/history/${conversationId}`);
    return response.data;
  },
};

export default api;
