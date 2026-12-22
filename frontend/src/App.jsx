import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { StudentProvider } from './contexts/StudentContext';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Upload from './pages/Upload';
import Profile from './pages/Profile';
import Assessment from './pages/Assessment';
import Roadmap from './pages/Roadmap';
import Mentor from './pages/Mentor';
import Revision from './pages/Revision';
import Interview from './pages/Interview';
import Projects from './pages/Projects';

function App() {
  return (
    <StudentProvider>
      <Router>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/assessment" element={<Assessment />} />
            <Route path="/roadmap" element={<Roadmap />} />
            <Route path="/mentor" element={<Mentor />} />
            <Route path="/revision" element={<Revision />} />
            <Route path="/interview" element={<Interview />} />
            <Route path="/projects" element={<Projects />} />
          </Routes>
        </Layout>
      </Router>
    </StudentProvider>
  );
}

export default App;
