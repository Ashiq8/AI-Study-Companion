import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Assessment = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [activeTab, setActiveTab] = useState('start');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [bookId] = useState('demo_book');
  const [topicId, setTopicId] = useState('');
  const [currentAttempt, setCurrentAttempt] = useState(null);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [assessmentResult, setAssessmentResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [masteryScores, setMasteryScores] = useState([]);

  useEffect(() => {
    if (hasStudent) {
      fetchHistory();
      fetchMasteryScores();
    }
  }, [hasStudent, studentId]);

  const fetchHistory = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getAssessmentHistory(studentId);
      setHistory(response.data);
    } catch (err) {
      console.error('Failed to fetch history:', err);
    }
  };

  const fetchMasteryScores = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getMasteryScores(studentId);
      setMasteryScores(response.data);
    } catch (err) {
      console.error('Failed to fetch mastery scores:', err);
    }
  };

  const handleStartAssessment = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.startAssessment({
        student_id: studentId,
        book_id: bookId,
        topic_id: topicId || null,
      });
      setCurrentAttempt(response.data);
      setCurrentQuestionIndex(0);
      setAnswers({});
      setAssessmentResult(null);
      setActiveTab('questions');
    } catch (err) {
      setError('Failed to start assessment: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleAnswerChange = (questionId, answer) => {
    setAnswers({ ...answers, [questionId]: answer });
  };

  const handleSubmitAnswer = async (questionId) => {
    if (!answers[questionId]) {
      setError('Please provide an answer');
      return;
    }

    try {
      await apiService.submitAnswer({
        attempt_id: currentAttempt.attempt_id,
        question_id: questionId,
        student_answer: answers[questionId],
      });
      setError(null);
    } catch (err) {
      setError('Failed to submit answer: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleSubmitAssessment = async () => {
    try {
      setLoading(true);
      const response = await apiService.submitAssessment({
        attempt_id: currentAttempt.attempt_id,
      });
      setAssessmentResult(response.data);
      setActiveTab('results');
      await fetchHistory();
      await fetchMasteryScores();
    } catch (err) {
      setError('Failed to submit assessment: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleViewResult = async (attemptId) => {
    try {
      setLoading(true);
      const response = await apiService.getAssessmentResult(attemptId);
      setAssessmentResult(response.data);
      setActiveTab('results');
    } catch (err) {
      setError('Failed to fetch result: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Assessment</h1>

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
            Start Assessment
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`px-4 py-2 ${activeTab === 'history' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            History
          </button>
          <button
            onClick={() => setActiveTab('mastery')}
            className={`px-4 py-2 ${activeTab === 'mastery' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Mastery Scores
          </button>
        </div>
      </div>

      {activeTab === 'start' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Start New Assessment</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Topic ID (Optional)</label>
              <input
                type="text"
                value={topicId}
                onChange={(e) => setTopicId(e.target.value)}
                placeholder="Leave empty for adaptive recommendation"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              onClick={handleStartAssessment}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Starting...' : 'Start Assessment'}
            </button>
          </div>
        </div>
      )}

      {activeTab === 'questions' && currentAttempt && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">
            Question {currentQuestionIndex + 1} of {currentAttempt.questions.length}
          </h2>

          {currentAttempt.questions.map((question, index) => (
            <div
              key={question.id}
              className={index === currentQuestionIndex ? 'block' : 'hidden'}
            >
              <div className="mb-4">
                <div className="text-gray-800 font-medium mb-2">{question.question_text}</div>
                <div className="text-sm text-gray-500 mb-2">
                  Type: {question.question_type} | Points: {question.points}
                </div>
              </div>

              {question.question_type === 'mcq' && question.choices && (
                <div className="space-y-2 mb-4">
                  {question.choices.map((choice, idx) => (
                    <label key={idx} className="flex items-center">
                      <input
                        type="radio"
                        name={question.id}
                        value={choice}
                        checked={answers[question.id] === choice}
                        onChange={(e) => handleAnswerChange(question.id, e.target.value)}
                        className="mr-2"
                      />
                      <span>{choice}</span>
                    </label>
                  ))}
                </div>
              )}

              {question.question_type === 'text' && (
                <textarea
                  value={answers[question.id] || ''}
                  onChange={(e) => handleAnswerChange(question.id, e.target.value)}
                  placeholder="Enter your answer"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 mb-4"
                  rows={4}
                />
              )}

              <div className="flex space-x-4">
                {currentQuestionIndex > 0 && (
                  <button
                    onClick={() => setCurrentQuestionIndex(currentQuestionIndex - 1)}
                    className="bg-gray-600 text-white px-4 py-2 rounded-md hover:bg-gray-700 transition-colors"
                  >
                    Previous
                  </button>
                )}

                <button
                  onClick={() => handleSubmitAnswer(question.id)}
                  className="bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700 transition-colors"
                >
                  Save Answer
                </button>

                {currentQuestionIndex < currentAttempt.questions.length - 1 ? (
                  <button
                    onClick={() => setCurrentQuestionIndex(currentQuestionIndex + 1)}
                    className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
                  >
                    Next
                  </button>
                ) : (
                  <button
                    onClick={handleSubmitAssessment}
                    disabled={loading}
                    className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                  >
                    {loading ? 'Submitting...' : 'Submit Assessment'}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'results' && assessmentResult && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Assessment Results</h2>
          
          <div className="mb-6">
            <div className="text-3xl font-bold text-blue-600 mb-2">
              Score: {assessmentResult.score.toFixed(1)}%
            </div>
            <div className="text-gray-600">{assessmentResult.summary_feedback}</div>
          </div>

          <h3 className="text-lg font-medium text-gray-800 mb-3">Question Breakdown</h3>
          <div className="space-y-4">
            {assessmentResult.graded_questions.map((graded, index) => (
              <div key={graded.question_id} className="p-4 bg-gray-50 rounded-md">
                <div className="font-medium text-gray-800 mb-2">
                  Q{index + 1}: {graded.question_text}
                </div>
                <div className="text-sm text-gray-600 mb-2">
                  Your Answer: {graded.student_answer}
                </div>
                <div className="text-sm text-gray-600 mb-2">
                  Corrected Answer: {graded.correct_answer}
                </div>
                <div className="text-sm text-gray-600 mb-2">
                  Points: {graded.points_awarded}/{graded.max_points}
                </div>
                <div className="text-sm text-gray-600">
                  Feedback: {graded.feedback}
                </div>
              </div>
            ))}
          </div>

          <button
            onClick={() => setActiveTab('start')}
            className="mt-6 bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 transition-colors"
          >
            Start New Assessment
          </button>
        </div>
      )}

      {activeTab === 'history' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Assessment History</h2>
          
          {history.length > 0 ? (
            <div className="space-y-3">
              {history.map((attempt) => (
                <div
                  key={attempt.attempt_id}
                  className="p-4 bg-gray-50 rounded-md flex justify-between items-center cursor-pointer hover:bg-gray-100"
                  onClick={() => handleViewResult(attempt.attempt_id)}
                >
                  <div>
                    <div className="font-medium text-gray-800">{attempt.topic_title}</div>
                    <div className="text-sm text-gray-500">
                      {new Date(attempt.created_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-blue-600">{attempt.score.toFixed(1)}%</div>
                    <div className="text-sm text-gray-500">{attempt.status}</div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No assessment history available</div>
          )}
        </div>
      )}

      {activeTab === 'mastery' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Topic Mastery Scores</h2>
          
          {masteryScores.length > 0 ? (
            <div className="space-y-3">
              {masteryScores.map((mastery) => (
                <div key={mastery.topic_id} className="p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-center">
                    <div className="font-medium text-gray-800">{mastery.topic_title}</div>
                    <div className="text-lg font-bold text-blue-600">
                      {(mastery.mastery_score * 100).toFixed(1)}%
                    </div>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2 mt-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full"
                      style={{ width: `${mastery.mastery_score * 100}%` }}
                    ></div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No mastery scores available</div>
          )}
        </div>
      )}
    </div>
  );
};

export default Assessment;
