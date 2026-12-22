import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Profile = () => {
  const navigate = useNavigate();
  const { studentId, studentData, setStudent, hasStudent, clearStudent } = useStudent();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [editing, setEditing] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    preferred_learning_style: 'Reading',
    daily_study_hours: 1.0,
  });
  const [goalText, setGoalText] = useState('');
  const [targetDate, setTargetDate] = useState('');

  useEffect(() => {
    if (hasStudent) {
      fetchStudentData();
    } else {
      setLoading(false);
    }
  }, [hasStudent]);

  const fetchStudentData = async () => {
    try {
      setLoading(true);
      const response = await apiService.getStudent(studentId);
      setStudent(studentId, response.data);
      setFormData({
        name: response.data.name,
        email: response.data.email,
        preferred_learning_style: response.data.preferred_learning_style || 'Reading',
        daily_study_hours: response.data.daily_study_hours || 1.0,
      });
      setError(null);
    } catch (err) {
      if (err.response?.status === 404) {
        // Student doesn't exist, clear the invalid studentId and show create form
        clearStudent();
        setError(null);
      } else {
        setError('Failed to load profile: ' + (err.response?.data?.detail || err.message));
      }
      console.error('Profile error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProfile = async () => {
    try {
      setLoading(true);
      const response = await apiService.createStudent(formData);
      // The API returns the profile identifier as `id` (StudentProfileModel).
      // Keep `student_id` as a fallback for older backend responses.
      const createdStudentId = response.data.id || response.data.student_id;
      setStudent(createdStudentId, response.data);
      setError(null);
      // Navigate to dashboard after successful creation
      navigate('/');
    } catch (err) {
      setError('Failed to create profile: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateProfile = async () => {
    if (!studentId) return;
    try {
      setLoading(true);
      await apiService.updateStudent({
        student_id: studentId,
        ...formData,
      });
      await fetchStudentData();
      setEditing(false);
      setError(null);
    } catch (err) {
      setError('Failed to update profile: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleUpdatePreferences = async () => {
    if (!studentId) return;
    try {
      setLoading(true);
      await apiService.updatePreferences({
        student_id: studentId,
        preferred_learning_style: formData.preferred_learning_style,
        daily_study_hours: formData.daily_study_hours,
      });
      await fetchStudentData();
      setError(null);
    } catch (err) {
      setError('Failed to update preferences: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleAddGoal = async () => {
    if (!studentId) return;
    if (!goalText || !targetDate) {
      setError('Please fill in both goal text and target date');
      return;
    }

    try {
      setLoading(true);
      await apiService.addGoal({
        student_id: studentId,
        goal_text: goalText,
        target_date: targetDate,
      });
      setGoalText('');
      setTargetDate('');
      await fetchStudentData();
      setError(null);
    } catch (err) {
      setError('Failed to add goal: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-600">Loading profile...</div>
      </div>
    );
  }

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Student Profile</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      {!hasStudent || !studentData ? (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Create Student Profile</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Name</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Email</label>
              <input
                type="email"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Learning Style</label>
              <select
                value={formData.preferred_learning_style}
                onChange={(e) => setFormData({ ...formData, preferred_learning_style: e.target.value })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="Reading">Reading</option>
                <option value="Visual">Visual</option>
                <option value="MCQ">MCQ</option>
                <option value="Hands-on">Hands-on</option>
              </select>
            </div>

            <div>
              <label className="block text-gray-700 text-sm font-medium mb-2">Daily Study Hours</label>
              <input
                type="number"
                step="0.5"
                value={formData.daily_study_hours}
                onChange={(e) => setFormData({ ...formData, daily_study_hours: parseFloat(e.target.value) })}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              onClick={handleCreateProfile}
              disabled={loading}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              {loading ? 'Creating...' : 'Create Profile'}
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Profile Information</h2>
              <button
                onClick={() => setEditing(!editing)}
                className="text-blue-600 hover:text-blue-800"
              >
                {editing ? 'Cancel' : 'Edit'}
              </button>
            </div>

            {editing ? (
              <div className="space-y-4">
                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">Name</label>
                  <input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">Email</label>
                  <input
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                <button
                  onClick={handleUpdateProfile}
                  className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 transition-colors"
                >
                  Save Changes
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                <div className="text-gray-600">
                  <span className="font-medium">Name:</span> {studentData.name}
                </div>
                <div className="text-gray-600">
                  <span className="font-medium">Email:</span> {studentData.email}
                </div>
                <div className="text-gray-600">
                  <span className="font-medium">Student ID:</span> {studentData.student_id}
                </div>
              </div>
            )}
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Learning Preferences</h2>
            
            <div className="space-y-4">
              <div>
                <label className="block text-gray-700 text-sm font-medium mb-2">Learning Style</label>
                <select
                  value={formData.preferred_learning_style}
                  onChange={(e) => setFormData({ ...formData, preferred_learning_style: e.target.value })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="Reading">Reading</option>
                  <option value="Visual">Visual</option>
                  <option value="MCQ">MCQ</option>
                  <option value="Hands-on">Hands-on</option>
                </select>
              </div>

              <div>
                <label className="block text-gray-700 text-sm font-medium mb-2">Daily Study Hours</label>
                <input
                  type="number"
                  step="0.5"
                  value={formData.daily_study_hours}
                  onChange={(e) => setFormData({ ...formData, daily_study_hours: parseFloat(e.target.value) })}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <button
                onClick={handleUpdatePreferences}
                className="bg-green-600 text-white px-6 py-2 rounded-md hover:bg-green-700 transition-colors"
              >
                Update Preferences
              </button>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold text-gray-800 mb-4">Learning Goals</h2>
            
            <div className="space-y-4">
              <div className="flex space-x-4">
                <input
                  type="text"
                  placeholder="Enter goal"
                  value={goalText}
                  onChange={(e) => setGoalText(e.target.value)}
                  className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <input
                  type="date"
                  value={targetDate}
                  onChange={(e) => setTargetDate(e.target.value)}
                  className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <button
                  onClick={handleAddGoal}
                  className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
                >
                  Add Goal
                </button>
              </div>

              {studentData.goals && studentData.goals.length > 0 ? (
                <ul className="space-y-2">
                  {studentData.goals.map((goal, index) => (
                    <li key={index} className="p-3 bg-gray-50 rounded-md flex justify-between items-center">
                      <div>
                        <div className="text-gray-700">{goal.goal_text}</div>
                        <div className="text-sm text-gray-500">Target: {goal.target_date}</div>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="text-gray-500">No goals set yet</div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Profile;
