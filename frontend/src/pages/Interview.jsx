import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Interview = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [activeTab, setActiveTab] = useState('start');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [interviewType, setInterviewType] = useState('technical');
  const [difficulty, setDifficulty] = useState('medium');
  const [currentSession, setCurrentSession] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [answer, setAnswer] = useState('');
  const [evaluation, setEvaluation] = useState(null);
  const [history, setHistory] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [report, setReport] = useState(null);

  useEffect(() => {
    if (hasStudent) {
      fetchHistory();
      fetchAnalytics();
    }
  }, [hasStudent, studentId]);

  const fetchHistory = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getInterviewHistory(studentId);
      setHistory(response.data);
    } catch (err) {
      console.error('Failed to fetch history:', err);
    }
  };

  const fetchAnalytics = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getInterviewAnalytics(studentId);
      setAnalytics(response.data);
    } catch (err) {
      console.error('Failed to fetch analytics:', err);
    }
  };

  const handleStartInterview = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.startInterview({
        student_id: studentId,
        interview_type: interviewType,
        initial_difficulty: difficulty,
      });
      setCurrentSession(response.data);
      setCurrentQuestion(null);
      setAnswer('');
      setEvaluation(null);
      setReport(null);
      setActiveTab('question');
    } catch (err) {
      setError('Failed to start interview: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleGetQuestion = async () => {
    if (!currentSession) return;

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getInterviewQuestion({
        session_id: currentSession.session_id,
      });
      setCurrentQuestion(response.data);
      setAnswer('');
      setEvaluation(null);
    } catch (err) {
      setError('Failed to get question: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitAnswer = async () => {
    if (!currentQuestion || !answer.trim()) {
      setError('Please provide an answer');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.submitInterviewAnswer({
        session_id: currentSession.session_id,
        question_id: currentQuestion.question_id,
        student_answer: answer,
      });
      setEvaluation(response.data);
    } catch (err) {
      setError('Failed to submit answer: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleGetHint = async () => {
    if (!currentQuestion) return;

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getInterviewHint({
        session_id: currentSession.session_id,
        question_id: currentQuestion.question_id,
      });
      setError('Hint: ' + response.data.hint_text);
    } catch (err) {
      setError('Failed to get hint: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleEndInterview = async () => {
    if (!currentSession) return;

    try {
      setLoading(true);
      setError(null);
      const response = await apiService.endInterview({
        session_id: currentSession.session_id,
      });
      setReport(response.data);
      setActiveTab('report');
      await fetchHistory();
      await fetchAnalytics();
    } catch (err) {
      setError('Failed to end interview: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleViewReport = async (sessionId) => {
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getInterviewReport(sessionId);
      setReport(response.data);
      setActiveTab('report');
    } catch (err) {
      setError('Failed to fetch report: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">AI Interview Coach</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <div className="mb-6">
        <div className="flex space-x-4 border-b">
          <button
            onClick={() => setActiveTab('start')}
            className={`px-4 py-2 ${activeTab === 'start' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Start Interview
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`px-4 py-2 ${activeTab === 'history' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            History
          </button>
          <button
            onClick={() => setActiveTab('analytics')}
            className={`px-4 py-2 ${activeTab === 'analytics' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Analytics
          </button>
        </div>
      </div>

      {activeTab === 'start' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Start New Interview</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Interview Type</label>
              <select
                value={interviewType}
                onChange={(e) => setInterviewType(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="technical">Technical</option>
                <option value="behavioral">Behavioral</option>
                <option value="system_design">System Design</option>
                <option value="mixed">Mixed</option>
              </select>
            </div>

            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Initial Difficulty</label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>

            <button
              onClick={handleStartInterview}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Starting...' : 'Start Interview'}
            </button>
          </div>
        </div>
      )}

      {activeTab === 'question' && currentSession && (
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Interview Session</h2>
              <div className="text-sm text-gray-500">
                Type: {currentSession.interview_type} | Difficulty: {currentSession.difficulty}
              </div>
            </div>

            {!currentQuestion ? (
              <button
                onClick={handleGetQuestion}
                disabled={loading}
                className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
              >
                {loading ? 'Loading...' : 'Get First Question'}
              </button>
            ) : (
              <div className="space-y-4">
                <div className="p-4 bg-blue-50 rounded-md">
                  <div className="text-sm text-gray-500 mb-2">
                    Topic: {currentQuestion.topic_id} | Difficulty: {currentQuestion.difficulty}
                  </div>
                  <div className="text-gray-800 font-medium">{currentQuestion.question_text}</div>
                </div>

                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">Your Answer</label>
                  <textarea
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                    placeholder="Type your answer..."
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows={6}
                  />
                </div>

                <div className="flex space-x-4">
                  <button
                    onClick={handleSubmitAnswer}
                    disabled={loading}
                    className="bg-green-600 text-white px-6 py-2 rounded-md hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                  >
                    {loading ? 'Submitting...' : 'Submit Answer'}
                  </button>
                  <button
                    onClick={handleGetHint}
                    disabled={loading}
                    className="bg-yellow-600 text-white px-6 py-2 rounded-md hover:bg-yellow-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                  >
                    Get Hint
                  </button>
                  <button
                    onClick={handleGetQuestion}
                    disabled={loading}
                    className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                  >
                    Next Question
                  </button>
                </div>
              </div>
            )}

            {evaluation && (
              <div className="mt-4 p-4 bg-green-50 rounded-md">
                <h3 className="font-medium text-gray-800 mb-2">Evaluation</h3>
                <div className="text-lg font-bold text-blue-600 mb-2">Score: {evaluation.score.toFixed(1)}/10</div>
                <div className="text-gray-700 mb-3">{evaluation.feedback}</div>
                <div className="text-sm text-gray-600">Next Difficulty: {evaluation.next_difficulty}</div>
                <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
                  <div>Technical: {evaluation.rubric_scores?.technical_accuracy?.toFixed(1)}</div>
                  <div>Communication: {evaluation.rubric_scores?.communication?.toFixed(1)}</div>
                  <div>Problem Solving: {evaluation.rubric_scores?.problem_solving?.toFixed(1)}</div>
                  <div>Confidence: {evaluation.rubric_scores?.confidence?.toFixed(1)}</div>
                </div>
              </div>
            )}

            <button
              onClick={handleEndInterview}
              disabled={loading}
              className="bg-red-600 text-white px-6 py-2 rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              End Interview
            </button>
          </div>
        </div>
      )}

      {activeTab === 'report' && report && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Interview Report</h2>
          
          <div className="mb-6">
            <div className="text-3xl font-bold text-blue-600 mb-2">
              Overall Score: {report.overall_score.toFixed(1)}/10
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            <div className="p-4 bg-green-50 rounded-md">
              <h3 className="font-medium text-gray-800 mb-2">Strengths</h3>
              <ul className="text-sm text-gray-700 space-y-1">
                {report.strengths.map((strength, index) => (
                  <li key={index}>• {strength}</li>
                ))}
              </ul>
            </div>
            <div className="p-4 bg-red-50 rounded-md">
              <h3 className="font-medium text-gray-800 mb-2">Areas to Improve</h3>
              <ul className="text-sm text-gray-700 space-y-1">
                {report.weaknesses.map((weakness, index) => (
                  <li key={index}>• {weakness}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="p-4 bg-blue-50 rounded-md mb-6">
            <h3 className="font-medium text-gray-800 mb-2">Mentor Comments</h3>
            <div className="text-gray-700">{report.mentor_comments}</div>
          </div>

          <div className="p-4 bg-purple-50 rounded-md mb-6">
            <h3 className="font-medium text-gray-800 mb-2">Recommended Topics</h3>
            <ul className="text-sm text-gray-700 space-y-1">
              {report.recommended_topics.map((topic, index) => (
                <li key={index}>• {topic}</li>
              ))}
            </ul>
          </div>

          <button
            onClick={() => setActiveTab('start')}
            className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 transition-colors"
          >
            Start New Interview
          </button>
        </div>
      )}

      {activeTab === 'history' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Interview History</h2>
          
          {history.length > 0 ? (
            <div className="space-y-3">
              {history.map((session) => (
                <div
                  key={session.session_id}
                  className="p-4 bg-gray-50 rounded-md flex justify-between items-center cursor-pointer hover:bg-gray-100"
                  onClick={() => handleViewReport(session.session_id)}
                >
                  <div>
                    <div className="font-medium text-gray-800">{session.interview_type}</div>
                    <div className="text-sm text-gray-500">
                      {new Date(session.started_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm text-gray-600">Difficulty: {session.difficulty}</div>
                    <div className="text-sm text-gray-500">{session.status}</div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No interview history available</div>
          )}
        </div>
      )}

      {activeTab === 'analytics' && analytics && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Interview Analytics</h2>
          
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="p-4 bg-blue-50 rounded-md text-center">
              <div className="text-2xl font-bold text-blue-600">{analytics.average_score.toFixed(1)}</div>
              <div className="text-sm text-gray-600">Average Score</div>
            </div>
            <div className="p-4 bg-green-50 rounded-md text-center">
              <div className="text-2xl font-bold text-green-600">{analytics.interview_count}</div>
              <div className="text-sm text-gray-600">Interviews</div>
            </div>
            <div className="p-4 bg-purple-50 rounded-md text-center">
              <div className="text-2xl font-bold text-purple-600">{analytics.strongest_domain}</div>
              <div className="text-sm text-gray-600">Strongest</div>
            </div>
            <div className="p-4 bg-red-50 rounded-md text-center">
              <div className="text-2xl font-bold text-red-600">{analytics.weakest_domain}</div>
              <div className="text-sm text-gray-600">Weakest</div>
            </div>
          </div>

          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Technical Score</span>
              <div className="w-1/2 bg-gray-200 rounded-full h-2">
                <div className="bg-blue-600 h-2 rounded-full" style={{ width: `${analytics.technical_score * 10}%` }}></div>
              </div>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Communication Score</span>
              <div className="w-1/2 bg-gray-200 rounded-full h-2">
                <div className="bg-green-600 h-2 rounded-full" style={{ width: `${analytics.communication_score * 10}%` }}></div>
              </div>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Problem Solving Score</span>
              <div className="w-1/2 bg-gray-200 rounded-full h-2">
                <div className="bg-purple-600 h-2 rounded-full" style={{ width: `${analytics.problem_solving_score * 10}%` }}></div>
              </div>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600">Confidence Score</span>
              <div className="w-1/2 bg-gray-200 rounded-full h-2">
                <div className="bg-yellow-600 h-2 rounded-full" style={{ width: `${analytics.confidence_score * 10}%` }}></div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Interview;
