import React, { useState, useEffect } from "react";
import "./index.css";
import LoginScreen from "./components/LoginScreen";
import ChatInterface from "./components/ChatInterface";

function App() {
  const [username, setUsername] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [isLoggedIn, setIsLoggedIn] = useState(false);

  // Check if user is already logged in
  useEffect(() => {
    const savedUsername = localStorage.getItem("agent_system_username");
    const savedSessionId = localStorage.getItem("agent_system_session_id");

    if (savedUsername && savedSessionId) {
      setUsername(savedUsername);
      setSessionId(savedSessionId);
      setIsLoggedIn(true);
    }
  }, []);

  const handleLogin = (name, session) => {
    setUsername(name);
    setSessionId(session);
    setIsLoggedIn(true);
    localStorage.setItem("agent_system_username", name);
    localStorage.setItem("agent_system_session_id", session);
  };

  const handleLogout = () => {
    setUsername("");
    setSessionId("");
    setIsLoggedIn(false);
    localStorage.removeItem("agent_system_username");
    localStorage.removeItem("agent_system_session_id");
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {!isLoggedIn ? (
        <LoginScreen onLogin={handleLogin} />
      ) : (
        <ChatInterface
          username={username}
          sessionId={sessionId}
          onLogout={handleLogout}
        />
      )}
    </div>
  );
}

export default App;
