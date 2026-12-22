import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Revision = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [activeTab, setActiveTab] = useState('today');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [todayReviews, setTodayReviews] = useState([]);
  const [upcomingReviews, setUpcomingReviews] = useState([]);
  const [history, setHistory] = useState([]);
  const [selectedReview, setSelectedReview] = useState(null);
  const [qualityScore, setQualityScore] = useState(3);
  const [studentAnswer, setStudentAnswer] = useState('');
  const [actualMinutes, setActualMinutes] = useState(5);

  useEffect(() => {
    if (hasStudent) {
      fetchTodayReviews();
      fetchUpcomingReviews();
      fetchHistory();
    }
  }, [hasStudent, studentId]);

  const fetchTodayReviews = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getTodayReviews(studentId);
      setTodayReviews(response.data);
    } catch (err) {
      console.error('Failed to fetch today reviews:', err);
    }
  };

  const fetchUpcomingReviews = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getUpcomingReviews(studentId);
      setUpcomingReviews(response.data);
    } catch (err) {
      console.error('Failed to fetch upcoming reviews:', err);
    }
  };

  const fetchHistory = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getRevisionHistory(studentId);
      setHistory(response.data);
    } catch (err) {
      console.error('Failed to fetch history:', err);
    }
  };

  const handleGenerateRevision = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    try {
      setLoading(true);
      setError(null);
      await apiService.generateRevision(studentId);
      await fetchTodayReviews();
      await fetchUpcomingReviews();
    } catch (err) {
      setError('Failed to generate revision schedule: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteReview = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    if (!selectedReview) {
      setError('Please select a review to complete');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      await apiService.completeReview({
        student_id: studentId,
        topic_id: selectedReview.topic_id,
        quality_score: qualityScore,
        student_answer: studentAnswer,
        is_correct: qualityScore >= 4,
        actual_minutes_spent: actualMinutes,
      });
      setSelectedReview(null);
      setStudentAnswer('');
      setQualityScore(3);
      await fetchTodayReviews();
      await fetchUpcomingReviews();
      await fetchHistory();
    } catch (err) {
      setError('Failed to complete review: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Revision (Spaced Repetition)</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <div className="mb-6">
        <div className="flex space-x-4 border-b">
          <button
            onClick={() => setActiveTab('today')}
            className={`px-4 py-2 ${activeTab === 'today' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Today's Reviews
          </button>
          <button
            onClick={() => setActiveTab('upcoming')}
            className={`px-4 py-2 ${activeTab === 'upcoming' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Upcoming
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`px-4 py-2 ${activeTab === 'history' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            History
          </button>
        </div>
      </div>

      {activeTab === 'today' && (
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Today's Revision Queue</h2>
              <button
                onClick={handleGenerateRevision}
                disabled={loading}
                className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors text-sm"
              >
                {loading ? 'Generating...' : 'Generate Schedule'}
              </button>
            </div>
            
            {todayReviews.length > 0 ? (
              <div className="space-y-3">
                {todayReviews.map((review) => (
                  <div
                    key={review.topic_id}
                    className={`p-4 rounded-md cursor-pointer ${
                      selectedReview?.topic_id === review.topic_id ? 'bg-blue-100 border-2 border-blue-500' : 'bg-gray-50 hover:bg-gray-100'
                    }`}
                    onClick={() => setSelectedReview(review)}
                  >
                    <div className="font-medium text-gray-800">{review.topic_title}</div>
                    <div className="text-sm text-gray-500">
                      Difficulty: {review.difficulty_adapted} | Est. Time: {review.estimated_minutes} min
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-gray-500">No reviews due today. Generate a schedule to get started.</div>
            )}
          </div>

          {selectedReview && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-800 mb-4">Complete Review</h2>
              
              <div className="mb-4 p-4 bg-blue-50 rounded-md">
                <div className="font-medium text-gray-800 mb-2">{selectedReview.topic_title}</div>
                <div className="text-sm text-gray-600">
                  Try to recall the key concepts from this topic without looking at your notes.
                </div>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">Your Answer</label>
                  <textarea
                    value={studentAnswer}
                    onChange={(e) => setStudentAnswer(e.target.value)}
                    placeholder="Write what you remember..."
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows={4}
                  />
                </div>

                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">
                    Quality Score (0-5): {qualityScore}
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="5"
                    value={qualityScore}
                    onChange={(e) => setQualityScore(parseInt(e.target.value))}
                    className="w-full"
                  />
                  <div className="flex justify-between text-xs text-gray-500 mt-1">
                    <span>0 - Complete blackout</span>
                    <span>5 - Perfect recall</span>
                  </div>
                </div>

                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">Time Spent (minutes)</label>
                  <input
                    type="number"
                    value={actualMinutes}
                    onChange={(e) => setActualMinutes(parseInt(e.target.value))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                <button
                  onClick={handleCompleteReview}
                  disabled={loading}
                  className="bg-green-600 text-white px-6 py-2 rounded-md hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                >
                  {loading ? 'Submitting...' : 'Submit Review'}
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'upcoming' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Upcoming Reviews</h2>
          
          {upcomingReviews.length > 0 ? (
            <div className="space-y-3">
              {upcomingReviews.map((review) => (
                <div key={review.topic_id} className="p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <div className="font-medium text-gray-800">{review.topic_title}</div>
                      <div className="text-sm text-gray-500">
                        Next Review: {review.next_review_date}
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm text-gray-600">Interval: {review.interval} days</div>
                      <div className="text-sm text-gray-600">Reps: {review.repetitions}</div>
                    </div>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full"
                      style={{ width: `${Math.min(review.ease_factor * 20, 100)}%` }}
                    ></div>
                  </div>
                  <div className="text-xs text-gray-500 mt-1">Ease Factor: {review.ease_factor.toFixed(2)}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No upcoming reviews scheduled</div>
          )}
        </div>
      )}

      {activeTab === 'history' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Revision History</h2>
          
          {history.length > 0 ? (
            <div className="space-y-3">
              {history.map((item) => (
                <div key={item.id} className="p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <div className="font-medium text-gray-800">{item.topic_title}</div>
                      <div className="text-sm text-gray-500">
                        Date: {item.review_date} | Time: {item.actual_minutes_spent} min
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-lg font-bold text-blue-600">{item.quality_score}/5</div>
                      <div className="text-sm text-gray-500">{item.difficulty_adapted}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No revision history available</div>
          )}
        </div>
      )}
    </div>
  );
};

export default Revision;
