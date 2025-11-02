import { useState, useEffect } from 'react';
import {
  ThemeProvider,
  CssBaseline,
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Box,
  useMediaQuery,
  useTheme,
} from '@mui/material';
import { Menu as MenuIcon, Brightness4, Brightness7 } from '@mui/icons-material';
import { lightTheme, darkTheme } from './theme/theme';
import ChatInterface from './components/ChatInterface';
import ChatHistory from './components/ChatHistory';

function App() {
  const [darkMode, setDarkMode] = useState(false);
  // themePref: 'dark' | 'light' | null. null means follow system preference
  const [themePref, setThemePref] = useState(null);
  const [historyOpen, setHistoryOpen] = useState(true);
  const [currentConversationId, setCurrentConversationId] = useState(null);

  const theme = useTheme();
  const isDesktop = useMediaQuery(theme.breakpoints.up('md'));
  // Keep drawer open on desktop, closed on mobile by default
  useEffect(() => {
    setHistoryOpen((prev) => (isDesktop ? true : false));
  }, [isDesktop]);

  // Load theme preference from localStorage
  useEffect(() => {
    // Check saved user preference first
    try {
      const savedTheme = localStorage.getItem('theme');
      if (savedTheme === 'dark') {
        setDarkMode(true);
        setThemePref('dark');
        return;
      }
      if (savedTheme === 'light') {
        setDarkMode(false);
        setThemePref('light');
        return;
      }
    } catch (e) {
      // ignore localStorage errors
    }

    // No explicit user preference: follow system
    if (window.matchMedia) {
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
      setDarkMode(prefersDark);
      setThemePref(null);
    }
  }, []);

  // Listen to system theme changes only when user has not set an explicit preference
  useEffect(() => {
    if (!window.matchMedia) return;
    if (themePref !== null) return; // user override exists

    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const handler = (e) => setDarkMode(e.matches);
    // Use addEventListener if available, fallback to addListener
    if (mq.addEventListener) mq.addEventListener('change', handler);
    else if (mq.addListener) mq.addListener(handler);

    return () => {
      if (mq.removeEventListener) mq.removeEventListener('change', handler);
      else if (mq.removeListener) mq.removeListener(handler);
    };
  }, [themePref]);

  const handleThemeToggle = () => {
    const newDark = !darkMode;
    setDarkMode(newDark);
    // Persist user's explicit preference
    try {
      localStorage.setItem('theme', newDark ? 'dark' : 'light');
      setThemePref(newDark ? 'dark' : 'light');
    } catch (e) {
      // ignore storage errors
      setThemePref(newDark ? 'dark' : 'light');
    }
  };

  const handleSelectConversation = (conversationId) => {
    setCurrentConversationId(conversationId);
  };

  const handleNewChat = () => {
    setCurrentConversationId(null);
  };

  const handleConversationStart = (conversationId) => {
    setCurrentConversationId(conversationId);
  };

  return (
    <ThemeProvider theme={darkMode ? darkTheme : lightTheme}>
      <CssBaseline />
      <Box sx={{ display: 'flex' }}>
        <AppBar
          position="fixed"
          sx={{
            zIndex: (theme) => theme.zIndex.drawer + 1,
          }}
        >
          <Toolbar>
            {!isDesktop&&<IconButton
              color="inherit"
              edge="start"
              onClick={() => setHistoryOpen(!historyOpen)}
              sx={{ mr: 2 }}
            >
              <MenuIcon />
            </IconButton>}
            <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
              RAG Chatbot
            </Typography>
            <IconButton color="inherit" onClick={handleThemeToggle}>
              {darkMode ? <Brightness7 /> : <Brightness4 />}
            </IconButton>
          </Toolbar>
        </AppBar>

        <ChatHistory
          open={historyOpen}
          variant={isDesktop ? 'persistent' : 'temporary'}
          onClose={() => setHistoryOpen(false)}
          onSelectConversation={handleSelectConversation}
          onNewChat={handleNewChat}
          currentConversationId={currentConversationId}
        />
        <Box
          component="main"
          sx={{
            flexGrow: 1,
            transition: (theme) =>
              theme.transitions.create('margin', {
                easing: theme.transitions.easing.sharp,
                duration: theme.transitions.duration.leavingScreen,
              }),
            // Only offset main content when the drawer is persistent on desktop
            // marginLeft: isDesktop && historyOpen ? '280px' : 0,
          }}
        >
          <Toolbar />
          <ChatInterface
            conversationId={currentConversationId}
            onConversationStart={handleConversationStart}
          />
        </Box>
      </Box>
    </ThemeProvider>
  );
}

export default App;
