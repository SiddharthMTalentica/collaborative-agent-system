import React from "react";
import { User, Bot, CheckCircle, XCircle, AlertCircle } from "lucide-react";

const ChatMessage = ({ message }) => {
  const isUser = message.role === "user";
  const isError = message.isError;

  return (
    <div
      className={`flex items-start gap-3 ${isUser ? "flex-row-reverse" : ""} fade-in`}
    >
      {/* Avatar */}
      <div
        className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
          isUser
            ? "bg-gradient-to-br from-emerald-500 to-teal-600"
            : isError
              ? "bg-gradient-to-br from-red-500 to-rose-600"
              : "bg-gradient-to-br from-blue-600 to-indigo-600"
        }`}
      >
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : isError ? (
          <AlertCircle className="w-4 h-4 text-white" />
        ) : (
          <Bot className="w-4 h-4 text-white" />
        )}
      </div>

      {/* Message Content */}
      <div className={`flex-1 max-w-3xl ${isUser ? "items-end" : ""}`}>
        <div
          className={`rounded-2xl p-4 shadow-sm ${
            isUser
              ? "bg-gradient-to-r from-emerald-500 to-teal-600 text-white"
              : isError
                ? "bg-red-50 border border-red-200 text-red-800"
                : "bg-white border border-gray-200"
          }`}
        >
          <div className="whitespace-pre-wrap break-words">
            {message.content}
          </div>

          {/* Agent Trace Summary */}
          {!isUser && message.agentTrace && !isError && (
            <div className="mt-3 pt-3 border-t border-gray-200">
              <AgentTraceSummary trace={message.agentTrace} />
            </div>
          )}
        </div>

        {/* Timestamp */}
        <div
          className={`text-xs text-gray-500 mt-1 px-1 ${isUser ? "text-right" : ""}`}
        >
          {new Date(message.timestamp).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
};

const AgentTraceSummary = ({ trace }) => {
  const agents = Object.keys(trace || {});

  if (agents.length === 0) return null;

  return (
    <div className="space-y-2">
      <div className="text-xs font-medium text-gray-500 flex items-center gap-1">
        <CheckCircle className="w-3 h-3" />
        Agent Execution Summary
      </div>
      <div className="flex flex-wrap gap-1">
        {agents.map((agent) => (
          <span
            key={agent}
            className="inline-flex items-center px-2 py-1 bg-blue-50 text-blue-700 text-xs rounded-md"
          >
            {agent}
          </span>
        ))}
      </div>
    </div>
  );
};

export default ChatMessage;
