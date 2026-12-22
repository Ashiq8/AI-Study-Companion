import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

// API Service Methods
export const apiService = {
  // Upload & Curriculum
  uploadPdf: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },

  extractCurriculum: async (filename) => {
    return api.post('/curriculum/extract', { filename });
  },

  extractCurriculumFromFile: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/curriculum/extract/file', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },

  // Student Profile
  createStudent: async (data) => {
    return api.post('/student/create', data);
  },

  getStudent: async (studentId) => {
    return api.get(`/student/${studentId}`);
  },

  updateStudent: async (data) => {
    return api.put('/student/update', data);
  },

  updatePreferences: async (data) => {
    return api.post('/student/preferences', data);
  },

  addGoal: async (data) => {
    return api.post('/student/goal', data);
  },

  getDashboard: async (studentId) => {
    return api.get(`/student/dashboard/get?student_id=${studentId}`);
  },

  getAnalytics: async (studentId) => {
    return api.get(`/student/analytics/get?student_id=${studentId}`);
  },

  // Assessment
  startAssessment: async (data) => {
    return api.post('/assessment/start', data);
  },

  submitAnswer: async (data) => {
    return api.post('/assessment/answer', data);
  },

  submitAssessment: async (data) => {
    return api.post('/assessment/submit', data);
  },

  getAssessmentResult: async (attemptId) => {
    return api.get(`/assessment/result/${attemptId}`);
  },

  getAssessmentHistory: async (studentId) => {
    return api.get(`/assessment/history/${studentId}`);
  },

  getMasteryScores: async (studentId) => {
    return api.get(`/assessment/mastery/${studentId}`);
  },

  // Roadmap
  generateRoadmap: async (data) => {
    return api.post('/roadmap/generate', data);
  },

  updateRoadmapItem: async (data) => {
    return api.post('/roadmap/update', data);
  },

  getTodayRoadmap: async (studentId) => {
    return api.get(`/roadmap/today?student_id=${studentId}`);
  },

  getWeeklyRoadmap: async (studentId) => {
    return api.get(`/roadmap/week?student_id=${studentId}`);
  },

  getStudentRoadmap: async (studentId) => {
    return api.get(`/roadmap/${studentId}`);
  },

  regenerateRoadmap: async (data) => {
    return api.post('/roadmap/regenerate', data);
  },

  // AI Mentor
  processChat: async (data) => {
    return api.post('/mentor/chat', data);
  },

  getExplanation: async (data) => {
    return api.post('/mentor/explain', data);
  },

  getHint: async (data) => {
    return api.post('/mentor/hint', data);
  },

  getQuizQuestion: async (data) => {
    return api.post('/mentor/quiz', data);
  },

  getSessionReview: async (data) => {
    return api.post('/mentor/review', data);
  },

  getStudentSession: async (studentId) => {
    return api.get(`/mentor/session/${studentId}`);
  },

  // Revision
  generateRevision: async (studentId) => {
    return api.post(`/revision/generate?student_id=${studentId}`);
  },

  getTodayReviews: async (studentId) => {
    return api.get(`/revision/today?student_id=${studentId}`);
  },

  completeReview: async (data) => {
    return api.post('/revision/complete', data);
  },

  getRevisionHistory: async (studentId) => {
    return api.get(`/revision/history?student_id=${studentId}`);
  },

  getUpcomingReviews: async (studentId) => {
    return api.get(`/revision/upcoming?student_id=${studentId}`);
  },

  // Interview
  startInterview: async (data) => {
    return api.post('/interview/start', data);
  },

  getInterviewQuestion: async (data) => {
    return api.post('/interview/question', data);
  },

  submitInterviewAnswer: async (data) => {
    return api.post('/interview/answer', data);
  },

  getInterviewHint: async (data) => {
    return api.post('/interview/hint', data);
  },

  endInterview: async (data) => {
    return api.post('/interview/end', data);
  },

  getInterviewHistory: async (studentId) => {
    return api.get(`/interview/history/${studentId}`);
  },

  getInterviewReport: async (sessionId) => {
    return api.get(`/interview/report/${sessionId}`);
  },

  getInterviewAnalytics: async (studentId) => {
    return api.get(`/interview/analytics/${studentId}`);
  },

  // Project Recommendations
  recommendProjects: async (data) => {
    return api.post('/projects/recommend', data);
  },

  completeProject: async (data) => {
    return api.post('/projects/complete', data);
  },

  getProjectHistory: async (studentId) => {
    return api.get(`/projects/history/${studentId}`);
  },

  getProjectDataset: async (projectId) => {
    return api.get(`/projects/dataset/${projectId}`);
  },

  getProjectGithub: async (projectId) => {
    return api.get(`/projects/github/${projectId}`);
  },

  getLearningPath: async (studentId) => {
    return api.get(`/projects/learning-path/${studentId}`);
  },

  getProjectAnalytics: async (studentId) => {
    return api.get(`/projects/analytics/${studentId}`);
  },

  getActiveRecommendations: async (studentId) => {
    return api.get(`/projects/${studentId}`);
  },

  // Knowledge Graph
  analyzeGraph: async () => {
    return api.get('/graph/analyze');
  },

  getTopicDetails: async (topicId) => {
    return api.get(`/graph/topic/${topicId}`);
  },

  getLearningPath: async (topicId) => {
    return api.get(`/graph/path/${topicId}`);
  },

  getNextTopics: async (completedIds) => {
    return api.get(`/graph/next?completed_ids=${completedIds}`);
  },
};

export default api;
