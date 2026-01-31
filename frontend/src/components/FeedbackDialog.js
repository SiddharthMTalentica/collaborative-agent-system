import React, { useState } from "react";
import { ThumbsUp, ThumbsDown, MessageSquare, X, Send } from "lucide-react";

const FeedbackDialog = ({ onSubmit, onClose }) => {
  const [rating, setRating] = useState(null);
  const [comment, setComment] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (rating === null) return;

    setIsSubmitting(true);
    try {
      await onSubmit({
        rating,
        comment: comment.trim(),
        timestamp: new Date().toISOString(),
      });
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full fade-in">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b border-gray-200">
          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              How was this response?
            </h3>
            <p className="text-sm text-gray-600 mt-1">
              Your feedback helps improve the AI agents
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Rating */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-3">
              Rate this response
            </label>
            <div className="flex gap-4 justify-center">
              <button
                onClick={() => setRating("positive")}
                className={`flex-1 p-4 rounded-xl border-2 transition-all ${
                  rating === "positive"
                    ? "border-green-500 bg-green-50"
                    : "border-gray-300 hover:border-green-300 hover:bg-green-50"
                }`}
              >
                <ThumbsUp
                  className={`w-8 h-8 mx-auto ${
                    rating === "positive" ? "text-green-600" : "text-gray-400"
                  }`}
                />
                <div
                  className={`text-sm font-medium mt-2 ${
                    rating === "positive" ? "text-green-700" : "text-gray-600"
                  }`}
                >
                  Good
                </div>
              </button>

              <button
                onClick={() => setRating("negative")}
                className={`flex-1 p-4 rounded-xl border-2 transition-all ${
                  rating === "negative"
                    ? "border-red-500 bg-red-50"
                    : "border-gray-300 hover:border-red-300 hover:bg-red-50"
                }`}
              >
                <ThumbsDown
                  className={`w-8 h-8 mx-auto ${
                    rating === "negative" ? "text-red-600" : "text-gray-400"
                  }`}
                />
                <div
                  className={`text-sm font-medium mt-2 ${
                    rating === "negative" ? "text-red-700" : "text-gray-600"
                  }`}
                >
                  Bad
                </div>
              </button>
            </div>
          </div>

          {/* Comment */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Additional comments (optional)
            </label>
            <div className="relative">
              <MessageSquare className="absolute left-3 top-3 w-5 h-5 text-gray-400" />
              <textarea
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="What could be improved?"
                className="w-full pl-10 pr-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all resize-none"
                rows="3"
              />
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex gap-3 p-6 bg-gray-50 rounded-b-2xl">
          <button
            onClick={onClose}
            className="flex-1 px-4 py-2.5 border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-white transition-colors"
          >
            Skip
          </button>
          <button
            onClick={handleSubmit}
            disabled={rating === null || isSubmitting}
            className="flex-1 px-4 py-2.5 bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-lg font-medium
                     hover:from-blue-700 hover:to-indigo-700 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
                     disabled:opacity-50 disabled:cursor-not-allowed transition-all
                     flex items-center justify-center gap-2"
          >
            {isSubmitting ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Submitting...
              </>
            ) : (
              <>
                <Send className="w-4 h-4" />
                Submit Feedback
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default FeedbackDialog;
