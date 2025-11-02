import { useState, useEffect } from 'react';
import {
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  IconButton,
  Typography,
  Box,
  Divider,
  Toolbar,
} from '@mui/material';
import { Delete, Add } from '@mui/icons-material';
import { historyAPI } from '../services/api';

const DRAWER_WIDTH = 280;

const ChatHistory = ({
  open,
  variant = 'persistent',
  onClose,
  onSelectConversation,
  onNewChat,
  currentConversationId,
}) => {
  const [conversations, setConversations] = useState([]);

  useEffect(() => {
    if (open) {
      loadConversations();
    }
  }, [open]);

  const loadConversations = async () => {
    try {
      const data = await historyAPI.getConversations();
      setConversations(data.conversations || []);
    } catch (error) {
      console.error('Failed to load conversations:', error);
    }
  };

  const handleDelete = async (conversationId, event) => {
    event.stopPropagation();
    try {
      await historyAPI.deleteConversation(conversationId);
      setConversations(conversations.filter((c) => c.id !== conversationId));
      if (currentConversationId === conversationId) {
        onNewChat();
      }
    } catch (error) {
      console.error('Failed to delete conversation:', error);
    }
  };

  return (
    <Drawer
      variant={variant}
      anchor="left"
      open={open}
      onClose={onClose}
      ModalProps={{ keepMounted: true }}
      sx={{
        width: { xs: 240, sm: DRAWER_WIDTH },
        flexShrink: 0,
        '& .MuiDrawer-paper': {
          width: { xs: 240, sm: DRAWER_WIDTH },
          boxSizing: 'border-box',
        },
      }}
    >
      <Toolbar />
      <Box sx={{ overflow: 'auto', height: '100%', display: 'flex', flexDirection: 'column' }}>
        <Box sx={{ p: 2 }}>
          <IconButton
            onClick={onNewChat}
            fullWidth
            variant="outlined"
            sx={{
              width: '100%',
              justifyContent: 'flex-start',
              border: '1px solid',
              borderColor: 'divider',
              borderRadius: 2,
              p: 1.5,
            }}
          >
            <Add sx={{ mr: 1 }} />
            <Typography>New Chat</Typography>
          </IconButton>
        </Box>
        <Divider />
          <List sx={{ flexGrow: 1, overflow: 'auto' }}>
          {conversations.map((conversation) => (
            <ListItem
              key={conversation.id}
              disablePadding
              secondaryAction={
                <IconButton
                  edge="end"
                  aria-label="delete"
                  onClick={(e) => handleDelete(conversation.id, e)}
                  size="small"
                >
                  <Delete fontSize="small" />
                </IconButton>
              }
            >
              <ListItemButton
                selected={currentConversationId === conversation.id}
                onClick={() => {
                  onSelectConversation(conversation.id);
                  // Close the temporary drawer on mobile after selecting
                  if (variant === 'temporary' && onClose) onClose();
                }}
              >
                <ListItemText
                  primary={conversation.title}
                  secondary={new Date(conversation.updated_at).toLocaleDateString()}
                  primaryTypographyProps={{
                    noWrap: true,
                    fontSize: '0.9rem',
                  }}
                  secondaryTypographyProps={{
                    fontSize: '0.75rem',
                  }}
                />
              </ListItemButton>
            </ListItem>
          ))}
        </List>
      </Box>
    </Drawer>
  );
};

export default ChatHistory;
