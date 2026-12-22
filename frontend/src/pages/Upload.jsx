import React, { useState } from 'react';
import { apiService } from '../services/api';

const Upload = () => {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [curriculumData, setCurriculumData] = useState(null);
  const [error, setError] = useState(null);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile && selectedFile.type === 'application/pdf') {
      setFile(selectedFile);
      setError(null);
    } else {
      setError('Please select a valid PDF file');
      setFile(null);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file first');
      return;
    }

    try {
      setUploading(true);
      setError(null);
      
      const response = await apiService.extractCurriculumFromFile(file);
      setUploadResult({ message: 'Upload successful', filename: file.filename });
      setCurriculumData(response.data);
      setError(null);
    } catch (err) {
      setError('Failed to upload and extract curriculum: ' + (err.response?.data?.detail || err.message));
      console.error('Upload error:', err);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Upload Curriculum</h1>
      
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <h2 className="text-xl font-semibold text-gray-800 mb-4">Upload PDF Curriculum</h2>
        
        <div className="mb-4">
          <label className="block text-gray-700 text-sm font-medium mb-2">
            Select PDF File
          </label>
          <input
            type="file"
            accept=".pdf"
            onChange={handleFileChange}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {file && (
          <div className="mb-4 p-3 bg-blue-50 rounded-md">
            <div className="text-sm text-gray-700">
              <span className="font-medium">Selected file:</span> {file.name}
            </div>
            <div className="text-sm text-gray-500">
              Size: {(file.size / 1024).toFixed(2)} KB
            </div>
          </div>
        )}

        <button
          onClick={handleUpload}
          disabled={!file || uploading || extracting}
          className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
        >
          {uploading ? 'Uploading...' : extracting ? 'Extracting...' : 'Upload & Extract'}
        </button>

        {error && (
          <div className="mt-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
            {error}
          </div>
        )}

        {uploadResult && (
          <div className="mt-4 bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded">
            {uploadResult.message}
          </div>
        )}
      </div>

      {curriculumData && (
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-4">Extracted Curriculum</h2>
          
          <div className="mb-4">
            <div className="text-gray-600">
              <span className="font-medium">Course Title:</span> {curriculumData.course_title}
            </div>
            <div className="text-gray-600">
              <span className="font-medium">Total Topics:</span> {curriculumData.topics?.length || 0}
            </div>
          </div>

          {curriculumData.topics && curriculumData.topics.length > 0 && (
            <div>
              <h3 className="text-lg font-medium text-gray-700 mb-3">Topics</h3>
              <div className="space-y-2 max-h-96 overflow-y-auto">
                {curriculumData.topics.map((topic, index) => (
                  <div key={index} className="p-3 bg-gray-50 rounded-md">
                    <div className="font-medium text-gray-800">{topic.title}</div>
                    <div className="text-sm text-gray-500">
                      Difficulty: {topic.difficulty} | Pages: {topic.page_range}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Upload;
