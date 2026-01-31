import React, { useState, useEffect, useRef } from "react";
import { Send, LogOut, User, Activity, TrendingUp, Zap } from "lucide-react";
import ChatMessage from "./ChatMessage";
import AgentExecutionPanel from "./AgentExecutionPanel";
import FeedbackDialog from "./FeedbackDialog";

const ChatInterface = ({ username, sessionId, onLogout }) => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [agentExecution, setAgentExecution] = useState(null);
  const [showFeedback, setShowFeedback] = useState(false);
  const [currentQueryId, setCurrentQueryId] = useState(null);
  const [stats, setStats] = useState({ queries: 0, agents: 0, avgTime: 0 });

  const messagesEndRef = useRef(null);
  const wsRef = useRef(null);

  // Auto-scroll to bottom
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Initialize WebSocket connection
  useEffect(() => {
    connectWebSocket();

    // Load previous messages from session
    loadChatHistory();

    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [sessionId]);

  const connectWebSocket = () => {
    const ws = new WebSocket(`ws://localhost:8000/ws/query/${sessionId}`);

    ws.onopen = () => {
      console.log("WebSocket connected");
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleWebSocketMessage(data);
    };

    ws.onerror = (error) => {
      console.error("WebSocket error:", error);
    };

    ws.onclose = () => {
      console.log("WebSocket disconnected");
      // Attempt to reconnect after 3 seconds
      setTimeout(connectWebSocket, 3000);
    };

    wsRef.current = ws;
  };

  const handleWebSocketMessage = (data) => {
    if (data.type === "agent_update") {
      // Real-time agent execution update
      setAgentExecution((prev) => ({
        ...prev,
        [data.agent]: {
          status: data.status,
          data: data.data,
          timestamp: new Date().toISOString(),
        },
      }));
    } else if (data.type === "final_response") {
      // Final response received
      const botMessage = {
        id: Date.now(),
        role: "assistant",
        content: data.data.final_response?.text || data.data.response,
        timestamp: new Date().toISOString(),
        queryId: data.data.query_id,
        agentTrace: data.data.agent_trace,
      };

      setMessages((prev) => [...prev, botMessage]);
      setCurrentQueryId(data.data.query_id);
      setIsLoading(false);
      setAgentExecution(null);

      // Show feedback dialog after response
      setTimeout(() => setShowFeedback(true), 500);

      // Update stats
      setStats((prev) => ({
        queries: prev.queries + 1,
        agents: Object.keys(data.data.agent_trace || {}).length,
        avgTime: prev.avgTime, // Calculate from trace
      }));
    } else if (data.error) {
      const errorMessage = {
        id: Date.now(),
        role: "assistant",
        content: `Error: ${data.error}`,
        timestamp: new Date().toISOString(),
        isError: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
      setIsLoading(false);
      setAgentExecution(null);
    }
  };

  const loadChatHistory = async () => {
    try {
      // Load previous queries for this session
      const response = await fetch(
        `/api/queries?session_id=${sessionId}&limit=20`,
      );
      if (response.ok) {
        const data = await response.json();

        // Convert to chat messages format
        const history =
          data.queries
            ?.map((query) => [
              {
                id: `user-${query.id}`,
                role: "user",
                content: query.query_text,
                timestamp: query.created_at,
              },
              {
                id: `assistant-${query.id}`,
                role: "assistant",
                content: query.response || "Processing...",
                timestamp: query.created_at,
                queryId: query.id,
                agentTrace: query.agent_trace,
              },
            ])
            .flat() || [];

        setMessages(history);
      }
    } catch (error) {
      console.error("Failed to load chat history:", error);
    }
  };

  const handleSendMessage = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = {
      id: Date.now(),
      role: "user",
      content: input.trim(),
      timestamp: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    setAgentExecution({});

    // Send via WebSocket
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "query",
          content: userMessage.content,
          text: userMessage.content,
          metadata: { username },
        }),
      );
    } else {
      // Fallback to REST API
      try {
        const response = await fetch(`/api/query?session_id=${sessionId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            content: userMessage.content,
            text: userMessage.content,
            metadata: { username },
          }),
        });

        if (response.ok) {
          const data = await response.json();
          const botMessage = {
            id: Date.now() + 1,
            role: "assistant",
            content: data.response,
            timestamp: new Date().toISOString(),
            queryId: data.query_id,
            agentTrace: data.agent_trace,
          };
          setMessages((prev) => [...prev, botMessage]);
          setCurrentQueryId(data.query_id);
          setTimeout(() => setShowFeedback(true), 500);
        }
      } catch (error) {
        console.error("Failed to send message:", error);
      } finally {
        setIsLoading(false);
        setAgentExecution(null);
      }
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleFeedbackSubmit = async (feedback) => {
    try {
      await fetch(`/api/query/${currentQueryId}/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(feedback),
      });
      setShowFeedback(false);
    } catch (error) {
      console.error("Failed to submit feedback:", error);
    }
  };

  return (
    <div className="h-screen flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-full flex items-center justify-center">
                  <Zap className="w-6 h-6 text-white" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-gray-800">
                    Agent System
                  </h1>
                  <p className="text-xs text-gray-500">
                    Multi-Agent AI Collaboration
                  </p>
                </div>
              </div>

              {/* Stats */}
              <div className="hidden md:flex items-center gap-4 ml-8">
                <StatBadge
                  icon={<Activity />}
                  label="Queries"
                  value={stats.queries}
                />
                <StatBadge
                  icon={<TrendingUp />}
                  label="Agents"
                  value={stats.agents}
                />
              </div>
            </div>

            {/* User Info */}
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2 px-3 py-1.5 bg-blue-50 rounded-full">
                <User className="w-4 h-4 text-blue-600" />
                <span className="text-sm font-medium text-blue-900">
                  {username}
                </span>
              </div>
              <button
                onClick={onLogout}
                className="p-2 text-gray-600 hover:text-gray-800 hover:bg-gray-100 rounded-lg transition-colors"
                title="Logout"
              >
                <LogOut className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Chat Area */}
        <div className="flex-1 flex flex-col">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            <div className="max-w-4xl mx-auto">
              {messages.length === 0 && (
                <div className="text-center py-12">
                  <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Zap className="w-8 h-8 text-blue-600" />
                  </div>
                  <h3 className="text-lg font-semibold text-gray-800 mb-2">
                    Welcome to Agent System
                  </h3>
                  <p className="text-gray-600 mb-4">
                    Ask me anything and watch the AI agents collaborate in
                    real-time
                  </p>
                  <div className="flex flex-wrap justify-center gap-2">
                    <SuggestionChip text="What is Docker?" onClick={setInput} />
                    <SuggestionChip
                      text="Explain microservices architecture"
                      onClick={setInput}
                    />
                    <SuggestionChip
                      text="How to implement OAuth2?"
                      onClick={setInput}
                    />
                  </div>
                </div>
              )}

              {messages.map((message) => (
                <ChatMessage key={message.id} message={message} />
              ))}

              {isLoading && (
                <div className="flex items-start gap-3 fade-in">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center flex-shrink-0">
                    <Zap className="w-4 h-4 text-white" />
                  </div>
                  <div className="flex-1 bg-white rounded-2xl p-4 shadow-sm">
                    <div className="flex items-center gap-2">
                      <div
                        className="w-2 h-2 bg-blue-600 rounded-full animate-bounce"
                        style={{ animationDelay: "0ms" }}
                      />
                      <div
                        className="w-2 h-2 bg-blue-600 rounded-full animate-bounce"
                        style={{ animationDelay: "150ms" }}
                      />
                      <div
                        className="w-2 h-2 bg-blue-600 rounded-full animate-bounce"
                        style={{ animationDelay: "300ms" }}
                      />
                      <span className="text-sm text-gray-600 ml-2">
                        Agents are processing...
                      </span>
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </div>

          {/* Input Area */}
          <div className="border-t border-gray-200 bg-white p-4">
            <div className="max-w-4xl mx-auto">
              <div className="flex gap-3">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="Type your message here..."
                  className="flex-1 resize-none border border-gray-300 rounded-xl px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  rows="1"
                  style={{ minHeight: "48px", maxHeight: "120px" }}
                  disabled={isLoading}
                />
                <button
                  onClick={handleSendMessage}
                  disabled={!input.trim() || isLoading}
                  className="px-6 py-3 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-xl font-medium
                           hover:from-blue-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
                           disabled:opacity-50 disabled:cursor-not-allowed transition-all
                           flex items-center gap-2"
                >
                  <Send className="w-5 h-5" />
                  Send
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Agent Execution Panel */}
        {(isLoading || agentExecution) && (
          <AgentExecutionPanel execution={agentExecution} />
        )}
      </div>

      {/* Feedback Dialog */}
      {showFeedback && (
        <FeedbackDialog
          onSubmit={handleFeedbackSubmit}
          onClose={() => setShowFeedback(false)}
        />
      )}
    </div>
  );
};

const StatBadge = ({ icon, label, value }) => (
  <div className="flex items-center gap-2 px-3 py-1.5 bg-gray-50 rounded-lg">
    <div className="text-gray-600">
      {React.cloneElement(icon, { className: "w-4 h-4" })}
    </div>
    <div className="text-xs">
      <div className="text-gray-500">{label}</div>
      <div className="font-semibold text-gray-800">{value}</div>
    </div>
  </div>
);

const SuggestionChip = ({ text, onClick }) => (
  <button
    onClick={() => onClick(text)}
    className="px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50 hover:border-blue-500 transition-colors"
  >
    {text}
  </button>
);

export default ChatInterface;
