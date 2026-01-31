import React from "react";
import {
  Activity,
  CheckCircle,
  Loader,
  Clock,
  Database,
  Brain,
  MessageSquare,
  Shield,
  FileText,
  Target,
} from "lucide-react";

const AGENT_ICONS = {
  ingestion: FileText,
  input_guardrails: Shield,
  planner: Target,
  intent: MessageSquare,
  memory: Database,
  retrieval: Database,
  reasoning: Brain,
  synthesis: MessageSquare,
  output_guardrails: Shield,
  finalize: CheckCircle,
};

const AGENT_COLORS = {
  ingestion: "blue",
  input_guardrails: "purple",
  planner: "indigo",
  intent: "cyan",
  memory: "emerald",
  retrieval: "teal",
  reasoning: "orange",
  synthesis: "pink",
  output_guardrails: "purple",
  finalize: "green",
};

const AgentExecutionPanel = ({ execution }) => {
  if (!execution) return null;

  const agents = Object.entries(execution || {});
  const completedCount = agents.filter(
    ([_, data]) => data.status === "completed",
  ).length;
  const totalCount = agents.length;

  return (
    <div className="w-96 border-l border-gray-200 bg-white overflow-y-auto">
      {/* Header */}
      <div className="sticky top-0 bg-white border-b border-gray-200 p-4 z-10">
        <div className="flex items-center gap-2 mb-2">
          <Activity className="w-5 h-5 text-blue-600 pulse-animation" />
          <h2 className="text-lg font-semibold text-gray-800">
            Agent Execution
          </h2>
        </div>
        <div className="text-sm text-gray-600">
          {completedCount} of {totalCount} agents completed
        </div>

        {/* Progress Bar */}
        <div className="mt-2 h-1.5 bg-gray-200 rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-blue-600 to-indigo-600 transition-all duration-300"
            style={{ width: `${(completedCount / totalCount) * 100}%` }}
          />
        </div>
      </div>

      {/* Agent List */}
      <div className="p-4 space-y-3">
        {agents.map(([agentName, data]) => (
          <AgentExecutionCard key={agentName} name={agentName} data={data} />
        ))}
      </div>

      {/* Real-time Updates Info */}
      <div className="sticky bottom-0 bg-gradient-to-t from-white via-white to-transparent p-4 border-t border-gray-200">
        <div className="flex items-center gap-2 text-xs text-gray-500">
          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
          Live updates enabled
        </div>
      </div>
    </div>
  );
};

const AgentExecutionCard = ({ name, data }) => {
  const Icon = AGENT_ICONS[name] || Activity;
  const color = AGENT_COLORS[name] || "gray";
  const isCompleted = data.status === "completed";
  const isStarted = data.status === "started";

  return (
    <div
      className={`border rounded-lg p-3 transition-all ${
        isCompleted
          ? "border-green-200 bg-green-50"
          : isStarted
            ? `border-${color}-200 bg-${color}-50`
            : "border-gray-200 bg-gray-50"
      }`}
    >
      <div className="flex items-start gap-3">
        {/* Icon */}
        <div
          className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
            isCompleted
              ? "bg-green-500"
              : isStarted
                ? `bg-${color}-500`
                : "bg-gray-400"
          }`}
        >
          <Icon className="w-4 h-4 text-white" />
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-1">
            <h4 className="text-sm font-medium text-gray-800 capitalize">
              {name.replace(/_/g, " ")}
            </h4>
            <StatusBadge status={data.status} />
          </div>

          {/* Timestamp */}
          {data.timestamp && (
            <div className="flex items-center gap-1 text-xs text-gray-500 mb-2">
              <Clock className="w-3 h-3" />
              {new Date(data.timestamp).toLocaleTimeString()}
            </div>
          )}

          {/* Data Summary */}
          {data.data && (
            <div className="mt-2 text-xs">
              <DataSummary data={data.data} agentName={name} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

const StatusBadge = ({ status }) => {
  if (status === "completed") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs">
        <CheckCircle className="w-3 h-3" />
        Done
      </span>
    );
  }

  if (status === "started") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full text-xs">
        <Loader className="w-3 h-3 animate-spin" />
        Running
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-gray-100 text-gray-600 rounded-full text-xs">
      Pending
    </span>
  );
};

const DataSummary = ({ data, agentName }) => {
  if (!data || typeof data !== "object") return null;

  // Different summaries for different agents
  switch (agentName) {
    case "planner":
      return (
        data.strategy && (
          <div className="p-2 bg-white rounded border border-gray-200">
            <div className="text-gray-600">Strategy:</div>
            <div className="font-medium text-gray-800">{data.strategy}</div>
          </div>
        )
      );

    case "intent":
      return (
        data.intent && (
          <div className="p-2 bg-white rounded border border-gray-200">
            <div className="text-gray-600">Intent:</div>
            <div className="font-medium text-gray-800">{data.intent}</div>
          </div>
        )
      );

    case "retrieval":
      const docCount =
        data.retrieved_documents?.length || data.documents?.length || 0;
      return (
        docCount > 0 && (
          <div className="p-2 bg-white rounded border border-gray-200">
            <div className="text-gray-600">Retrieved:</div>
            <div className="font-medium text-gray-800">
              {docCount} documents
            </div>
          </div>
        )
      );

    case "input_guardrails":
    case "output_guardrails":
      return (
        <div className="p-2 bg-white rounded border border-gray-200">
          <div className="flex items-center gap-2">
            {data.approved ? (
              <>
                <CheckCircle className="w-4 h-4 text-green-600" />
                <span className="text-green-700 font-medium">Approved</span>
              </>
            ) : (
              <>
                <Shield className="w-4 h-4 text-red-600" />
                <span className="text-red-700 font-medium">Blocked</span>
              </>
            )}
          </div>
          {data.total_violations > 0 && (
            <div className="text-red-600 mt-1">
              {data.total_violations} violations
            </div>
          )}
        </div>
      );

    default:
      // Generic summary
      const keys = Object.keys(data).slice(0, 2);
      return (
        keys.length > 0 && (
          <div className="p-2 bg-white rounded border border-gray-200 text-gray-600">
            {keys.map((key) => (
              <div key={key} className="truncate">
                <span className="font-medium">{key}:</span>{" "}
                {String(data[key]).slice(0, 50)}
              </div>
            ))}
          </div>
        )
      );
  }
};

export default AgentExecutionPanel;
