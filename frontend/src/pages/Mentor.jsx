import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Mentor = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [activeTab, setActiveTab] = useState('chat');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [topicId, setTopicId] = useState('');
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [explanation, setExplanation] = useState(null);
  const [hintQuestion, setHintQuestion] = useState('');
  const [hintAnswer, setHintAnswer] = useState('');
  const [hintResult, setHintResult] = useState(null);
  const [quizTopic, setQuizTopic] = useState('');
  const [quizQuestion, setQuizQuestion] = useState(null);
  const [sessionData, setSessionData] = useState(null);

  useEffect(() => {
    if (hasStudent) {
      fetchSession();
    }
  }, [hasStudent, studentId]);

  const fetchSession = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getStudentSession(studentId);
      setSessionData(response.data);
      setChatHistory(response.data.messages || []);
    } catch (err) {
      console.error('Failed to fetch session:', err);
    }
  };

  const handleSendMessage = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    if (!message.trim()) {
      setError('Please enter a message');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.processChat({
        student_id: studentId,
        message_text: message,
        topic_id: topicId || null,
      });
      
      setChatHistory([...chatHistory, 
        { sender: 'Student', message_text: message, timestamp: new Date().toISOString() },
        { sender: 'Mentor', message_text: response.data.mentor_response, timestamp: new Date().toISOString() }
      ]);
      setMessage('');
      await fetchSession();
    } catch (err) {
      setError('Failed to send message: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleGetExplanation = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    if (!topicId) {
      setError('Please enter a topic ID');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getExplanation({
        student_id: studentId,
        topic_id: topicId,
      });
      setExplanation(response.data);
    } catch (err) {
      setError('Failed to get explanation: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleGetHint = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    if (!hintQuestion || !hintAnswer) {
      setError('Please enter both question and answer');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getHint({
        student_id: studentId,
        question_id: 'demo_question',
        question_text: hintQuestion,
        correct_answer: hintAnswer,
      });
      setHintResult(response.data);
    } catch (err) {
      setError('Failed to get hint: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleGetQuiz = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    if (!quizTopic) {
      setError('Please enter a topic ID');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getQuizQuestion({
        student_id: studentId,
        topic_id: quizTopic,
      });
      setQuizQuestion(response.data);
    } catch (err) {
      setError('Failed to get quiz question: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">AI Mentor Chat</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <div className="mb-6">
        <div className="flex space-x-4 border-b">
          <button
            onClick={() => setActiveTab('chat')}
            className={`px-4 py-2 ${activeTab === 'chat' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Chat
          </button>
          <button
            onClick={() => setActiveTab('explain')}
            className={`px-4 py-2 ${activeTab === 'explain' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Get Explanation
          </button>
          <button
            onClick={() => setActiveTab('hint')}
            className={`px-4 py-2 ${activeTab === 'hint' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Get Hint
          </button>
          <button
            onClick={() => setActiveTab('quiz')}
            className={`px-4 py-2 ${activeTab === 'quiz' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Practice Quiz
          </button>
        </div>
      </div>

      {activeTab === 'chat' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Chat with AI Mentor</h2>
          
          <div className="mb-4">
            <label className="block text-gray-700 text-sm font-medium mb-2">Topic ID (Optional)</label>
            <input
              type="text"
              value={topicId}
              onChange={(e) => setTopicId(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="h-96 overflow-y-auto mb-4 p-4 bg-gray-50 rounded-md">
            {chatHistory.length > 0 ? (
              chatHistory.map((msg, index) => (
                <div key={index} className={`mb-3 ${msg.sender === 'Student' ? 'text-right' : 'text-left'}`}>
                  <div className={`inline-block px-4 py-2 rounded-lg ${
                    msg.sender === 'Student' ? 'bg-blue-600 text-white' : 'bg-gray-200 text-gray-800'
                  }`}>
                    <div className="text-xs mb-1 opacity-75">{msg.sender}</div>
                    <div>{msg.message_text}</div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-gray-500 text-center">Start a conversation with your AI mentor</div>
            )}
          </div>

          <div className="flex space-x-4">
            <input
              type="text"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
              placeholder="Type your message..."
              className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={handleSendMessage}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Sending...' : 'Send'}
            </button>
          </div>
        </div>
      )}

      {activeTab === 'explain' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Get Topic Explanation</h2>
          
          <div className="space-y-4 mb-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Topic ID</label>
              <input
                type="text"
                value={topicId}
                onChange={(e) => setTopicId(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              onClick={handleGetExplanation}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Getting explanation...' : 'Get Explanation'}
            </button>
          </div>

          {explanation && (
            <div className="p-4 bg-blue-50 rounded-md">
              <h3 className="font-medium text-gray-800 mb-2">Explanation</h3>
              <div className="text-gray-700 whitespace-pre-wrap">{explanation.mentor_response}</div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'hint' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Get Progressive Hint</h2>
          
          <div className="space-y-4 mb-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Question</label>
              <textarea
                value={hintQuestion}
                onChange={(e) => setHintQuestion(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                rows={3}
              />
            </div>

            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Correct Answer</label>
              <textarea
                value={hintAnswer}
                onChange={(e) => setHintAnswer(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                rows={2}
              />
            </div>

            <button
              onClick={handleGetHint}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Getting hint...' : 'Get Hint'}
            </button>
          </div>

          {hintResult && (
            <div className="p-4 bg-green-50 rounded-md">
              <div className="text-sm text-gray-600 mb-2">Level: {hintResult.hint_level}</div>
              <div className="text-gray-700">{hintResult.hint_text}</div>
              {hintResult.is_final_solution && (
                <div className="mt-2 text-sm text-blue-600 font-medium">This is the final solution</div>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === 'quiz' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Practice Quiz</h2>
          
          <div className="space-y-4 mb-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Topic ID</label>
              <input
                type="text"
                value={quizTopic}
                onChange={(e) => setQuizTopic(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              onClick={handleGetQuiz}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Generating...' : 'Generate Question'}
            </button>
          </div>

          {quizQuestion && (
            <div className="p-4 bg-purple-50 rounded-md">
              <h3 className="font-medium text-gray-800 mb-2">Practice Question</h3>
              <div className="text-gray-700 mb-4">{quizQuestion.question_text}</div>
              {quizQuestion.choices && (
                <div className="space-y-2">
                  {quizQuestion.choices.map((choice, index) => (
                    <div key={index} className="p-2 bg-white rounded">
                      {choice}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Mentor;
