import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { useStudent } from '../contexts/StudentContext';

const Projects = () => {
  const navigate = useNavigate();
  const { studentId, hasStudent } = useStudent();
  const [activeTab, setActiveTab] = useState('recommend');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [completedProjects, setCompletedProjects] = useState([]);
  const [learningPath, setLearningPath] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [githubUrl, setGithubUrl] = useState('');
  const [score, setScore] = useState(7.0);
  const [datasetInfo, setDatasetInfo] = useState(null);
  const [githubInfo, setGithubInfo] = useState(null);

  useEffect(() => {
    if (hasStudent) {
      fetchRecommendations();
      fetchCompletedProjects();
      fetchLearningPath();
      fetchAnalytics();
    }
  }, [hasStudent, studentId]);

  const fetchRecommendations = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getActiveRecommendations(studentId);
      setRecommendations(response.data);
    } catch (err) {
      console.error('Failed to fetch recommendations:', err);
    }
  };

  const fetchCompletedProjects = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getProjectHistory(studentId);
      setCompletedProjects(response.data);
    } catch (err) {
      console.error('Failed to fetch completed projects:', err);
    }
  };

  const fetchLearningPath = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getLearningPath(studentId);
      setLearningPath(response.data.path);
    } catch (err) {
      console.error('Failed to fetch learning path:', err);
    }
  };

  const fetchAnalytics = async () => {
    if (!studentId) return;
    try {
      const response = await apiService.getProjectAnalytics(studentId);
      setAnalytics(response.data);
    } catch (err) {
      console.error('Failed to fetch analytics:', err);
    }
  };

  const handleGenerateRecommendations = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.recommendProjects({ student_id: studentId });
      setRecommendations(response.data);
    } catch (err) {
      setError('Failed to generate recommendations: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleCompleteProject = async () => {
    if (!studentId) {
      setError('Please create a student profile first');
      return;
    }
    if (!selectedProject) {
      setError('Please select a project to complete');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      await apiService.completeProject({
        student_id: studentId,
        project_id: selectedProject.project_id,
        github_submission_url: githubUrl,
        student_score: score,
      });
      setSelectedProject(null);
      setGithubUrl('');
      setScore(7.0);
      await fetchRecommendations();
      await fetchCompletedProjects();
      await fetchAnalytics();
    } catch (err) {
      setError('Failed to complete project: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleViewDataset = async (projectId) => {
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getProjectDataset(projectId);
      setDatasetInfo(response.data);
      setActiveTab('dataset');
    } catch (err) {
      setError('Failed to fetch dataset: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleViewGithub = async (projectId) => {
    try {
      setLoading(true);
      setError(null);
      const response = await apiService.getProjectGithub(projectId);
      setGithubInfo(response.data);
      setActiveTab('github');
    } catch (err) {
      setError('Failed to fetch GitHub template: ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Project Recommendations</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-6">
          {error}
        </div>
      )}

      <div className="mb-6">
        <div className="flex space-x-4 border-b">
          <button
            onClick={() => setActiveTab('recommend')}
            className={`px-4 py-2 ${activeTab === 'recommend' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Recommendations
          </button>
          <button
            onClick={() => setActiveTab('completed')}
            className={`px-4 py-2 ${activeTab === 'completed' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Completed
          </button>
          <button
            onClick={() => setActiveTab('path')}
            className={`px-4 py-2 ${activeTab === 'path' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Learning Path
          </button>
          <button
            onClick={() => setActiveTab('analytics')}
            className={`px-4 py-2 ${activeTab === 'analytics' ? 'border-b-2 border-blue-600 text-blue-600' : 'text-gray-600'}`}
          >
            Analytics
          </button>
        </div>
      </div>

      {activeTab === 'recommend' && (
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-gray-800">Recommended Projects</h2>
              <button
                onClick={handleGenerateRecommendations}
                disabled={loading}
                className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors text-sm"
              >
                {loading ? 'Generating...' : 'Generate New'}
              </button>
            </div>
            
            {recommendations.length > 0 ? (
              <div className="space-y-4">
                {recommendations.map((project) => (
                  <div
                    key={project.project_id}
                    className={`p-4 rounded-md cursor-pointer ${
                      selectedProject?.project_id === project.project_id ? 'bg-blue-100 border-2 border-blue-500' : 'bg-gray-50 hover:bg-gray-100'
                    }`}
                    onClick={() => setSelectedProject(project)}
                  >
                    <div className="flex justify-between items-start mb-2">
                      <div>
                        <div className="font-medium text-gray-800">{project.title}</div>
                        <div className="text-sm text-gray-500">
                          Difficulty: {project.difficulty} | {project.estimated_duration_hours}h
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-sm font-medium text-blue-600">
                          {(project.confidence_score * 100).toFixed(0)}% match
                        </div>
                        <div className="text-xs text-gray-500">
                          Portfolio: {project.portfolio_value_score.toFixed(1)}/10
                        </div>
                      </div>
                    </div>
                    <div className="text-sm text-gray-600 mb-2">{project.description}</div>
                    <div className="flex flex-wrap gap-2 mb-2">
                      {project.technology_stack?.map((tech, index) => (
                        <span key={index} className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-xs">
                          {tech}
                        </span>
                      ))}
                    </div>
                    <div className="text-xs text-gray-500">{project.recommendation_reason}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="text-gray-500">No recommendations available. Click "Generate New" to get started.</div>
            )}
          </div>

          {selectedProject && (
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-xl font-semibold text-gray-800 mb-4">Complete Project</h2>
              
              <div className="mb-4 p-4 bg-blue-50 rounded-md">
                <div className="font-medium text-gray-800 mb-2">{selectedProject.title}</div>
                <div className="text-sm text-gray-600">{selectedProject.description}</div>
              </div>

              <div className="space-y-4">
                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">GitHub URL</label>
                  <input
                    type="url"
                    value={githubUrl}
                    onChange={(e) => setGithubUrl(e.target.value)}
                    placeholder="https://github.com/username/repo"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>

                <div>
                  <label className="block text-gray-700 text-sm font-medium mb-2">
                    Self-Assessment Score (1-10): {score}
                  </label>
                  <input
                    type="range"
                    min="1"
                    max="10"
                    step="0.5"
                    value={score}
                    onChange={(e) => setScore(parseFloat(e.target.value))}
                    className="w-full"
                  />
                </div>

                <div className="flex space-x-4">
                  <button
                    onClick={handleCompleteProject}
                    disabled={loading}
                    className="bg-green-600 text-white px-6 py-2 rounded-md hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                  >
                    {loading ? 'Submitting...' : 'Mark Complete'}
                  </button>
                  <button
                    onClick={() => handleViewDataset(selectedProject.project_id)}
                    className="bg-blue-600 text-white px-4 py-2 rounded-md hover:bg-blue-700 transition-colors"
                  >
                    View Dataset
                  </button>
                  <button
                    onClick={() => handleViewGithub(selectedProject.project_id)}
                    className="bg-purple-600 text-white px-4 py-2 rounded-md hover:bg-purple-700 transition-colors"
                  >
                    GitHub Template
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'completed' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Completed Projects</h2>
          
          {completedProjects.length > 0 ? (
            <div className="space-y-3">
              {completedProjects.map((project) => (
                <div key={project.project_id} className="p-4 bg-gray-50 rounded-md">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <div className="font-medium text-gray-800">{project.title}</div>
                      <div className="text-sm text-gray-500">
                        Difficulty: {project.difficulty} | {project.estimated_duration_hours}h
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-lg font-bold text-green-600">{(project.confidence_score * 10).toFixed(1)}/10</div>
                      <div className="text-sm text-gray-500">Score</div>
                    </div>
                  </div>
                  {project.github_template_url && (
                    <a
                      href={project.github_template_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-600 hover:underline text-sm"
                    >
                      View Submission →
                    </a>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No completed projects yet</div>
          )}
        </div>
      )}

      {activeTab === 'path' && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Project Learning Path</h2>
          
          {learningPath.length > 0 ? (
            <div className="space-y-3">
              {learningPath.map((item) => (
                <div key={item.project_id} className="p-4 bg-gray-50 rounded-md flex items-center">
                  <div className="w-8 h-8 bg-blue-600 text-white rounded-full flex items-center justify-center mr-4 font-medium">
                    {item.sequence_number}
                  </div>
                  <div className="flex-1">
                    <div className="font-medium text-gray-800">{item.title}</div>
                    <div className="text-sm text-gray-500">Difficulty: {item.difficulty}</div>
                  </div>
                  <span className={`px-2 py-1 rounded text-xs ${
                    item.status === 'Completed' ? 'bg-green-100 text-green-800' : 'bg-blue-100 text-blue-800'
                  }`}>
                    {item.status}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-gray-500">No learning path available</div>
          )}
        </div>
      )}

      {activeTab === 'analytics' && analytics && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Project Analytics</h2>
          
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="p-4 bg-blue-50 rounded-md text-center">
              <div className="text-2xl font-bold text-blue-600">{analytics.projects_completed}</div>
              <div className="text-sm text-gray-600">Completed</div>
            </div>
            <div className="p-4 bg-green-50 rounded-md text-center">
              <div className="text-2xl font-bold text-green-600">{analytics.average_difficulty}</div>
              <div className="text-sm text-gray-600">Avg Difficulty</div>
            </div>
            <div className="p-4 bg-purple-50 rounded-md text-center">
              <div className="text-2xl font-bold text-purple-600">{analytics.career_readiness_score.toFixed(1)}</div>
              <div className="text-sm text-gray-600">Career Readiness</div>
            </div>
            <div className="p-4 bg-yellow-50 rounded-md text-center">
              <div className="text-2xl font-bold text-yellow-600">{analytics.portfolio_score.toFixed(1)}</div>
              <div className="text-sm text-gray-600">Portfolio Score</div>
            </div>
          </div>

          <div className="mb-6">
            <div className="flex justify-between items-center mb-2">
              <span className="text-gray-600">Skill Coverage</span>
              <span className="text-gray-800 font-medium">{analytics.skill_coverage_pct.toFixed(1)}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-3">
              <div
                className="bg-blue-600 h-3 rounded-full"
                style={{ width: `${analytics.skill_coverage_pct}%` }}
              ></div>
            </div>
          </div>

          {analytics.missing_skills && analytics.missing_skills.length > 0 && (
            <div className="p-4 bg-red-50 rounded-md">
              <h3 className="font-medium text-gray-800 mb-2">Missing Skills</h3>
              <div className="flex flex-wrap gap-2">
                {analytics.missing_skills.map((skill, index) => (
                  <span key={index} className="px-2 py-1 bg-red-100 text-red-800 rounded text-xs">
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'dataset' && datasetInfo && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Dataset Information</h2>
          
          <button
            onClick={() => setActiveTab('recommend')}
            className="mb-4 text-blue-600 hover:underline"
          >
            ← Back to Recommendations
          </button>

          <div className="space-y-4">
            <div>
              <div className="text-sm text-gray-500 mb-1">Dataset Name</div>
              <div className="font-medium text-gray-800">{datasetInfo.dataset_name}</div>
            </div>
            <div>
              <div className="text-sm text-gray-500 mb-1">URL/Description</div>
              <div className="text-gray-700">{datasetInfo.dataset_url_or_desc}</div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'github' && githubInfo && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">GitHub Template</h2>
          
          <button
            onClick={() => setActiveTab('recommend')}
            className="mb-4 text-blue-600 hover:underline"
          >
            ← Back to Recommendations
          </button>

          <div className="space-y-4">
            <div>
              <div className="text-sm text-gray-500 mb-1">Repository URL</div>
              <a
                href={githubInfo.repo_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-blue-600 hover:underline"
              >
                {githubInfo.repo_url}
              </a>
            </div>

            <div>
              <div className="text-sm text-gray-500 mb-1">Folder Structure</div>
              <pre className="bg-gray-50 p-3 rounded-md text-sm overflow-x-auto">
                {githubInfo.folder_structure}
              </pre>
            </div>

            <div>
              <div className="text-sm text-gray-500 mb-1">README Template</div>
              <pre className="bg-gray-50 p-3 rounded-md text-sm overflow-x-auto">
                {githubInfo.readme_template}
              </pre>
            </div>

            {githubInfo.deployment_template && (
              <div>
                <div className="text-sm text-gray-500 mb-1">Deployment Template</div>
                <pre className="bg-gray-50 p-3 rounded-md text-sm overflow-x-auto">
                  {githubInfo.deployment_template}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default Projects;
