import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Dashboard = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (hasStudent) {
      fetchDashboardData();
    } else {
      setLoading(false);
      setError('Please create a student profile first to access the dashboard.');
    }
  }, [hasStudent, studentId]);

  const fetchDashboardData = async () => {
    if (!studentId) return;
    try {
      setLoading(true);
      const response = await apiService.getDashboard(studentId);
      setDashboardData(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to load dashboard data. Please create a student profile first.');
      console.error('Dashboard error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-600">Loading dashboard...</div>
      </div>
    );
  }

  if (error && !hasStudent) {
    return (
      <div className="bg-yellow-50 border border-yellow-200 text-yellow-700 px-4 py-3 rounded">
        {error}{' '}
        <button
          onClick={() => navigate('/profile')}
          className="underline font-medium"
        >
          Create Profile
        </button>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
        {error}
      </div>
    );
  }

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Dashboard</h1>
      
      {dashboardData ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-gray-500 text-sm mb-2">Overall Completion</div>
            <div className="text-3xl font-bold text-blue-600">
              {dashboardData.overall_completion_percentage?.toFixed(1) || 0}%
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-gray-500 text-sm mb-2">Total Study Time</div>
            <div className="text-3xl font-bold text-green-600">
              {Math.floor((dashboardData.total_study_time_minutes || 0) / 60)}h
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-gray-500 text-sm mb-2">Completed Topics</div>
            <div className="text-3xl font-bold text-purple-600">
              {dashboardData.completed_topics_count || 0}
            </div>
          </div>
          
          <div className="bg-white rounded-lg shadow p-6">
            <div className="text-gray-500 text-sm mb-2">Weak Topics</div>
            <div className="text-3xl font-bold text-red-600">
              {dashboardData.weak_topics_count || 0}
            </div>
          </div>
        </div>
      ) : (
        <div className="bg-yellow-50 border border-yellow-200 text-yellow-700 px-4 py-3 rounded">
          No dashboard data available. Please create a student profile and upload curriculum.
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {dashboardData?.learning_goals && dashboardData.learning_goals.length > 0 && (
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Learning Goals</h2>
            <ul className="space-y-2">
              {dashboardData.learning_goals.map((goal, index) => (
                <li key={index} className="flex items-start">
                  <span className="text-blue-500 mr-2">•</span>
                  <div>
                    <div className="text-gray-700">{goal.goal_text}</div>
                    <div className="text-sm text-gray-500">Target: {goal.target_date}</div>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {dashboardData?.next_unlocked_topics && dashboardData.next_unlocked_topics.length > 0 && (
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Next Topics to Study</h2>
            <ul className="space-y-2">
              {dashboardData.next_unlocked_topics.map((topic, index) => (
                <li key={index} className="flex items-start">
                  <span className="text-green-500 mr-2">•</span>
                  <div className="text-gray-700">
                    {typeof topic === 'string' ? topic : topic.title || topic.concept || topic.skill || topic.id}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
