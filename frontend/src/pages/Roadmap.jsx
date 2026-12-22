import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Roadmap = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [activeTab, setActiveTab] = useState('generate');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [goalId, setGoalId] = useState('demo_goal');
  const [roadmap, setRoadmap] = useState(null);
  const [todayItems, setTodayItems] = useState([]);
  const [weeklyItems, setWeeklyItems] = useState([]);

  useEffect(() => {
    if (hasStudent) {
      fetchTodayItems();
      fetchWeeklyItems();
      fetchRoadmap();
    }
  }, [hasStudent, studentId]);

  const fetchTodayItems = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getTodayRoadmap(studentId);
      setTodayItems(response.data);
    } catch (err) {
      console.error('Failed to fetch today items:', err);
    }
  };

  const fetchWeeklyItems = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getWeeklyRoadmap(studentId);
      setWeeklyItems(response.data);
    } catch (err) {
      console.error('Failed to fetch weekly items:', err);
    }
  };

  const fetchRoadmap = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getStudentRoadmap(studentId);
      setRoadmap(response.data);
    } catch (err) {
      console.error('Failed to fetch roadmap:', err);
    }
  };

  const handleGenerateRoadmap = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.generateRoadmap({
        student_id: studentId,
        goal_id: goalId,
      });
      setRoadmap(response.data);
      await fetchTodayItems();
      await fetchWeeklyItems();
      setActiveTab('view');
    } catch (err) {
      setError('Failed to generate roadmap: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateItem = async (itemId, status) => {
    if (!studentId) return;
    try {
      await apiService.updateRoadmapItem({
        student_id: studentId,
        roadmap_item_id: itemId,
        status: status,
        actual_minutes_spent: 30,
      });
      await fetchTodayItems();
      await fetchWeeklyItems();
      await fetchRoadmap();
      setError(null);
    } catch (err) {
      setError('Failed to update item: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleRegenerate = async () => {
    if (!studentId) return;
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.regenerateRoadmap({
        student_id: studentId,
        goal_id: goalId,
      });
      setRoadmap(response.data);
      await fetchTodayItems();
      await fetchWeeklyItems();
    } catch (err) {
      setError('Failed to regenerate roadmap: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Study Roadmap</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <div className="mb-6">
        <div className="flex space-x-4 border-b">
          <button
            onClick={() => setActiveTab('generate')}
            className={`px-4 py-2 ${activeTab === 'generate' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Generate Roadmap
          </button>
          <button
            onClick={() => setActiveTab('today')}
            className={`px-4 py-2 ${activeTab === 'today' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Today's Tasks
          </button>
          <button
            onClick={() => setActiveTab('week')}
            className={`px-4 py-2 ${activeTab === 'week' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            This Week
          </button>
          <button
            onClick={() => setActiveTab('view')}
            className={`px-4 py-2 ${activeTab === 'view' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Full Roadmap
          </button>
        </div>
      </div>

      {activeTab === 'generate' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Generate New Roadmap</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Goal ID</label>
              <input
                type="text"
                value={goalId}
                onChange={(e) => setGoalId(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              onClick={handleGenerateRoadmap}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Generating...' : 'Generate Roadmap'}
            </button>
          </div>
        </div>
      )}

      {activeTab === 'today' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Today's Study Tasks</h2>
          
          {todayItems.length > 0 ? (
            <div className="space-y-3">
              {todayItems.map((item) => (
                <div key={item.id} className="p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <div className="font-medium text-gray-800">{item.topic_title}</div>
                      <div className="text-sm text-gray-500">
                        Est. Time: {item.estimated_minutes} min | Style: {item.recommended_style}
                      </div>
                    </div>
                    <span className={`px-2 py-1 rounded text-xs ${
                      item.status === 'Completed' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'
                    }`}>
                      {item.status}
                    </span>
                  </div>
                  <div className="text-sm text-gray-600 mb-3">{item.reason}</div>
                  {item.status !== 'Completed' && (
                    <button
                      onClick={() => handleUpdateItem(item.id, 'Completed')}
                      className="bg-green-600 text-white px-4 py-1 rounded text-sm hover:bg-green-700 transition-colors"
                    >
                      Mark Complete
                    </button>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No tasks scheduled for today</div>
          )}
        </div>
      )}

      {activeTab === 'week' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">This Week's Tasks</h2>
          
          {weeklyItems.length > 0 ? (
            <div className="space-y-3">
              {weeklyItems.map((item) => (
                <div key={item.id} className="p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <div className="font-medium text-gray-800">{item.topic_title}</div>
                      <div className="text-sm text-gray-500">
                        Date: {item.target_date} | Est. Time: {item.estimated_minutes} min
                      </div>
                    </div>
                    <span className={`px-2 py-1 rounded text-xs ${
                      item.status === 'Completed' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'
                    }`}>
                      {item.status}
                    </span>
                  </div>
                  <div className="text-sm text-gray-600">{item.reason}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No tasks scheduled for this week</div>
          )}
        </div>
      )}

      {activeTab === 'view' && roadmap && (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold text-gray-800">Full Study Roadmap</h2>
            <button
              onClick={handleRegenerate}
              disabled={loading}
              className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors text-sm"
            >
              {loading ? 'Regenerating...' : 'Regenerate'}
            </button>
          </div>
          
          <div className="mb-4 text-sm text-gray-600">
            Version: {roadmap.version} | Status: {roadmap.status} | Created: {new Date(roadmap.created_at).toLocaleDateString()}
          </div>

          <div className="space-y-3">
            {roadmap.items.map((item) => (
              <div key={item.id} className="p-4 bg-gray-50 rounded-md">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <div className="font-medium text-gray-800">
                      #{item.sequence_number} - {item.topic_title}
                    </div>
                    <div className="text-sm text-gray-500">
                      Date: {item.target_date} | Est. Time: {item.estimated_minutes} min
                    </div>
                  </div>
                  <span className={`px-2 py-1 rounded text-xs ${
                    item.status === 'Completed' ? 'bg-green-100 text-green-800' : 
                    item.status === 'Unlocked' ? 'bg-blue-100 text-blue-800' : 'bg-gray-100 text-gray-800'
                  }`}>
                    {item.status}
                  </span>
                </div>
                <div className="text-sm text-gray-600 mb-2">
                  Style: {item.recommended_style}
                </div>
                <div className="text-sm text-gray-600">{item.reason}</div>
                {item.status !== 'Completed' && (
                  <button
                    onClick={() => handleUpdateItem(item.id, 'Completed')}
                    className="mt-2 bg-green-600 text-white px-4 py-1 rounded text-sm hover:bg-green-700 transition-colors"
                  >
                    Mark Complete
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default Roadmap;
