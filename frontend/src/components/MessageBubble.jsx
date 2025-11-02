import React from 'react';
import { Box, Typography, Paper, Chip } from '@mui/material';
import { SmartToy, Description } from '@mui/icons-material';

const MessageBubble = ({ message, sources }) => {
  const isUser = message.role === 'user';

  return (
    <Box
      sx={{
        display: 'flex',
        justifyContent: isUser ? 'flex-end' : 'flex-start',
        mb: 2,
      }}
    >
  <Box sx={{ maxWidth: { xs: '90%', sm: '70%', md: '60%' } }}>
        <Box sx={{ display: 'flex', alignItems: 'center', mb: 0.5 }}>
          {!isUser && <SmartToy sx={{ fontSize: 20, mr: 1 }} />}
          <Typography variant="caption" color="text.secondary">
            {isUser ? 'You' : 'Assistant'}
          </Typography>
        </Box>
        <Paper
          elevation={1}
          sx={{
            p: 2,
            bgcolor: isUser ? 'primary.main' : 'background.paper',
            color: isUser ? 'primary.contrastText' : 'text.primary',
            borderRadius: 2,
          }}
        >
          <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>
            {message.content}
          </Typography>
        </Paper>
        {sources && sources.length > 0 && (
          <Box sx={{ mt: 1, display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
            {sources.map((source, idx) => (
              <Chip
                key={idx}
                icon={<Description />}
                label={`${source.filename}`}
                size="small"
                variant="outlined"
                sx={{ fontSize: '0.75rem' }}
              />
            ))}
          </Box>
        )}
        <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
          {new Date(message.timestamp).toLocaleTimeString()}
        </Typography>
      </Box>
    </Box>
  );
};

export default MessageBubble;
